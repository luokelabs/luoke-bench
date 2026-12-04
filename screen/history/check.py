#!/usr/bin/env python3
"""Checks the screen-history set: python3 -I screen/history/check.py

- sets/users.json: every shot has a page (pages/<id>.html), times are "YYYY-MM-DD HH:MM", in order, before "now";
  25–40 shots and 5–7 days per user; the page's own status bar / menu bar shows the shot's time.
- sets/history.jsonl: fields, unique ids, known users and types, at least 10 per type, evidence shots belong to the user.
- Answers come from the pages: every fact of a non-derived question (one of its | alternatives) is in the text of its
  evidence pages (tags stripped, compared with vision/vlm.py's norm); `old` values too. Derived answers (a date read off the
  screenshot time, "N 天前", a count or a sum) are not words on a page: they are printed for a person to check against `design`.
- Abstain questions have no evidence and no facts.
Standard library only.
"""
import html
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "vision"))
import vlm  # noqa: E402

TYPES = {"fact", "update", "time", "aggregate", "abstain"}
FIELDS = {"id", "user", "q", "type", "evidence", "design"}


def text_of(path):
    s = open(path, encoding="utf-8").read()
    s = re.sub(r"<style.*?</style>|<title>.*?</title>", " ", s, flags=re.S)
    s = re.sub(r"<br\s*/?>", "\n", s)
    return html.unescape(re.sub(r"<[^>]+>", " ", s))


def main():
    bad = []
    users = json.load(open(os.path.join(HERE, "sets", "users.json"), encoding="utf-8"))
    rows = [json.loads(l) for l in open(os.path.join(HERE, "sets", "history.jsonl"), encoding="utf-8") if l.strip()]
    texts, owner = {}, {}
    nshots = 0
    for u, info in users.items():
        times = [s["time"] for s in info["shots"]]
        if times != sorted(times):
            bad.append(f"{u}: shots out of order")
        days = sorted({t[:10] for t in times})
        if not 25 <= len(times) <= 40:
            bad.append(f"{u}: {len(times)} shots")
        if not 5 <= len(days) <= 7:
            bad.append(f"{u}: {len(days)} days")
        for s in info["shots"]:
            nshots += 1
            sid = s["image"][:-4]
            if not re.fullmatch(r"2026-11-\d\d \d\d:\d\d", s["time"]) or s["time"] >= info["now"]:
                bad.append(f"{sid}: time {s['time']}")
            p = os.path.join(HERE, "pages", sid + ".html")
            if not os.path.exists(p):
                bad.append(f"{sid}: no page")
                continue
            texts[sid] = text_of(p)
            owner[sid] = u
            hm = s["time"][11:16]
            if hm not in texts[sid]:
                bad.append(f"{sid}: status bar does not show {hm}")
    ids = set()
    count = {}
    derived = []
    for r in rows:
        miss = FIELDS - set(r)
        if miss:
            bad.append(f"{r.get('id')}: missing {sorted(miss)}")
            continue
        if r["id"] in ids:
            bad.append(f"{r['id']}: duplicate id")
        ids.add(r["id"])
        if r["user"] not in users or r["type"] not in TYPES:
            bad.append(f"{r['id']}: user/type")
            continue
        count[r["type"]] = count.get(r["type"], 0) + 1
        for e in r["evidence"]:
            if owner.get(e) != r["user"]:
                bad.append(f"{r['id']}: evidence {e} is not {r['user']}'s")
        if r["type"] == "abstain":
            if r["evidence"] or r.get("facts"):
                bad.append(f"{r['id']}: abstain with evidence/facts")
            continue
        if not r.get("facts") or not r["evidence"]:
            bad.append(f"{r['id']}: no facts/evidence")
            continue
        ev = "\n".join(texts.get(e, "") for e in r["evidence"])
        if r.get("derived"):
            derived.append(f"  {r['id']}  {r['q']}  →  {' / '.join(f.split('|')[0] for f in r['facts'])}   （{r['design']}）")
        else:
            for f in r["facts"]:
                if not vlm.has(ev, f):
                    bad.append(f"{r['id']}: fact {f!r} not on {r['evidence']}")
        for f in r.get("old", []):
            if not vlm.has(ev, f):
                bad.append(f"{r['id']}: old value {f!r} not on {r['evidence']}")
        hist = "\n".join(t for k, t in texts.items() if owner[k] == r["user"])
        for f in r.get("never", []):
            if not vlm.has(hist, f):
                bad.append(f"{r['id']}: never-value {f!r} is not in the history (no point)")
    for t in sorted(TYPES):
        if count.get(t, 0) < 10:
            bad.append(f"type {t}: only {count.get(t, 0)}")
    print(f"{len(users)} 个用户，{nshots} 张截图，{len(rows)} 题：" + "、".join(f"{t} {count.get(t, 0)}" for t in ["fact", "update", "time", "aggregate", "abstain"]))
    print(f"推算出来的答案（不是页面上的原字，人核）{len(derived)} 题：")
    print("\n".join(derived))
    if bad:
        print(f"{len(bad)} 处不对：")
        print("\n".join("  " + b for b in bad))
        return 1
    print("check OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
