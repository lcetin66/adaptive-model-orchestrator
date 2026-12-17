# Copyright (c) 2026 LCetin
# SPDX-License-Identifier: MIT

import unittest

from scripts.model_capabilities import base_categories, select_model


class ModelCapabilityTests(unittest.TestCase):
    def test_embedding_models_are_not_coders(self):
        self.assertEqual(base_categories("mxbai-embed-large:latest"), ["embedding"])

    def test_coder_name_is_only_a_candidate_until_verified(self):
        self.assertEqual(base_categories("devstral-small-2:latest"), ["planning/review"])

    def test_verified_workspace_model_wins_coding_route(self):
        records = [
            {"model": "patch", "categories": ["patch-coder"], "patch_output": True, "verified": False},
            {"model": "workspace", "categories": ["workspace-coder", "patch-coder"], "patch_output": True, "verified": True},
        ]
        choice = select_model(records, "fix this code and run tests")
        self.assertEqual(choice["model"], "workspace")

    def test_embedding_task_routes_to_embedding_category(self):
        records = [{"model": "embed", "categories": ["embedding"], "verified": False}]
        self.assertEqual(select_model(records, "retrieve similar documents")["model"], "embed")


if __name__ == "__main__":
    unittest.main()
