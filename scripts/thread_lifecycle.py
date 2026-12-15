#!/usr/bin/env python3
# Copyright (c) 2026 LCetin
# SPDX-License-Identifier: MIT

"""Validate and close delegated-agent lifecycle states."""

from __future__ import annotations

import json
import sys
from collections.abc import Mapping
from typing import Any, Final, TextIO

MAX_INPUT_BYTES: Final = 256 * 1024
TERMINAL: Final = {"completed", "no-op", "failed", "unavailable", "timeout"}
ACTIVE: Final = {"pending", "running"}


def update(payload: Mapping[str, Any]) -> dict[str, Any]:
    agent_id = str(payload.get("agentId", "")).strip()
    status = str(payload.get("status", "")).strip()
    if not agent_id:
        raise ValueError("agentId is required")
    if status not in ACTIVE | TERMINAL:
        raise ValueError("status must be pending, running, or a terminal state")

    result = {
        "agentId": agent_id,
        "model": str(payload.get("model", "unknown")),
        "stage": str(payload.get("stage", "unknown")),
        "status": status,
        "retryCount": max(0, int(payload.get("retryCount", 0))),
        "changedFiles": payload.get("changedFiles", []),
        "closed": status in TERMINAL,
    }
    if result["closed"]:
        result["closeReason"] = f"terminal:{status}"
    return result


def main(stdin: TextIO = sys.stdin, stdout: TextIO = sys.stdout) -> int:
    try:
        raw = stdin.read(MAX_INPUT_BYTES + 1)
        if len(raw.encode("utf-8")) > MAX_INPUT_BYTES:
            raise ValueError("input exceeds the 256 KiB safety limit")
        payload = json.loads(raw)
        if not isinstance(payload, Mapping):
            raise TypeError("input must be a JSON object")
        print(json.dumps(update(payload), sort_keys=True), file=stdout)
        return 0
    except (json.JSONDecodeError, TypeError, ValueError) as error:
        print(json.dumps({"error": str(error)}), file=stdout)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
