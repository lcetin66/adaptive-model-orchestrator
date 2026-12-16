#!/usr/bin/env python3
# Copyright (c) 2026 LCetin
# SPDX-License-Identifier: MIT

"""Privacy-preserving escalation event log and summary."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

MAX_EVENT_BYTES = 16_384
TRIGGERS = {
    "repeated-no-op", "repeated-failure", "timeout", "scope-violation",
    "malformed-output", "unsupported-model", "quota-threshold",
    "capacity-insufficient", "manual-escalation",
}


def sanitize(value: object, limit: int = 500) -> str:
    text = str(value).replace("\n", " ").replace("\r", " ").strip()
    return text[:limit]


def record(path: Path, *, task_id: str, from_model: str, to_model: str,
           trigger: str, decision: str, retry_count: int = 0,
           provider: str = "unknown") -> dict[str, Any]:
    if trigger not in TRIGGERS:
        raise ValueError(f"unknown escalation trigger: {trigger}")
    event = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "taskId": sanitize(task_id, 120),
        "fromModel": sanitize(from_model, 160),
        "toModel": sanitize(to_model, 160),
        "provider": sanitize(provider, 80),
        "trigger": trigger,
        "decision": sanitize(decision, 80),
        "retryCount": max(0, int(retry_count)),
    }
    encoded = json.dumps(event, sort_keys=True).encode("utf-8")
    if len(encoded) > MAX_EVENT_BYTES:
        raise ValueError("escalation event exceeds the 16 KiB safety limit")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(encoded.decode("utf-8") + "\n")
    return event


def summary(path: Path) -> dict[str, Any]:
    triggers: Counter[str] = Counter()
    decisions: Counter[str] = Counter()
    events = 0
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(event, dict):
                continue
            events += 1
            triggers[str(event.get("trigger", "unknown"))] += 1
            decisions[str(event.get("decision", "unknown"))] += 1
    return {"events": events, "triggers": dict(triggers), "decisions": dict(decisions)}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("record", "summary"))
    parser.add_argument("--file", type=Path, required=True)
    parser.add_argument("--task-id", default="unknown")
    parser.add_argument("--from-model", default="unknown")
    parser.add_argument("--to-model", default="unknown")
    parser.add_argument("--provider", default="unknown")
    parser.add_argument("--trigger", choices=sorted(TRIGGERS))
    parser.add_argument("--decision", default="fallback")
    parser.add_argument("--retry-count", type=int, default=0)
    args = parser.parse_args()
    if args.action == "record":
        if not args.trigger:
            parser.error("--trigger is required for record")
        output = record(args.file, task_id=args.task_id, from_model=args.from_model,
                        to_model=args.to_model, provider=args.provider,
                        trigger=args.trigger, decision=args.decision,
                        retry_count=args.retry_count)
    else:
        output = summary(args.file)
    print(json.dumps(output, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
