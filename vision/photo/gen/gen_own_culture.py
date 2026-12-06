#!/usr/bin/env python3
"""own_culture：中国文化单选题（49 道），五类照 CCBench：菜品服饰、景观建筑、文物、传统表演、书画，各 10 道，菜品服饰里 1 道停用。

    ~/.cache/luoke-bench/venv2/bin/python -I vision/photo/gen/gen_own_culture.py

题在 own_culture_items.json（图、问法、选项、答案、考什么），图来自维基共享资源，只收公有领域、CC0、CC BY；
作者、许可、页面和取图地址在 vision/photo/attribution.json（commons.py get 时记下的）。这个脚本把缓存里缺的图按
记下的地址取回来（commons.py fetch），检查每张图都有来源记录，然后写 sets/own_culture.jsonl。
题里带 crop（{"from": 原图文件名, "box": [x0, y0, x1, y1]（原图像素）, "why": 裁掉什么}）的用裁过的图：从原图裁出来
另存成题里的 image，attribution.json 里记成原图的条目加 crop_of 和 modified。
题里带 retired（停用的原因）的不写进题表，编号照样占着，别的题的 id 不变。
题面、选项、答案都是自己写的，没有用 CCBench 的题和图。跑分时循环评测。
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PHOTO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import commons  # noqa: E402

ITEMS = os.path.join(HERE, "own_culture_items.json")
SET = os.path.join(PHOTO, "sets", "own_culture.jsonl")
CATS = ["food_clothes", "scenery_building", "cultural_relic", "traditional_show", "calligraphy_painting"]


def main():
    items = json.load(open(ITEMS, encoding="utf-8"))
    attr = commons.load_attr()
    bad = []
    for r in items:
        a = attr.get(r["crop"]["from"] if r.get("crop") else r["image"])
        if r["category"] not in CATS:
            bad.append(f"{r['image']}: 类别 {r['category']}")
        if r["answer"] not in r["options"] or len(set(r["options"])) != len(r["options"]):
            bad.append(f"{r['image']}: 答案不在选项里，或选项重复")
        if not a or not commons.usable(a.get("license")) or not a.get("source"):
            bad.append(f"{r['image']}: 没有可用的来源记录")
    counts = {c: sum(r["category"] == c for r in items) for c in CATS}
    if bad or any(v != 10 for v in counts.values()):
        sys.exit("\n".join(bad + [f"每类题数：{counts}"]))
    if any(not os.path.exists(os.path.join(commons.IMG, r["image"])) for r in items):
        commons.fetch_all()
    crops = [r for r in items if r.get("crop")]
    if crops:
        from PIL import Image
        for r in crops:
            c = r["crop"]
            Image.open(os.path.join(commons.IMG, c["from"])).convert("RGB").crop(tuple(c["box"])).save(
                os.path.join(commons.IMG, r["image"]), "JPEG", quality=90)
            attr[r["image"]] = dict(attr[c["from"]], crop_of=c["from"],
                                    modified=f"从 {c['from']} 裁出 {c['box']}（原图像素），去掉{c['why']}（gen_own_culture.py）")
        commons.save_attr(attr)
    with open(SET, "w", encoding="utf-8") as fh:
        for i, r in enumerate(sorted(items, key=lambda r: CATS.index(r["category"])), 1):
            if r.get("retired"):
                continue
            fh.write(json.dumps({"id": f"ocu{i:03d}", "image": r["image"], "src": r["src"], "q": r["q"], "options": r["options"],
                                 "answer": r["answer"], "category": r["category"], "design": r["design"]},
                                ensure_ascii=False) + "\n")
    print(f"{sum(not r.get('retired') for r in items)} 题 -> {os.path.relpath(SET)}；{counts}（含停用的）")


if __name__ == "__main__":
    main()
