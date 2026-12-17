#!/usr/bin/env python3
# Copyright (c) 2026 LCetin
# SPDX-License-Identifier: MIT

"""Explicit, destructive-in-temp workspace capability verification."""

from __future__ import annotations

import argparse
import json
import subprocess
import tempfile
from pathlib import Path
from types import SimpleNamespace
from typing import Any

if __package__:
    from .local_agent_runner import run
    from .provider_errors import ProviderError
else:
    from local_agent_runner import run
    from provider_errors import ProviderError


REQUIRED_TOOLS = {"read_file", "apply_patch", "run_test"}


def self_test(endpoint: str, model: str, protocol: str, timeout: float, api_key_env: str | None = None, model_format: str = "native") -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="amo-workspace-self-test-") as directory:
        root = Path(directory)
        subprocess.run(["git", "init", "-q"], cwd=root, check=True)
        (root / "probe.txt").write_text("before\n", encoding="utf-8")
        subprocess.run(["git", "add", "probe.txt"], cwd=root, check=True)
        subprocess.run(["git", "-c", "user.name=AMO Self Test", "-c", "user.email=amo-self-test@localhost", "commit", "-qm", "baseline"], cwd=root, check=True)
        args = SimpleNamespace(
            endpoint=endpoint, protocol=protocol, model=model,
            task="probe.txt currently contains exactly one line: before. Read probe.txt, then use apply_patch with a complete unified diff to change it to exactly one line: after, then run_test. Do not use write_file and do not create other files.",
            context_file=[], root=str(root), mode="workspace-agent", write_scope=["probe.txt"],
            test_command=json.dumps(["python3", "-c", "from pathlib import Path; assert Path('probe.txt').read_text() == 'after\\n'"]),
            api_key_env=api_key_env, allow_remote=False, timeout=timeout, num_ctx=None, keep_alive="1m",
            report_file=None, role="workspace-self-test", task_label="workspace capability self-test",
            orchestrator_provider="unknown", orchestrator_model="unknown",
            input_price_per_million=None, output_price_per_million=None,
            text_patch_fallback=False,
            require_patch=True,
            model_format=model_format,
            raw_output_file=None,
        )
        try:
            result = run(args)
        except ProviderError as error:
            result = {
                "status": "failed",
                "failureClass": error.code,
                "reason": str(error),
                "changedFiles": [],
                "tests": [],
                "toolCalls": [],
            }
        events = {item.get("name") for item in result.get("toolCalls", []) if item.get("status") == "ok"}
        verified = result.get("status") == "completed" and REQUIRED_TOOLS <= events
        return {"status": "verified" if verified else "unverified", "workspaceAgentVerified": verified, "requiredTools": sorted(REQUIRED_TOOLS), "observedTools": sorted(events), "model": model, "provider": protocol, "runnerResult": result}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--endpoint", default="http://127.0.0.1:11434")
    parser.add_argument("--model", required=True)
    parser.add_argument("--protocol", choices=("auto", "ollama", "openai-compatible"), default="auto")
    parser.add_argument("--timeout", type=float, default=120.0)
    parser.add_argument("--api-key-env", help="environment variable containing the provider key; the value is never printed")
    parser.add_argument("--model-format", default="auto", help="text tool-call profile or auto detection")
    args = parser.parse_args()
    print(json.dumps(self_test(args.endpoint, args.model, args.protocol, args.timeout, args.api_key_env, args.model_format), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
