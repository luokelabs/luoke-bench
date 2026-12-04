#!/usr/bin/env python3
"""检查拍照翻译题：vision/translate/sets/translate.jsonl 对 vision/translate/pages/。

    python3 -I vision/translate/check.py

查什么：
- 每题有 id、page、q、kind、category、lang、never、design；id 形如 tr01 且不重；kind 是 full / point；
  category 是 menu / sign / package / notice；today 有的话是 YYYY-MM-DD。
- point 题 answers 是非空字符串列表；full 题 facts 是非空列表、ref 非空。
- 题引用的页面在 pages/ 里，每个页面都有题用。
- 答案是中文、页面是外文，没法逐字对；只对数字：point 题第一个答案、full 题每条要点的第一个写法里的每串数字，都要在
  页面文字里出现（页面去掉千分位逗号，9,50 拆成 9 和 50 也算）。要换算才得出的（17:00 减 30 分钟、novembre=11 月）
  列在 DERIVED 里，不查。
- full 题的参考译文 ref 要覆盖全部要点、不含 never（判分 unit.py 的 selftest 也会查）。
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
FIELDS = ["id", "page", "q", "kind", "category", "lang", "never", "design"]
CATS = {"menu", "sign", "package", "notice"}
DERIVED = {"tr20": "novembre 是 11 月", "tr32": "17:00 减 30 分钟是 16:30", "tr37": "22:00 减 30 分钟是 21:30"}
BANNED = ["微信", "支付宝", "淘宝", "美团", "12306", "滴滴", "钉钉", "飞书", "小红书", "抖音", "B站", "iPhone", "iPad",
          "MacBook", "Apple", "华为", "小米", "京东", "拼多多", "顺丰", "Google", "谷歌", "Starbucks", "McDonald",
          "Uniqlo", "Muji", "Tylenol", "Advil", "Nurofen", "Panasonic", "Zojirushi", "Tiger", "RATP", "Ryanair"]


def visible_text(raw):
    raw = re.sub(r"<(style|script|title)[^>]*>.*?</\1>", " ", raw, flags=re.S | re.I)
    raw = re.sub(r"<br\s*/?>", "\n", raw, flags=re.I)
    raw = re.sub(r"<[^>]+>", " ", raw)
    return html.unescape(raw).replace("\xa0", " ")


def main():
    errors, warns = [], []
    pdir = os.path.join(HERE, "pages")
    pages = {f[:-5]: open(os.path.join(pdir, f), encoding="utf-8").read() for f in os.listdir(pdir) if f.endswith(".html")}
    texts = {k: visible_text(v) for k, v in pages.items()}
    rows = [json.loads(line) for line in open(os.path.join(HERE, "sets", "translate.jsonl"), encoding="utf-8") if line.strip()]
    seen, used, count = set(), set(), {}
    for i, r in enumerate(rows, 1):
        rid = r.get("id", f"line {i}")
        for f in FIELDS:
            if f not in r or (r[f] in ("", None) and f != "never"):
                errors.append(f"{rid}: 缺 {f}")
        if rid in seen:
            errors.append(f"{rid}: id 重复")
        seen.add(rid)
        if not re.fullmatch(r"tr\d\d", str(rid)):
            errors.append(f"{rid}: id 应形如 tr01")
        if r.get("category") not in CATS:
            errors.append(f"{rid}: category {r.get('category')!r}")
        if "today" in r and not re.fullmatch(r"\d{4}-\d\d-\d\d", r["today"]):
            errors.append(f"{rid}: today 格式")
        if not isinstance(r.get("never"), list):
            errors.append(f"{rid}: never 应是列表")
        kind = r.get("kind")
        key = (r.get("category"), kind)
        count[key] = count.get(key, 0) + 1
        if kind == "point":
            ans = r.get("answers")
            if not ans or not all(isinstance(a, str) and a for a in ans):
                errors.append(f"{rid}: answers 应是非空字符串列表")
                continue
            firsts = [ans[0]]
        elif kind == "full":
            if not r.get("facts") or not r.get("ref"):
                errors.append(f"{rid}: full 题要有 facts 和 ref")
                continue
            firsts = [vlm.alts(f)[0] for f in r["facts"]]
            miss = [f for f in r["facts"] if not vlm.has(r["ref"], f)]
            if miss:
                errors.append(f"{rid}: ref 没覆盖要点 {miss}")
        else:
            errors.append(f"{rid}: kind {kind!r}")
            continue
        page = r.get("page")
        if page not in pages:
            errors.append(f"{rid}: 没有页面 {page}.html")
            continue
        used.add(page)
        if not os.path.exists(os.path.join(IMG, page + ".png")):
            warns.append(f"{rid}: 还没渲染 {page}.png")
        if rid in DERIVED:
            continue
        digits = set(re.findall(r"\d+", texts[page].replace(",", "")) + re.findall(r"\d+", texts[page]))
        for a in firsts:
            for d in re.findall(r"\d+", a.replace(",", "")):
                if d not in digits and d.lstrip("0") not in digits:
                    errors.append(f"{rid}: 答案里的 {d}（{a}）页面上没有")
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
