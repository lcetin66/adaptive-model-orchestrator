# Copyright (c) 2026 LCetin
# SPDX-License-Identifier: MIT

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERIFY = ROOT / "scripts" / "verify_patch.py"


class VerifyPatchTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.repo = Path(self.temp_dir.name)
        self.run_git("init", "-q")
        self.run_git("config", "user.email", "test@example.invalid")
        self.run_git("config", "user.name", "AMO Test")
        (self.repo / "tracked.txt").write_text("before\n", encoding="utf-8")
        self.run_git("add", "tracked.txt")
        self.run_git("commit", "-qm", "fixture")

    def tearDown(self):
        self.temp_dir.cleanup()

    def run_git(self, *args):
        return subprocess.run(
            ["git", *args], cwd=self.repo, check=True, capture_output=True, text=True
        )

    def run_verify(self, contract, *extra):
        contract_path = self.repo / "contract.json"
        contract_path.write_text(json.dumps(contract), encoding="utf-8")
        return subprocess.run(
            [
                sys.executable,
                str(VERIFY),
                str(contract_path),
                "--root",
                str(self.repo),
                *extra,
            ],
            capture_output=True,
            text=True,
            check=False,
        )

    def test_completed_requires_and_accepts_real_diff(self):
        (self.repo / "tracked.txt").write_text("after\n", encoding="utf-8")
        result = self.run_verify(
            {
                "status": "completed",
                "changedFiles": ["tracked.txt"],
                "tests": ["fixture"],
                "risks": [],
                "nextStep": "review",
            },
            "--write-scope",
            "tracked.txt",
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_no_op_is_valid_without_a_diff(self):
        result = self.run_verify(
            {
                "status": "no-op",
                "changedFiles": [],
                "tests": [],
                "risks": ["runtime unavailable"],
                "nextStep": "fallback",
            }
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_scope_violation_fails(self):
        (self.repo / "tracked.txt").write_text("after\n", encoding="utf-8")
        result = self.run_verify(
            {
                "status": "completed",
                "changedFiles": ["tracked.txt"],
                "tests": ["fixture"],
                "risks": [],
                "nextStep": "review",
            },
            "--write-scope",
            "other.txt",
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("write scope", result.stdout)

    def test_scope_violation_records_escalation(self):
        (self.repo / "tracked.txt").write_text("after\n", encoding="utf-8")
        event_file = self.repo / "events.jsonl"
        result = self.run_verify(
            {
                "status": "completed",
                "changedFiles": ["tracked.txt"],
                "tests": [],
                "risks": [],
                "nextStep": "fallback",
            },
            "--write-scope", "other.txt", "--event-file", str(event_file),
            "--from-model", "qwen", "--to-model", "devstral",
        )
        self.assertNotEqual(result.returncode, 0)
        event = json.loads(event_file.read_text(encoding="utf-8").splitlines()[0])
        self.assertEqual(event["trigger"], "scope-violation")

    def test_parent_traversal_path_is_rejected(self):
        result = self.run_verify(
            {
                "status": "completed",
                "changedFiles": ["../outside.txt"],
                "tests": [],
                "risks": [],
                "nextStep": "stop",
            }
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("repository-relative", result.stdout)

    def test_oversized_contract_is_rejected_without_traceback(self):
        contract_path = self.repo / "contract.json"
        contract_path.write_bytes(b"{" + (b"x" * (262_144 + 1)))
        result = subprocess.run(
            [sys.executable, str(VERIFY), str(contract_path), "--root", str(self.repo)],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("contract exceeds", result.stdout)
        self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
