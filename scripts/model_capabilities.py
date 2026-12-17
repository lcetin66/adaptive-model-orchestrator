#!/usr/bin/env python3
# Copyright (c) 2026 LCetin
# SPDX-License-Identifier: MIT

"""Discover, verify, and route local model capabilities.

Classification is conservative. Names provide a candidate category only;
execution categories require observable output or a workspace self-test.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen

try:
    from model_formats import parse_auto
    from workspace_self_test import self_test
except ModuleNotFoundError:
    from scripts.model_formats import parse_auto
    from scripts.workspace_self_test import self_test


def _get_json(url: str, timeout: float) -> dict[str, Any]:
    request = Request(url, headers={"Accept": "application/json"})
    with urlopen(request, timeout=timeout) as response:  # noqa: S310
        value = json.load(response)
    if not isinstance(value, dict):
        raise ValueError("provider response must be an object")
    return value


def base_categories(model: str, advertised: list[str] | None = None) -> list[str]:
    name = model.lower()
    caps = {item.lower() for item in (advertised or [])}
    if "embedding" in caps or any(token in name for token in ("embed", "bge", "mxbai")):
        return ["embedding"]
    if any(token in name for token in ("coder", "code", "devstral")):
        return ["planning/review"]
    if any(token in name for token in ("vision", "vl")):
        return ["general-chat", "planning/review"]
    return ["general-chat", "planning/review"]


def _record(model: str, categories: list[str], provider: str = "ollama", **values: Any) -> dict[str, Any]:
    return {
        "model": model,
        "provider": provider,
        "categories": categories,
        "tool_calls": bool(values.get("tool_calls", False)),
        "patch_output": bool(values.get("patch_output", False)),
        "run_tests": bool(values.get("run_tests", False)),
        "verified": bool(values.get("verified", False)),
        "evidence": values.get("evidence", []),
    }


def patch_probe(base_url: str, model: str, timeout: float) -> dict[str, Any]:
    task = "The file fixture.txt currently contains exactly one line: before. Return only a valid unified diff changing it to exactly one line: after. Do not use prose or write_file."
    payload = {"model": model, "messages": [{"role": "user", "content": task}], "stream": False}
    request = Request(base_url.rstrip("/") + "/api/chat", data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"}, method="POST")
    with urlopen(request, timeout=timeout) as result:  # noqa: S310
        response = json.load(result)
    message = response.get("message", {}) if isinstance(response, dict) else {}
    native = bool(message.get("tool_calls")) if isinstance(message, dict) else False
    text = str(message.get("content", "")) if isinstance(message, dict) else ""
    try:
        parsed = parse_auto(text)
        patch = any(call.name == "apply_patch" for call in parsed.calls)
    except Exception:
        patch = False
    return {"tool_calls": native, "patch_output": patch, "raw": response}


def scan_ollama(base_url: str, verify_workspace: bool = False, timeout: float = 120.0, raw_dir: Path | None = None) -> list[dict[str, Any]]:
    data = _get_json(base_url.rstrip("/") + "/api/tags", min(timeout, 5.0))
    records: list[dict[str, Any]] = []
    for item in data.get("models", []):
        if not isinstance(item, dict):
            continue
        model = str(item.get("name", ""))
        details = item.get("details", {}) if isinstance(item.get("details"), dict) else {}
        advertised = [str(value) for value in item.get("capabilities", [])]
        record = _record(model, base_categories(model, advertised), evidence=["ollama model inventory"])
        if record["categories"] == ["embedding"]:
            record["evidence"].append("embedding metadata/name")
            records.append(record)
            continue
        try:
            probe = patch_probe(base_url, model, timeout)
            record["tool_calls"] = probe["tool_calls"]
            record["patch_output"] = probe["patch_output"]
            record["evidence"].append("patch output probe")
            if raw_dir:
                raw_dir.mkdir(parents=True, exist_ok=True)
                (raw_dir / (model.replace("/", "_").replace(":", "_") + ".json")).write_text(json.dumps(probe["raw"], indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        except Exception as error:
            record["evidence"].append(f"patch probe unavailable: {error}")
        if verify_workspace and record["patch_output"]:
            result = self_test(base_url, model, "ollama", timeout)
            record["run_tests"] = result.get("workspaceAgentVerified", False)
            record["verified"] = result.get("workspaceAgentVerified", False)
            record["tool_calls"] = result.get("workspaceAgentVerified", False)
            record["evidence"].append("workspace self-test: " + result.get("status", "unknown"))
        if record["verified"]:
            record["categories"] = ["workspace-coder", "patch-coder"]
        elif record["patch_output"]:
            record["categories"] = ["patch-coder", "planning/review"]
        records.append(record)
    return records


def select_model(records: list[dict[str, Any]], task: str) -> dict[str, Any] | None:
    text = task.lower()
    if any(token in text for token in ("embed", "search", "retrieve", "similarity")):
        wanted = "embedding"
    elif any(token in text for token in ("code", "patch", "edit", "implement", "fix", "test")):
        wanted = "workspace-coder" if any(item.get("verified") for item in records) else "patch-coder"
    elif any(token in text for token in ("review", "plan", "design", "summarize")):
        wanted = "planning/review"
    else:
        wanted = "general-chat"
    candidates = [item for item in records if wanted in item.get("categories", [])]
    candidates.sort(key=lambda item: (item.get("verified", False), item.get("patch_output", False), item.get("tool_calls", False)), reverse=True)
    return {"task": task, "category": wanted, "model": candidates[0]["model"], "reason": "capability registry match", "candidates": candidates} if candidates else None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--ollama-url", default=os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434"))
    parser.add_argument("--verify-workspace", action="store_true")
    parser.add_argument("--timeout", type=float, default=120.0)
    parser.add_argument("--raw-dir", type=Path)
    parser.add_argument("--registry-file", type=Path, help="write the capability registry as JSON")
    parser.add_argument("--task", action="append", default=[])
    args = parser.parse_args()
    records = scan_ollama(args.ollama_url, args.verify_workspace, args.timeout, args.raw_dir)
    output: dict[str, Any] = {"models": records, "routing": [select_model(records, task) for task in args.task]}
    if args.registry_file:
        args.registry_file.parent.mkdir(parents=True, exist_ok=True)
        args.registry_file.write_text(json.dumps(output, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(output, indent=2, sort_keys=True, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
