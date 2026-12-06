#!/usr/bin/env python3
"""How well a local model reads bills.

  python3 mail/bills/run_bills.py --base-url http://127.0.0.1:8000/v1 --model Qwen3.5-9B-4bit [--api-key KEY] [--label NAME]
                             [--dataset mail/bills/dataset | --gold FILE --per-kind 5] [--max-chars 6000]

--dataset (the default): the questions in mail/bills/dataset -- anonymized bill mails as received (.eml), each with
its answer (.answer.json). --gold: the bills of this machine's own mailboxes that mail/bills/bills_gold.py read.

Each bill goes to the model as luoke_mail/bill_extract.py asks it (copy the numbers, never work them out), and what
comes back is scored:
  right              read right and taken (it passes the checks the parsers' readings pass)
  right_but_refused  read right, not taken: no sum on the bill to check it by
  caught             read wrong, and the checks refused it
  unusable           the reply is not JSON in the asked shape
  checked_but_wrong  read wrong and taken -- must be 0 before a model may read any bill for the user
  not_run            longer than --max-chars (a statement of 200 purchases): for bigger models
A bill whose own sums do not add up (verdict "refuse") is right only when the model's reading is refused too.
Results -> mail/results/bills/<label>.json -- the scores and which fields went wrong, never a bill's text or amounts.
Stdlib only, Python 3.9.
"""
from __future__ import annotations

import argparse
import email
import email.policy
import glob
import json
import os
import platform
import random
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
BENCH = os.path.dirname(HERE)  # mail/
sys.path.insert(0, BENCH)
import mailrepo  # noqa: E402
import sampling  # noqa: E402

ROOT = mailrepo.setup()  # the luoke-mail checkout under test (bills.py, bill_extract.py: branch bench-real-mail)

from luoke_mail import __version__, bill_extract, bills, config, engines  # noqa: E402

CENT = 0.005


def near(a, b) -> bool:
    if a is None or b is None:
        return a is None and b is None
    return abs(float(a) - float(b)) < CENT


def wrong_fields(kind: str, got: dict, want: dict) -> list[str]:
    """What the model got wrong, by name -- the scores need no amounts."""
    out = []
    if want.get("period") is not None and got.get("period") != want["period"]:   # null: the text prints no month
        out.append("period")
    if kind == "phone_bill":
        for k in ("spend", "total"):
            if not near(got.get(k), want.get(k)):
                out.append(k)
        ga, wa = got.get("account") or {}, want.get("account") or {}
        out += [f"account.{k}" for k in ("last", "income", "spending", "arrears", "balance") if not near(ga.get(k), wa.get(k))]
        if len(got.get("items") or []) != len(want.get("items") or []):
            out.append("items.count")
        if not near(sum(t["amount"] for t in got.get("topups") or []), sum(t["amount"] for t in want.get("topups") or [])):
            out.append("topups.sum")
        return out
    for k in ("due", "balance", "minimum"):
        if want.get(k) is not None and (got.get(k) != want.get(k) if k == "due" else not near(got.get(k), want.get(k))):
            out.append(k)
    wt = [t for t in want.get("transactions") or [] if t.get("kind") != "instalment_whole" and t.get("currency") == "CNY"]
    gt = [t for t in got.get("transactions") or [] if t.get("currency", "CNY") == "CNY" and t.get("kind") != "instalment_whole"]
    wf = sorted((t["currency"], round(abs(t.get("listed", t["amount"])), 2)) for t in want.get("transactions") or [] if t.get("currency") != "CNY")
    gf = sorted((t.get("currency"), round(abs(t["amount"]), 2)) for t in got.get("transactions") or [] if t.get("currency", "CNY") != "CNY")
    if wf != gf:
        out.append("transactions.foreign")
    if wt or gt:
        if len(gt) != len(wt):
            out.append("transactions.count")
        if not near(round(sum(t["amount"] for t in gt if t["amount"] > 0), 2), round(sum(t["amount"] for t in wt if t["amount"] > 0), 2)):
            out.append("transactions.spent")
        if not near(round(sum(t["amount"] for t in gt if t["amount"] < 0), 2), round(sum(t["amount"] for t in wt if t["amount"] < 0), 2)):
            out.append("transactions.back")
    return out


_TYPE = {"消费": "spend", "还款或退款": "credit", "分期原价，不计入": "instalment_whole"}


def dataset(folder: str) -> list[dict]:
    """The questions of mail/bills/dataset, in the shape --gold has: the bill's text and the answer as a record."""
    out = []
    for q in sorted(glob.glob(os.path.join(folder, "*.eml"))):
        ans = json.load(open(q[:-4] + ".answer.json"))
        msg = email.message_from_bytes(open(q, "rb").read(), policy=email.policy.default)
        html = next((p.get_content() for p in msg.walk() if p.get_content_type() == "text/html"), "")
        want = dict(ans["expected"])
        if "transactions" in want:
            want["transactions"] = [dict(t, kind=_TYPE[t["type"]], listed=t.get("printed", t["amount"]))
                                    for t in want["transactions"]]
        out.append({"question": os.path.basename(q), "tests": ans.get("tests"), "issuer": ans["issuer"], "kind": ans["kind"],
                    "verdict": ans["verdict"], "text": bills.bill_text(html), "record": want})
    return out


