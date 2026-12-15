#!/usr/bin/env python3
# Copyright (c) 2026 LCetin
# SPDX-License-Identifier: MIT

"""Persist evidence-based local model routing health."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

VALID_RESULTS = {"completed", "failed", "no-op", "unavailable"}
COUNTER_NAMES = {"completed": "completed", "failed": "failed", "no-op": "noOp", "unavailable": "unavailable"}


def load(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"version": 1, "models": {}}
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict) or not isinstance(value.get("models", {}), dict):
        raise ValueError("health registry must be a JSON object with models")
    return value


def record(registry: dict[str, Any], model: str, provider: str, result: str, reason: str) -> dict[str, Any]:
    if result not in VALID_RESULTS:
        raise ValueError("invalid result")
    entry = registry.setdefault("models", {}).setdefault(model, {
        "provider": provider,
        "probeCount": 0,
        "completed": 0,
        "failed": 0,
        "noOp": 0,
        "unavailable": 0,
        "mode": "unknown",
    })
    entry["provider"] = provider
    entry["probeCount"] += 1
    counter = COUNTER_NAMES[result]
    entry[counter] = entry.get(counter, 0) + 1
    entry["lastResult"] = result
    entry["lastReason"] = reason
    entry["lastProbe"] = datetime.now(timezone.utc).isoformat()
    if result == "completed":
        entry["mode"] = "workspace-agent"
    elif result == "no-op" and entry.get("mode") == "workspace-agent" and reason == "no-tool-call":
        # A vague task can produce a valid conversational response. Do not
        # downgrade a previously verified model for one non-coding request.
        entry["mode"] = "workspace-agent"
    elif result in {"failed", "unavailable"} or (result == "no-op" and ("tool-proposal" in reason or entry["noOp"] >= 2)):
        entry["mode"] = "proposal-only"
    return entry


def route(registry: dict[str, Any], model: str) -> dict[str, Any]:
    entry = registry.get("models", {}).get(model)
    if not entry:
        return {"model": model, "mode": "probe-required", "reason": "no-health-evidence"}
    return {
        "model": model,
        "mode": entry.get("mode", "unknown"),
        "reason": entry.get("lastReason", "no-recorded-reason"),
        "lastResult": entry.get("lastResult"),
        "probeCount": entry.get("probeCount", 0),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("record", "route"))
    parser.add_argument("--file", type=Path, required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--provider", default="ollama")
    parser.add_argument("--result", choices=sorted(VALID_RESULTS))
    parser.add_argument("--reason", default="")
    args = parser.parse_args()
    registry = load(args.file)
    if args.action == "record":
        if not args.result:
            parser.error("--result is required for record")
        output = record(registry, args.model, args.provider, args.result, args.reason)
        args.file.parent.mkdir(parents=True, exist_ok=True)
        args.file.write_text(json.dumps(registry, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    else:
        output = route(registry, args.model)
    print(json.dumps(output, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
