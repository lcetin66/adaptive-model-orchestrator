#!/usr/bin/env python3
# Copyright (c) 2026 LCetin
# SPDX-License-Identifier: MIT

"""Deterministic retry/fallback decision helper for delegated agent results."""

from __future__ import annotations

import json
import sys


def decide(payload: dict) -> dict:
    status = payload.get("status")
    retry_count = int(payload.get("retryCount", 0))
    supported = payload.get("modelSupported", True)
    if not supported:
        return {"decision": "fallback", "reason": "model-unavailable", "retry": False}
    if status == "completed":
        return {"decision": "accept", "reason": "verified-by-primary", "retry": False}
    if status == "no-op" and retry_count < 1:
        return {"decision": "retry", "reason": "plan-only-or-no-diff", "retry": True}
    if status == "timeout" and retry_count < 1:
        return {"decision": "retry", "reason": "single-timeout-retry", "retry": True}
    if status in {"no-op", "failed", "timeout", "unavailable"}:
        return {"decision": "fallback", "reason": "retry-budget-exhausted", "retry": False}
    return {"decision": "stop", "reason": "unknown-status", "retry": False}


def main() -> int:
    try:
        payload = json.load(sys.stdin)
        result = decide(payload)
    except (ValueError, TypeError, json.JSONDecodeError) as error:
        print(json.dumps({"error": str(error)}))
        return 1
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
