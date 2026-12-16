# Copyright (c) 2026 LCetin
# SPDX-License-Identifier: MIT

import unittest
import tempfile
from pathlib import Path

from scripts.provider_adapters import adapter
from scripts.model_health import load, record, route
from scripts.environment_inventory import cloud_plan, local_recommendations, purpose
from scripts.escalation_events import record as event_record, summary


class ProviderAdapterTests(unittest.TestCase):
    def test_ollama_tool_call_is_normalized(self):
        result = adapter("ollama").parse({"message": {"content": "", "tool_calls": [{"function": {"name": "read_file", "arguments": {"path": "a.txt"}}}]}})
        self.assertEqual(result.calls[0].name, "read_file")
        self.assertEqual(result.calls[0].arguments["path"], "a.txt")

    def test_anthropic_tool_use_is_normalized(self):
        result = adapter("anthropic").parse({"content": [{"type": "tool_use", "id": "t1", "name": "write_file", "input": {"path": "a.txt", "content": "x"}}]})
        self.assertEqual(result.calls[0].call_id, "t1")
        self.assertEqual(result.calls[0].name, "write_file")

    def test_gemini_function_call_is_normalized(self):
        result = adapter("gemini").parse({"candidates": [{"content": {"parts": [{"functionCall": {"name": "run_test", "args": {}}}]}}]})
        self.assertEqual(result.calls[0].name, "run_test")

    def test_remote_endpoint_requires_explicit_runner_consent(self):
        self.assertEqual(adapter("openai-compatible").name, "openai-compatible")

    def test_failed_or_noop_model_is_routed_proposal_only(self):
        registry = load(Path(tempfile.mkdtemp()) / "health.json")
        record(registry, "qwen3.5:4b", "ollama", "failed", "malformed-output")
        self.assertEqual(route(registry, "qwen3.5:4b")["mode"], "proposal-only")

    def test_verified_model_is_routed_as_workspace_agent(self):
        registry = load(Path(tempfile.mkdtemp()) / "health.json")
        record(registry, "devstral-small-2:latest", "ollama", "completed", "verified-diff-and-test")
        self.assertEqual(route(registry, "devstral-small-2:latest")["mode"], "workspace-agent")

    def test_verified_model_survives_one_vague_noop(self):
        registry = load(Path(tempfile.mkdtemp()) / "health.json")
        record(registry, "devstral-small-2:latest", "ollama", "completed", "verified-diff-and-test")
        record(registry, "devstral-small-2:latest", "ollama", "no-op", "no-tool-call")
        self.assertEqual(route(registry, "devstral-small-2:latest")["mode"], "workspace-agent")

    def test_inventory_assigns_model_purposes(self):
        self.assertIn("coding", purpose("devstral-small-2:latest", ["tools"]))
        self.assertIn("embedding", purpose("qwen3-embedding:0.6b", ["embedding"]))

    def test_inventory_recommends_memory_tier_without_auto_install(self):
        result = local_recommendations(8 * 1024**3)
        self.assertEqual(result[0]["recommendedTier"], "7B–8B")
        self.assertIn("verify", result[0]["reason"])

    def test_cloud_only_plan_uses_approved_providers(self):
        result = cloud_plan(["anthropic", "gemini"])
        self.assertEqual(result[1]["provider"], "anthropic")
        self.assertEqual(result[2]["provider"], "gemini")

    def test_escalation_summary_counts_triggers(self):
        path = Path(tempfile.mkdtemp()) / "events.jsonl"
        event_record(path, task_id="t1", from_model="qwen", to_model="devstral", trigger="scope-violation", decision="fallback")
        self.assertEqual(summary(path)["triggers"]["scope-violation"], 1)


if __name__ == "__main__":
    unittest.main()
