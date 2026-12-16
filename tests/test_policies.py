# Copyright (c) 2026 LCetin
# SPDX-License-Identifier: MIT

import json
import os
import tempfile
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

    def test_thread_lifecycle_closes_terminal_results(self):
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts/thread_lifecycle.py")],
            input=json.dumps({"agentId": "a-1", "status": "completed", "model": "local"}),
            capture_output=True,
            text=True,
            check=True,
        )
        state = json.loads(result.stdout)
        self.assertTrue(state["closed"])
        self.assertEqual(state["closeReason"], "terminal:completed")

    def test_capability_probe_does_not_claim_workspace_access(self):
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts/capability_probe.py"), "--base-url", "http://127.0.0.1:1"],
            capture_output=True,
            text=True,
            check=True,
        )
        probe = json.loads(result.stdout)
        self.assertEqual(probe["status"], "unavailable")
        self.assertFalse(probe["filesystemAccess"])
        self.assertEqual(probe["patchMode"], "proposal")

    def test_capacity_report_rejects_model_larger_than_memory(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        from capacity_report import report

        self.assertEqual(report(8, memory=4 * 1024**3)["status"], "insufficient")

    def test_quota_probe_without_key_does_not_spend(self):
        env = {key: value for key, value in os.environ.items() if key != "OPENROUTER_API_KEY"}
        result = subprocess.run(
            ["node", str(ROOT / "scripts/quota_probe.mjs"), "openrouter"],
            env=env,
            capture_output=True,
            text=True,
            check=True,
        )
        probe = json.loads(result.stdout)
        self.assertEqual(probe["status"], "unknown")
        self.assertIn("do-not-spend-automatically", probe["actions"])

    def test_repeated_noop_writes_escalation_event(self):
        with tempfile.TemporaryDirectory() as directory:
            event_file = os.path.join(directory, "events.jsonl")
            result = subprocess.run(
                [sys.executable, str(ROOT / "scripts/agent_state.py")],
                input=json.dumps({
                    "status": "no-op", "retryCount": 1, "taskId": "t1",
                    "fromModel": "qwen", "toModel": "devstral",
                    "eventFile": event_file,
                }),
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertEqual(json.loads(result.stdout)["decision"], "fallback")
            with open(event_file, encoding="utf-8") as handle:
                event = json.loads(handle.readline())
            self.assertEqual(event["trigger"], "repeated-no-op")
            self.assertNotIn("content", event)
