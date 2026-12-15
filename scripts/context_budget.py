#!/usr/bin/env python3
# Copyright (c) 2026 LCetin
# SPDX-License-Identifier: MIT

"""Build a compact, relevant handoff without dropping critical constraints."""

from __future__ import annotations

import json
import re
import sys
from collections.abc import Iterable, Mapping, Sequence
from typing import Any, Final, TextIO

CRITICAL: Final = ("goal", "constraints", "decisions", "risks", "nextStep")
OPTIONAL: Final = ("relevantFiles", "completed", "tests")
MAX_INPUT_BYTES: Final = 1_048_576


def as_lines(value: object) -> list[str]:
    if value is None or value == "" or value == []:
        return []
    if isinstance(value, Sequence) and not isinstance(value, str):
        return [str(item) for item in value if str(item).strip()]
    return [str(value)]


def tokens(values: Iterable[object]) -> set[str]:
    text = " ".join(" ".join(as_lines(value)) for value in values).lower()
    return {
        token
        for token in re.findall(r"[a-z0-9_/-]{3,}", text)
        if token not in {"the", "and", "for"}
    }


def relevant_history(history: object, source: Mapping[str, object]) -> list[str]:
    if not isinstance(history, list):
        return []
    terms = tokens(
        source.get(name, [])
        for name in ("goal", "constraints", "decisions", "relevantFiles")
    )
    if not terms:
        return []
    selected: list[str] = []
    for entry in history:
        value = str(entry)
        if any(term in value.lower() for term in terms):
            selected.append(value)
    return selected


def render(data: Mapping[str, Any], max_chars: int = 4000) -> str:
    if max_chars < 80:
        raise ValueError("max_chars must be at least 80")
    fields: dict[str, object] = {
        name: data.get(name) for name in (*CRITICAL, *OPTIONAL)
    }
    fields["history"] = relevant_history(data.get("history"), data)
    lines: list[str] = []
    for name in (*CRITICAL, *OPTIONAL, "history"):
        values = as_lines(fields[name])
        if not values:
            continue
        lines.append(f"{name.upper()}:")
        lines.extend(f"- {value}" for value in values)

    result = "\n".join(lines)
    if len(result) <= max_chars:
        return result

    # Remove low-value sections first, while keeping critical fields visible.
    for name in ("history", "tests", "completed", "relevantFiles"):
        marker = f"{name.upper()}:"
        result = re.sub(rf"\n?{re.escape(marker)}\n(?:- .*\n?)*", "\n", result)
        if len(result) <= max_chars:
            return result.strip()

    # If critical content itself is too large, truncate each critical value.
    return result[: max_chars - len("\n[truncated]")] + "\n[truncated]"


def load_json(stdin: TextIO) -> Mapping[str, Any]:
    raw = stdin.read(MAX_INPUT_BYTES + 1)
    if len(raw.encode("utf-8")) > MAX_INPUT_BYTES:
        raise ValueError("input exceeds the 1 MiB safety limit")
    data = json.loads(raw)
    if not isinstance(data, Mapping):
        raise TypeError("input must be a JSON object")
    return data


def main(stdin: TextIO = sys.stdin, stdout: TextIO = sys.stdout) -> int:
    try:
        data = load_json(stdin)
        output = render(data, int(data.get("maxChars", 4000)))
    except (json.JSONDecodeError, TypeError, ValueError) as error:
        print(json.dumps({"error": str(error)}), file=stdout)
        return 1
    print(output, file=stdout)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
