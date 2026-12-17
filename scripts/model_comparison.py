#!/usr/bin/env python3
# Copyright (c) 2026 LCetin
# SPDX-License-Identifier: MIT

"""Compare direct Ollama output with the AMO workspace path.

This is an opt-in evaluation helper. It stores raw responses only in the
caller-selected output directory and never changes the project workspace.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import tempfile
from pathlib import Path
from types import SimpleNamespace
from urllib.request import Request, urlopen

try:
    from local_agent_runner import run, tool_schema
except ModuleNotFoundError:
    from scripts.local_agent_runner import run, tool_schema

DEFAULT_MODELS = (
    "qwen3-coder:30b",
    "devstral-small-2:latest",
    "qwen2.5-coder:3b",
    "qwen2.5-coder:latest",
    "qwen3.5:4b",
)
TASK = "The file fixture.txt currently contains exactly one line: before. Change it to exactly one line: after. Make only that one-file change and verify it."


def direct_call(endpoint: str, model: str, timeout: float) -> dict:
    payload = {"model": model, "messages": [{"role": "user", "content": TASK}], "stream": False}
    request = Request(endpoint.rstrip("/") + "/api/chat", data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"}, method="POST")
    with urlopen(request, timeout=timeout) as response:  # noqa: S310
        return json.load(response)


def compare_model(model: str, endpoint: str, output_dir: Path, timeout: float) -> dict:
    model_dir = output_dir / model.replace("/", "_").replace(":", "_")
    model_dir.mkdir(parents=True, exist_ok=True)
    direct_path = model_dir / "direct-raw.json"
    try:
        direct = direct_call(endpoint, model, timeout)
        direct_path.write_text(json.dumps(direct, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        direct_status = "received"
    except Exception as error:  # comparison must continue across unavailable models
        direct = {"error": str(error)}
        direct_path.write_text(json.dumps(direct, indent=2) + "\n", encoding="utf-8")
        direct_status = "failed"

    with tempfile.TemporaryDirectory(prefix="amo-model-compare-") as directory:
        root = Path(directory)
        subprocess.run(["git", "init", "-q"], cwd=root, check=True)
        (root / "fixture.txt").write_text("before\n", encoding="utf-8")
        subprocess.run(["git", "add", "fixture.txt"], cwd=root, check=True)
        subprocess.run(["git", "-c", "user.name=AMO", "-c", "user.email=amo@localhost", "commit", "-qm", "baseline"], cwd=root, check=True)
        report_path = model_dir / "amo-report.json"
        args = SimpleNamespace(
            endpoint=endpoint, protocol="ollama", model=model, task=TASK,
            context_file=[], root=str(root), mode="workspace-agent", write_scope=["fixture.txt"],
            test_command=json.dumps(["python3", "-c", "from pathlib import Path; assert Path('fixture.txt').read_text() == 'after\\n'"]),
            api_key_env=None, allow_remote=False, timeout=timeout, num_ctx=None, keep_alive="1m",
            report_file=str(report_path), raw_output_file=str(model_dir / "amo-raw.jsonl"),
            role="model-comparison", task_label="same tiny patch task",
            orchestrator_provider="amo-comparison", orchestrator_model="primary",
            input_price_per_million=None, output_price_per_million=None,
            text_patch_fallback=False, require_patch=True, model_format="auto",
        )
        try:
            amo = run(args)
        except Exception as error:
            amo = {"status": "failed", "failureClass": "comparison-error", "reason": str(error)}
    execution = amo.get("execution", {})
    if not execution and report_path.exists():
        report = json.loads(report_path.read_text(encoding="utf-8"))
        agents = report.get("agents", [])
        if agents:
            execution = agents[-1].get("execution", {})
    return {
        "model": model,
        "direct": {"status": direct_status, "rawFile": str(direct_path)},
        "amo": amo,
        "comparison": {
            "patchProduced": execution.get("patchProduced", bool(amo.get("changedFiles"))),
            "patchApplied": execution.get("patchApplied", any(item.get("name") == "apply_patch" and item.get("status") in {"ok", "applied"} for item in amo.get("toolCalls", []))),
            "testRun": execution.get("testRun", any(item.get("name") == "run_test" and item.get("status") == "ok" for item in amo.get("toolCalls", []))),
            "workspaceAgentVerified": execution.get("workspaceAgentVerified", False),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--endpoint", default="http://127.0.0.1:11434")
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--model", action="append", dest="models", default=[])
    parser.add_argument("--timeout", type=float, default=120.0)
    args = parser.parse_args()
    output_dir = Path(args.output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    models = tuple(args.models) or DEFAULT_MODELS
    results = [compare_model(model, args.endpoint, output_dir, args.timeout) for model in models]
    summary = output_dir / "summary.json"
    summary.write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(results, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
