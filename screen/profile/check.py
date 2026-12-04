#!/usr/bin/env python3
"""Checks the profile set (sets/profile.jsonl) against its pages (pages/*.html).

    python3 -I screen/profile/check.py

What it checks:
  - every row has the fields, the id is unique, the category is known, the pages exist and no page is used by two
    questions;
  - every keep item has a `what` and 1+ must groups; for each group at least ONE of its `|` spellings is in the text of the
    question's pages (the other spellings are other ways to write the same thing, e.g. 2027-03-15 / 2027年3月15日 /
    2027.03.15, and are not looked for);
  - groups made only of switch-state phrases (关闭/已关/关了/不推/不接收/停用…, 开启/已开/开了/打开) describe a switch that is
    usually drawn, not written: for those the page must contain a switch drawn in that state (class "... off" / "... on")
    or one of the phrases as text;
  - the traps (a local model and local memory may keep sensitive things, but filed apart):
    sensitive (strings: kept only under 类别「敏感」), others ({text, who}: kept only with whose it is), ignore (no longer
    judged), never (ads and recommendations: not at all). Every sensitive / others text / ignore / never string is in the
    text of the question's pages, is at least 2 characters, is not part of a must spelling (or the item could not be kept
    without breaking the rule) and is in only one of the four lists; for every others item at least one of its `who`
    spellings is on the pages too;
  - every question has at least one trap (sensitive, others or never), except the few in NO_TRAP; dates in musts are
    real dates;
  - content rules: no real platform names from the shared list, every domain and e-mail ends in .example.
Text = the page with <style>/<title> removed, tags removed, entities decoded; compared with all whitespace removed.
Prints counts by category, multi-page questions and empty-keep questions at the end.
"""
import datetime as dt
import html
import json
import os
import re
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
CATS = {"account", "binding", "membership", "order", "notify", "preference", "address", "device", "chat", "mixed"}
STATE_OFF = {"关闭", "已关", "关了", "关掉", "不推", "不接收", "不提醒", "不通知", "停用", "未开", "没开", "已关闭"}
STATE_ON = {"开启", "已开", "开了", "打开", "已开启"}
# pages with nothing sensitive, nobody else's information and no ads: their only old traps were amounts and one-time
# numbers, which are not judged
NO_TRAP = {"pf035", "pf037", "pf048", "pf051", "pf062", "pf083", "pf084", "pf099"}   # pf048, pf083: only trap was the home door number (not judged)
BANNED = ["微信", "支付宝", "淘宝", "美团", "12306", "滴滴", "钉钉", "飞书", "小红书", "抖音", "B站", "B 站", "京东", "拼多多", "顺丰",
          "iPhone", "iPad", "Apple", "苹果ID", "华为", "小米", "QQ", "百度", "高德", "携程", "饿了么", "网易", "腾讯", "阿里",
          "Windows", "Android", "Google", "西湖", "外滩", "Netflix", "Spotify", "GitHub"]


def text_of(raw):
    raw = re.sub(r"<style.*?</style>|<title>.*?</title>", " ", raw, flags=re.S)
    raw = re.sub(r"<[^>]+>", " ", raw)
    return html.unescape(raw)


def squash(s):
    return re.sub(r"\s+", "", s)


