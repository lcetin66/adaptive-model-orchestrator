#!/usr/bin/env python3
# Copyright (c) 2026 LCetin
# SPDX-License-Identifier: MIT

"""Deterministic retry/fallback decision helper for delegated agent results."""

from __future__ import annotations

import json
import sys
from collections.abc import Mapping
from typing import Any, Final, TextIO

VALID_STATUSES: Final = {"completed", "no-op", "failed", "timeout", "unavailable"}
MAX_INPUT_BYTES: Final = 1_048_576


def decide(payload: Mapping[str, Any]) -> dict[str, Any]:
    status = payload.get("status")
    retry_count = int(payload.get("retryCount", 0))
    supported = payload.get("modelSupported", True)
    if status not in VALID_STATUSES:
        return {"decision": "stop", "reason": "unknown-status", "retry": False}
    if not supported:
        return {"decision": "fallback", "reason": "model-unavailable", "retry": False}
    if status == "completed":
        return {"decision": "accept", "reason": "verified-by-primary", "retry": False}
    if status == "no-op" and retry_count < 1:
        return {"decision": "retry", "reason": "plan-only-or-no-diff", "retry": True}
    if status == "timeout" and retry_count < 1:
        return {"decision": "retry", "reason": "single-timeout-retry", "retry": True}
    if status in {"no-op", "failed", "timeout", "unavailable"}:
        return {
            "decision": "fallback",
            "reason": "retry-budget-exhausted",
            "retry": False,
        }
    raise AssertionError("unreachable status branch")


def load_json(stdin: TextIO) -> Mapping[str, Any]:
    raw = stdin.read(MAX_INPUT_BYTES + 1)
    if len(raw.encode("utf-8")) > MAX_INPUT_BYTES:
        raise ValueError("input exceeds the 1 MiB safety limit")
    payload = json.loads(raw)
    if not isinstance(payload, Mapping):
        raise TypeError("input must be a JSON object")
    return payload


def main(stdin: TextIO = sys.stdin, stdout: TextIO = sys.stdout) -> int:
    try:
        result = decide(load_json(stdin))
    except (json.JSONDecodeError, TypeError, ValueError) as error:
        print(json.dumps({"error": str(error)}), file=stdout)
        return 1
    print(json.dumps(result, sort_keys=True), file=stdout)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
