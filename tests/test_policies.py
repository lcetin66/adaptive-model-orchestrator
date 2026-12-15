# Copyright (c) 2026 LCetin
# SPDX-License-Identifier: MIT

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class PolicyTests(unittest.TestCase):
    def run_state(self, payload):
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts/agent_state.py")],
            input=json.dumps(payload),
            capture_output=True,
            text=True,
            check=True,
        )
        return json.loads(result.stdout)

    def run_quota(self, payload):
        result = subprocess.run(
            ["node", str(ROOT / "scripts/quota_report.mjs"), json.dumps(payload)],
            capture_output=True,
            text=True,
            check=True,
        )
        return json.loads(result.stdout)

    def test_no_op_retries_once_then_falls_back(self):
        self.assertEqual(
            self.run_state({"status": "no-op", "retryCount": 0})["decision"], "retry"
        )
        self.assertEqual(
            self.run_state({"status": "no-op", "retryCount": 1})["decision"], "fallback"
        )

    def test_unsupported_model_falls_back_without_retry(self):
        result = self.run_state({"status": "failed", "modelSupported": False})
        self.assertEqual(
            result,
            {"decision": "fallback", "reason": "model-unavailable", "retry": False},
        )

    def test_oversized_json_input_is_rejected(self):
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts/agent_state.py")],
            input=json.dumps({"status": "no-op", "padding": "x" * (2**20)}),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("safety limit", result.stdout)

    def test_quota_requires_a_decision_at_eighty_five_percent(self):
        result = self.run_quota(
            {"period": "weekly", "used": 17, "limit": 20, "currency": "EUR"}
        )
        self.assertEqual(result["status"], "decision-required")
        self.assertIn("ask-user", result["actions"])

    def test_quota_blocks_at_ninety_five_percent(self):
        result = self.run_quota(
            {"period": "daily", "used": 9.5, "limit": 10, "currency": "EUR"}
        )
        self.assertEqual(result["status"], "blocked")
        self.assertIn("stop-billable-call", result["actions"])
