#!/usr/bin/env python3
# Copyright (c) 2026 LCetin
# SPDX-License-Identifier: MIT

"""Provider-neutral AMO tool loop for local and approved hosted adapters."""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

if __package__:
    from .local_agent_runner import MAX_TOOL_ROUNDS, Workspace, local_endpoint, request_json, tool_schema, changed_files
    from .provider_adapters import adapter
    from .usage_report import cost_for, extract_usage, write_report
    from .provider_errors import ProviderError
    from .model_formats import parse_auto, parse_model_text
else:
    from local_agent_runner import MAX_TOOL_ROUNDS, Workspace, local_endpoint, request_json, tool_schema, changed_files
    from provider_adapters import adapter
    from usage_report import cost_for, extract_usage, write_report
    from provider_errors import ProviderError
    from model_formats import parse_auto, parse_model_text


def run(args: argparse.Namespace) -> dict[str, Any]:
    if not args.allow_remote and not local_endpoint(args.endpoint):
        return {"status": "unavailable", "reason": "remote-endpoint-requires-explicit-allow-remote", "changedFiles": [], "tests": []}
    selected = adapter(args.provider)
    root = Path(args.root).resolve()
    health_path = Path(args.health_file)
    if not health_path.is_absolute():
        health_path = root / health_path
    if args.mode == "workspace-agent" and not args.force_probe:
        if __package__:
            from .model_health import load, route
        else:
            from model_health import load, route
        health = route(load(health_path), args.model)
        if health["mode"] == "proposal-only":
            return {"status": "unavailable", "provider": args.provider, "model": args.model, "reason": "model-health-proposal-only", "changedFiles": [], "tests": []}
    scope = set(args.write_scope)
    command = json.loads(args.test_command) if args.test_command else None
    if command is not None and (not isinstance(command, list) or not all(isinstance(item, str) for item in command)):
        raise ValueError("test-command must be a JSON string array")
    baseline = changed_files(root)
    workspace = Workspace(root, scope, command, baseline)
    messages: list[dict[str, Any]] = [{"role": "user", "content": args.task}]
    key = None
    if args.api_key_env:
        import os
        key = os.getenv(args.api_key_env)
    endpoint = selected.endpoint(args.endpoint, args.model)
    usage_total = {"inputTokens": 0, "outputTokens": 0, "totalTokens": 0}
    call_count = 0
    processed_calls: set[str] = set()
    failed_calls: dict[str, int] = {}
    for _ in range(MAX_TOOL_ROUNDS):
        response = request_json(endpoint, selected.payload(args.model, messages, tool_schema() if args.mode == "workspace-agent" else []), selected.headers(key), args.timeout)
        usage = extract_usage(args.provider, response)
        call_count += 1
        for field in usage_total:
            if usage[field] is not None:
                usage_total[field] += int(usage[field])
        parsed = selected.parse(dict(response))
        model_format = getattr(args, "model_format", "native")
        if not parsed.calls and model_format != "native" and parsed.text.strip():
            parsed = parse_auto(parsed.text) if model_format == "auto" else parse_model_text(parsed.text, model_format)
        if not parsed.calls:
            actual = changed_files(root) - baseline
            test_error: str | None = None
            if actual and workspace.tested_files != actual and workspace.test_command:
                try:
                    workspace.call("run_test", {})
                except (OSError, ValueError, subprocess.SubprocessError) as error:
                    test_error = str(error)
            if actual and workspace.tested_files == actual:
                result = {"status": "completed", "provider": args.provider, "changedFiles": sorted(actual), "tests": ["configured primary test command"], "risks": [], "nextStep": "primary review"}
                _record_usage(args, usage_total, call_count)
                return result
            if actual:
                result = {"status": "failed", "provider": args.provider, "changedFiles": sorted(actual), "tests": [], "risks": [test_error or "real diff exists without a passing post-change test"], "nextStep": "fix the implementation and rerun the configured test command"}
                _record_usage(args, usage_total, call_count)
                return result
            proposal_text = parsed.text
            reason = "model-returned-tool-proposal-as-text" if any(token in proposal_text for token in ("write_file", "run_test", "apply_patch", '"name"')) else "no-tool-call"
            result = {"status": "no-op", "provider": args.provider, "patchMode": "proposal", "proposal": proposal_text, "changedFiles": [], "tests": [], "risks": [reason]}
            _record_usage(args, usage_total, call_count)
            return result
        messages.append({"role": "assistant", "content": parsed.text, "tool_calls": [{"id": call.call_id, "name": call.name, "arguments": call.arguments} for call in parsed.calls]})
        for call in parsed.calls:
            call_key = json.dumps({"name": call.name, "arguments": call.arguments}, sort_keys=True, ensure_ascii=False)
            if call_key in processed_calls:
                output = "tool call already processed; do not repeat it"
            else:
                try:
                    output = workspace.call(call.name, call.arguments)
                    processed_calls.add(call_key)
                except Exception as error:  # tool failures are returned to the model for recovery
                    output = f"tool error: {error}"
                    failed_calls[call_key] = failed_calls.get(call_key, 0) + 1
                    if failed_calls[call_key] >= 2:
                        result = {"status": "failed", "provider": args.provider, "failureClass": "repeated-tool-error", "reason": f"tool call repeated after error: {call.name}", "changedFiles": sorted(changed_files(root) - baseline), "tests": [], "risks": ["repeated tool error"], "nextStep": "fallback to a verified agent"}
                        _record_usage(args, usage_total, call_count)
                        return result
            selected.tool_result(messages, call, output)
        actual = changed_files(root) - baseline
        if actual and workspace.tested_files == actual:
            result = {"status": "completed", "provider": args.provider, "changedFiles": sorted(actual), "tests": ["configured primary test command"], "risks": [], "nextStep": "primary review"}
            _record_usage(args, usage_total, call_count)
            return result
    actual = changed_files(root) - baseline
    if actual and workspace.test_command:
        try:
            workspace.call("run_test", {})
        except (OSError, ValueError, subprocess.SubprocessError):
            pass
    if actual and workspace.tested_files == actual:
        result = {"status": "completed", "provider": args.provider, "changedFiles": sorted(actual), "tests": ["configured primary test command"], "risks": [], "roundLimitRecovered": True, "nextStep": "primary review"}
        _record_usage(args, usage_total, call_count)
        return result
    result = {"status": "failed", "provider": args.provider, "failureClass": "tool-call-round-limit", "reason": "tool-call round limit exceeded", "changedFiles": sorted(actual), "tests": [], "risks": ["tool-call round limit exceeded"], "nextStep": "fallback or retry with a smaller task"}
    _record_usage(args, usage_total, call_count)
    return result


