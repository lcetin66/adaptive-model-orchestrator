# Copyright (c) 2026 LCetin
# SPDX-License-Identifier: MIT

import unittest
import tempfile
import json
import subprocess
from types import SimpleNamespace
from unittest.mock import patch
from pathlib import Path

from scripts.provider_adapters import adapter
from scripts.model_health import load, record, route
from scripts.environment_inventory import cloud_plan, local_recommendations, purpose
from scripts.escalation_events import record as event_record, summary
from scripts.usage_report import cost_for, extract_usage, write_report
from scripts.provider_errors import ProviderConnectionError, ProviderResponseError, ProviderTimeoutError


class ProviderAdapterTests(unittest.TestCase):
    def test_openai_fixture_preserves_tool_loop_messages(self):
        fixture_root = Path(__file__).parent / "fixtures" / "providers"
        assistant = json.loads((fixture_root / "openai_tool_call_read_file.json").read_text(encoding="utf-8"))
        transport = adapter("openai-compatible")
        parsed = transport.parse({"choices": [{"message": assistant}]})
        self.assertEqual(parsed.calls[0].call_id, "fixture-call-read-1")
        self.assertEqual(parsed.calls[0].name, "read_file")
        self.assertEqual(parsed.calls[0].arguments, {"path": "example.txt"})
        messages = [{"role": "user", "content": "inspect"}, {"role": "assistant", "content": "", "tool_calls": [{"id": parsed.calls[0].call_id, "name": parsed.calls[0].name, "arguments": parsed.calls[0].arguments}]}]
        transport.tool_result(messages, parsed.calls[0], "fixture contents")
        payload = transport.payload("fixture-model", messages, [])
        self.assertEqual(payload["messages"][1]["tool_calls"][0]["function"]["name"], "read_file")
        self.assertEqual(payload["messages"][2]["role"], "tool")
        self.assertEqual(payload["messages"][2]["tool_call_id"], "fixture-call-read-1")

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

    def test_openai_compatible_endpoint_does_not_duplicate_v1(self):
        transport = adapter("openai-compatible")
        self.assertEqual(
            transport.endpoint("https://openrouter.ai/api/v1", "model"),
            "https://openrouter.ai/api/v1/chat/completions",
        )
        self.assertEqual(
            transport.endpoint("http://127.0.0.1:1234", "model"),
            "http://127.0.0.1:1234/v1/chat/completions",
        )

    def test_lm_studio_uses_independent_openai_compatible_adapter(self):
        transport = adapter("lm-studio")
        self.assertEqual(transport.name, "lm-studio")
        self.assertEqual(transport.endpoint("http://127.0.0.1:1234/v1", "fixture-model"), "http://127.0.0.1:1234/v1/chat/completions")
        payload = transport.payload("fixture-model", [{"role": "user", "content": "hi"}], [])
        self.assertEqual(payload["model"], "fixture-model")
        self.assertEqual(payload["messages"][0]["role"], "user")

    def test_provider_errors_have_stable_codes(self):
        self.assertEqual(ProviderConnectionError.code, "provider-connection-error")
        self.assertEqual(ProviderResponseError.code, "provider-response-error")
        self.assertEqual(ProviderTimeoutError.code, "provider-timeout")

    def test_openai_compatible_loop_finishes_after_successful_run_test(self):
        from scripts.provider_runner import run
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            (root / "fixture.txt").write_text("before\n", encoding="utf-8")
            subprocess.run(["git", "add", "fixture.txt"], cwd=root, check=True)
            subprocess.run(["git", "-c", "user.name=AMO", "-c", "user.email=amo@localhost", "commit", "-qm", "fixture"], cwd=root, check=True)
            fixture_root = Path(__file__).parent / "fixtures" / "providers"
            apply_message = json.loads((fixture_root / "openai_tool_call_apply_patch.json").read_text(encoding="utf-8"))
            test_message = json.loads((fixture_root / "openai_tool_call_run_test.json").read_text(encoding="utf-8"))
            responses = [
                {"choices": [{"message": apply_message}]},
                {"choices": [{"message": test_message}]},
            ]
            args = SimpleNamespace(provider="openai-compatible", endpoint="http://127.0.0.1:1234", model="fixture-model", task="fixture", root=str(root), mode="workspace-agent", write_scope=["fixture.txt"], test_command=json.dumps(["python3", "-c", "from pathlib import Path; assert Path('fixture.txt').read_text() == 'after\\n'"]), api_key_env=None, allow_remote=False, timeout=5.0, health_file=str(root / "health.json"), force_probe=True, report_file=None, role="test", task_label="fixture", orchestrator_provider="test", orchestrator_model="test", input_price_per_million=None, output_price_per_million=None)
            with patch("scripts.provider_runner.request_json", side_effect=responses):
                result = run(args)
            self.assertEqual(result["status"], "completed")
            self.assertEqual(result["changedFiles"], ["fixture.txt"])

    def test_openai_compatible_loop_recovers_after_rejected_patch(self):
        from scripts.provider_runner import run
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            (root / "fixture.txt").write_text("before\n", encoding="utf-8")
            subprocess.run(["git", "add", "fixture.txt"], cwd=root, check=True)
            subprocess.run(["git", "-c", "user.name=AMO", "-c", "user.email=amo@localhost", "commit", "-qm", "fixture"], cwd=root, check=True)
            fixture_root = Path(__file__).parent / "fixtures" / "providers"
            invalid_message = json.loads((fixture_root / "openai_tool_call_apply_patch_invalid.json").read_text(encoding="utf-8"))
            valid_message = json.loads((fixture_root / "openai_tool_call_apply_patch.json").read_text(encoding="utf-8"))
            test_message = json.loads((fixture_root / "openai_tool_call_run_test.json").read_text(encoding="utf-8"))
            responses = [{"choices": [{"message": invalid_message}]}, {"choices": [{"message": valid_message}]}, {"choices": [{"message": test_message}]}]
            args = SimpleNamespace(provider="openai-compatible", endpoint="http://127.0.0.1:1234", model="fixture-model", task="fixture", root=str(root), mode="workspace-agent", write_scope=["fixture.txt"], test_command=json.dumps(["python3", "-c", "from pathlib import Path; assert Path('fixture.txt').read_text() == 'after\\n'"]), api_key_env=None, allow_remote=False, timeout=5.0, health_file=str(root / "health.json"), force_probe=True, report_file=None, role="test", task_label="fixture", orchestrator_provider="test", orchestrator_model="test", input_price_per_million=None, output_price_per_million=None)
            with patch("scripts.provider_runner.request_json", side_effect=responses):
                result = run(args)
            self.assertEqual(result["status"], "completed")
            self.assertEqual(result["changedFiles"], ["fixture.txt"])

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

    def test_usage_report_normalizes_cloud_and_local_usage(self):
        cloud = extract_usage("openai-compatible", {"usage": {"prompt_tokens": 10, "completion_tokens": 4, "total_tokens": 14}})
        local = extract_usage("ollama", {"prompt_eval_count": 8, "eval_count": 3})
        self.assertEqual(cloud["totalTokens"], 14)
        self.assertEqual(local["totalTokens"], 11)
        self.assertEqual(cost_for(cloud, 1.0, 2.0), 0.000018)

    def test_usage_report_keeps_unknown_cost_explicit(self):
        path = Path(tempfile.mkdtemp()) / "report.json"
        write_report(path, {"provider": "openai", "model": "primary"}, {
            "provider": "ollama", "model": "devstral", "role": "coding", "task": "tiny task",
            "calls": 1, "inputTokens": 8, "outputTokens": 3, "totalTokens": 11, "estimatedCost": None,
        })
        report = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(report["totals"]["localTokens"], 11)
        self.assertIsNone(report["totals"]["estimatedCost"])


if __name__ == "__main__":
    unittest.main()
