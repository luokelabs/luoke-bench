"""Checks the reference summaries in sets/*.jsonl: lengths, fields, fact types.

    python3 -I meeting/summary/check_refs.py

Counting: only letters, digits and CJK characters (no punctuation, spaces or section headings).
A: 150-250 (not checked when A is VCSum's own summary, "A_source": "vcsum"). C: overview + decisions + todos (who,
what, due) + open, at most 200. Forums and round tables (VCSum) have their own C: overview + 4-8 points (who, point),
at most 300. `where`: [mm:ss] times for AliMeeting, turn numbers (#12) for VCSum and our own meetings.
Standard library only.
"""
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
NONWORD = re.compile(r"[^\w]|_", re.U)
TYPES = ("数字", "决定", "待办", "没定", "观点")
WHERE = re.compile(r"\d\d:\d\d(–\d\d:\d\d)?(、\d\d:\d\d(–\d\d:\d\d)?)*")
WHERE_TURN = re.compile(r"#\d+(–#\d+)?(、#\d+(–#\d+)?)*")


def count(text):
    return len(NONWORD.sub("", text))


def c_count(c):
    if "points" in c:     # forum / round table
        return count(c["overview"] + "".join(p["who"] + p["point"] for p in c["points"]))
    todos = "".join(t["who"] + t["what"] + t["due"] for t in c["todos"])
    return count(c["overview"] + "".join(c["decisions"]) + todos + "".join(c["open"]))


def check(row):
    errs = []
    for key in ("id", "topic", "A", "C", "facts", "traps"):
        if key not in row:
            errs.append("missing " + key)
    a, c = count(row["A"]), c_count(row["C"])
    if row.get("A_source") != "vcsum" and not 150 <= a <= 250:
        errs.append(f"A has {a} chars")
    if "\n" in row["A"]:
        errs.append("A has a line break")
    forum = "points" in row["C"]
    if c > (300 if forum else 200):
        errs.append(f"C has {c} chars")
    if forum and not 4 <= len(row["C"]["points"]) <= 8:
        errs.append(f"C has {len(row['C']['points'])} points")
    for pt in row["C"].get("points", []):
        if not pt.get("who") or not pt.get("point"):
            errs.append("point without who/point")
    for todo in row["C"].get("todos", []):
        if not todo.get("who") or not todo.get("due"):
            errs.append("todo without who/due: " + todo.get("what", ""))
    for fact in row["facts"]:
        if fact.get("type") not in TYPES:
            errs.append("bad type: " + fact["text"])
        if fact.get("need") not in ("必须", "可选"):
            errs.append("bad need: " + fact["text"])
        if not (WHERE_TURN if row["id"][0] in "vo" else WHERE).fullmatch(fact.get("where", "")):
            errs.append("bad where: " + fact["text"])
    return a, c, errs


def main():
    bad = 0
    for path in sorted(glob.glob(os.path.join(HERE, "sets", "*.jsonl"))):
        if path.endswith("_swapped.jsonl"):   # vcsum_swapped: transcripts, not references
            continue
        for line in open(path, encoding="utf-8"):
            row = json.loads(line)
            a, c, errs = check(row)
            flag = "OK" if not errs else "; ".join(errs)
            print(f"{os.path.basename(path)} {row['id']}: A {a} C {c} facts {len(row['facts'])} {flag}")
            bad += bool(errs)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
