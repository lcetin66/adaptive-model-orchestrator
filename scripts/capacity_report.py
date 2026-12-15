#!/usr/bin/env python3
# Copyright (c) 2026 LCetin
# SPDX-License-Identifier: MIT

"""Report conservative local memory capacity for a model request."""

from __future__ import annotations

import argparse
import json
import os
import platform
import subprocess


def memory_bytes() -> int | None:
    if platform.system() == "Darwin":
        result = subprocess.run(["sysctl", "-n", "hw.memsize"], capture_output=True, text=True, check=False)
        if result.returncode == 0 and result.stdout.strip().isdigit():
            return int(result.stdout.strip())
    try:
        return os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE")
    except (ValueError, OSError):
        return None


def report(model_size_gb: float, memory: int | None = None) -> dict[str, object]:
    available = memory if memory is not None else memory_bytes()
    required = model_size_gb * 1024**3 * 1.25
    status = "unknown" if available is None else ("fit" if available >= required else "insufficient")
    return {
        "status": status,
        "modelSizeGb": model_size_gb,
        "estimatedRequiredBytes": int(required),
        "physicalMemoryBytes": available,
        "reason": "conservative model-size estimate; VRAM and context are not measured",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model-size-gb", type=float, required=True)
    args = parser.parse_args()
    if args.model_size_gb <= 0:
        parser.error("--model-size-gb must be positive")
    print(json.dumps(report(args.model_size_gb), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
