#!/usr/bin/env python3
# Copyright (c) 2026 LCetin
# SPDX-License-Identifier: MIT

"""Privacy-preserving per-task token and cost accounting."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping


def extract_usage(provider: str, response: Mapping[str, Any]) -> dict[str, int | None]:
    usage = response.get("usage", {})
    if provider == "ollama":
        input_tokens, output_tokens = response.get("prompt_eval_count"), response.get("eval_count")
    elif provider == "gemini":
        metadata = response.get("usageMetadata", {})
        input_tokens, output_tokens = metadata.get("promptTokenCount"), metadata.get("candidatesTokenCount")
    else:
        input_tokens = usage.get("prompt_tokens", usage.get("input_tokens")) if isinstance(usage, Mapping) else None
        output_tokens = usage.get("completion_tokens", usage.get("output_tokens")) if isinstance(usage, Mapping) else None
    input_tokens = int(input_tokens) if isinstance(input_tokens, (int, float)) else None
    output_tokens = int(output_tokens) if isinstance(output_tokens, (int, float)) else None
    total = input_tokens + output_tokens if input_tokens is not None and output_tokens is not None else None
    if isinstance(usage, Mapping) and isinstance(usage.get("total_tokens"), (int, float)):
        total = int(usage["total_tokens"])
    return {"inputTokens": input_tokens, "outputTokens": output_tokens, "totalTokens": total}


def cost_for(usage: Mapping[str, int | None], input_price: float | None, output_price: float | None) -> float | None:
    if usage.get("inputTokens") is None or usage.get("outputTokens") is None or input_price is None or output_price is None:
        return None
    return (usage["inputTokens"] * input_price + usage["outputTokens"] * output_price) / 1_000_000


def write_report(path: Path, orchestrator: Mapping[str, str], agent: Mapping[str, Any]) -> dict[str, Any]:
    existing: dict[str, Any] = {}
    if path.exists():
        loaded = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(loaded, dict):
            existing = loaded
    agents = list(existing.get("agents", []))
    agents.append(dict(agent))
    cloud_tokens = sum(int(item.get("totalTokens", 0) or 0) for item in agents if item.get("provider") not in {"ollama", "local", "openai-compatible-local"})
    local_tokens = sum(int(item.get("totalTokens", 0) or 0) for item in agents if item.get("provider") in {"ollama", "local", "openai-compatible-local"})
    known_costs = [float(item["estimatedCost"]) for item in agents if isinstance(item.get("estimatedCost"), (int, float))]
    report = {
        "version": 1,
        "orchestrator": dict(orchestrator),
        "agents": agents,
        "totals": {
            "inputTokens": sum(int(item.get("inputTokens", 0) or 0) for item in agents),
            "outputTokens": sum(int(item.get("outputTokens", 0) or 0) for item in agents),
            "totalTokens": cloud_tokens + local_tokens,
            "cloudTokens": cloud_tokens,
            "localTokens": local_tokens,
            "estimatedCloudTokensAvoidedByLocal": local_tokens,
            "estimatedCost": round(sum(known_costs), 8) if len(known_costs) == len(agents) else None,
            "costStatus": "known" if len(known_costs) == len(agents) else "unknown-unpriced-provider-or-usage",
            "savingsBasis": "local token count used as an estimated cloud-equivalent; counterfactual is not observable",
        },
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return report
