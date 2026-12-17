#!/usr/bin/env python3
# Copyright (c) 2026 LCetin
# SPDX-License-Identifier: MIT

"""Provider-neutral tool-call translations for AMO adapters."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class ToolCall:
    call_id: str
    name: str
    arguments: dict[str, Any]


@dataclass(frozen=True)
class ParsedResponse:
    text: str
    calls: tuple[ToolCall, ...]


def openai_tools(tools: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return tools


class Adapter:
    name = "base"

    def endpoint(self, base_url: str, model: str) -> str:
        return base_url

    def headers(self, api_key: str | None) -> dict[str, str]:
        return {"Authorization": f"Bearer {api_key}"} if api_key else {}

    def payload(self, model: str, messages: list[dict[str, Any]], tools: list[dict[str, Any]]) -> dict[str, Any]:
        raise NotImplementedError

    def parse(self, response: dict[str, Any]) -> ParsedResponse:
        raise NotImplementedError

    def tool_result(self, messages: list[dict[str, Any]], call: ToolCall, output: str) -> None:
        messages.append({"role": "tool", "tool_call_id": call.call_id, "name": call.name, "content": output})


class OpenAICompatibleAdapter(Adapter):
    name = "openai-compatible"

    def endpoint(self, base_url: str, model: str) -> str:
        base = base_url.rstrip("/")
        if base.endswith("/chat/completions"):
            return base
        if base.endswith("/v1"):
            return base + "/chat/completions"
        return base + "/v1/chat/completions"

    def payload(self, model: str, messages: list[dict[str, Any]], tools: list[dict[str, Any]]) -> dict[str, Any]:
        normalized = []
        for item in messages:
            if item.get("role") == "assistant" and item.get("tool_calls"):
                normalized.append({"role": "assistant", "content": item.get("content", ""), "tool_calls": [{"id": call["id"], "type": "function", "function": {"name": call["name"], "arguments": json.dumps(call["arguments"])}} for call in item["tool_calls"]]})
            else:
                normalized.append(item)
        payload: dict[str, Any] = {"model": model, "messages": normalized, "stream": False}
        if tools:
            payload.update({"tools": openai_tools(tools), "tool_choice": "auto"})
        return payload

    def parse(self, response: dict[str, Any]) -> ParsedResponse:
        message = response.get("choices", [{}])[0].get("message", {})
        calls = tuple(ToolCall(str(item.get("id", "")), str(item.get("function", {}).get("name", "")), json.loads(item.get("function", {}).get("arguments", "{}"))) for item in message.get("tool_calls", []))
        return ParsedResponse(str(message.get("content", "") or ""), calls)


class LMStudioAdapter(OpenAICompatibleAdapter):
    """LM Studio's local OpenAI-compatible chat transport."""

    name = "lm-studio"

    def endpoint(self, base_url: str, model: str) -> str:
        return super().endpoint(base_url, model)

    def payload(self, model: str, messages: list[dict[str, Any]], tools: list[dict[str, Any]]) -> dict[str, Any]:
        # Keep LM Studio's wire format isolated even though it currently
        # follows OpenAI-compatible chat completions.
        return super().payload(model, messages, tools)


class OllamaAdapter(OpenAICompatibleAdapter):
    name = "ollama"

    def endpoint(self, base_url: str, model: str) -> str:
        return base_url.rstrip("/") if base_url.endswith("/api/chat") else base_url.rstrip("/") + "/api/chat"

    def payload(self, model: str, messages: list[dict[str, Any]], tools: list[dict[str, Any]]) -> dict[str, Any]:
        payload = super().payload(model, messages, tools)
        payload["stream"] = False
        payload["model"] = model
        payload["messages"] = messages
        if tools:
            payload["tools"] = tools
        return payload

    def parse(self, response: dict[str, Any]) -> ParsedResponse:
        message = response.get("message", {})
        calls = tuple(ToolCall(str(item.get("id", "")), str(item.get("function", {}).get("name", "")), item.get("function", {}).get("arguments", {})) for item in message.get("tool_calls", []))
        return ParsedResponse(str(message.get("content", "") or ""), calls)


