# Copyright (c) 2026 LCetin
# SPDX-License-Identifier: MIT

import unittest

from scripts.context_budget import render


class ContextBudgetTests(unittest.TestCase):
    def test_empty_fields_are_omitted(self):
        result = render({"goal": "fix router", "tests": [], "completed": ""})
        self.assertIn("GOAL:", result)
        self.assertNotIn("TESTS:", result)

    def test_constraints_and_risks_are_preserved(self):
        result = render(
            {
                "goal": "fix router",
                "constraints": ["do not push"],
                "decisions": ["local first"],
                "risks": ["credential leakage"],
                "nextStep": "run tests",
            }
        )
        for value in ("do not push", "local first", "credential leakage", "run tests"):
            self.assertIn(value, result)

    def test_history_is_filtered_by_relevance(self):
        result = render(
            {
                "goal": "router patch",
                "history": ["router patch failed", "unrelated holiday planning"],
            }
        )
        self.assertIn("router patch failed", result)
        self.assertNotIn("holiday planning", result)

    def test_budget_removes_optional_sections_first(self):
        result = render(
            {
                "goal": "router patch",
                "constraints": ["do not push"],
                "risks": ["credential leakage"],
                "nextStep": "run tests",
                "completed": ["x" * 500],
                "tests": ["y" * 500],
                "history": ["router " + ("z" * 500)],
            },
            max_chars=180,
        )
        self.assertLessEqual(len(result), 180)
        self.assertIn("GOAL:", result)


if __name__ == "__main__":
    unittest.main()
