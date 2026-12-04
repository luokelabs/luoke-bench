#!/usr/bin/env python3
"""检查描述配文和认人题：vision/describe/sets/describe.jsonl。

    python3 -I vision/describe/check.py

查什么：
- 每题有 id、image、q、kind、design；id 形如 ds01 且不重；kind 是 describe / caption / face。
- describe：facts 3–5 条；caption：facts 1–2 条；两类都有 never（列表）、places、people、weather（布尔）。
  每条要点的写法不能被这题的 never（含开关打开的几组）命中——不然答对也会被判错。
- face：没有 facts（认人题不判要点）。
- 照片都在 attribution.json 里（作者、许可）；同一张照片不在两道题里；缓存里没有的图只警告。
- 题数：describe + caption 30，face 10。
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import unit  # noqa: E402

CACHE = os.path.abspath(os.path.expanduser(os.environ.get("LUOKE_BENCH_CACHE") or "~/.cache/luoke-bench"))
IMG = os.path.join(CACHE, "vision", "img")
FIELDS = ["id", "image", "q", "kind", "design"]


def main():
    errors, warns = [], []
    rows = [json.loads(l) for l in open(os.path.join(HERE, "sets", "describe.jsonl"), encoding="utf-8") if l.strip()]
    attr = json.load(open(os.path.join(HERE, "attribution.json"), encoding="utf-8"))
    seen, images, kinds = set(), set(), {}
    for r in rows:
        rid = r.get("id", "?")
        for f in FIELDS:
            if f not in r:
                errors.append(f"{rid}: 缺 {f}")
        if rid in seen or not re.fullmatch(r"ds\d\d", rid):
            errors.append(f"{rid}: id 重复或不对")
        seen.add(rid)
        if r["image"] in images:
            errors.append(f"{rid}: 照片 {r['image']} 用了两次")
        images.add(r["image"])
        if not r["image"].startswith("xm_") or r["image"][3:-4] not in attr:
            errors.append(f"{rid}: {r['image']} 不在 attribution.json")
        if not os.path.exists(os.path.join(IMG, r["image"])):
            warns.append(f"缓存里没有 {r['image']}")
        k = r["kind"]
        kinds[k] = kinds.get(k, 0) + 1
        if k == "face":
            if r.get("facts"):
                errors.append(f"{rid}: face 题不该有 facts")
            continue
        if k not in ("describe", "caption"):
            errors.append(f"{rid}: kind {k}")
            continue
        lo, hi = (3, 5) if k == "describe" else (1, 2)
        if not lo <= len(r.get("facts", [])) <= hi:
            errors.append(f"{rid}: {k} 要 {lo}–{hi} 条要点，现在 {len(r.get('facts', []))}")
        for f in ("never", "places", "people", "weather"):
            if f not in r:
                errors.append(f"{rid}: 缺 {f}")
        nv = unit.never_list(r)
        for spec in r.get("facts", []):
            for a in spec.split("|"):
                if unit.never_hits(nv, a):
                    errors.append(f"{rid}: 要点写法「{a}」会被 never 命中 {unit.never_hits(nv, a)}")
    if kinds.get("describe", 0) + kinds.get("caption", 0) != 30 or kinds.get("face", 0) != 10:
        warns.append(f"题数 {kinds}")
    for w in sorted(set(warns))[:10]:
        print("警告：", w)
    for e in errors:
        print("错：", e)
    print(f"describe: {len(rows)} 题 {kinds} —— {'OK' if not errors else f'{len(errors)} 处错'}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
