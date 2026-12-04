#!/usr/bin/env python3
"""检查白板整理题：vision/board/sets/board.jsonl 对 vision/board/pages/。

    python3 -I vision/board/check.py

查什么：
- 每题有 id、page、q、kind、category、never、design；id 形如 bd01 且不重；kind 是 transcribe / points /
  todos / point；category 是 whiteboard / slide / notebook / agenda；today 有的话是 YYYY-MM-DD。
- point 题 answers 是非空字符串列表；其余题 facts 是非空列表、ref 非空，ref 覆盖全部要点且不含 never。
- 题引用的页面在 pages/ 里，每个页面都有题用。
- 答案要在图上：point 题的 answers、其余题每条要点，至少有一种写法在页面文字里出现（去标签、去空白、去千分位逗号后找）；
  never 里的每条也要在页面上（它们是划掉的字、别的栏的内容，或改之前的时间地点）。
- 页面不出现真实品牌、平台名（共同规矩的短名单）。
- 渲染好的 PNG 不在缓存里时只警告。
"""
import html
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import vlm  # noqa: E402

CACHE = os.path.abspath(os.path.expanduser(os.environ.get("LUOKE_BENCH_CACHE") or "~/.cache/luoke-bench"))
IMG = os.path.join(CACHE, "vision", "img")
FIELDS = ["id", "page", "q", "kind", "category", "never", "design"]
KINDS = {"transcribe", "points", "todos", "point"}
CATS = {"whiteboard", "slide", "notebook", "agenda"}
BANNED = ["微信", "支付宝", "淘宝", "美团", "12306", "滴滴", "钉钉", "飞书", "小红书", "抖音", "B站", "iPhone", "iPad",
          "MacBook", "Apple", "华为", "小米", "京东", "拼多多", "顺丰", "菜鸟", "饿了么", "携程", "Google", "谷歌", "Excel", "PowerPoint"]


def visible_text(raw):
    raw = re.sub(r"<(style|script|title)[^>]*>.*?</\1>", " ", raw, flags=re.S | re.I)
    raw = re.sub(r"<[^>]+>", "", raw)
    return html.unescape(raw)


def squash(s):
    return re.sub(r"[\s　,]+", "", s)


def main():
    errors, warns = [], []
    pdir = os.path.join(HERE, "pages")
    pages = {f[:-5]: open(os.path.join(pdir, f), encoding="utf-8").read() for f in os.listdir(pdir) if f.endswith(".html")}
    texts = {k: squash(visible_text(v)) for k, v in pages.items()}
    rows = [json.loads(line) for line in open(os.path.join(HERE, "sets", "board.jsonl"), encoding="utf-8") if line.strip()]
    seen, used, count = set(), set(), {}
    for i, r in enumerate(rows, 1):
        rid = r.get("id", f"line {i}")
        for f in FIELDS:
            if f not in r or (r[f] in ("", None) and f != "never"):
                errors.append(f"{rid}: 缺 {f}")
        if rid in seen:
            errors.append(f"{rid}: id 重复")
        seen.add(rid)
        if not re.fullmatch(r"bd\d\d", str(rid)):
            errors.append(f"{rid}: id 应形如 bd01")
        if r.get("category") not in CATS:
            errors.append(f"{rid}: category {r.get('category')!r}")
        if r.get("kind") not in KINDS:
            errors.append(f"{rid}: kind {r.get('kind')!r}")
            continue
        if "today" in r and not re.fullmatch(r"\d{4}-\d\d-\d\d", r["today"]):
            errors.append(f"{rid}: today 格式")
        key = (r["category"], r["kind"])
        count[key] = count.get(key, 0) + 1
        if r["kind"] == "point":
            ans = r.get("answers")
            if not ans or not all(isinstance(a, str) and a for a in ans):
                errors.append(f"{rid}: answers 应是非空字符串列表")
                continue
            specs = ["|".join(ans)]
        else:
            if not r.get("facts") or not r.get("ref"):
                errors.append(f"{rid}: 要有 facts 和 ref")
                continue
            specs = r["facts"]
            miss = [f for f in specs if not vlm.has(r["ref"], f)]
            if miss:
                errors.append(f"{rid}: ref 没覆盖要点 {miss}")
            for n in r["never"]:
                if vlm.has(r["ref"], n):
                    errors.append(f"{rid}: ref 里有 never 的 {n}")
        page = r.get("page")
        if page not in pages:
            errors.append(f"{rid}: 没有页面 {page}.html")
            continue
        used.add(page)
        if not os.path.exists(os.path.join(IMG, page + ".png")):
            warns.append(f"{rid}: 还没渲染 {page}.png")
        for spec in specs:
            if not any(squash(a) in texts[page] for a in vlm.alts(spec)):
                errors.append(f"{rid}: 页面上找不到 {spec}")
        for spec in r["never"]:
            if not any(squash(a) in texts[page] for a in vlm.alts(spec)):
                errors.append(f"{rid}: never 的 {spec} 页面上没有")
    for p in pages:
        if p not in used:
            errors.append(f"页面 {p} 没有题用")
        for b in BANNED:
            if b.lower() in texts[p].lower():
                errors.append(f"页面 {p}: 出现真实品牌 {b}")
    print(f"{len(rows)} 题，{len(pages)} 个页面")
    for c in sorted(CATS):
        print(f"  {c}: " + "，".join(f"{k} {n}" for (cc, k), n in sorted(count.items()) if cc == c))
    for w in warns:
        print("warn:", w)
    for e in errors:
        print("ERROR:", e)
    print("OK" if not errors else f"{len(errors)} 个错误")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
