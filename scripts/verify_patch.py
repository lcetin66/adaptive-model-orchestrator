#!/usr/bin/env python3
# Copyright (c) 2026 LCetin
# SPDX-License-Identifier: MIT

"""Verify an agent execution contract against the current Git worktree."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any, Final

STATUSES: Final = {"completed", "no-op", "failed", "unavailable"}
MAX_CONTRACT_BYTES: Final = 262_144
MAX_BASELINE_BYTES: Final = 1_048_576


def git_changed_files(root: Path) -> set[str]:
    result = subprocess.run(
        ["git", "status", "--porcelain=v1", "-z", "--untracked-files=all"],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    )
    changed: set[str] = set()
    for record in result.stdout.split("\0"):
        if len(record) < 4:
            continue
        path = record[3:]
        if " -> " in path:
            path = path.split(" -> ", 1)[1]
        changed.add(path.strip())
    return changed


def load_baseline(path: Path | None) -> set[str]:
    if path is None:
        return set()
    try:
        raw = path.read_bytes()
        if len(raw) > MAX_BASELINE_BYTES:
            raise ValueError("baseline exceeds the 1 MiB safety limit")
        lines = raw.decode("utf-8").splitlines()
    except OSError as error:
        raise ValueError(f"cannot read baseline: {error}") from error
    baseline: set[str] = set()
    for line in lines:
        if not line.strip():
            continue
        value = line[3:] if len(line) >= 4 else line
        if " -> " in value:
            value = value.split(" -> ", 1)[1]
        baseline.add(value.strip())
    return baseline


def relative_paths(values: Sequence[str]) -> tuple[set[str], list[str]]:
    paths: set[str] = set()
    errors: list[str] = []
    for value in values:
        path = Path(value)
        if path.is_absolute() or ".." in path.parts or value in {"", "."}:
            errors.append(f"invalid repository-relative path: {value!r}")
        else:
            paths.add(path.as_posix())
    return paths, errors


def load_contract(path: Path) -> tuple[dict[str, Any], list[str]]:
    try:
        raw = path.read_bytes()
        if len(raw) > MAX_CONTRACT_BYTES:
            raise ValueError("contract exceeds the 256 KiB safety limit")
        value = json.loads(raw.decode("utf-8"))
    except (OSError, UnicodeDecodeError, ValueError, json.JSONDecodeError) as error:
        return {}, [f"cannot read contract: {error}"]
    if not isinstance(value, dict):
        return {}, ["contract must be a JSON object"]
    errors: list[str] = []
    status = value.get("status")
    if status not in STATUSES:
        errors.append("status must be one of: " + ", ".join(sorted(STATUSES)))
    if not isinstance(value.get("changedFiles"), list):
        errors.append("changedFiles must be a list")
    if not isinstance(value.get("tests"), list):
        errors.append("tests must be a list")
    if not isinstance(value.get("risks"), list):
        errors.append("risks must be a list")
    if not isinstance(value.get("nextStep"), str):
        errors.append("nextStep must be a string")
    return value, errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("contract", type=Path)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--write-scope", action="append", default=[])
    parser.add_argument(
        "--baseline-status",
        type=Path,
        help="file containing git status --short output captured before the task",
    )
    parser.add_argument("--event-file", type=Path)
    parser.add_argument("--task-id", default="unknown")
    parser.add_argument("--from-model", default="unknown")
    parser.add_argument("--to-model", default="unknown")
    parser.add_argument("--provider", default="unknown")
    args = parser.parse_args()

    contract, errors = load_contract(args.contract)
    if errors:
        print("FAIL")
        print("\n".join(f"- {error}" for error in errors))
        return 1

    reported, path_errors = relative_paths(contract["changedFiles"])
    scope, scope_errors = relative_paths(args.write_scope)
    errors.extend(path_errors)
    errors.extend(scope_errors)
    if scope and not reported <= scope:
        errors.append("reported changedFiles exceed the declared write scope")

    try:
        baseline = load_baseline(args.baseline_status)
    except ValueError as error:
        errors.append(str(error))
        baseline = set()
    actual = git_changed_files(args.root) - baseline
    try:
        contract_relative = args.contract.resolve().relative_to(args.root.resolve())
    except ValueError:
        contract_relative = None
    if contract_relative is not None:
        actual.discard(contract_relative.as_posix())
    if scope and not actual <= scope:
        errors.append("worktree changes exceed the declared write scope")
    if reported != actual:
        errors.append(
            "reported changedFiles do not match the worktree: "
            f"reported={sorted(reported)} actual={sorted(actual)}"
        )

    if contract["status"] == "completed" and not reported:
        errors.append("completed requires at least one observable changed file")
    if contract["status"] == "no-op" and reported:
        errors.append("no-op cannot report observable changed files")

    if errors:
        if args.event_file:
            trigger = "scope-violation" if any("scope" in error for error in errors) else "malformed-output"
            try:
                from escalation_events import record
                record(args.event_file, task_id=args.task_id, from_model=args.from_model,
                       to_model=args.to_model, provider=args.provider, trigger=trigger,
                       decision="fallback")
            except (OSError, ValueError, TypeError):
                pass
        print("FAIL")
        print("\n".join(f"- {error}" for error in errors))
        return 1

    print(f"OK: {contract['status']} ({len(actual)} changed file(s))")
    return 0


if __name__ == "__main__":
    sys.exit(main())
