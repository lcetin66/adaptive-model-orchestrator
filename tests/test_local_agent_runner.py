# Copyright (c) 2026 LCetin
# SPDX-License-Identifier: MIT

import tempfile
import json
import subprocess
import unittest
from pathlib import Path

from scripts.local_agent_runner import Workspace, _record_usage, append_raw_output, chat_endpoint, compose_task, extract_text_patch, malformed_tool_call, model_limits, normalize_unified_diff, patch_paths, safe_path


class LocalAgentRunnerTests(unittest.TestCase):
    def test_workspace_path_cannot_escape_root(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaises(ValueError):
                safe_path(root, "../outside.txt")

    def test_write_file_requires_declared_scope(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            workspace = Workspace(root, {"allowed.txt"}, None)
            with self.assertRaises(ValueError):
                workspace.call("write_file", {"path": "other.txt", "content": "x"})
            workspace.call("write_file", {"path": "allowed.txt", "content": "x"})
            self.assertEqual((root / "allowed.txt").read_text(), "x")

    def test_read_file_supports_bounded_line_ranges(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "sample.txt").write_text("one\ntwo\nthree\n", encoding="utf-8")
            workspace = Workspace(root, set(), None)
            self.assertEqual(workspace.call("read_file", {"path": "sample.txt", "start_line": 2, "end_line": 3}), "2: two\n3: three")

    def test_patch_paths_reject_parent_traversal(self):
        with self.assertRaises(ValueError):
            patch_paths("--- a/../secret\n+++ b/allowed.txt\n@@\n+x")

    def test_patch_paths_extract_targets(self):
        patch = "--- a/old.txt\n+++ b/new.txt\n@@\n+value\n"
        self.assertEqual(patch_paths(patch), {"new.txt"})

    def test_context_is_explicitly_injected_into_task(self):
        with tempfile.TemporaryDirectory() as directory:
            context = Path(directory) / "context.md"
            context.write_text("AMO_PROJECT=adaptive-model-orchestrator", encoding="utf-8")
            task = compose_task("run the smoke test", [str(context)])
            self.assertIn("AMO_PROJECT=adaptive-model-orchestrator", task)
            self.assertIn("## Assigned task\nrun the smoke test", task)

    def test_text_patch_fallback_extracts_only_unified_diff(self):
        patch = "Here is the patch:\n```diff\n--- a/allowed.txt\n+++ b/allowed.txt\n@@\n-old\n+new\n```"
        self.assertIn("+++ b/allowed.txt", extract_text_patch(patch) or "")
        self.assertIsNone(extract_text_patch("Here is a plan without a patch."))

    def test_unified_diff_normalizer_removes_markdown_fence_and_prose(self):
        text = "I made the change:\n```diff\n--- a/allowed.txt\n+++ b/allowed.txt\n@@ -1 +1 @@\n-old\n+new\n```\n"
        normalized = normalize_unified_diff(text)
        self.assertEqual(normalized, "--- a/allowed.txt\n+++ b/allowed.txt\n@@ -1 +1 @@\n-old\n+new\n")

    def test_model_limits_adapt_to_coding_model(self):
        self.assertEqual(model_limits("devstral-small-2:latest", "workspace-agent"), (12288, 120.0))
        self.assertEqual(model_limits("qwen2.5-coder:3b", "proposal"), (6144, 45.0))

    def test_openai_chat_endpoint_does_not_duplicate_v1(self):
        self.assertEqual(chat_endpoint("http://127.0.0.1:1337/v1", "openai-compatible"), "http://127.0.0.1:1337/v1/chat/completions")
        self.assertEqual(chat_endpoint("http://127.0.0.1:1234", "openai-compatible"), "http://127.0.0.1:1234/v1/chat/completions")

    def test_json_like_tool_text_is_malformed(self):
        self.assertTrue(malformed_tool_call('{"name":"apply_patch","arguments":{"patch":"..."}}'))
        self.assertFalse(malformed_tool_call("I will edit the file with a normal explanation."))

    def test_composed_context_requires_tool_and_test(self):
        with tempfile.TemporaryDirectory() as directory:
            context = Path(directory) / "context.md"
            context.write_text("context", encoding="utf-8")
            task = compose_task("change one file", [str(context)])
            self.assertIn("prefer apply_patch", task)
            self.assertIn("run the configured test", task)

    def test_timeout_usage_report_is_written_with_unknown_usage(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "report.json"
            args = type("Args", (), {
                "report_file": str(path), "orchestrator_provider": "openai", "orchestrator_model": "primary",
                "protocol": "ollama", "model": "devstral", "role": "coding", "task_label": "timeout",
                "input_price_per_million": 0.0, "output_price_per_million": 0.0,
            })()
            _record_usage(args, {"inputTokens": None, "outputTokens": None, "totalTokens": None}, 0, [], "timeout", "socket timeout")
            report = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(report["agents"][0]["status"], "timeout")
            self.assertEqual(report["agents"][0]["error"], "socket timeout")
            self.assertIsNone(report["totals"]["estimatedCost"])

    def test_raw_output_capture_is_explicit(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "raw.jsonl"
            append_raw_output(str(path), "fixture-model", {"message": {"content": "raw"}})
            self.assertIn('"model": "fixture-model"', path.read_text())

    def test_apply_patch_is_idempotent_for_repeated_calls(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            (root / "fixture.txt").write_text("before\n", encoding="utf-8")
            subprocess.run(["git", "add", "fixture.txt"], cwd=root, check=True)
            subprocess.run(["git", "-c", "user.name=AMO", "-c", "user.email=amo@localhost", "commit", "-qm", "fixture"], cwd=root, check=True)
            workspace = Workspace(root, {"fixture.txt"}, None)
            patch = "--- a/fixture.txt\n+++ b/fixture.txt\n@@ -1 +1 @@\n-before\n+after\n"
            self.assertIn("applied patch", workspace.call("apply_patch", {"patch": patch}))
            self.assertIn("already", workspace.call("apply_patch", {"patch": patch}))

    def test_apply_patch_normalizes_fenced_patch_arguments(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            (root / "fixture.txt").write_text("before\n", encoding="utf-8")
            subprocess.run(["git", "add", "fixture.txt"], cwd=root, check=True)
            subprocess.run(["git", "-c", "user.name=AMO", "-c", "user.email=amo@localhost", "commit", "-qm", "fixture"], cwd=root, check=True)
            fenced = "```diff\n--- a/fixture.txt\n+++ b/fixture.txt\n@@ -1 +1 @@\n-before\n+after\n```"
            Workspace(root, {"fixture.txt"}, None).call("apply_patch", {"patch": fenced})
            self.assertEqual((root / "fixture.txt").read_text(), "after\n")

    def test_strict_workspace_requires_patch_before_test_and_write(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            workspace = Workspace(root, {"fixture.txt"}, ["true"], set(), require_patch=True)
            with self.assertRaises(ValueError):
                workspace.call("write_file", {"path": "fixture.txt", "content": "x"})
            with self.assertRaises(ValueError):
                workspace.call("run_test", {})


if __name__ == "__main__":
    unittest.main()
