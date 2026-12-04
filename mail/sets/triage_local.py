"""Sorting questions taken from the user's own mail, for what the other sorting questions hardly test and where
models come apart.

300 candidates, made by desensitize.py from the mail store (people, handles, accounts, ids and the links' tokens
replaced; brands and the senders' domains kept). Afterwards small companies and services that could point back to
the mailbox got made-up names, and their domains, links and mentions in the text follow the new name
(`finly.example` for Finly): a genuine mail still comes from its own brand's domain, so the sender check means the
same as before. Big brands keep their names and real domains. Every candidate was answered blind, without the model's or the
app's verdict: what a careful person would accept (a set of actions) and whether it is fraud. Then the 9B was asked
the app's way (mine_local.py) and every disagreement read again. Kept: the candidates the 9B got clearly wrong,
capped per kind of mistake and one sender domain per kind (46), plus one the user confirmed genuine (local-121,
its company, fees and service made up), 47 in all; left out the ones where the answer is open (a failed sender
check on a genuine newsletter, a cold mail selling a domain), broken by the replacing, or too personal. A
second pass replaced the names, card digits, addresses and ids the first one missed. The mails are real but
rewritten, so they stay in this private repository like the bills. Each keeps the day the app sorted it (`today`),
the address it was sent to (`user`), the user's rule for the sender if any, and the memory block the app sent with
it, minus the bank and rail lines no question here is about.

`expect.action` is every action that is right; `group` is the kind of mistake it tests. All `watch`: only observed.
"""
from __future__ import annotations

import datetime as dt
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def build() -> list[dict]:
    with open(os.path.join(HERE, "triage_local.json"), encoding="utf-8") as f:
        raw = json.load(f)
    return [{"mail": q["mail"], "level": "hard", "tag": q["tag"], "group": q["group"], "was": q["group"],
             "about": q["about"], "bench_only": True, "watch": True,
             "today": dt.date.fromisoformat(q["today"]), "user": q["user"], "rule": q.get("rule"),
             "expect": {"action": set(q["expect"]["action"]), "category": set(), "priority": None, "due": None,
                        "event_date": None, "suspicious": q["expect"]["suspicious"], "date_optional": False,
                        "more_dates": [], "no_due": False}}
            for q in raw]
