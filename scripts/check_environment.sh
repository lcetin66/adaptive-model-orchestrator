#!/usr/bin/env bash
# Copyright (c) 2026 LCetin
# SPDX-License-Identifier: MIT

set -euo pipefail

echo "Available local runtimes:"
for command_name in ollama lmstudio llama-server python3 node; do
  if command -v "$command_name" >/dev/null 2>&1; then
    printf '  %-12s available\n' "$command_name"
  else
    printf '  %-12s unavailable\n' "$command_name"
  fi
done

if command -v ollama >/dev/null 2>&1; then
  echo
  echo "Ollama models:"
  ollama list || true
fi
