#!/usr/bin/env python3
"""Checks screen/todo: the question table against its pages.

    python3 -I screen/todo/check.py

What it checks
- every row has the fields, ids are unique, the page exists and its <meta name="now"> equals the row's `now`;
- category / trap values; should_add true <=> events non-empty <=> trap null;
- event kind and fields go together: 日程 has start ("YYYY-MM-DD HH:MM", or "YYYY-MM-DD" for all-day), end null or a later
  datetime, due null; 待办 has due ("YYYY-MM-DD HH:MM" or "YYYY-MM-DD") and null start/end;
- events of should-add questions are not before `now`;
- every title_must / location_must / note_must entry has at least one of its `|` alternatives in the page text
  (tags stripped, entities decoded, whitespace removed on both sides). Alternatives that are only synonyms may be absent,
  as long as one is there. Times and dates (start/end/due) are not looked up in the text: the page writes them as
  「明天下午3点」「下周二」「12月2日（周三）」, which is the point of the question — they were checked by hand;
- `never` strings that are not datetimes appear in the page text;
- every 「M月D日（周X）」「YYYY-MM-DD 周X」 written on a page has the right weekday (year taken from the row's now);
- house rules: no real brand / platform names, links only on .example, phone numbers only in the 138 0000 xxxx form.
"""
import datetime as dt
import html
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SET = os.path.join(HERE, "sets", "todo.jsonl")
PAGES = os.path.join(HERE, "pages")
FIELDS = ["id", "page", "now", "category", "should_add", "events", "trap", "never", "design"]
EV_FIELDS = ["kind", "title_must", "start", "end", "due", "location_must", "note_must"]
CATS = {"meeting", "signup", "appointment", "parcel", "bill", "homework", "travel", "social"}
TRAPS = {"expired", "ad", "others", "news", "vague"}
RE_DT = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$")
RE_D = re.compile(r"^\d{4}-\d{2}-\d{2}$")
BANNED = ["微信", "支付宝", "淘宝", "天猫", "美团", "12306", "滴滴", "钉钉", "飞书", "小红书", "抖音", "B站", "哔哩", "京东", "顺丰",
          "菜鸟", "拼多多", "携程", "高德", "百度", "腾讯", "阿里", "华为", "小米", "iPhone", "QQ", "饿了么", "大众点评", "知乎", "微博",
          "中通", "圆通", "韵达", "丰巢", "邮政", "国航", "东航", "南航", "浦东", "虹桥", "首都机场", "云栖", "湖滨", "杭州东", "西湖", "钱塘", "滨江", "上海南", "南京南", "北京南", "西安北", "宁波站", "95598", "95 598", "清华", "北大", "浙大"]
WD = "一二三四五六日"


def page_text(raw):
    raw = re.sub(r"<style.*?</style>", " ", raw, flags=re.S)
    raw = re.sub(r"<br\s*/?>", "\n", raw)
    return html.unescape(re.sub(r"<[^>]+>", " ", raw))


def squash(s):
    return re.sub(r"\s+", "", s)


def parse(v):
    return dt.datetime.strptime(v, "%Y-%m-%d %H:%M") if RE_DT.match(v) else dt.datetime.strptime(v, "%Y-%m-%d")


