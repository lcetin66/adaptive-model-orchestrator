#!/usr/bin/env python3
# Copyright (c) 2026 LCetin
# SPDX-License-Identifier: MIT

"""Provider-neutral AMO tool loop for local and approved hosted adapters."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

try:
    from local_agent_runner import MAX_TOOL_ROUNDS, Workspace, local_endpoint, request_json, tool_schema, changed_files
    from provider_adapters import adapter
except ModuleNotFoundError:
    from scripts.local_agent_runner import MAX_TOOL_ROUNDS, Workspace, local_endpoint, request_json, tool_schema, changed_files
    from scripts.provider_adapters import adapter


def run(args: argparse.Namespace) -> dict[str, Any]:
    if not args.allow_remote and not local_endpoint(args.endpoint):
        return {"status": "unavailable", "reason": "remote-endpoint-requires-explicit-allow-remote", "changedFiles": [], "tests": []}
    selected = adapter(args.provider)
    root = Path(args.root).resolve()
    health_path = Path(args.health_file)
    if not health_path.is_absolute():
        health_path = root / health_path
    if args.mode == "workspace-agent" and not args.force_probe:
        from model_health import load, route
        health = route(load(health_path), args.model)
        if health["mode"] == "proposal-only":
            return {"status": "unavailable", "provider": args.provider, "model": args.model, "reason": "model-health-proposal-only", "changedFiles": [], "tests": []}
    scope = set(args.write_scope)
    command = json.loads(args.test_command) if args.test_command else None
    if command is not None and (not isinstance(command, list) or not all(isinstance(item, str) for item in command)):
        raise ValueError("test-command must be a JSON string array")
    workspace = Workspace(root, scope, command)
    baseline = changed_files(root)
    messages: list[dict[str, Any]] = [{"role": "user", "content": args.task}]
    key = None
    if args.api_key_env:
        import os
        key = os.getenv(args.api_key_env)
    endpoint = selected.endpoint(args.endpoint, args.model)
    for _ in range(MAX_TOOL_ROUNDS):
        response = request_json(endpoint, selected.payload(args.model, messages, tool_schema() if args.mode == "workspace-agent" else []), selected.headers(key), args.timeout)
        parsed = selected.parse(dict(response))
        if not parsed.calls:
            actual = changed_files(root) - baseline
            if actual and workspace.tested_files == actual:
                return {"status": "completed", "provider": args.provider, "changedFiles": sorted(actual), "tests": ["configured primary test command"], "risks": [], "nextStep": "primary review"}
            if actual:
                return {"status": "failed", "provider": args.provider, "changedFiles": sorted(actual), "tests": [], "risks": ["real diff exists without a passing post-change test"], "nextStep": "run the configured test command"}
            proposal_text = parsed.text
            reason = "model-returned-tool-proposal-as-text" if any(token in proposal_text for token in ("write_file", "run_test", "apply_patch", '"name"')) else "no-tool-call"
            return {"status": "no-op", "provider": args.provider, "patchMode": "proposal", "proposal": proposal_text, "changedFiles": [], "tests": [], "risks": [reason]}
        messages.append({"role": "assistant", "content": parsed.text, "tool_calls": [{"id": call.call_id, "name": call.name, "arguments": call.arguments} for call in parsed.calls]})
        for call in parsed.calls:
            try:
                output = workspace.call(call.name, call.arguments)
            except Exception as error:  # tool failures are returned to the model for recovery
                output = f"tool error: {error}"
            selected.tool_result(messages, call, output)
    raise RuntimeError("tool-call round limit exceeded")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--provider", choices=("ollama", "openai-compatible", "anthropic", "gemini"), required=True)
    parser.add_argument("--endpoint", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--task", required=True)
    parser.add_argument("--root", default=".")
    parser.add_argument("--mode", choices=("proposal", "workspace-agent"), default="proposal")
    parser.add_argument("--write-scope", action="append", default=[])
    parser.add_argument("--test-command")
    parser.add_argument("--api-key-env")
    parser.add_argument("--allow-remote", action="store_true")
    parser.add_argument("--timeout", type=float, default=30.0)
    parser.add_argument("--health-file", default=".amo/model-health.json", help="JSON model health registry")
    parser.add_argument("--force-probe", action="store_true", help="ignore proposal-only health and run a new probe")
    args = parser.parse_args()
    try:
        result = run(args)
        if args.health_file:
            from model_health import load, record
            registry_path = Path(args.health_file)
            if not registry_path.is_absolute():
                registry_path = Path(args.root).resolve() / registry_path
            registry = load(registry_path)
            record(registry, args.model, args.provider, result["status"], "; ".join(result.get("risks", [])) or result["status"])
            registry_path.parent.mkdir(parents=True, exist_ok=True)
            entry = registry["models"][args.model]
            registry_path.write_text(json.dumps(registry, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            result["modelMode"] = entry["mode"]
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0
    except Exception as error:
        print(json.dumps({"status": "failed", "reason": str(error), "changedFiles": [], "tests": []}))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
