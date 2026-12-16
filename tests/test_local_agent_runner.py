# Copyright (c) 2026 LCetin
# SPDX-License-Identifier: MIT

import tempfile
import unittest
from pathlib import Path

from scripts.local_agent_runner import Workspace, compose_task, patch_paths, safe_path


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


if __name__ == "__main__":
    unittest.main()
