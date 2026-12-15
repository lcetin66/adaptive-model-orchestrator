# Copyright (c) 2026 LCetin
# SPDX-License-Identifier: MIT

import tempfile
import unittest
from pathlib import Path

from scripts.local_agent_runner import Workspace, patch_paths, safe_path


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

    def test_patch_paths_reject_parent_traversal(self):
        with self.assertRaises(ValueError):
            patch_paths("--- a/../secret\n+++ b/allowed.txt\n@@\n+x")

    def test_patch_paths_extract_targets(self):
        patch = "--- a/old.txt\n+++ b/new.txt\n@@\n+value\n"
        self.assertEqual(patch_paths(patch), {"new.txt"})


if __name__ == "__main__":
    unittest.main()
