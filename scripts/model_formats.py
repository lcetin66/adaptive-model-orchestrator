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
except ModuleNotFoundError:
    from scripts.provider_adapters import ParsedResponse, ToolCall
    from scripts.provider_errors import ProviderToolCallError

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
        value = json.loads(text.strip())
    except json.JSONDecodeError as error:
        raise ProviderToolCallError(f"model text is not valid tool JSON: {error}") from error
    if isinstance(value, dict) and "tool_calls" in value:
        items = value["tool_calls"]
    else:
        items = [value]
    if not isinstance(items, list):
        raise ProviderToolCallError("tool_calls must be a JSON array")
    return ParsedResponse(text, tuple(_call(item, index) for index, item in enumerate(items, 1)))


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
}
_ALIASES = {"qwen": "qwen-xml", "qwen-tool-call": "qwen-xml", "json": "json-text"}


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
