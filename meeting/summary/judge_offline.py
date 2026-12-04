#!/usr/bin/env python3
"""Judge summaries that were run without a judge, outside the script: write the judge's input in batches, have a judge
(e.g. Claude in a Claude Code session) answer each batch, then fold the answers back into the results.

    python3 meeting/summary/judge_offline.py build --label 9b-1129 [--label 9b-1129-plain] --out DIR [--batches 7]
        → DIR/batchN.md: JUDGE_PROMPT, then one `### label|id|format` block per summary (judge_input, same as --judge-*)
    (the judge writes DIR/out/batchN.jsonl, one line per block: {"key": "label|id|format", "judge": {...JUDGE_PROMPT JSON}})
    python3 meeting/summary/judge_offline.py merge --label 9b-1129 [--label 9b-1129-plain] --out DIR --judge-name NAME
        → results/<label>/items.jsonl gets "content", summary.json gets the judged scores and meta.judge_model = NAME

Before merging, the same two rules apply to every batch: a 待办 line that is only a placeholder (「未定」「无」) is not a
to-do; a to-do naming 「说话人N」 is not judged for its owner (the speaker numbers don't map to the reference's names).
Stdlib only.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_summary as RS  # noqa: E402

PLACEHOLDER = re.compile(r"(未定|无|暂无|待定|截止(时间)?[：:]?\s*未定)")
SPEAKER = re.compile(r"说话人\s*\d")


def items_of(label):
    path = os.path.join(RS.RESULTS, label, "items.jsonl")
    return [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]


def refs_for(items):
    sets = sorted({i["set"] for i in items})
    return {r["id"]: r for r in RS.load_refs(sets)}


def build(labels, out, batches):
    blocks = []
    for label in labels:
        items = items_of(label)
        refs = refs_for(items)
        for it in items:
            text = RS.strip_think(it.get("text") or "")
            blocks.append((f"{label}|{it['id']}|{it['format']}", RS.judge_input(refs[it["id"]], it["format"], text)))
    os.makedirs(os.path.join(out, "out"), exist_ok=True)
    for b in range(batches):
        with open(os.path.join(out, f"batch{b + 1}.md"), "w", encoding="utf-8") as f:
            f.write(RS.JUDGE_PROMPT + "\n\n下面每题以 `### KEY` 开头。逐题判，把结果写成 JSONL：每行 "
                    "{\"key\": KEY, \"judge\": <上面格式的 JSON>}。\n\n")
            for key, text in blocks[b::batches]:
                f.write(f"### {key}\n{text}\n\n")
    print(f"{len(blocks)} 份，分 {batches} 批 → {out}/batch*.md；判完放 {out}/out/batch*.jsonl")


def normalize(j):
    todos = []
    for t in j.get("todos") or []:
        txt = str(t.get("text") or "").strip(" -：:（）()")
        if PLACEHOLDER.fullmatch(txt):
            continue
        if SPEAKER.search(txt):
            t["who_ok"] = None
        todos.append(t)
    j["todos"] = todos
    return j


def merge(labels, out, judge_name):
    judged = {}
    for p in sorted(glob.glob(os.path.join(out, "out", "batch*.jsonl"))):
        for l in open(p, encoding="utf-8"):
            if l.strip():
                x = json.loads(l)
                judged[x["key"]] = normalize(x["judge"])
    for label in labels:
        items = items_of(label)
        refs = refs_for(items)
        missing = 0
        for it in items:
            j = judged.get(f"{label}|{it['id']}|{it['format']}")
            if j is None:
                missing += 1
                continue
            it["judge_raw"] = None
            it["content"] = RS.content_scores(refs[it["id"]], it["format"], j, it["rule"])
        d = os.path.join(RS.RESULTS, label)
        summary = json.load(open(os.path.join(d, "summary.json"), encoding="utf-8"))
        summary["scores"] = RS.summarize(items)
        summary["meta"]["judge_model"] = judge_name
        with open(os.path.join(d, "items.jsonl"), "w", encoding="utf-8") as f:
            for it in items:
                f.write(json.dumps(it, ensure_ascii=False) + "\n")
        with open(os.path.join(d, "summary.json"), "w", encoding="utf-8") as f:
            json.dump(summary, f, ensure_ascii=False, indent=1)
        print(f"{label}：没判的 {missing} 份")
        for fmt, s in summary["scores"].items():
            print(f"  {fmt}: {s['meetings']} 场  覆盖率 {s['coverage_pct_mean']}%  硬性错 {s['hard_error_meetings']} 场  "
                  f"没有硬性错 {s['clean_pct']}%  踩易错点 {s['traps_fallen']}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step", choices=("build", "merge"))
    ap.add_argument("--label", action="append", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--batches", type=int, default=7)
    ap.add_argument("--judge-name", default="offline judge")
    a = ap.parse_args()
    if a.step == "build":
        build(a.label, a.out, a.batches)
    else:
        merge(a.label, a.out, a.judge_name)


if __name__ == "__main__":
    main()
