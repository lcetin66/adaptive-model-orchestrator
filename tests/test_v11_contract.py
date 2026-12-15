# Copyright (c) 2026 LCetin
# SPDX-License-Identifier: MIT

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class V11ContractTests(unittest.TestCase):
    def test_handoff_requires_scope_and_relevant_files(self):
        text = (ROOT / "references/handoff-protocol.md").read_text(encoding="utf-8")
        for field in (
            "WRITE_SCOPE:",
            "RELEVANT_FILES:",
            "CHANGED_FILES:",
            "TEST_COMMAND:",
        ):
            self.assertIn(field, text)

    def test_credential_guidance_forbids_secret_leaks(self):
        text = (ROOT / "references/provider-credentials.md").read_text(encoding="utf-8")
        self.assertIn("Never put API keys", text)
        self.assertIn("prompt", text)
        self.assertIn("logs", text)

    def test_repository_has_no_literal_api_key(self):
        pattern = re.compile(r"sk-(?:or-v1-)?[A-Za-z0-9]{20,}")
        ignored = {".git"}
        for path in ROOT.rglob("*"):
            if not path.is_file() or ignored.intersection(path.parts):
                continue
            if path.suffix not in {".md", ".py", ".mjs", ".yaml", ".sh", ".json"}:
                continue
            self.assertIsNone(
                pattern.search(path.read_text(encoding="utf-8")), str(path)
            )

    def test_localized_docs_describe_v11(self):
        for name in (
            "README.md",
            "README.tr.md",
            "README.de.md",
            "SKILL.tr.md",
            "SKILL.de.md",
        ):
            text = (ROOT / name).read_text(encoding="utf-8")
            self.assertIn("1.1", text, name)


if __name__ == "__main__":
    unittest.main()
