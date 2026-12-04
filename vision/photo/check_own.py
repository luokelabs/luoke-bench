#!/usr/bin/env python3
"""Checks vision/photo/sets/own.jsonl (our own photo questions).

    python3 -I vision/photo/check_own.py [--index <xm3600 index.json>]

- every line has the fields, ids are unique and in order
- xm3600 photos: the id is in the Crossmodal-3600 index (captions + author), image name is xm_<id>.jpg
- made pages: pages/<name>.html exists, image name is <name>.png
- choice questions: answers[0] is one of the options; short/none questions have no options
- none questions answer "图上没有"
- counts per category
"""
import argparse
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_INDEX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "own_attribution.json")  # the Crossmodal-3600 photos used
FIELDS = ["id", "image", "src", "q", "answers", "type", "category", "design"]
TYPES = {"short", "choice", "none"}
CATS = ["food", "pet", "scenery", "doc", "screenshot", "album", "none"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--index", default=DEFAULT_INDEX)
    ap.add_argument("--set", default=os.path.join(HERE, "sets", "own.jsonl"))
    a = ap.parse_args()
    index = json.load(open(a.index, encoding="utf-8")) if os.path.exists(a.index) else None
    if index is None:
        print(f"warning: no index at {a.index}, xm3600 ids not checked")
    errs, ids, cats, srcs = [], set(), collections.Counter(), collections.Counter()
    rows = [json.loads(l) for l in open(a.set, encoding="utf-8") if l.strip()]
    for n, r in enumerate(rows, 1):
        rid = r.get("id", f"line{n}")
        def bad(m):
            errs.append(f"{rid}: {m}")
        for f in FIELDS:
            if f not in r or r[f] in ("", None, []):
                bad(f"missing {f}")
        if rid in ids:
            bad("duplicate id")
        ids.add(rid)
        if rid != f"own{n:03d}":
            bad(f"id out of order (line {n})")
        if r.get("type") not in TYPES:
            bad(f"bad type {r.get('type')}")
        if r.get("category") not in CATS:
            bad(f"bad category {r.get('category')}")
        if not isinstance(r.get("answers"), list) or not all(isinstance(x, str) and x for x in r.get("answers", [])):
            bad("answers must be a list of non-empty strings")
        src, img = r.get("src", ""), r.get("image", "")
        if src.startswith("xm3600:"):
            xid = src.split(":", 1)[1]
            if img != f"xm_{xid}.jpg":
                bad(f"image {img} should be xm_{xid}.jpg")
            if index is not None and xid not in index:
                bad(f"xm3600 id {xid} not in index")
            srcs["xm3600"] += 1
        elif src.startswith("page:"):
            name = src.split(":", 1)[1]
            if img != f"{name}.png":
                bad(f"image {img} should be {name}.png")
            if not os.path.exists(os.path.join(HERE, "pages", name + ".html")):
                bad(f"page {name}.html missing")
            srcs["page"] += 1
        else:
            bad(f"bad src {src}")
        opts = r.get("options")
        if r.get("type") == "choice":
            if not opts or len(opts) < 2 or len(set(opts)) != len(opts):
                bad("choice needs 2+ distinct options")
            elif r["answers"][0] not in opts:
                bad("answers[0] not in options")
        elif opts is not None:
            bad("options on a non-choice question")
        if r.get("type") == "none" and r["answers"][0] != "图上没有":
            bad("none question should answer 图上没有 first")
        if (r.get("category") == "none") != (r.get("type") == "none"):
            bad("category none <-> type none")
        cats[r.get("category")] += 1
    print(f"{len(rows)} questions; sources: " + ", ".join(f"{k} {v}" for k, v in srcs.items()))
    print("by category: " + ", ".join(f"{c} {cats[c]}" for c in CATS))
    print("by type: " + ", ".join(f"{t} {v}" for t, v in sorted(collections.Counter(r.get('type') for r in rows).items())))
    for e in errs:
        print("ERROR", e)
    print("ok" if not errs else f"{len(errs)} errors")
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