class AnthropicAdapter(Adapter):
    name = "anthropic"

    def endpoint(self, base_url: str, model: str) -> str:
        return base_url.rstrip("/") if base_url.endswith("/messages") else base_url.rstrip("/") + "/v1/messages"

    def headers(self, api_key: str | None) -> dict[str, str]:
        return {"x-api-key": api_key, "anthropic-version": "2023-06-01"} if api_key else {"anthropic-version": "2023-06-01"}

    def payload(self, model: str, messages: list[dict[str, Any]], tools: list[dict[str, Any]]) -> dict[str, Any]:
        converted: list[dict[str, Any]] = []
        for message in messages:
            if message["role"] == "tool":
                converted.append({"role": "user", "content": [{"type": "tool_result", "tool_use_id": message["tool_call_id"], "content": message["content"]}]})
            elif message["role"] == "assistant" and message.get("tool_calls"):
                content = []
                if message.get("content"):
                    content.append({"type": "text", "text": message["content"]})
                content.extend({"type": "tool_use", "id": call["id"], "name": call["name"], "input": call["arguments"]} for call in message["tool_calls"])
                converted.append({"role": "assistant", "content": content})
            else:
                converted.append({"role": message["role"], "content": message["content"]})
        payload: dict[str, Any] = {"model": model, "max_tokens": 4096, "messages": converted}
        if tools:
            payload["tools"] = [{"name": item["function"]["name"], "description": item["function"].get("description", ""), "input_schema": item["function"]["parameters"]} for item in tools]
        return payload

    def parse(self, response: dict[str, Any]) -> ParsedResponse:
        text: list[str] = []
        calls: list[ToolCall] = []
        for block in response.get("content", []):
            if block.get("type") == "text":
                text.append(str(block.get("text", "")))
            elif block.get("type") == "tool_use":
                calls.append(ToolCall(str(block.get("id", "")), str(block.get("name", "")), block.get("input", {})))
        return ParsedResponse("\n".join(text), tuple(calls))


class GeminiAdapter(Adapter):
    name = "gemini"

    def endpoint(self, base_url: str, model: str) -> str:
        return base_url.rstrip("/") + f"/v1beta/models/{model}:generateContent"

    def headers(self, api_key: str | None) -> dict[str, str]:
        return {"x-goog-api-key": api_key} if api_key else {}

    def payload(self, model: str, messages: list[dict[str, Any]], tools: list[dict[str, Any]]) -> dict[str, Any]:
        contents = []
        for message in messages:
            if message["role"] == "tool":
                contents.append({"role": "user", "parts": [{"functionResponse": {"name": message["name"], "response": {"result": message["content"]}}}]})
            elif message["role"] == "assistant" and message.get("tool_calls"):
                parts = ([{"text": message["content"]}] if message.get("content") else [])
                parts.extend({"functionCall": {"name": call["name"], "args": call["arguments"]}} for call in message["tool_calls"])
                contents.append({"role": "model", "parts": parts})
            else:
                contents.append({"role": "user" if message["role"] == "user" else "model", "parts": [{"text": message["content"]}]})
        payload: dict[str, Any] = {"contents": contents}
        if tools:
            payload["tools"] = [{"function_declarations": [{"name": item["function"]["name"], "description": item["function"].get("description", ""), "parameters": item["function"]["parameters"]} for item in tools]}]
        return payload

    def parse(self, response: dict[str, Any]) -> ParsedResponse:
        text: list[str] = []
        calls: list[ToolCall] = []
        for part in response.get("candidates", [{}])[0].get("content", {}).get("parts", []):
            if "text" in part:
                text.append(str(part["text"]))
            if "functionCall" in part:
                call = part["functionCall"]
                calls.append(ToolCall(str(call.get("id", call.get("name", ""))), str(call.get("name", "")), call.get("args", {})))
        return ParsedResponse("\n".join(text), tuple(calls))


def adapter(name: str) -> Adapter:
    values = {"ollama": OllamaAdapter(), "openai-compatible": OpenAICompatibleAdapter(), "lm-studio": LMStudioAdapter(), "anthropic": AnthropicAdapter(), "gemini": GeminiAdapter()}
    if name not in values:
        raise ValueError(f"unsupported transport adapter: {name}")
    return values[name]
