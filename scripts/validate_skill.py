#!/usr/bin/env python3
# Copyright (c) 2026 LCetin
# SPDX-License-Identifier: MIT

"""Small dependency-free validator for the package layout and skill links."""

import sys
from pathlib import Path
from typing import Final

REQUIRED: Final = (
    "SKILL.md",
    "README.md",
    "README.tr.md",
    "README.de.md",
    "LICENSE",
    "agents/openai.yaml",
)
LINKED: Final = (
    "references/model-routing.md",
    "references/handoff-protocol.md",
    "references/execution-contract.md",
    "references/provider-credentials.md",
    "references/quota-and-consent.md",
    "references/capacity-and-failure.md",
    "references/localized-identity.md",
    "references/retry-and-quota-policies.md",
    "references/context-budgeting.md",
    "agents/orchestrator.md",
)
HELPERS: Final = (
    "scripts/capability_probe.py",
    "scripts/capacity_report.py",
    "scripts/quota_probe.mjs",
    "scripts/thread_lifecycle.py",
    "scripts/local_agent_runner.py",
    "scripts/provider_adapters.py",
    "scripts/provider_runner.py",
    "scripts/copilot_host_adapter.py",
    "scripts/model_health.py",
    "scripts/environment_inventory.py",
    "scripts/escalation_events.py",
    "scripts/usage_report.py",
    "scripts/workspace_self_test.py",
    "scripts/provider_errors.py",
    "scripts/model_formats.py",
    "scripts/patch_normalizer.py",
    "scripts/model_comparison.py",
    "scripts/model_capabilities.py",
)


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    missing = [item for item in REQUIRED if not (root / item).is_file()]
    skill = root / "SKILL.md"
    text = skill.read_text(encoding="utf-8") if skill.is_file() else ""
    errors: list[str] = []
    if (
        not text.startswith("---\n")
        or "name:" not in text
        or "description:" not in text
    ):
        errors.append("SKILL.md frontmatter is incomplete")
    if missing:
        errors.append("missing: " + ", ".join(missing))
    for link in LINKED:
        if not (root / link).is_file():
            errors.append("missing linked resource: " + link)
    for helper in HELPERS:
        if not (root / helper).is_file():
            errors.append("missing runtime helper: " + helper)
    if errors:
        print("FAIL")
        print("\n".join(f"- {error}" for error in errors))
        return 1
    print("OK: adaptive-model-orchestrator package layout is valid")
    return 0


if __name__ == "__main__":
    sys.exit(main())
