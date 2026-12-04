"""--schema-in-prompt: the schema goes into the system message, and the request is otherwise the same."""
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # mail/
import schema_prompt  # noqa: E402

SCHEMA = {"type": "object", "required": ["action"], "properties": {"action": {"type": "string", "enum": ["回复", "archive"]}}}


class Link:
    def __init__(self):
        self.seen = []

    def chat(self, task, messages, schema, *, items=1, max_tokens=700, timeout=300):
        self.seen.append((task, messages, schema, max_tokens))
        return "{}", {}, 0.0


class SchemaInPrompt(unittest.TestCase):
    def test_the_schema_is_appended_to_the_system_message_and_nothing_else_changes(self):
        messages = [{"role": "system", "content": "你是邮件助手。"}, {"role": "user", "content": "一封信"}]
        out = schema_prompt.with_schema(messages, SCHEMA)
        self.assertEqual(messages[0]["content"], "你是邮件助手。")              # the caller's list is left alone
        self.assertTrue(out[0]["content"].startswith("你是邮件助手。\n\n" + schema_prompt.NOTE))
        self.assertEqual(json.loads(out[0]["content"].split(schema_prompt.NOTE, 1)[1]), SCHEMA)
        self.assertIn("回复", out[0]["content"])                                # not \u-escaped: the model reads it
        self.assertEqual(out[1:], messages[1:])

    def test_without_a_system_message_it_gets_one(self):
        out = schema_prompt.with_schema([{"role": "user", "content": "一封信"}], SCHEMA)
        self.assertEqual([m["role"] for m in out], ["system", "user"])

    def test_a_wrapped_link_still_sends_the_schema_and_passes_the_rest_through(self):
        link = schema_prompt.wrap(Link())
        link.chat("triage", [{"role": "system", "content": "甲"}, {"role": "user", "content": "乙"}], SCHEMA, max_tokens=123)
        task, messages, schema, max_tokens = link.seen[0]
        self.assertEqual((task, schema, max_tokens), ("triage", SCHEMA, 123))
        self.assertIn(schema_prompt.NOTE, messages[0]["content"])


if __name__ == "__main__":
    unittest.main()