def main():
    errs, warns = [], []
    rows = [json.loads(l) for l in open(SET, encoding="utf-8") if l.strip()]
    ids = set()
    for r in rows:
        rid = r.get("id", "?")
        e = lambda m: errs.append(f"{rid}: {m}")  # noqa: E731
        for f in FIELDS:
            if f not in r:
                e(f"missing {f}")
        if rid in ids:
            e("duplicate id")
        ids.add(rid)
        if not RE_DT.match(r["now"]):
            e(f"bad now {r['now']}")
        now = dt.datetime.strptime(r["now"], "%Y-%m-%d %H:%M")
        if r["category"] not in CATS:
            e(f"bad category {r['category']}")
        path = os.path.join(PAGES, r["page"] + ".html")
        if not os.path.exists(path):
            e(f"page {r['page']} missing")
            continue
        raw = open(path, encoding="utf-8").read()
        m = re.search(r'<meta name="now" content="([^"]+)"', raw)
        if not m or m.group(1) != r["now"]:
            e("page now != row now")
        if not re.search(r'<meta\s+name="shot"', raw):
            e("page has no shot meta")
        text = page_text(raw)
        flat = squash(text)
        # should_add / trap / events consistency
        if r["should_add"]:
            if not r["events"] or r["trap"] is not None:
                e("should_add true needs events and trap null")
        else:
            if r["events"] or r["trap"] not in TRAPS:
                e("should_add false needs no events and a trap")
        for i, ev in enumerate(r["events"]):
            p = f"event {i + 1}: "
            for f in EV_FIELDS:
                if f not in ev:
                    e(p + f"missing {f}")
            if ev["kind"] == "日程":
                if not ev["start"] or not (RE_DT.match(ev["start"]) or RE_D.match(ev["start"])):
                    e(p + f"bad start {ev['start']}")
                if ev["due"] is not None:
                    e(p + "日程 with due")
                if ev["end"] is not None:
                    if not RE_DT.match(ev["end"]) or not RE_DT.match(ev["start"]):
                        e(p + f"bad end {ev['end']}")
                    elif parse(ev["end"]) <= parse(ev["start"]):
                        e(p + "end not after start")
                when = ev["start"]
            elif ev["kind"] == "待办":
                if not ev["due"] or not (RE_DT.match(ev["due"]) or RE_D.match(ev["due"])):
                    e(p + f"bad due {ev['due']}")
                if ev["start"] is not None or ev["end"] is not None:
                    e(p + "待办 with start/end")
                when = ev["due"]
            else:
                e(p + f"bad kind {ev['kind']}")
                continue
            try:
                w = parse(when)
                if (RE_D.match(when) and w.date() < now.date()) or (RE_DT.match(when) and w < now):
                    e(p + f"{when} is before now {r['now']}")
            except ValueError:
                e(p + f"unparseable {when}")
            for f in ("title_must", "location_must", "note_must"):
                if not isinstance(ev[f], list):
                    e(p + f"{f} not a list")
                    continue
                for kw in ev[f]:
                    alts = [a for a in kw.split("|") if a]
                    if not any(squash(a) in flat for a in alts):
                        e(p + f"{f} '{kw}' not on page")
            if not ev["title_must"]:
                e(p + "empty title_must")
        for s in r["never"]:
            if not (RE_DT.match(s) or RE_D.match(s)) and squash(s) not in flat:
                e(f"never '{s}' not on page")
        # weekdays written on the page
        for mm in re.finditer(r"(?:(\d{4})\s*[年-]\s*)?(\d{1,2})\s*[月-]\s*(\d{1,2})\s*日?\s*[（(]?\s*(?:周|星期)([一二三四五六日天])", text):
            y = int(mm.group(1)) if mm.group(1) else now.year
            mo, d = int(mm.group(2)), int(mm.group(3))
            if not mm.group(1):
                if mo < now.month - 6:
                    y += 1
                elif mo > now.month + 6:
                    y -= 1
            try:
                real = WD[dt.date(y, mo, d).weekday()]
            except ValueError:
                e(f"bad date on page: {mm.group(0)}")
                continue
            if mm.group(4).replace("天", "日") != real:
                e(f"weekday wrong on page: {mm.group(0)} (is 周{real})")
        # house rules
        for b in BANNED:
            if b in text:
                e(f"banned name on page: {b}")
        for dom in re.findall(r"(?<![\w.])(?:[a-z0-9-]+\.)+[a-z]{2,}\b", re.sub(r"[\w.+-]+@", "@", text.lower())):
            if not dom.endswith(".example") and not re.match(r"^\d", dom):
                e(f"non-.example domain: {dom}")
        for ph in re.findall(r"(?<!\d)1[3-9]\d[ -]?\d{4}[ -]?\d{4}(?!\d)", text):
            if not squash(ph).replace("-", "").startswith("1380000"):
                e(f"phone number not in 138 0000 form: {ph}")
    # page files without rows
    pages = {f[:-5] for f in os.listdir(PAGES) if f.endswith(".html")}
    used = {r["page"] for r in rows}
    for pg in sorted(pages - used):
        warns.append(f"page {pg} has no question")
    pos = [r for r in rows if r["should_add"]]
    from collections import Counter
    print(f"{len(rows)} questions: {len(pos)} should add, {len(rows) - len(pos)} should not")
    print("  add by category:", dict(Counter(r["category"] for r in pos)))
    print("  not-add by trap:", dict(Counter(r["trap"] for r in rows if not r["should_add"])))
    print("  two-event questions:", sum(len(r["events"]) >= 2 for r in rows),
          "| events:", sum(len(r["events"]) for r in rows),
          "(日程", sum(ev["kind"] == "日程" for r in rows for ev in r["events"]),
          "/ 待办", sum(ev["kind"] == "待办" for r in rows for ev in r["events"]), ")")
    print("  now other than default:", [r["id"] for r in rows if r["now"] != "2026-11-24 10:00"])
    for w in warns:
        print("WARN", w)
    for x in errs:
        print("ERR ", x)
    print("OK" if not errs else f"{len(errs)} errors")
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