def _record_usage(args: argparse.Namespace, usage: dict[str, int], call_count: int) -> None:
    if not args.report_file:
        return
    provider = args.provider if args.provider == "ollama" else ("openai-compatible-local" if local_endpoint(args.endpoint) else args.provider)
    write_report(Path(args.report_file), {"provider": args.orchestrator_provider, "model": args.orchestrator_model}, {
        "provider": provider, "model": args.model, "role": args.role, "task": args.task_label,
        "calls": call_count, **usage,
        "estimatedCost": cost_for(usage, args.input_price_per_million, args.output_price_per_million),
    })


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--provider", choices=("ollama", "openai-compatible", "lm-studio", "anthropic", "gemini"), required=True)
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
    parser.add_argument("--report-file", help="append token and cost usage to a JSON task report")
    parser.add_argument("--role", default="delegated-agent")
    parser.add_argument("--task-label", default="delegated task")
    parser.add_argument("--orchestrator-provider", default="unknown")
    parser.add_argument("--orchestrator-model", default="unknown")
    parser.add_argument("--input-price-per-million", type=float)
    parser.add_argument("--output-price-per-million", type=float)
    parser.add_argument("--model-format", default="auto", help="text tool-call profile or auto detection")
    args = parser.parse_args()
    try:
        result = run(args)
        if args.health_file:
            if __package__:
                from .model_health import load, record
            else:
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
    except ProviderError as error:
        print(json.dumps({"status": "failed", "failureClass": error.code, "reason": str(error), "changedFiles": [], "tests": []}))
        return 1
    except Exception as error:
        print(json.dumps({"status": "failed", "reason": str(error), "changedFiles": [], "tests": []}))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
