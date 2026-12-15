#!/usr/bin/env python3
# Copyright (c) 2026 LCetin
# SPDX-License-Identifier: MIT

"""Build a compact, relevant handoff without dropping critical constraints."""

from __future__ import annotations

import json
import re
import sys
from collections.abc import Iterable


CRITICAL = ("goal", "constraints", "decisions", "risks", "nextStep")
OPTIONAL = ("relevantFiles", "completed", "tests")


def as_lines(value: object) -> list[str]:
    if value is None or value == "" or value == []:
        return []
    if isinstance(value, (list, tuple, set)):
        return [str(item) for item in value if str(item).strip()]
    return [str(value)]


def tokens(values: Iterable[object]) -> set[str]:
    text = " ".join(" ".join(as_lines(value)) for value in values).lower()
    return {token for token in re.findall(r"[a-z0-9_/-]{3,}", text) if token not in {"the", "and", "for"}}


def relevant_history(history: object, source: dict) -> list[str]:
    if not isinstance(history, list):
        return []
    terms = tokens(source.get(name, []) for name in ("goal", "constraints", "decisions", "relevantFiles"))
    if not terms:
        return []
    selected = []
    for entry in history:
        value = str(entry)
        if any(term in value.lower() for term in terms):
            selected.append(value)
    return selected


def render(data: dict, max_chars: int = 4000) -> str:
    if max_chars < 80:
        raise ValueError("max_chars must be at least 80")
    fields = {name: data.get(name) for name in (*CRITICAL, *OPTIONAL)}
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


def main() -> int:
    try:
        data = json.load(sys.stdin)
        output = render(data, int(data.get("maxChars", 4000)))
    except (json.JSONDecodeError, TypeError, ValueError) as error:
        print(json.dumps({"error": str(error)}))
        return 1
    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
