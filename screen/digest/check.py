#!/usr/bin/env python3
"""Checks screen/digest: the question table against its pages and the articles they come from.

    python3 -I screen/digest/check.py

What it checks
- every row has the fields; ids unique; kind is one of the four and each kind has at least 10 rows; 1–3 pages, all exist;
  asks differ;
- the article body (no in-article ads) is 1,500–4,000 characters (字数 as an editor counts it: Chinese characters,
  letters, digits and punctuation, no whitespace);
- 8–14 facts, need 必须/可选, at least 5 必须; every `must` entry has one of its `|` spellings in the article's own text
  (title + body, ads taken out) — facts come from the article, not from comments or ads. Spellings that are only
  synonyms (「九成」 for 90%, 「下午4点」 for 16:00) may be absent as long as one spelling is there;
- every `never` entry is on the page (some spelling of it) and in none of its spellings in the article's own text, so a
  correct summary never trips it;
- the reference summary is 150–250 characters, scores 1 with unit.score (all 必须 facts covered, no invented number,
  no never), and covers at least half the 可选 facts;
- every 「M月D日（周X）」 on a page has the right weekday (2026 for Nov–Dec, 2027 for Jan–Oct unless a year is written);
- house rules: no real brand / platform names, links only on .example, phone numbers only in the 138 0000 xxxx form.
"""
import datetime as dt
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gen  # noqa: E402
import unit as U  # noqa: E402

FIELDS = ["id", "kind", "device", "layout", "pages", "ask", "ref", "facts", "never", "design"]
KINDS = ["新闻政策", "评测导购", "经验分享", "通知规则"]
BLOCK = ["微信", "支付宝", "淘宝", "天猫", "京东", "美团", "饿了么", "拼多多", "12306", "滴滴", "钉钉", "飞书", "小红书",
         "抖音", "B站", "哔哩", "携程", "大众点评", "顺丰", "MacBook", "云栖", "iPhone", "Apple", "华为", "小米", "Windows",
         "知乎", "百度", "高德", "学而思", "小熊电器", "九阳", "美的", "格力", "戴森", "科沃斯", "石头科技", "飞利浦",
         "欧乐B", "索尼", "耐克", "阿迪达斯", "李宁", "安踏", "波司登"]
WEEK = "一二三四五六日"


def weekday_errors(text):
    errs = []
    for m in re.finditer(r"(?:(\d{4})年)?(\d{1,2})月(\d{1,2})日[（(]周([一二三四五六日])[)）]", text):
        y = int(m.group(1)) if m.group(1) else (2026 if int(m.group(2)) >= 11 else 2027)
        try:
            d = dt.date(y, int(m.group(2)), int(m.group(3)))
        except ValueError:
            errs.append(m.group(0))
            continue
        if WEEK[d.weekday()] != m.group(4):
            errs.append(f"{m.group(0)} 应为周{WEEK[d.weekday()]}")
    return errs


def main():
    arts = {a["id"]: a for a in gen.load_articles()}
    rows = U.load()
    errs = []
    ids = set()
    asks = set()
    kinds = {k: 0 for k in KINDS}
    for r in rows:
        rid = r.get("id")
        e = lambda msg: errs.append(f"{rid}: {msg}")  # noqa: E731
        miss = [f for f in FIELDS if f not in r]
        if miss:
            e(f"missing {miss}")
            continue
        if rid in ids:
            e("duplicate id")
        ids.add(rid)
        if r["ask"] in asks:
            e("ask repeats another row")
        asks.add(r["ask"])
        if r["kind"] not in kinds:
            e(f"kind {r['kind']}")
        else:
            kinds[r["kind"]] += 1
        if not 1 <= len(r["pages"]) <= 3:
            e(f"{len(r['pages'])} pages")
        for p in r["pages"]:
            if not os.path.exists(os.path.join(U.PAGES, p + ".html")):
                e(f"page {p} missing")
        a = arts[rid]
        own = a["title"] + "\n" + gen.body_text(a["body"])
        n = len(re.sub(r"\s", "", gen.body_text(a["body"])))
        if not 1500 <= n <= 4000:
            e(f"body {n} chars")
        src = U.source(r)
        facts = r["facts"]
        if not 8 <= len(facts) <= 14:
            e(f"{len(facts)} facts")
        if sum(f["need"] == "必须" for f in facts) < 5:
            e("fewer than 5 必须 facts")
        for f in facts:
            if f["need"] not in ("必须", "可选"):
                e(f"need {f['need']}")
            for m in f["must"]:
                if not U.vlm.has(own, m):
                    e(f"fact {f['text']!r}: {m!r} not in the article")
        for nv in r["never"]:
            if not U.vlm.has(src, nv):
                e(f"never {nv!r} not on the page")
            if U.vlm.has(own, nv):
                e(f"never {nv!r} is in the article itself")
        c = U.RS.count(r["ref"])
        if not 150 <= c <= 250:
            e(f"ref {c} chars")
        s = U.score(r, r["ref"], src)
        if s["score"] != 1.0 or s["coverage"] != 1.0:
            e(f"ref scores {s}")
        if s["optional_coverage"] is not None and s["optional_coverage"] < 0.5:
            e(f"ref covers only {s['optional_coverage']} of 可选")
        for w in weekday_errors(src):
            e(f"weekday {w}")
        for w in BLOCK:
            if w in src:
                e(f"brand {w}")
        for u in re.findall(r"\b[\w.-]+\.(?:com|cn|net|org|io)\b", src):
            e(f"domain {u}")
        for ph in re.findall(r"(?<!\d)1[3-9]\d[\s-]?\d{4}[\s-]?\d{4}(?!\d)", src):
            if not re.match(r"138[\s-]?0000", ph):
                e(f"phone {ph}")
    for k, v in kinds.items():
        if v < 10:
            errs.append(f"kind {k}: only {v}")
    for x in errs:
        print(x)
    dev = {}
    for r in rows:
        dev[r["device"]] = dev.get(r["device"], 0) + 1
    print(f"{len(rows)} rows, {sum(len(r['pages']) for r in rows)} pages; " + ", ".join(f"{k} {v}" for k, v in kinds.items())
          + "; " + ", ".join(f"{k} {v}" for k, v in sorted(dev.items())) + f"; {len(errs)} problems")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
