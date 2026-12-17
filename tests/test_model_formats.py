# Copyright (c) 2026 LCetin
# SPDX-License-Identifier: MIT

import unittest
from pathlib import Path

from scripts.model_formats import available_formats, detect_format, parse_auto, parse_model_text
from scripts.provider_errors import ProviderToolCallError


class ModelFormatTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).parent / "fixtures" / "model_formats"

    def test_qwen_xml_read_file_is_normalized(self):
        result = parse_model_text((self.root / "qwen_tool_call_read_file.txt").read_text(), "qwen-xml")
        self.assertEqual(result.calls[0].name, "read_file")
        self.assertEqual(result.calls[0].arguments, {"path": "example.txt"})

    def test_qwen_xml_accepts_stringified_arguments(self):
        result = parse_model_text((self.root / "qwen_tool_call_apply_patch.txt").read_text(), "qwen")
        self.assertEqual(result.calls[0].name, "apply_patch")
        self.assertIn("+++ b/example.txt", result.calls[0].arguments["patch"])

    def test_json_text_profile_is_provider_neutral(self):
        result = parse_model_text('{"tool_calls":[{"id":"c1","function":{"name":"run_test","arguments":{}}}]}', "json-text")
        self.assertEqual(result.calls[0].call_id, "c1")
        self.assertEqual(result.calls[0].name, "run_test")

    def test_unknown_tool_is_rejected(self):
        with self.assertRaises(ProviderToolCallError):
            parse_model_text('<tool_call>{"name":"shell","arguments":{}}</tool_call>', "qwen-xml")

    def test_native_profile_does_not_execute_text(self):
        result = parse_model_text('{"name":"apply_patch","arguments":{}}', "native")
        self.assertEqual(result.calls, ())
        self.assertEqual(set(available_formats()), {"native", "json-text", "qwen-xml", "patch-text", "patch-json"})

    def test_auto_detects_plain_diff_as_apply_patch(self):
        result = parse_model_text("--- a/example.txt\n+++ b/example.txt\n@@ -1 +1 @@\n-before\n+after\n", "patch-text")
        self.assertEqual(result.calls[0].name, "apply_patch")
        self.assertEqual(detect_format(result.text), "patch-text")

    def test_auto_detects_qwen_and_json_patch_formats(self):
        self.assertEqual(detect_format('<tool_call>{"name":"read_file","arguments":{"path":"x"}}</tool_call>'), "qwen-xml")
        text = '{"patch":"--- a/x\\n+++ b/x\\n@@ -1 +1 @@\\n-a\\n+b\\n"}'
        self.assertEqual(detect_format(text), "patch-json")
        self.assertEqual(parse_auto(text).calls[0].name, "apply_patch")

    def test_auto_detects_patch_inside_json(self):
        result = parse_model_text('{"patch":"--- a/example.txt\\n+++ b/example.txt\\n@@ -1 +1 @@\\n-before\\n+after\\n"}', "patch-json")
        self.assertEqual(result.calls[0].arguments["patch"].splitlines()[0], "--- a/example.txt")

    def test_qwen_without_tool_block_is_not_silently_accepted(self):
        with self.assertRaises(ProviderToolCallError):
            parse_model_text("I cannot call tools for this request.", "qwen-xml")


if __name__ == "__main__":
    unittest.main()
