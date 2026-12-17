#!/usr/bin/env python3
# Copyright (c) 2026 LCetin
# SPDX-License-Identifier: MIT

"""Safe local-model adapter for Ollama and OpenAI-compatible local servers.

Supported protocols:
* Ollama native ``/api/chat``
* OpenAI-compatible ``/v1/chat/completions`` used by llama.cpp, LM Studio,
  vLLM, LocalAI and compatible local servers

The model never receives an unrestricted shell or filesystem API. Workspace
tools are executed by this primary runner and are constrained to ``--root``
and ``--write-scope``.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, Final
from urllib.parse import urlparse
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

try:
    from usage_report import cost_for, extract_usage, write_report
    from provider_errors import ProviderConnectionError, ProviderResponseError, ProviderTimeoutError, ProviderToolCallError
    from model_formats import parse_auto, parse_model_text
    from patch_normalizer import normalize_unified_diff
except ModuleNotFoundError:
    from scripts.usage_report import cost_for, extract_usage, write_report
    from scripts.provider_errors import ProviderConnectionError, ProviderResponseError, ProviderTimeoutError, ProviderToolCallError
    from scripts.model_formats import parse_auto, parse_model_text
    from scripts.patch_normalizer import normalize_unified_diff

MAX_BODY_BYTES: Final = 2 * 1024 * 1024
MAX_FILE_BYTES: Final = 512 * 1024
MAX_TOOL_ROUNDS: Final = 8
MAX_CONTEXT_BYTES: Final = 64 * 1024


def local_endpoint(url: str) -> bool:
    host = urlparse(url).hostname
    return host in {"localhost", "127.0.0.1", "::1"}


def chat_endpoint(base_url: str, protocol: str) -> str:
    endpoint = base_url.rstrip("/")
    if protocol == "ollama":
        return endpoint if endpoint.endswith("/api/chat") else endpoint + "/api/chat"
    if protocol == "openai-compatible":
        if endpoint.endswith("/chat/completions"):
            return endpoint
        return endpoint + "/chat/completions" if endpoint.endswith("/v1") else endpoint + "/v1/chat/completions"
    raise ValueError("unsupported protocol")


def load_context_files(paths: Sequence[str], max_bytes: int = MAX_CONTEXT_BYTES) -> str:
    """Load explicit host context and make it visible to the local model."""
    sections: list[str] = []
    for raw_path in paths:
        path = Path(raw_path).expanduser().resolve()
        text = path.read_text(encoding="utf-8")
        sections.append(f"## Context file: {path}\n{text}")
        if sum(len(section.encode("utf-8")) for section in sections) >= max_bytes:
            break
    result = "\n\n".join(sections)
    encoded = result.encode("utf-8")
    return encoded[:max_bytes].decode("utf-8", errors="ignore")


def compose_task(task: str, context_files: Sequence[str], max_context_bytes: int = MAX_CONTEXT_BYTES, require_patch: bool = False) -> str:
    context = load_context_files(context_files, max_context_bytes)
    if not context:
        return task
    contract = (
        "The patch argument must be a complete unified diff, for example:\n"
        "--- a/example.txt\n+++ b/example.txt\n@@ -1 +1 @@\n-old\n+new\n"
        if require_patch else ""
    )
    return (
        "You are a delegated local coding agent. Follow the host-provided "
        "project context and use workspace tools. For an existing-file change, "
        "prefer apply_patch; for a new file, use write_file. Do not return a "
        "plan-only answer. Use a tool call and run the configured test before "
        "claiming completion.\n" + contract + "\n"
        f"{context}\n\n## Assigned task\n{task}"
    )


def safe_path(root: Path, value: str) -> Path:
    candidate = (root / value).resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError as error:
        raise ValueError("path escapes workspace root") from error
    return candidate


def relative_name(root: Path, path: Path) -> str:
    return path.resolve().relative_to(root.resolve()).as_posix()


def allowed_path(root: Path, value: str, scope: set[str]) -> Path:
    path = safe_path(root, value)
    if scope and relative_name(root, path) not in scope:
        raise ValueError("path is outside declared write scope")
    return path


def tool_schema() -> list[dict[str, Any]]:
    return [
        {"type": "function", "function": {"name": "read_file", "description": "Read a UTF-8 text file or a bounded line range inside the workspace.", "parameters": {"type": "object", "properties": {"path": {"type": "string"}, "start_line": {"type": "integer", "minimum": 1}, "end_line": {"type": "integer", "minimum": 1}}, "required": ["path"]}}},
        {"type": "function", "function": {"name": "write_file", "description": "Write a UTF-8 text file inside the declared write scope.", "parameters": {"type": "object", "properties": {"path": {"type": "string"}, "content": {"type": "string"}}, "required": ["path", "content"]}}},
        {"type": "function", "function": {"name": "apply_patch", "description": "Apply one complete unified diff. The patch string MUST contain repository paths on lines beginning exactly with --- a/<path> and +++ b/<path>, followed by a valid @@ hunk. Never send prose, JSON, or a code snippet instead of the diff.", "parameters": {"type": "object", "properties": {"patch": {"type": "string", "description": "Complete unified diff, for example: --- a/example.txt\\n+++ b/example.txt\\n@@ -1 +1 @@\\n-old\\n+new\\n"}}, "required": ["patch"], "additionalProperties": False}}},
        {"type": "function", "function": {"name": "run_test", "description": "Run the primary agent's preconfigured test command.", "parameters": {"type": "object", "properties": {}, "additionalProperties": False}}},
    ]


def changed_files(root: Path) -> set[str]:
    result = subprocess.run(["git", "status", "--porcelain=v1", "-z", "--untracked-files=all"], cwd=root, capture_output=True, text=True, check=True)
    values = set()
    for record in result.stdout.split("\0"):
        if len(record) >= 4:
            value = record[3:]
            values.add(value.split(" -> ", 1)[-1].strip())
    return values


def patch_paths(patch: str) -> set[str]:
    paths: set[str] = set()
    for line in patch.splitlines():
        if line.startswith(("--- a/", "+++ b/")):
            value = line[6:]
            if value == "/dev/null":
                continue
            if not value or value.startswith("/") or ".." in Path(value).parts:
                raise ValueError("patch contains an unsafe path")
            if line.startswith("+++ b/"):
                paths.add(value)
    if not paths:
        raise ValueError("patch has no repository file targets")
    return paths


def extract_text_patch(text: str) -> str | None:
    """Backward-compatible name for the shared unified-diff normalizer."""
    return normalize_unified_diff(text)


def model_limits(model: str, mode: str) -> tuple[int, float]:
    """Choose conservative limits from observed model family, not parameter count."""
    name = model.lower()
    if "devstral" in name:
        return (12288, 120.0 if mode == "workspace-agent" else 75.0)
    if "coder" in name or "qwen" in name:
        return (6144, 90.0 if mode == "workspace-agent" else 45.0)
    return (6144, 60.0 if mode == "workspace-agent" else 30.0)


def malformed_tool_call(text: str) -> bool:
    """Detect JSON-like tool syntax returned as text instead of a real call."""
    return bool(re.search(r"(?:tool_calls?|function_call|\"name\"\s*:\s*\"(?:read_file|write_file|apply_patch|run_test)\")", text, re.IGNORECASE))


class Workspace:
    def __init__(self, root: Path, scope: set[str], test_command: list[str] | None, baseline: set[str] | None = None, require_patch: bool = False) -> None:
        self.root = root.resolve()
        self.scope = scope
        self.test_command = test_command
        self.baseline = baseline or set()
        self.tested_files: set[str] | None = None
        self.applied_patches: set[str] = set()
        self.require_patch = require_patch
        self.patch_applied = False

    def call(self, name: str, args: Mapping[str, Any]) -> str:
        if name == "read_file":
            path = safe_path(self.root, str(args.get("path", "")))
            data = path.read_bytes()
            if len(data) > MAX_FILE_BYTES:
                raise ValueError("file exceeds the 512 KiB safety limit")
            text = data.decode("utf-8")
            start_line = args.get("start_line")
            end_line = args.get("end_line")
            if start_line is None and end_line is None:
                return text
            start = max(1, int(start_line or 1))
            end = max(start, int(end_line or start + 199))
            lines = text.splitlines()
            return "\n".join(f"{index}: {lines[index - 1]}" for index in range(start, min(end, len(lines)) + 1))
        if name == "write_file":
            if self.require_patch:
                raise ValueError("write_file is disabled; self-test requires apply_patch")
            path = allowed_path(self.root, str(args.get("path", "")), self.scope)
            content = str(args.get("content", ""))
            if len(content.encode("utf-8")) > MAX_FILE_BYTES:
                raise ValueError("file exceeds the 512 KiB safety limit")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
            return f"wrote {relative_name(self.root, path)}"
        if name == "apply_patch":
            patch = normalize_unified_diff(str(args.get("patch", "")))
            if patch is None:
                raise ValueError("patch is not a valid unified diff")
            patch_key = json.dumps(patch, ensure_ascii=False)
            if patch_key in self.applied_patches:
                return "patch already processed; do not apply it again"
            paths = patch_paths(patch)
            if self.scope and not paths <= self.scope:
                raise ValueError("patch targets files outside declared write scope")
            check = subprocess.run(["git", "apply", "--check", "--whitespace=error"], input=patch, text=True, cwd=self.root, capture_output=True, check=False)
            if check.returncode:
                reverse = subprocess.run(["git", "apply", "--reverse", "--check", "--whitespace=error"], input=patch, text=True, cwd=self.root, capture_output=True, check=False)
                if reverse.returncode == 0:
                    self.applied_patches.add(patch_key)
                    return "patch already applied; do not apply it again"
                raise ValueError(f"patch rejected: {check.stderr.strip()[:500]}")
            subprocess.run(["git", "apply", "--whitespace=error"], input=patch, text=True, cwd=self.root, capture_output=True, check=True)
            self.applied_patches.add(patch_key)
            self.patch_applied = True
            return f"applied patch to {', '.join(sorted(paths))}"
        if name == "run_test":
            if not self.test_command:
                raise ValueError("no primary test command was configured")
            if self.require_patch and not self.patch_applied:
                raise ValueError("run_test requires a successful apply_patch")
            result = subprocess.run(self.test_command, cwd=self.root, capture_output=True, text=True, timeout=120, check=False)
            output = (result.stdout + result.stderr)[-4000:]
            if result.returncode:
                raise ValueError(f"test failed ({result.returncode}): {output}")
            self.tested_files = changed_files(self.root) - self.baseline
            return output or "test passed"
        raise ValueError(f"unknown tool: {name}")


def request_json(url: str, payload: Mapping[str, Any], headers: Mapping[str, str], timeout: float) -> Mapping[str, Any]:
    encoded = json.dumps(payload).encode("utf-8")
    request = Request(url, data=encoded, headers={"Content-Type": "application/json", **headers}, method="POST")
    try:
        with urlopen(request, timeout=timeout) as response:  # noqa: S310
            body = response.read(MAX_BODY_BYTES + 1)
    except TimeoutError as error:
        raise ProviderTimeoutError(str(error)) from error
    except HTTPError as error:
        raise ProviderResponseError(f"HTTP {error.code}: {error.reason}") from error
    except URLError as error:
        raise ProviderConnectionError(str(error.reason)) from error
    except OSError as error:
        raise ProviderConnectionError(str(error)) from error
    if len(body) > MAX_BODY_BYTES:
        raise ProviderResponseError("server response exceeds the 2 MiB safety limit")
    try:
        value = json.loads(body.decode("utf-8"))
    except json.JSONDecodeError as error:
        raise ProviderResponseError(f"invalid JSON response: {error}") from error
    if not isinstance(value, Mapping):
        raise ProviderResponseError("server response must be a JSON object")
    return value


def extract_message(protocol: str, response: Mapping[str, Any]) -> Mapping[str, Any]:
    if protocol == "ollama":
        message = response.get("message", {})
    else:
        choices = response.get("choices", [])
        message = choices[0].get("message", {}) if choices else {}
    if not isinstance(message, Mapping):
        return {}
    return message


def append_raw_output(path: str | None, model: str, response: Mapping[str, Any]) -> None:
    """Optionally persist raw provider responses for an explicit comparison run."""
    if not path:
        return
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps({"model": model, "response": response}, ensure_ascii=False) + "\n")


def run(args: argparse.Namespace) -> dict[str, Any]:
    if not args.allow_remote and not local_endpoint(args.endpoint):
        return {"status": "unavailable", "reason": "remote-endpoint-requires-explicit-allow-remote"}
    root = Path(args.root).resolve()
    scope = set(args.write_scope)
    command = json.loads(args.test_command) if args.test_command else None
    if command is not None and (not isinstance(command, list) or not all(isinstance(item, str) for item in command)):
        raise ValueError("test-command must be a JSON string array")
    baseline = changed_files(root)
    workspace = Workspace(root, scope, command, baseline, getattr(args, "require_patch", False))
    protocol = args.protocol
    if protocol == "auto":
        protocol = "ollama" if "/api" in args.endpoint else "openai-compatible"
    endpoint = chat_endpoint(args.endpoint, protocol)
    default_ctx, default_timeout = model_limits(args.model, args.mode)
    num_ctx = args.num_ctx or default_ctx
    timeout = min(args.timeout or default_timeout, default_timeout)
    context_budget = min(MAX_CONTEXT_BYTES, max(16 * 1024, num_ctx * 4))
    messages: list[dict[str, Any]] = [{"role": "user", "content": compose_task(args.task, args.context_file, context_budget, getattr(args, "require_patch", False))}]
    headers = {}
    if args.api_key_env and os.getenv(args.api_key_env):
        headers["Authorization"] = f"Bearer {os.environ[args.api_key_env]}"
    tools = tool_schema() if args.mode == "workspace-agent" else []
    usage_total = {"inputTokens": 0, "outputTokens": 0, "totalTokens": 0}
    call_count = 0
    tool_events: list[dict[str, str]] = []
    failed_calls: dict[str, int] = {}
    for _ in range(MAX_TOOL_ROUNDS):
        if protocol == "ollama":
            payload = {"model": args.model, "messages": messages, "stream": False, "keep_alive": args.keep_alive}
            if num_ctx:
                payload["options"] = {"num_ctx": num_ctx}
            if tools:
                payload["tools"] = tools
        else:
            payload = {"model": args.model, "messages": messages, "stream": False}
            if tools:
                payload["tools"] = tools
                payload["tool_choice"] = "auto"
        try:
            response = request_json(endpoint, payload, headers, timeout)
        except (TimeoutError, ProviderTimeoutError) as error:
            usage_unknown = {"inputTokens": None, "outputTokens": None, "totalTokens": None}
            _record_usage(args, usage_unknown, call_count, tool_events, "timeout", str(error))
            return {"status": "timeout", "mode": args.mode, "model": args.model, "failureClass": "timeout", "reason": str(error), "changedFiles": sorted(changed_files(root) - baseline), "tests": [], "toolCalls": tool_events}
        except (ProviderConnectionError, ProviderResponseError, OSError, ValueError, json.JSONDecodeError) as error:
            usage_unknown = {"inputTokens": None, "outputTokens": None, "totalTokens": None}
            _record_usage(args, usage_unknown, call_count, tool_events, "failed", str(error))
            return {"status": "failed", "mode": args.mode, "model": args.model, "failureClass": "connection-or-response-error", "reason": str(error), "changedFiles": sorted(changed_files(root) - baseline), "tests": [], "toolCalls": tool_events}
        append_raw_output(getattr(args, "raw_output_file", None), args.model, response)
        usage = extract_usage("ollama" if protocol == "ollama" else "openai-compatible", response)
        call_count += 1
        for field in usage_total:
            if usage[field] is not None:
                usage_total[field] += int(usage[field])
        message = extract_message(protocol, response)
        calls = message.get("tool_calls", [])
        model_format = getattr(args, "model_format", "native")
        if not calls and model_format not in {"native"} and str(message.get("content", "")).strip():
            try:
                parsed = parse_auto(str(message.get("content", ""))) if model_format == "auto" else parse_model_text(str(message.get("content", "")), model_format)
            except ProviderToolCallError as error:
                _record_usage(args, usage_total, call_count, tool_events, "failed", str(error))
                return {
                    "status": "failed",
                    "mode": args.mode,
                    "model": args.model,
                    "failureClass": "malformed-tool-call",
                    "reason": str(error),
                    "changedFiles": sorted(changed_files(root) - baseline),
                    "tests": [],
                    "toolCalls": tool_events,
                    "nextStep": "fallback to a verified agent or retry with the correct model format",
                }
            calls = [{"id": call.call_id, "type": "function", "function": {"name": call.name, "arguments": call.arguments}} for call in parsed.calls]
            message = dict(message)
            message["tool_calls"] = calls
        if not calls:
            actual = changed_files(root) - baseline
            text = str(message.get("content", ""))
            if malformed_tool_call(text):
                result = {"status": "failed", "mode": args.mode, "patchMode": "proposal", "failureClass": "malformed-tool-call", "proposal": text, "changedFiles": [], "tests": [], "risks": ["model emitted JSON-like tool syntax as text; no tool was executed"], "toolCalls": tool_events, "nextStep": "fallback to a verified agent"}
                _record_usage(args, usage_total, call_count, tool_events)
                return result
            if args.mode == "workspace-agent":
                patch = extract_text_patch(str(message.get("content", "")))
                if patch:
                    try:
                        workspace.call("apply_patch", {"patch": patch})
                        tool_events.append({"name": "text_patch_fallback", "status": "applied"})
                        workspace.call("run_test", {})
                        tool_events.append({"name": "run_test", "status": "ok", "source": "primary-gate"})
                    except (OSError, ValueError, subprocess.SubprocessError) as error:
                        tool_events.append({"name": "text_patch_fallback", "status": "rejected"})
                        if "test" in str(error).lower():
                            tool_events.append({"name": "run_test", "status": "error", "source": "primary-gate", "error": str(error)[:500]})
                        result = {"status": "failed", "mode": args.mode, "patchMode": "text-patch-fallback", "changedFiles": sorted(changed_files(root) - baseline), "tests": [], "risks": [str(error)], "toolCalls": tool_events, "nextStep": "review the rejected patch"}
                        _record_usage(args, usage_total, call_count, tool_events)
                        return result
                    actual = changed_files(root) - baseline
                    result = {"status": "completed", "mode": args.mode, "patchMode": "text-patch-fallback", "changedFiles": sorted(actual), "tests": ["configured primary test command"], "risks": [], "toolCalls": tool_events, "nextStep": "primary review"}
                    _record_usage(args, usage_total, call_count, tool_events)
                    return result
            test_error: str | None = None
            if actual and workspace.tested_files != actual and workspace.test_command:
                try:
                    # The primary runner owns the final test gate even when the
                    # model forgets to call run_test itself.
                    workspace.call("run_test", {})
                    tool_events.append({"name": "run_test", "status": "ok", "source": "primary-gate"})
                except (OSError, ValueError, subprocess.SubprocessError) as error:
                    tool_events.append({"name": "run_test", "status": "error", "source": "primary-gate", "error": str(error)[:500]})
                    test_error = str(error)
            if actual and workspace.tested_files == actual:
                result = {"status": "completed", "mode": args.mode, "patchMode": "workspace-agent", "changedFiles": sorted(actual), "tests": ["configured primary test command"], "risks": [], "toolCalls": tool_events, "nextStep": "primary review"}
                _record_usage(args, usage_total, call_count, tool_events)
                return result
            if actual:
                result = {"status": "failed", "mode": args.mode, "patchMode": "workspace-agent", "changedFiles": sorted(actual), "tests": [], "risks": [test_error or "real diff exists without a passing post-change test"], "toolCalls": tool_events, "nextStep": "fix the implementation and rerun the configured test command"}
                _record_usage(args, usage_total, call_count, tool_events)
                return result
            result = {"status": "no-op", "mode": args.mode, "patchMode": "proposal", "proposal": text, "changedFiles": [], "tests": [], "risks": ["no-tool-call-before-first-write"], "toolCalls": tool_events, "nextStep": "primary review"}
            _record_usage(args, usage_total, call_count, tool_events)
            return result
        messages.append(dict(message))
        for call in calls:
            function = call.get("function", {})
            name = function.get("name")
            raw_arguments = function.get("arguments", {})
            arguments = json.loads(raw_arguments) if isinstance(raw_arguments, str) else raw_arguments
            call_key = json.dumps({"name": str(name), "arguments": arguments}, sort_keys=True, ensure_ascii=False)
            try:
                output = workspace.call(str(name), arguments)
                tool_events.append({"name": str(name), "status": "ok"})
            except (OSError, ValueError, subprocess.SubprocessError) as error:
                output = f"tool error: {error}"
                tool_events.append({"name": str(name), "status": "error", "error": str(error)[:500]})
                failed_calls[call_key] = failed_calls.get(call_key, 0) + 1
                if failed_calls[call_key] >= 2:
                    result = {"status": "failed", "mode": args.mode, "model": args.model, "failureClass": "repeated-tool-error", "reason": f"tool call repeated after error: {name}", "changedFiles": sorted(changed_files(root) - baseline), "tests": [], "toolCalls": tool_events, "nextStep": "fallback to a verified agent"}
                    _record_usage(args, usage_total, call_count, tool_events, "failed", "repeated-tool-error")
                    return result
            if protocol == "ollama":
                messages.append({"role": "tool", "content": output})
            else:
                messages.append({"role": "tool", "tool_call_id": call.get("id", ""), "content": output})
        actual = changed_files(root) - baseline
        if actual and workspace.tested_files == actual:
            result = {"status": "completed", "mode": args.mode, "model": args.model, "patchMode": "workspace-agent", "changedFiles": sorted(actual), "tests": ["configured primary test command"], "risks": [], "toolCalls": tool_events, "nextStep": "primary review"}
            _record_usage(args, usage_total, call_count, tool_events, "completed")
            return result
    actual = changed_files(root) - baseline
    if actual and workspace.test_command:
        try:
            workspace.call("run_test", {})
            tool_events.append({"name": "run_test", "status": "ok", "source": "primary-gate"})
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            tool_events.append({"name": "run_test", "status": "error", "source": "primary-gate", "error": str(error)[:500]})
    if actual and workspace.tested_files == actual:
        result = {"status": "completed", "mode": args.mode, "model": args.model, "patchMode": "workspace-agent", "roundLimitRecovered": True, "changedFiles": sorted(actual), "tests": ["configured primary test command"], "risks": [], "toolCalls": tool_events, "nextStep": "primary review"}
        _record_usage(args, usage_total, call_count, tool_events, "completed")
        return result
    _record_usage(args, usage_total, call_count, tool_events, "failed", "tool-call-round-limit")
    return {"status": "failed", "mode": args.mode, "model": args.model, "failureClass": "tool-call-round-limit", "reason": "tool-call round limit exceeded", "changedFiles": sorted(actual), "tests": [], "toolCalls": tool_events, "nextStep": "fallback or retry with a smaller task"}


def _record_usage(args: argparse.Namespace, usage: dict[str, int | None], call_count: int, tool_events: list[dict[str, str]], status: str = "completed", error: str | None = None) -> None:
    if not args.report_file:
        return
    provider = "ollama" if args.protocol in {"auto", "ollama"} else "openai-compatible-local"
    patch_produced = any(item.get("name") in {"apply_patch", "text_patch_fallback"} for item in tool_events)
    patch_applied = any(item.get("name") in {"apply_patch", "text_patch_fallback"} and item.get("status") in {"ok", "applied"} for item in tool_events)
    test_run = any(item.get("name") == "run_test" and item.get("status") == "ok" for item in tool_events)
    write_report(Path(args.report_file), {"provider": args.orchestrator_provider, "model": args.orchestrator_model}, {
        "provider": provider, "model": args.model, "role": args.role, "task": args.task_label,
        "calls": call_count, "status": status, "error": error, "toolCalls": tool_events,
        "execution": {"patchProduced": patch_produced, "patchApplied": patch_applied, "testRun": test_run, "workspaceAgentVerified": status == "completed" and patch_applied and test_run},
        **usage,
        "estimatedCost": cost_for(usage, args.input_price_per_million, args.output_price_per_million),
    })


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--endpoint", required=True)
    parser.add_argument("--protocol", choices=("auto", "ollama", "openai-compatible"), default="auto")
    parser.add_argument("--model", required=True)
    parser.add_argument("--task", required=True)
    parser.add_argument("--context-file", action="append", default=[], help="Explicit host context file to prepend to the task.")
    parser.add_argument("--root", default=".")
    parser.add_argument("--mode", choices=("proposal", "workspace-agent"), default="proposal")
    parser.add_argument("--write-scope", action="append", default=[])
    parser.add_argument("--test-command", help="JSON array configured by the primary agent")
    parser.add_argument("--api-key-env")
    parser.add_argument("--allow-remote", action="store_true")
    parser.add_argument("--timeout", type=float, help="Override the model-family timeout.")
    parser.add_argument("--num-ctx", type=int, help="Override the model-family Ollama context limit.")
    parser.add_argument("--keep-alive", default="10m", help="Ollama model keep-alive duration.")
    parser.add_argument("--report-file", help="append token and cost usage to a JSON task report")
    parser.add_argument("--raw-output-file", help="append raw provider responses for an explicit model comparison")
    parser.add_argument("--role", default="delegated-agent")
    parser.add_argument("--task-label", default="delegated task")
    parser.add_argument("--orchestrator-provider", default="unknown")
    parser.add_argument("--orchestrator-model", default="unknown")
    parser.add_argument("--input-price-per-million", type=float)
    parser.add_argument("--output-price-per-million", type=float)
    parser.add_argument("--text-patch-fallback", action="store_true", help="Opt-in: validate and apply a unified patch found in model text.")
    parser.add_argument("--require-patch", action="store_true", help="Require apply_patch before permitting write-free workspace test execution.")
    parser.add_argument("--model-format", default="auto", help="text tool-call profile or auto detection")
    args = parser.parse_args()
    try:
        print(json.dumps(run(args), indent=2, sort_keys=True))
        return 0
    except TimeoutError as error:
        print(json.dumps({"status": "timeout", "reason": str(error), "changedFiles": [], "tests": []}))
        return 1
    except (OSError, ValueError, RuntimeError, json.JSONDecodeError, ProviderToolCallError) as error:
        print(json.dumps({"status": "failed", "reason": str(error), "changedFiles": [], "tests": []}))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