def machine() -> str:
    """What the model ran on: the model of Mac, chip and memory (macOS), else the platform."""
    try:
        hw, chip, mem = (subprocess.run(["sysctl", "-n", k], capture_output=True, text=True, timeout=5).stdout.strip()
                         for k in ("hw.model", "machdep.cpu.brand_string", "hw.memsize"))
        return f"{hw}, {chip}, {int(mem) // 2 ** 30} GB, {platform.platform()}"
    except (OSError, ValueError, subprocess.SubprocessError):
        return platform.platform()


def score(kind: str, verdict: str, rec: dict, want: dict) -> tuple[str, list[str]]:
    usable = not any(p.startswith(("模型的回答用不了", "engine:")) for p in rec["problems"])
    if not usable:
        return "unusable", ["unusable"]
    checked = not rec["problems"]
    if verdict == "refuse":                # the bill's own sums do not add up: taking any reading of it is wrong
        return ("checked_but_wrong", ["taken"]) if checked else ("right", [])
    wrong = wrong_fields(kind, rec, want)
    if not wrong:
        return ("right" if checked else "right_but_refused"), []
    return ("checked_but_wrong" if checked else "caught"), wrong


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--api-key", default=os.environ.get("LUOKE_API_KEY"))
    ap.add_argument("--dataset", default=os.path.join(HERE, "dataset"))
    ap.add_argument("--gold", help="this machine's own bills (mail/bills/bills_gold.py) instead of the dataset")
    ap.add_argument("--per-kind", type=int, default=5, help="--gold: bills per issuer and kind")
    ap.add_argument("--max-chars", type=int, default=6000, help="longer bills are not_run (a statement of 200 purchases)")
    ap.add_argument("--max-tokens", type=int, default=4000)
    ap.add_argument("--label", default=None)
    ap.add_argument("--out", default=os.path.join(BENCH, "results", "bills"), help="where the result goes")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--sample", type=int, default=None, help="N bills of the dataset, drawn with --sample-seed, the same for every run")
    ap.add_argument("--sample-seed", type=int, default=1203)
    ap.add_argument("--only", default="", help="issuer kind pairs, e.g. '招商银行 card_notice,浦发银行 card_summary'")
    a = ap.parse_args()

    if a.gold:
        gold = [json.loads(ln) for ln in open(a.gold)]
        random.Random(a.seed).shuffle(gold)
        picked, seen = [], {}
        for g in gold:
            key = (g["issuer"], g["kind"])
            if a.only and f"{key[0]} {key[1]}" not in a.only.split(","):
                continue
            if len(g["text"]) <= a.max_chars and seen.get(key, 0) < a.per_kind:
                seen[key] = seen.get(key, 0) + 1
                picked.append(dict(g, verdict="read"))
    else:
        picked = [g for g in dataset(a.dataset) if not a.only or f"{g['issuer']} {g['kind']}" in a.only.split(",")]

    if a.sample:
        picked = sampling.pick(picked, a.sample, a.sample_seed)

    def chat(msgs, schema):
        content, usage, secs = engines.chat_json(a.base_url, a.model, msgs, schema, a.api_key,
                                                 max_tokens=a.max_tokens, timeout=1800)
        return content

    rows = []
    for n, g in enumerate(picked, 1):
        row = {"question": g.get("question"), "tests": g.get("tests"), "issuer": g["issuer"], "kind": g["kind"],
               "verdict": g["verdict"], "chars": len(g["text"])}
        if len(g["text"]) > a.max_chars:
            row.update(status="not_run", wrong=[], problems=[])
        else:
            t0 = time.time()
            try:
                rec = bill_extract.extract(chat, g["kind"], g["text"])
            except Exception as ex:  # noqa: BLE001 -- an engine error is a failed item, not a failed run
                rec = {"problems": [f"engine: {type(ex).__name__}: {str(ex)[:120]}"]}
            status, wrong = score(g["kind"], g["verdict"], rec, g["record"])
            row.update(secs=round(time.time() - t0, 1), status=status, wrong=wrong,
                       problems=[re.sub(r"-?\d[\d,]*(?:\.\d+)?", "…", p)[:60] for p in rec["problems"]])   # no amounts
        rows.append({k: v for k, v in row.items() if v is not None})
        print(f"{n}/{len(picked)} {g.get('question') or g['issuer'] + ' ' + g['kind']} {row.get('secs', '-')}s "
              f"{row['status']} {row['wrong'][:4]}", flush=True)

    statuses = ("right", "right_but_refused", "caught", "unusable", "checked_but_wrong", "not_run")
    count = {s: sum(r["status"] == s for r in rows) for s in statuses}
    by = {}
    for r in rows:
        by.setdefault(f"{r['issuer']} {r['kind']}", {s: 0 for s in statuses})[r["status"]] += 1
    out = {"model": a.model, "base_url": a.base_url, "app": __version__, "machine": machine(),
           "date": time.strftime("%Y-%m-%d %H:%M"), "questions": "--gold" if a.gold else os.path.relpath(a.dataset, BENCH),
           "sample": a.sample, "sample_seed": a.sample_seed if a.sample else None, "max_chars": a.max_chars, "max_tokens": a.max_tokens, "score": count, "by_kind": by, "results": rows}
    label = a.label or a.model.replace("/", "_")
    path = os.path.join(a.out, f"{label}.json")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(out, open(path, "w"), ensure_ascii=False, indent=1)
    print(json.dumps(count, ensure_ascii=False))
    print("->", path)


if __name__ == "__main__":
    main()
