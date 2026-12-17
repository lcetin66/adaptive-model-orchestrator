#!/usr/bin/env python3
# Copyright (c) 2026 LCetin
# SPDX-License-Identifier: MIT

"""Read-only Ollama capability probe; never grants workspace permissions."""

from __future__ import annotations

import argparse
import json
import sys
from urllib.error import URLError
from urllib.request import urlopen


def probe(base_url: str, model: str | None, timeout: float, protocol: str = "auto") -> dict[str, object]:
    if protocol == "auto":
        protocol = "openai-compatible" if "/v1" in base_url else "ollama"
    if protocol not in {"ollama", "openai-compatible"}:
        raise ValueError("protocol must be ollama or openai-compatible")
    endpoint = base_url.rstrip("/") + ("/v1/models" if protocol == "openai-compatible" else "/api/tags")
    try:
        with urlopen(endpoint, timeout=timeout) as response:  # noqa: S310
            data = json.load(response)
    except (OSError, URLError, TimeoutError) as error:
        return {
            "provider": protocol,
            "status": "unavailable",
            "reason": f"endpoint-unreachable: {error}",
            "endpoint": base_url,
            "protocol": protocol,
            "modelAvailable": False,
            "toolAccess": False,
            "filesystemAccess": False,
            "terminalAccess": False,
            "patchMode": "proposal",
        }

    names = [
        item.get("id" if protocol == "openai-compatible" else "name")
        for item in data.get("data" if protocol == "openai-compatible" else "models", [])
        if isinstance(item, dict)
    ]
    available = model is None or model in names
    selected = next((item for item in data.get("data" if protocol == "openai-compatible" else "models", []) if isinstance(item, dict) and item.get("id" if protocol == "openai-compatible" else "name") == model), {})
    advertised = "tools" in selected.get("capabilities", []) if isinstance(selected, dict) else False
    return {
        "provider": protocol,
        "status": "available" if available else "model-unavailable",
        "endpoint": base_url,
        "model": model,
        "models": names,
        "protocol": protocol,
        "modelAvailable": available,
        "toolCalling": "unknown",
        "toolCallingAdvertised": advertised,
        "workspaceAgentVerified": False,
        "toolAccess": False,
        "filesystemAccess": False,
        "terminalAccess": False,
        "patchMode": "proposal",
        "reason": "model-list-does-not-prove-workspace-tools",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:11434")
    parser.add_argument("--model")
    parser.add_argument("--protocol", choices=("auto", "ollama", "openai-compatible"), default="auto")
    parser.add_argument("--timeout", type=float, default=2.0)
    parser.add_argument("--workspace-self-test", action="store_true", help="explicitly verify read_file, apply_patch, and run_test in a temporary workspace")
    args = parser.parse_args()
    result = probe(args.base_url, args.model, args.timeout, args.protocol)
    if args.workspace_self_test and result.get("modelAvailable") and args.model:
        if __package__:
            from .workspace_self_test import self_test
        else:
            from workspace_self_test import self_test
        result["workspaceSelfTest"] = self_test(args.base_url, args.model, args.protocol, max(args.timeout, 30.0))
        result["workspaceAgentVerified"] = bool(result["workspaceSelfTest"].get("workspaceAgentVerified"))
        result["toolAccess"] = result["workspaceAgentVerified"]
        result["filesystemAccess"] = result["workspaceAgentVerified"]
        result["terminalAccess"] = result["workspaceAgentVerified"]
        result["patchMode"] = "workspace-agent" if result["workspaceAgentVerified"] else "proposal"
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
