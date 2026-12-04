#!/usr/bin/env python3
"""Checks the after-meeting questions in sets/qa.jsonl against the transcripts.

    python3 -I meeting/qa/check.py [file.jsonl …]        # default sets/qa.jsonl
    python3 -I meeting/qa/check.py --show <题 id>         # print the transcript lines around the question's where

For every question:
- fields: id (unique), meeting (an id of meeting/summary/sets), q, type, where, design; answers for the short
  types, facts (text + must) for gist; no 说话人N anywhere in what the model or the grader sees.
- where: mm:ss for AliMeeting, #n (turn / line number) for VCSum and our own meetings, same as the summary facts; inside
  the transcript.
- num / who / final: one of the answers (or the question's `quote`, the transcript's own words where the answer comes
  from) is in the transcript near where (±30 s, or ±2 turns). Numbers and names are looked up as written there.
- gist: every must keyword (A|B: either) of every fact is near where.
- absent: answers is ["会上没说到"]; none of `absent_check` (A|B: each) is anywhere in the transcript.
Then counts by type and set. Needs the AliMeeting TextGrids and VCSum in the cache (meeting/README.md). Standard library.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MEETING = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(MEETING, "summary"))
import transcripts  # noqa: E402
import vcsum  # noqa: E402

SETS = tuple(n for n in ("alimeeting_test", "alimeeting_eval", "own", "vcsum_test")   # vcsum_test: private copy only
             if os.path.exists(os.path.join(MEETING, "summary", "sets", n + ".jsonl")))
TYPES = ("num", "who", "final", "absent", "gist")
ABSENT = "会上没说到"
WHERE = re.compile(r"\d\d:\d\d(–\d\d:\d\d)?(、\d\d:\d\d(–\d\d:\d\d)?)*$")
WHERE_TURN = re.compile(r"#\d+(–#\d+)?(、#\d+(–#\d+)?)*$")
PAD_S, PAD_TURN = 30, 2


def meetings():
    out = {}
    for name in SETS:
        for line in open(os.path.join(MEETING, "summary", "sets", name + ".jsonl"), encoding="utf-8"):
            row = json.loads(line)
            row["_set"] = name
            out[row["id"]] = row
    return out


_lines = {}


def lines(row):
    """[(key, text)]: key is seconds for AliMeeting, the turn / line number otherwise."""
    mid = row["id"]
    if mid not in _lines:
        if mid.startswith("vcsum_"):
            text = vcsum.transcript(mid[len("vcsum_"):])
            _lines[mid] = list(enumerate(text.rstrip("\n").split("\n")))
        elif row.get("transcript"):
            _lines[mid] = list(enumerate(row["transcript"].split("\n")))
        else:
            for d in transcripts.GRIDS:
                p = os.path.join(d, mid + ".TextGrid")
                if os.path.exists(p):
                    break
            else:
                raise SystemExit(f"找不到 {mid} 的 TextGrid：先下载、解开 AliMeeting（meeting/README.md）")
            out = []
            for ln in transcripts.render(transcripts.turns(p), True).rstrip("\n").split("\n"):
                m = re.match(r"\[(\d\d):(\d\d)\] (.*)", ln)
                out.append((int(m.group(1)) * 60 + int(m.group(2)), m.group(3)))
            _lines[mid] = out
    return _lines[mid]


def spans(where, timed):
    out = []
    for part in where.split("、"):
        ends = part.split("–")
        if timed:
            v = [int(x[:2]) * 60 + int(x[3:]) for x in ends]
        else:
            v = [int(x[1:]) for x in ends]
        out.append((v[0], v[-1]))
    return out


def window(row, where):
    timed = not (row["id"].startswith("vcsum_") or row.get("transcript"))
    pad = PAD_S if timed else PAD_TURN
    got = []
    for lo, hi in spans(where, timed):
        got += [t for k, t in lines(row) if lo - pad <= k <= hi + pad]
    return "\n".join(got)


def flat(s):
    return re.sub(r"\s+", "", str(s)).lower()


def found(text, spec):
    t = flat(text)
    return any(flat(a) and flat(a) in t for a in str(spec).split("|"))


def check(qs, refs):
    errs, quote_only = [], []
    seen = set()
    for q in qs:
        qid = q.get("id", "?")
        def bad(msg):
            errs.append(f"{qid}: {msg}")
        for key in ("id", "meeting", "q", "type", "where", "design"):
            if key not in q:
                bad("缺 " + key)
        if qid in seen:
            bad("id 重复")
        seen.add(qid)
        row = refs.get(q.get("meeting"))
        if not row:
            bad("没有这场会")
            continue
        if q.get("type") not in TYPES:
            bad("type 不对")
            continue
        timed = not (row["id"].startswith("vcsum_") or row.get("transcript"))
        if not (WHERE if timed else WHERE_TURN).match(q["where"]):
            bad(f"where 格式不对：{q['where']}")
            continue
        keys = [k for k, _ in lines(row)]
        if any(hi < lo or lo < keys[0] - 1 or hi > keys[-1] + 1 for lo, hi in spans(q["where"], timed)):
            bad(f"where 超出转写：{q['where']}")
            continue
        shown = json.dumps({k: q.get(k) for k in ("q", "answers", "facts")}, ensure_ascii=False)
        if "说话人" in shown:
            bad("题或答案里有「说话人」")
        near = window(row, q["where"])
        if q["type"] == "absent":
            if q.get("answers") != [ABSENT]:
                bad(f"absent 的 answers 应该是 [{ABSENT}]")
            if not q.get("absent_check"):
                bad("absent 要列 absent_check")
            full = "\n".join(t for _, t in lines(row))
            for spec in q.get("absent_check", []):
                if found(full, spec):
                    bad(f"转写里其实有「{spec}」")
        elif q["type"] == "gist":
            if not q.get("facts"):
                bad("gist 要有 facts")
            for f in q.get("facts", []):
                if not f.get("must"):
                    bad(f"fact 没有 must：{f.get('text')}")
                for spec in f.get("must", []):
                    if not found(near, spec):
                        bad(f"where 附近找不到「{spec}」")
        else:
            if not q.get("answers"):
                bad("没有 answers")
            elif any(ABSENT in a for a in q["answers"]):
                bad("非 absent 题的答案里有「会上没说到」")
            elif not any(found(near, a) for a in q["answers"]):
                if q.get("quote") and found(near, q["quote"]):
                    quote_only.append(qid)
                else:
                    bad("答案（和 quote）在 where 附近都找不到")
            if q.get("quote") and not found(near, q["quote"]):
                bad("quote 在 where 附近找不到")
    return errs, quote_only


def report(qs, refs):
    by_type, by_set, per = {}, {}, {}
    for q in qs:
        by_type[q["type"]] = by_type.get(q["type"], 0) + 1
        s = refs[q["meeting"]]["_set"]
        by_set[s] = by_set.get(s, 0) + 1
        per[q["meeting"]] = per.get(q["meeting"], 0) + 1
    print(f"{len(qs)} 题，{len(per)} 场")
    print("题型：" + "  ".join(f"{t} {by_type.get(t, 0)}" for t in TYPES))
    print("出处：" + "  ".join(f"{s} {by_set.get(s, 0)}" for s in SETS))
    missing = [m for m in refs if m not in per]
    if missing:
        print("没出题的场：" + " ".join(missing))


def main():
    args = sys.argv[1:]
    refs = meetings()
    if args[:1] == ["--show"]:
        q = next(q for f in [os.path.join(HERE, "sets", "qa.jsonl")] for q in map(json.loads, open(f, encoding="utf-8")) if q["id"] == args[1])
        print(json.dumps(q, ensure_ascii=False, indent=1))
        print(window(refs[q["meeting"]], q["where"]))
        return
    files = args or [os.path.join(HERE, "sets", "qa.jsonl")]
    qs = [json.loads(line) for f in files for line in open(f, encoding="utf-8") if line.strip()]
    errs, quote_only = check(qs, refs)
    for e in errs:
        print(e)
    if quote_only:
        print(f"答案不在原文、靠 quote 核的 {len(quote_only)} 题（人名由别处的称呼推出等）：{' '.join(quote_only)}")
    report(qs, refs)
    print("OK" if not errs else f"{len(errs)} 处问题")
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
