#!/usr/bin/env python3
"""检查两图对比题：vision/compare/sets/compare.jsonl。

    python3 -I vision/compare/check.py

查什么：
- 每题有 id、images、q、kind、category、never、design；id 形如 cp01 且不重；images 正好两张、不相同；
  kind 是 diff / which / point，diff 有非空 facts，which 的 answers 是 ["1"] 或 ["2"]，point 有非空 answers；category 是 page / photo。
- page 题：两张图都是 pages/ 里的同一对（cmp_<名>_a / _b）；diff、point 的每条要点（每条「|」隔开的写法里至少一个）能在
  这对页面的文字里找到（去标签、去空格和千分位逗号；「27」这类数字照原样找）。DERIVED 里列的是要换算或看图才得出的，不查文字。
  never 里的写法不能出现在答案或要点里。which 题：答案指的那张，和「新的那张」（_b）对得上，除非题在 WHICH_A 里。
- photo 题：一张是 xm_<id>.jpg（在 attribution.json 里），另一张是 cmp_<名>_b.jpg。
- 每个页面都有题用；页面里没有真实品牌短名单里的词；缓存里没有的图只警告。
"""
import html
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.abspath(os.path.expanduser(os.environ.get("LUOKE_BENCH_CACHE") or "~/.cache/luoke-bench"))
IMG = os.path.join(CACHE, "vision", "img")
FIELDS = ["id", "images", "q", "kind", "category", "never", "design"]
DERIVED = {"cp06": "900 = 22,700 − 21,800", "cp23": "9 分钟 = 41 − 32", "cp09": "开关的开 / 关是画出来的，没有文字",
           "cp22": "46.5 写成 -46.50"}
BANNED = ["微信", "支付宝", "淘宝", "美团", "12306", "滴滴", "钉钉", "飞书", "小红书", "抖音", "B站", "京东", "拼多多", "顺丰",
          "东航", "国航", "南航", "iPhone", "Apple", "Excel", "PowerPoint", "Word"]


def text_of(raw):
    raw = re.sub(r"<(style|script|title)[^>]*>.*?</\1>", " ", raw, flags=re.S | re.I)
    t = html.unescape(re.sub(r"<[^>]+>", " ", raw))
    t = re.sub(r"(?<=\d),(?=\d{3})", "", t)
    return re.sub(r"\s+", "", t)


def main():
    errors, warns = [], []
    rows = [json.loads(l) for l in open(os.path.join(HERE, "sets", "compare.jsonl"), encoding="utf-8") if l.strip()]
    attr = json.load(open(os.path.join(HERE, "attribution.json"), encoding="utf-8"))
    pdir = os.path.join(HERE, "pages")
    pages = {f[:-5]: open(os.path.join(pdir, f), encoding="utf-8").read() for f in os.listdir(pdir) if f.endswith(".html")}
    texts = {k: text_of(v) for k, v in pages.items()}
    seen, used, kinds = set(), set(), {}
    for r in rows:
        rid = r.get("id", "?")
        for f in FIELDS:
            if f not in r:
                errors.append(f"{rid}: 缺 {f}")
        if rid in seen or not re.fullmatch(r"cp\d\d", rid):
            errors.append(f"{rid}: id 重复或不对")
        seen.add(rid)
        kinds[(r["category"], r["kind"])] = kinds.get((r["category"], r["kind"]), 0) + 1
        ims = r["images"]
        if len(ims) != 2 or ims[0] == ims[1]:
            errors.append(f"{rid}: images 要两张不同的")
            continue
        k = r["kind"]
        if k == "diff" and not r.get("facts"):
            errors.append(f"{rid}: diff 没有 facts")
        if k == "which" and r.get("answers") not in (["1"], ["2"]):
            errors.append(f"{rid}: which 答案 {r.get('answers')}")
        if k == "point" and not r.get("answers"):
            errors.append(f"{rid}: point 没有 answers")
        for p in ims:
            if not os.path.exists(os.path.join(IMG, p)):
                warns.append(f"缓存里没有 {p}")
        if r["category"] == "page":
            names = [p[:-4] for p in ims]
            base = {n.rsplit("_", 1)[0] for n in names}
            if len(base) != 1 or any(n not in pages for n in names):
                errors.append(f"{rid}: 页面对不对 {names}")
                continue
            used.update(names)
            both = texts[names[0]] + texts[names[1]]
            if k in ("diff", "point") and rid not in DERIVED:
                for spec in r.get("facts") or r.get("answers"):
                    if not any(re.sub(r"\s+", "", a) in both for a in spec.split("|")):
                        errors.append(f"{rid}: 要点「{spec}」在页面上找不到")
            if k == "which":
                newer = 1 if names[0].endswith("_b") else 2
                if int(r["answers"][0]) != newer:
                    errors.append(f"{rid}: which 答案 {r['answers'][0]}，新的那张是第 {newer} 张")
        elif r["category"] == "photo":
            xs = [p for p in ims if p.startswith("xm_")]
            cs = [p for p in ims if p.startswith("cmp_") and p.endswith("_b.jpg")]
            if len(xs) != 1 or len(cs) != 1:
                errors.append(f"{rid}: 照片对要一张原图、一张改过的")
            elif xs[0][3:-4] not in attr:
                errors.append(f"{rid}: {xs[0]} 不在 attribution.json")
            if k == "which" and ims[int(r["answers"][0]) - 1] != (cs[0] if cs else None):
                errors.append(f"{rid}: which 答案没指向改过的那张")
        else:
            errors.append(f"{rid}: category {r['category']}")
        for spec in r["never"]:
            for a in spec.split("|"):
                for good in (r.get("facts") or []) + (r.get("answers") or []):
                    if a and a in good.split("|"):
                        errors.append(f"{rid}: never「{a}」也在答案里")
    for name in pages:
        if name not in used:
            errors.append(f"页面 {name} 没有题用")
        for b in BANNED:
            if b in texts[name]:
                errors.append(f"页面 {name} 出现真实品牌 {b}")
    for w in sorted(set(warns))[:10]:
        print("警告：", w)
    for e in errors:
        print("错：", e)
    summary = ", ".join(f"{c}/{k} {n}" for (c, k), n in sorted(kinds.items()))
    print(f"compare: {len(rows)} 题（{summary}），{len(pages)} 个页面 —— {'OK' if not errors else f'{len(errors)} 处错'}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
