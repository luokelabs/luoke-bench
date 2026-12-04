#!/usr/bin/env python3
"""Builds our own reading questions and their pages: own_text, own_kie, own_doc, own_qa (vision/ocr/sets/own_*.jsonl,
pages in vision/ocr/own/pages/). Each set's page data and answers live together in text.py, kie.py, doc.py, qa.py.

    python3 -I vision/ocr/own/gen.py [text|kie|doc|qa]   # writes pages/ and the four sets (or only the ones named)
    python3 -I screen/render.py vision/ocr/own/pages --out ~/.cache/luoke-bench/vision/own_raw
    python3 -I vision/ocr/own/looks.py                   # own_raw/<page>.png -> img/<page>.jpg: photo, scan, screen looks
    python3 -I vision/ocr/own/check.py

Ids and page names: ot### (整段识别), ok### (关键信息抽取), od### (整页文档), oq### (问答、抽取、整页、手写答案).
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common  # noqa: E402

SETS = os.path.join(os.path.dirname(HERE), "sets")
MODULES = (("own_text", "text"), ("own_kie", "kie"), ("own_doc", "doc"), ("own_qa", "qa"))


def main():
    import importlib
    os.makedirs(common.PAGES, exist_ok=True)
    pages = set()
    only = sys.argv[1:]                    # e.g. `gen.py text`: build only that set (other sets' pages are left alone)
    for name, mod in MODULES:
        if only and mod not in only:
            continue
        rows = importlib.import_module(mod).build()
        for r in rows:                     # the picture the question shows: the page rendered, then looks.py
            r["image"] = r["page"] + ".jpg"
        pages |= {r["page"] for r in rows}
        path = os.path.join(SETS, name + ".jsonl")
        with open(path, "w", encoding="utf-8") as fh:
            for r in rows:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
        cats = {}
        for r in rows:
            cats[r["category"]] = cats.get(r["category"], 0) + 1
        print(f"{name}: {len(rows)} 题", cats)
    for f in [] if only else os.listdir(common.PAGES):
        if f.endswith(".html") and f[:-5] not in pages:
            os.remove(os.path.join(common.PAGES, f))
    print(f"{len(pages)} pages")


if __name__ == "__main__":
    main()
