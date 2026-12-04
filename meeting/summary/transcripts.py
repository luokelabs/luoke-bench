"""Builds the 'from text' inputs of the summary set: AliMeeting's manual transcripts, one speaker turn per line.

    python3 -I meeting/summary/transcripts.py                 # every meeting found (test and eval)
    python3 -I meeting/summary/transcripts.py --with-time     # prefix [mm:ss]; the `where` column of the facts uses these

Reads the TextGrid files of AliMeeting's Test_Ali.tar.gz and Eval_Ali.tar.gz (OpenSLR 119, CC BY-SA 4.0) already
unpacked under $LUOKE_BENCH_CACHE/meeting/raw (default ~/.cache/luoke-bench/meeting/raw), far-field folders. Writes
<cache>/meeting/transcripts/<id>.txt. Speakers become 说话人1, 说话人2, … in order of first speech. Standard library only.
"""
import argparse
import glob
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.abspath(os.path.expanduser(os.environ.get("LUOKE_BENCH_CACHE") or "~/.cache/luoke-bench"))
RAW = os.path.join(CACHE, "meeting", "raw")
GRIDS = [os.path.join(RAW, f"{part}_Ali", f"{part}_Ali_far", "textgrid_dir") for part in ("Test", "Eval")]


def turns(path):
    text = open(path, encoding="utf-8").read()
    segs = []
    for tier in re.split(r"\titem \[\d+\]:", text)[1:]:
        name = re.search(r'name = "(.*?)"', tier).group(1)
        for start, _end, words in re.findall(r'xmin = ([\d.]+)\s+xmax = ([\d.]+)\s+text = "(.*?)"', tier, re.S):
            if words.strip():
                segs.append((float(start), name, words.replace("\n", "")))
    segs.sort()
    return segs


def render(segs, with_time):
    order = {}
    lines = []
    for start, name, words in segs:
        who = "说话人%d" % order.setdefault(name, len(order) + 1)
        stamp = "[%02d:%02d] " % (start // 60, start % 60) if with_time else ""
        lines.append(f"{stamp}{who}：{words}")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--with-time", action="store_true")
    args = ap.parse_args()
    ids = set()
    for name in glob.glob(os.path.join(HERE, "sets", "alimeeting_*.jsonl")):
        ids |= {json.loads(line)["id"] for line in open(name, encoding="utf-8")}
    grids = {os.path.basename(g)[:-len(".TextGrid")]: g for d in GRIDS for g in glob.glob(os.path.join(d, "*.TextGrid"))}
    missing = sorted(ids - set(grids))
    if missing:
        raise SystemExit(f"no TextGrid for {missing}: download and unpack Test_Ali / Eval_Ali first (see meeting/README.md)")
    out = os.path.join(CACHE, "meeting", "transcripts")
    os.makedirs(out, exist_ok=True)
    for mid, grid in sorted(grids.items()):
        with open(os.path.join(out, mid + ".txt"), "w", encoding="utf-8") as fh:
            fh.write(render(turns(grid), args.with_time))
    print(f"{len(grids)} transcripts in {out}")


if __name__ == "__main__":
    main()
