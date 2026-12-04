#!/usr/bin/env python3
"""查变体题表：python3 -I screen/variants/check.py

- 每行有 id/src/part/set/variant，id 不重，src 在原题库里；
- 除了图片名（page/pages）、english 改过的 answers（原来的放 answers_zh）以外，字段和原题一模一样；
- 图片名 = 原图 + _s50 / _dark / _en；dark、english 的 HTML 在 pages/ 下，PNG 都渲染出来了；缩图正好是原图一半宽；
- dark 三个题库各 30 题、没有问颜色的题；english 20 题，都是 webqa_zh；
- english 页面：可见文字里没有剩下的中文；改过的答案里，英文写法（不是纯数字的）真在英文页面文字里，
  原来的中文答案也都还留在 answers 里（题是中文问的，用中文名答也算对）。
"""
import html as _h
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import gen  # noqa: E402
import run_screen  # noqa: E402

errs, warns = [], []
src = {(p, r["id"]): (n, f, r) for p, n, f, r in gen.load_src()}
SUFFIX = {"small": "_s50", "dark": "_dark", "english": "_en"}


def visible(path):
    raw = open(path, encoding="utf-8").read()
    raw = re.sub(r"(?s)<(style|script|title)[^>]*>.*?</\1>", " ", raw)
    return _h.unescape(re.sub(r"<[^>]+>", " ", raw))


def main():
    try:
        from PIL import Image
    except ImportError:
        Image = None
        warns.append("没有 PIL，不查缩图尺寸")
    ids = set()
    counts = {}
    for name in ("small", "dark", "english"):
        rows = [json.loads(l) for l in open(os.path.join(HERE, "sets", name + ".jsonl"), encoding="utf-8") if l.strip()]
        for r in rows:
            for k in ("id", "src", "part", "set", "variant"):
                if k not in r:
                    errs.append(f"{r.get('id')} 少字段 {k}")
            if r["id"] in ids:
                errs.append(f"id 重复 {r['id']}")
            ids.add(r["id"])
            if r["variant"] != name:
                errs.append(f"{r['id']} variant 不是 {name}")
            key = (r["part"], r["src"])
            if key not in src:
                errs.append(f"{r['id']} 原题 {r['src']} 不存在")
                continue
            n, field, o = src[key]
            counts[(name, r["part"])] = counts.get((name, r["part"]), 0) + 1
            changed = {field} | ({"answers"} if "answers_zh" in r else set())
            for k, v in o.items():
                if k == "id" or k in changed:
                    continue
                if r.get(k) != v:
                    errs.append(f"{r['id']} 字段 {k} 和原题不一样")
            extra = set(r) - set(o) - {"src", "part", "set", "variant", "answers_zh"}
            if extra:
                errs.append(f"{r['id']} 多了字段 {extra}")
            if "answers_zh" in r and r["answers_zh"] != o.get("answers"):
                errs.append(f"{r['id']} answers_zh 不是原答案")
            olds = gen.pages_of(o, field)
            news = gen.pages_of(r, field)
            if news != [p + SUFFIX[name] for p in olds]:
                errs.append(f"{r['id']} 图片名不对 {news}")
            for old, new in zip(olds, news):
                png = run_screen.pic(new)
                if not os.path.exists(png):
                    errs.append(f"{r['id']} 没渲染 {new}.png")
                    continue
                if name == "small" and Image:
                    w0 = Image.open(run_screen.pic(old)).size[0]
                    if Image.open(png).size[0] != w0 // 2:
                        errs.append(f"{new} 不是原图一半宽")
                if name in ("dark", "english"):
                    d = gen.DARK_DIR if name == "dark" else gen.EN_DIR
                    if not os.path.exists(os.path.join(d, new + ".html")):
                        errs.append(f"{r['id']} 没有 {new}.html")
            if name == "dark" and gen.COLOR_Q.search(r.get("q", "")):
                errs.append(f"{r['id']} 问颜色的题不该进深色")
            if name == "english":
                if r["part"] != "webqa":
                    errs.append(f"{r['id']} english 只做 webqa_zh")
                text = visible(os.path.join(gen.EN_DIR, r["page"] + ".html"))
                left = sorted(set(re.findall(r"[㐀-鿿]+", text)))
                if left:
                    errs.append(f"{r['page']} 还有中文：{left[:6]}")
                if "answers_zh" in r:
                    norm_text = run_screen.vlm.norm(text)
                    for a in r["answers"]:
                        if re.search(r"[㐀-鿿]", a) or re.fullmatch(r"[\d.\s]+", a):
                            continue
                        if run_screen.vlm.norm(a) not in norm_text:
                            errs.append(f"{r['id']} 英文答案「{a}」不在页面上")
                    for a in r["answers_zh"]:
                        if a not in r["answers"]:
                            errs.append(f"{r['id']} 原答案「{a}」没留在 answers 里")
    for part in ("webqa", "todo", "profile"):
        if counts.get(("dark", part)) != gen.DARK_N:
            errs.append(f"dark {part} 不是 {gen.DARK_N} 题：{counts.get(('dark', part))}")
    if sum(v for (n, _), v in counts.items() if n == "english") != 20:
        errs.append("english 不是 20 题")
    for e in errs:
        print("ERR ", e)
    for w in warns:
        print("WARN", w)
    print(f"{len(ids)} 题（{', '.join(f'{n}/{p} {c}' for (n, p), c in sorted(counts.items()))}）；{len(errs)} 处错")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
