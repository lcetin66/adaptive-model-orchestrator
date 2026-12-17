#!/usr/bin/env python3
# Copyright (c) 2026 LCetin
# SPDX-License-Identifier: MIT

"""Model-output format profiles, independent of provider transports.

Providers describe how messages travel.  A model-format profile describes how
an otherwise text-only model represents a tool call.  Parsed calls are still
subject to the normal workspace scope and verification gates.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any, Callable
from xml.etree import ElementTree

try:
    from provider_adapters import ParsedResponse, ToolCall
    from provider_errors import ProviderToolCallError
    from patch_normalizer import normalize_unified_diff, strip_code_fence
except ModuleNotFoundError:
    from scripts.provider_adapters import ParsedResponse, ToolCall
    from scripts.provider_errors import ProviderToolCallError
    from scripts.patch_normalizer import normalize_unified_diff, strip_code_fence

_TOOLS = {"read_file", "write_file", "apply_patch", "run_test"}


@dataclass(frozen=True)
class ModelFormatProfile:
    name: str
    description: str
    parser: Callable[[str], ParsedResponse]


def _arguments(value: Any) -> dict[str, Any]:
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except json.JSONDecodeError as error:
            raise ProviderToolCallError(f"tool arguments are not valid JSON: {error}") from error
    if not isinstance(value, dict):
        raise ProviderToolCallError("tool arguments must be a JSON object")
    return value


def _call(item: Any, index: int) -> ToolCall:
    if not isinstance(item, dict):
        raise ProviderToolCallError("tool call must be a JSON object")
    function = item.get("function", item)
    if not isinstance(function, dict):
        raise ProviderToolCallError("tool function must be a JSON object")
    name = str(function.get("name", ""))
    if name not in _TOOLS:
        raise ProviderToolCallError(f"unsupported tool in model output: {name or '<empty>'}")
    return ToolCall(str(item.get("id") or f"model-text-{index}"), name, _arguments(function.get("arguments", {})))


def _json_text(text: str) -> ParsedResponse:
    try:
        value = json.loads(strip_code_fence(text))
    except json.JSONDecodeError as error:
        raise ProviderToolCallError(f"model text is not valid tool JSON: {error}") from error
    if isinstance(value, dict) and "tool_calls" in value:
        items = value["tool_calls"]
    else:
        items = [value]
    if not isinstance(items, list):
        raise ProviderToolCallError("tool_calls must be a JSON array")
    return ParsedResponse(text, tuple(_call(item, index) for index, item in enumerate(items, 1)))


def _patch_json(text: str) -> ParsedResponse:
    try:
        value = json.loads(strip_code_fence(text))
    except json.JSONDecodeError as error:
        raise ProviderToolCallError(f"patch JSON is not valid JSON: {error}") from error
    patch = value.get("patch") if isinstance(value, dict) else None
    if isinstance(value, dict) and isinstance(value.get("arguments"), dict):
        patch = value["arguments"].get("patch")
    if not isinstance(patch, str):
        raise ProviderToolCallError("JSON output does not contain a patch string")
    normalized = normalize_unified_diff(patch)
    if normalized is None:
        raise ProviderToolCallError("JSON patch value is not a valid unified diff")
    return ParsedResponse(text, (ToolCall("model-text-1", "apply_patch", {"patch": normalized}),))


def _qwen_xml(text: str) -> ParsedResponse:
    blocks = re.findall(r"<tool_call\b[^>]*>(.*?)</tool_call>", text, flags=re.IGNORECASE | re.DOTALL)
    if not blocks:
        raise ProviderToolCallError("no Qwen <tool_call> block found")
    calls: list[ToolCall] = []
    for index, block in enumerate(blocks, 1):
        raw = block.strip()
        try:
            if raw.startswith("{"):
                value = json.loads(raw)
            else:
                element = ElementTree.fromstring(f"<tool_call>{raw}</tool_call>")
                value = {child.tag: child.text or "" for child in element}
                if "arguments" in value:
                    value["arguments"] = _arguments(value["arguments"])
        except (json.JSONDecodeError, ElementTree.ParseError, ProviderToolCallError) as error:
            raise ProviderToolCallError(f"invalid Qwen tool_call block: {error}") from error
        calls.append(_call(value, index))
    return ParsedResponse(text, tuple(calls))


_PROFILES = {
    "native": ModelFormatProfile("native", "Provider-native structured tool calls", lambda text: ParsedResponse(text, ())),
    "json-text": ModelFormatProfile("json-text", "A JSON object emitted as ordinary model text", _json_text),
    "qwen-xml": ModelFormatProfile("qwen-xml", "Qwen <tool_call> XML-wrapped JSON", _qwen_xml),
    "patch-text": ModelFormatProfile("patch-text", "Plain or Markdown-fenced unified diff", lambda text: _patch_from_text(text)),
    "patch-json": ModelFormatProfile("patch-json", "JSON object containing a unified diff", _patch_json),
}
_ALIASES = {"qwen": "qwen-xml", "qwen-tool-call": "qwen-xml", "json": "json-text", "diff": "patch-text", "patch": "patch-text"}


def _patch_from_text(text: str) -> ParsedResponse:
    patch = normalize_unified_diff(text)
    if patch is None:
        raise ProviderToolCallError("model text does not contain a valid unified diff")
    return ParsedResponse(text, (ToolCall("model-text-1", "apply_patch", {"patch": patch}),))


def profile(name: str) -> ModelFormatProfile:
    key = _ALIASES.get(name.lower(), name.lower())
    try:
        return _PROFILES[key]
    except KeyError as error:
        raise ValueError(f"unknown model format: {name}") from error


def available_formats() -> tuple[str, ...]:
    return tuple(_PROFILES)


def parse_model_text(text: str, name: str) -> ParsedResponse:
    return profile(name).parser(text)


def detect_format(text: str) -> str:
    """Detect only from observable output; never infer execution capability."""
    if re.search(r"<tool_call\b.*?</tool_call>", text, flags=re.IGNORECASE | re.DOTALL):
        return "qwen-xml"
    if normalize_unified_diff(text):
        return "patch-text"
    stripped = strip_code_fence(text)
    try:
        value = json.loads(stripped)
    except json.JSONDecodeError:
        return "unknown"
    if isinstance(value, dict) and ("tool_calls" in value or "name" in value or "function" in value):
        return "json-text"
    if isinstance(value, dict) and ("patch" in value or isinstance(value.get("arguments"), dict) and "patch" in value["arguments"]):
        return "patch-json"
    return "unknown"


def parse_auto(text: str) -> ParsedResponse:
    detected = detect_format(text)
    if detected == "unknown":
        return ParsedResponse(text, ())
    return parse_model_text(text, detected)
