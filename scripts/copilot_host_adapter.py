#!/usr/bin/env python3
# Copyright (c) 2026 LCetin
# SPDX-License-Identifier: MIT

"""Line-oriented host bridge for Copilot CLI/IDE extensions."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import TextIO

if __package__:
    from .local_agent_runner import Workspace
else:
    from local_agent_runner import Workspace


def serve(stdin: TextIO, stdout: TextIO, workspace: Workspace) -> int:
    for line in stdin:
        if not line.strip():
            continue
        event: object = None
        try:
            event = json.loads(line)
            if not isinstance(event, dict) or event.get("kind") != "tool_call":
                raise ValueError("expected a tool_call event")
            output = workspace.call(str(event.get("name", "")), event.get("arguments", {}))
            response = {"kind": "tool_result", "id": event.get("id", ""), "ok": True, "output": output}
        except (json.JSONDecodeError, OSError, TypeError, ValueError) as error:
            event_id = event.get("id", "") if isinstance(event, dict) else ""
            response = {"kind": "tool_result", "id": event_id, "ok": False, "error": str(error)}
        print(json.dumps(response, sort_keys=True), file=stdout, flush=True)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=".")
    parser.add_argument("--write-scope", action="append", default=[])
    parser.add_argument("--test-command")
    args = parser.parse_args()
    command = json.loads(args.test_command) if args.test_command else None
    if command is not None and (not isinstance(command, list) or not all(isinstance(item, str) for item in command)):
        parser.error("test-command must be a JSON string array")
    return serve(sys.stdin, sys.stdout, Workspace(Path(args.root), set(args.write_scope), command))


if __name__ == "__main__":
    raise SystemExit(main())
