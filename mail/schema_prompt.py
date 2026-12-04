"""The JSON Schema written into the prompt as well (run_triage.py --schema-in-prompt).

Some engines put the text of `response_format`'s schema into the prompt themselves; others only constrain what the
model may write. The same model then reads different prompts, and their scores are not one comparison. With this the
engines of the second kind get the schema in the prompt too. Do not use it with an engine that adds it itself: the
model would read it twice.
"""
from __future__ import annotations

import json

NOTE = "输出必须是一个符合下面这份 JSON Schema 的 JSON 对象：\n"


def with_schema(messages: list[dict], schema: dict) -> list[dict]:
    """The same messages with the schema at the end of the system message (a system message of its own when there is none)."""
    text = NOTE + json.dumps(schema, ensure_ascii=False, separators=(",", ":"))
    out = [dict(m) for m in messages]
    for m in out:
        if m.get("role") == "system":
            m["content"] = f"{m['content']}\n\n{text}"
            return out
    return [{"role": "system", "content": text}] + out


def wrap(link):
    """`link` (luoke_mail.engines.Link), every request of which carries its schema in the prompt."""
    chat = link.chat

    def chat_with_schema(task, messages, schema, **kw):
        return chat(task, with_schema(messages, schema), schema, **kw)

    link.chat = chat_with_schema
    return link
