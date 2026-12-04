#!/usr/bin/env python3
"""Checks our own reading sets (vision/ocr/sets/own_*.jsonl) against their pages (vision/ocr/own/pages/).

    python3 -I vision/ocr/own/check.py

- every row has id, page, q, category, kind, an answer (answer, or answers + for kie fields), design;
  ids unique; the counts per category are the planned ones (the public sets they replace, kind for kind);
- the page exists, and every page is used;
- the answer is on the page: for own_text every piece of the answer (split at spaces) is in the page's visible text;
  for own_doc and own_qa's page kind, ≥ 98% of the answer's characters are; every non-empty kie field value is; a vqa
  answer's first spelling is (hand answers are not looked up: 对/错 stands for a √/×);
- own_kie's prompt carries the answer's own keys as its schema;
- no real brand or platform names on any page (the list in vision/ocr/check.py);
- every row shows <page>.jpg (looks.py's output); warns (does not fail) when it is missing from the cache.
"""
import collections
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OCR = os.path.dirname(HERE)
sys.path.insert(0, os.path.dirname(OCR))
import vlm  # noqa: E402
import run_vision  # noqa: E402


def _screens_check():
    """vision/ocr/check.py (the screenshot set's checker), for its brand list and visible-text helper."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("vision_ocr_check", os.path.join(OCR, "check.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_sc = _screens_check()
BANNED, IMG, visible_text = _sc.BANNED, _sc.IMG, _sc.visible_text

PLAN = {"own_text": {"文档": 15, "场景": 20, "手写": 10, "密集": 10, "竖排": 10},
        "own_kie": {"试卷": 12, "表单": 18},
        "own_doc": {"拍照": 15, "扫描": 15},
        "own_qa": {"文档问答": 25, "关键信息抽取": 25, "整页识别": 10, "手写答案": 10}}


def squash(s):
    return re.sub(r"\s+", "", s)


def main():
    bad = []
    used = set()
    ids = set()
    for name, plan in PLAN.items():
        path = os.path.join(OCR, "sets", name + ".jsonl")
        rows = [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]
        got = collections.Counter(r.get("category") for r in rows)
        if dict(got) != plan:
            bad.append(f"{name}: categories {dict(got)} != {plan}")
        for r in rows:
            rid = r.get("id")
            for k in ("id", "page", "q", "category", "kind", "design"):
                if k not in r:
                    bad.append(f"{rid}: no {k}")
            if rid in ids:
                bad.append(f"{rid}: id twice")
            ids.add(rid)
            pf = os.path.join(HERE, "pages", r["page"] + ".html")
            if not os.path.exists(pf):
                bad.append(f"{rid}: no page {r['page']}")
                continue
            used.add(r["page"])
            raw = open(pf, encoding="utf-8").read()
            vis = squash(visible_text(raw))
            for b in BANNED:
                if b in vis:
                    bad.append(f"{rid}: brand name {b} on the page")
            if r.get("image") != r["page"] + ".jpg":
                bad.append(f"{rid}: image is not {r['page']}.jpg")
            elif not os.path.exists(os.path.join(IMG, r["image"])):
                print(f"  warn {rid}: {r['image']} not made (render.py, then looks.py)")
            kind = r["kind"]
            if name == "own_qa":
                if not r.get("answers") or not all(isinstance(a, str) and a for a in r["answers"]):
                    bad.append(f"{rid}: answers")
                    continue
            elif not r.get("answer"):
                bad.append(f"{rid}: answer")
                continue
            if kind == "text":
                miss = [p for p in r["answer"].split() if squash(p) not in vis]
                if miss:
                    bad.append(f"{rid}: not on the page: {miss[:3]}")
            elif kind in ("doc", "page"):
                ref = run_vision.plain(r["answer"]) if kind == "doc" else r["answers"][0]
                have = collections.Counter(vlm.norm(visible_text(raw)))
                want = collections.Counter(vlm.norm(ref))
                short = sum(n for ch, n in (want - have).items() if ch != "_")   # "_" is norm's sentence break, not a character
                if short > 0.02 * max(1, sum(want.values())):
                    bad.append(f"{rid}: {short} of the answer's characters are not on the page")
            elif kind == "kie":
                fields = json.loads(r["answer"]) if name == "own_kie" else r["fields"]
                if name == "own_kie" and not r["q"].endswith(json.dumps(blank(fields), ensure_ascii=False)):
                    bad.append(f"{rid}: the schema in q is not the answer's keys")
                if name == "own_qa" and json.loads(r["answers"][0]) != fields:
                    bad.append(f"{rid}: answers[0] is not the fields")
                for k, v in vlm.leaves(fields):
                    if v.strip() and squash(v) not in vis:
                        bad.append(f"{rid}: field {k}={v!r} not on the page")
                if not any(v.strip() for _, v in vlm.leaves(fields)):
                    bad.append(f"{rid}: no non-empty field")
            elif kind == "vqa":
                if squash(r["answers"][0]) not in vis:
                    bad.append(f"{rid}: answer {r['answers'][0]!r} not on the page")
    for f in os.listdir(os.path.join(HERE, "pages")):
        if f.endswith(".html") and f[:-5] not in used:
            bad.append(f"page {f} not used")
    for b in bad:
        print(b)
    print(f"{len(ids)} questions, {len(used)} pages: {'OK' if not bad else f'{len(bad)} problems'}")
    return 1 if bad else 0


def blank(v):
    if isinstance(v, dict):
        return {k: blank(x) for k, x in v.items()}
    if isinstance(v, list):
        return [blank(v[0])] if v else []
    return ""


if __name__ == "__main__":
    sys.exit(main())
