#!/usr/bin/env python3
# Copyright (c) 2026 LCetin
# SPDX-License-Identifier: MIT

"""Provider/model-neutral unified-diff extraction and normalization."""

from __future__ import annotations

import re


def normalize_unified_diff(text: str) -> str | None:
    """Return a diff without prose or Markdown fences, or ``None``."""
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    start = re.search(r"(?m)^--- a/[^\n]+\n\+\+\+ b/[^\n]+\n", normalized)
    if not start:
        return None
    candidate = normalized[start.start():]
    fence = re.search(r"(?m)^\s*```\s*$", candidate)
    if fence:
        candidate = candidate[:fence.start()]
    candidate = candidate.strip() + "\n"
    if "+++ b/" not in candidate or "@@" not in candidate:
        return None
    return candidate


def strip_code_fence(text: str) -> str:
    """Remove a single Markdown code fence while retaining its contents."""
    value = text.strip()
    value = re.sub(r"^```(?:json|diff|patch)?\s*", "", value, flags=re.IGNORECASE)
    value = re.sub(r"\s*```$", "", value)
    return value.strip()