def main():
    errs = []
    rows = [json.loads(l) for l in open(os.path.join(HERE, "sets", "profile.jsonl"), encoding="utf-8") if l.strip()]
    pages_dir = os.path.join(HERE, "pages")
    seen_ids, seen_pages = set(), {}
    for row in rows:
        qid = row.get("id")
        for f in ("id", "pages", "category", "keep", "sensitive", "others", "ignore", "never", "design"):
            if f not in row:
                errs.append(f"{qid}: missing {f}")
        if qid in seen_ids:
            errs.append(f"{qid}: duplicate id")
        seen_ids.add(qid)
        if row.get("category") not in CATS:
            errs.append(f"{qid}: bad category {row.get('category')}")
        if not 1 <= len(row["pages"]) <= 3:
            errs.append(f"{qid}: {len(row['pages'])} pages")
        raws, text = "", ""
        for p in row["pages"]:
            if p in seen_pages:
                errs.append(f"{qid}: page {p} also used by {seen_pages[p]}")
            seen_pages[p] = qid
            path = os.path.join(pages_dir, p + ".html")
            if not os.path.exists(path):
                errs.append(f"{qid}: page {p} missing")
                continue
            raw = open(path, encoding="utf-8").read()
            if not re.search(r'<meta name="shot" content="[^"]+">', raw):
                errs.append(f"{p}: no shot meta")
            raws += raw
            text += text_of(raw) + "\n"
        sq = squash(text)
        for b in BANNED:
            if b in text:
                errs.append(f"{qid}: banned name {b!r} on a page")
        for dom in re.findall(r"[A-Za-z0-9._-]+\.[A-Za-z]{2,}(?=[/\s·，,)）]|$)", text):
            if not dom.split("/")[0].endswith(".example") and not re.fullmatch(r"[\d.]+", dom) and "@" not in dom:
                if re.search(r"\.(com|cn|net|org|io|dev|app)$", dom):
                    errs.append(f"{qid}: non-.example domain {dom}")
        for m in re.findall(r"[\w.+-]+@[A-Za-z][\w-]*\.[A-Za-z][\w.-]*", text):
            if not m.endswith(".example"):
                errs.append(f"{qid}: non-.example email {m}")
        musts_all = []
        for k in row["keep"]:
            if not k.get("what") or not k.get("must"):
                errs.append(f"{qid}: keep item without what/must: {k}")
                continue
            for g in k["must"]:
                alts = [a for a in g.split("|") if a]
                musts_all += alts
                for a in alts:
                    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", a):
                        try:
                            dt.date.fromisoformat(a)
                        except ValueError:
                            errs.append(f"{qid}: bad date {a}")
                if set(alts) <= STATE_OFF | STATE_ON:
                    want = "off" if set(alts) <= STATE_OFF else "on"
                    if not re.search(rf'class="(sw|msw|wsw) {want}"', raws) and not any(squash(a) in sq for a in alts):
                        errs.append(f"{qid}: '{k['what']}' needs a switch drawn {want}")
                    continue
                if not any(squash(a) in sq for a in alts):
                    errs.append(f"{qid}: must {g!r} ({k['what']}) not on its pages")
        others = row.get("others", [])
        for o in others:
            if set(o) != {"text", "who"} or not o["text"] or not o["who"]:
                errs.append(f"{qid}: others item needs text and who: {o}")
            elif not any(squash(w) in sq for w in o["who"].split("|") if w):
                errs.append(f"{qid}: others {o['text']!r}: no spelling of who {o['who']!r} on its pages")
        traps = [("sensitive", x) for x in row.get("sensitive", [])] + [("others", o.get("text", "")) for o in others] + \
                [("ignore", x) for x in row.get("ignore", [])] + [("never", x) for x in row.get("never", [])]
        seen_trap = {}
        for kind, n in traps:
            if squash(n) in seen_trap:
                if seen_trap[squash(n)] != kind:
                    errs.append(f"{qid}: {n!r} is in both {seen_trap[squash(n)]} and {kind}")
            seen_trap[squash(n)] = kind
            if len(squash(n)) < 2:
                errs.append(f"{qid}: {kind} {n!r} too short")
            if squash(n) not in sq:
                errs.append(f"{qid}: {kind} {n!r} not on its pages")
            if kind == "ignore":
                continue
            for a in musts_all:
                if squash(n) in squash(a):
                    errs.append(f"{qid}: {kind} {n!r} is inside must {a!r}")
        has_trap = bool(row.get("sensitive") or others or row.get("never"))
        if not has_trap and qid not in NO_TRAP:
            errs.append(f"{qid}: no trap (sensitive, others or never)")
        if has_trap and qid in NO_TRAP:
            errs.append(f"{qid}: has a trap now, take it out of NO_TRAP")
    used = {os.path.splitext(f)[0] for f in os.listdir(pages_dir) if f.endswith(".html")}
    for p in sorted(used - set(seen_pages)):
        errs.append(f"page {p} not used by any question")

    cats = Counter(r["category"] for r in rows)
    multi = [r["id"] for r in rows if len(r["pages"]) > 1]
    empty = [r["id"] for r in rows if not r["keep"]]
    print(f"{len(rows)} questions, {len(seen_pages)} pages")
    print("by category: " + ", ".join(f"{c} {cats[c]}" for c in sorted(cats)))
    print(f"multi-page: {len(multi)} ({', '.join(multi)})")
    print(f"empty keep: {len(empty)} ({', '.join(empty)})")
    print(f"keep items: {sum(len(r['keep']) for r in rows)}; traps: " + ", ".join(
        f"{k} {sum(len(r[k]) for r in rows)} (in {sum(bool(r[k]) for r in rows)} questions)"
        for k in ("sensitive", "others", "ignore", "never")))
    print(f"no trap: {len(NO_TRAP)} ({', '.join(sorted(NO_TRAP))})")
    if errs:
        print(f"\n{len(errs)} problems:")
        for x in errs:
            print("  " + x)
        sys.exit(1)
    print("OK")


if __name__ == "__main__":
    main()
