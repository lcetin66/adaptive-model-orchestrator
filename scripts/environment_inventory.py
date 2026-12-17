#!/usr/bin/env python3
# Copyright (c) 2026 LCetin
# SPDX-License-Identifier: MIT

"""Discover local models and produce an approval-gated routing plan."""

from __future__ import annotations

import argparse
import json
import os
import platform
from pathlib import Path
from typing import Any
from urllib.error import URLError
from urllib.request import Request, urlopen

try:
    from capacity_report import memory_bytes
    from model_health import load, route
    from model_capabilities import scan_ollama, select_model
except ModuleNotFoundError:
    from scripts.capacity_report import memory_bytes
    from scripts.model_health import load, route
    from scripts.model_capabilities import scan_ollama, select_model


def get_json(url: str, timeout: float = 2.0) -> dict[str, Any] | None:
    try:
        request = Request(url, headers={"Accept": "application/json"})
        with urlopen(request, timeout=timeout) as response:  # noqa: S310
            value = json.load(response)
        return value if isinstance(value, dict) else None
    except (OSError, URLError, TimeoutError, ValueError):
        return None


def purpose(name: str, capabilities: list[str]) -> list[str]:
    lower = name.lower()
    if "embedding" in capabilities or "embed" in lower:
        return ["embedding", "rag", "similarity"]
    result: list[str] = []
    if any(token in lower for token in ("coder", "code", "devstral")):
        result.extend(("coding", "testing", "review"))
    if not result:
        result.extend(("discovery", "summarization", "planning"))
    if "vision" in capabilities:
        result.append("vision")
    return result


def ollama_models(base_url: str) -> list[dict[str, Any]]:
    data = get_json(base_url.rstrip("/") + "/api/tags")
    if not data:
        return []
    models = []
    for item in data.get("models", []):
        if not isinstance(item, dict):
            continue
        name = str(item.get("name", ""))
        details = item.get("details", {}) if isinstance(item.get("details"), dict) else {}
        capabilities = [str(value) for value in item.get("capabilities", [])]
        health = route(load(Path(os.getenv("AMO_MODEL_HEALTH", ".amo/model-health.json"))), name)
        models.append({
            "provider": "ollama",
            "model": name,
            "sizeBytes": item.get("size"),
            "parameterSize": details.get("parameter_size"),
            "capabilities": capabilities,
            "purposes": purpose(name, capabilities),
            "routing": health,
        })
    return models


def compatible_models(base_url: str, provider: str) -> list[dict[str, Any]]:
    data = get_json(base_url.rstrip("/") + "/v1/models")
    if not data:
        return []
    return [{
        "provider": provider,
        "model": str(item.get("id", "")),
        "capabilities": ["unknown"],
        "purposes": ["probe-required"],
        "routing": {"mode": "probe-required", "reason": "server-model-list-does-not-prove-tools"},
    } for item in data.get("data", []) if isinstance(item, dict) and item.get("id")]


def local_recommendations(memory: int | None) -> list[dict[str, str]]:
    gb = memory / 1024**3 if memory else 0
    if gb < 8:
        tier, examples = "3B–4B", "small coding/instruct models"
    elif gb < 16:
        tier, examples = "7B–8B", "quantized coding models"
    elif gb < 32:
        tier, examples = "12B–14B", "quantized coding and general models"
    else:
        tier, examples = "24B–32B", "strong quantized coding models"
    return [{"role": "local-coding", "recommendedTier": tier, "examples": examples, "reason": "based on physical memory only; verify VRAM, context, and tool calling before installation"}]


def cloud_plan(providers: list[str]) -> list[dict[str, str]]:
    if not providers:
        return [{"role": "cloud-setup", "action": "ask-user", "reason": "no approved cloud provider was configured"}]
    return [
        {"role": "discovery-and-summary", "provider": providers[0], "selection": "lowest-cost capable approved model"},
        {"role": "coding", "provider": providers[0], "selection": "approved coding-capable model with execution verification"},
        {"role": "high-risk-review", "provider": providers[-1], "selection": "independent approved strong model"},
    ]


def inventory(args: argparse.Namespace) -> dict[str, Any]:
    memory = memory_bytes()
    local = [] if args.mode == "cloud-only" else ollama_models(args.ollama_url)
    capability_registry = []
    if args.verify_local_capabilities and args.mode != "cloud-only":
        capability_registry = scan_ollama(args.ollama_url, verify_workspace=args.verify_workspace, timeout=args.probe_timeout)
    if args.openai_url and args.mode != "local-only":
        local.extend(compatible_models(args.openai_url, args.openai_provider))
    providers = [item.strip() for item in args.cloud_providers.split(",") if item.strip()]
    result: dict[str, Any] = {
        "mode": args.mode,
        "platform": platform.platform(),
        "physicalMemoryBytes": memory,
        "localModels": local,
        "capabilityRegistry": capability_registry,
        "cloudProviders": providers,
        "routingPlan": cloud_plan(providers) if args.mode == "cloud-only" else [],
        "recommendations": [] if local or args.mode == "cloud-only" else local_recommendations(memory),
        "requiresUserApproval": True,
        "actionsTaken": [],
        "automaticRouting": {},
    }
    records = capability_registry or [{"model": item.get("model"), "categories": purpose(str(item.get("model", "")), item.get("capabilities", []))} for item in local]
    for task in args.route_task:
        choice = select_model(records, task)
        result["automaticRouting"][task] = choice or {"category": "unavailable", "reason": "no capable local model was verified"}
    if args.mode == "local-only" and not local:
        result["recommendations"] = local_recommendations(memory)
        result["nextQuestion"] = "No local model was found. Which recommended model may be installed after capacity and cost confirmation?"
    elif args.mode == "cloud-only":
        result["nextQuestion"] = "Which listed cloud providers and models are approved, and what quota/budget limits apply?"
    elif local:
        result["nextQuestion"] = "Which discovered models should be approved for coding, review, embedding, or planning?"
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("auto", "local-only", "cloud-only"), default="auto")
    parser.add_argument("--ollama-url", default=os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434"))
    parser.add_argument("--openai-url", default=os.getenv("LOCAL_OPENAI_BASE_URL", ""))
    parser.add_argument("--openai-provider", default="openai-compatible-local")
    parser.add_argument("--cloud-providers", default=os.getenv("AMO_CLOUD_PROVIDERS", ""))
    parser.add_argument("--verify-local-capabilities", action="store_true", help="probe patch output for discovered local models")
    parser.add_argument("--verify-workspace", action="store_true", help="run the temporary workspace self-test for patch-capable models")
    parser.add_argument("--probe-timeout", type=float, default=120.0)
    parser.add_argument("--route-task", action="append", default=[], help="task text to route automatically from the capability registry")
    args = parser.parse_args()
    print(json.dumps(inventory(args), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
