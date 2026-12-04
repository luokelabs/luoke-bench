#!/usr/bin/env python3
"""检查相册问答题：vision/album/sets/album.jsonl。

    python3 -I vision/album/check.py

查什么：
- 每题有 id、set、album、q、type、answers、today、design；id 形如 am01 且不重；type 是 when / count / where /
  exists / none；today 是 YYYY-MM-DD。
- album 每张有 name、image、time（YYYY-MM-DD HH:MM）、city；按时间排；不超过 20 张；同一本相册（set）每题的 album 一样；
  拍摄时间都不晚于 today。
- 答案：when 是相册里某一天、且不晚于 today；count 是正整数；where 的城市都在这本相册里；exists 是 yes / no；none 没有答案。
- 自己渲染的截图、小票（pages/*.html）：页面都有题用；截图上印的日期和元数据那天对得上（DATES）；页面里没有真实品牌短名单里的词。
- XM3600 照片都在 attribution.json 里（作者、许可）；缓存里没有的图只警告。
- 题型数：none 约 15%（5–7 题）。
"""
import datetime as dt
import html
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.abspath(os.path.expanduser(os.environ.get("LUOKE_BENCH_CACHE") or "~/.cache/luoke-bench"))
IMG = os.path.join(CACHE, "vision", "img")
FIELDS = ["id", "set", "album", "q", "type", "answers", "today", "design"]
TYPES = {"when", "count", "where", "exists", "none"}
DATES = {"al1_movie": "10月24日", "al2_train": "2026年4月18日", "al2_hotpot1": "2026-09-19", "al2_hotpot2": "2026-11-12",
         "al3_milktea": "2026-11-02", "al4_hotel": "5月12日"}
BANNED = ["微信", "支付宝", "淘宝", "美团", "12306", "滴滴", "钉钉", "飞书", "小红书", "抖音", "B站", "大众点评", "携程", "猫眼",
          "饿了么", "喜茶", "奈雪", "海底捞", "如家", "汉庭", "iPhone", "Apple"]


def text_of(raw):
    raw = re.sub(r"<(style|script|title)[^>]*>.*?</\1>", " ", raw, flags=re.S | re.I)
    return html.unescape(re.sub(r"<[^>]+>", " ", raw))


def main():
    errors, warns = [], []
    rows = [json.loads(l) for l in open(os.path.join(HERE, "sets", "album.jsonl"), encoding="utf-8") if l.strip()]
    attr = json.load(open(os.path.join(HERE, "attribution.json"), encoding="utf-8"))
    pages = {f[:-5]: open(os.path.join(HERE, "pages", f), encoding="utf-8").read()
             for f in os.listdir(os.path.join(HERE, "pages")) if f.endswith(".html")}
    seen, albums, used_pages, kinds = set(), {}, set(), {}
    for r in rows:
        rid = r.get("id", "?")
        for f in FIELDS:
            if f not in r:
                errors.append(f"{rid}: 缺 {f}")
        if rid in seen or not re.fullmatch(r"am\d\d", rid):
            errors.append(f"{rid}: id 重复或不对")
        seen.add(rid)
        if r["type"] not in TYPES:
            errors.append(f"{rid}: type {r['type']}")
        kinds[r["type"]] = kinds.get(r["type"], 0) + 1
        today = dt.date.fromisoformat(r["today"])
        al = r["album"]
        if albums.setdefault(r["set"], al) != al:
            errors.append(f"{rid}: 同一本相册 {r['set']} 的照片和别的题不一样")
        if len(al) > 20:
            errors.append(f"{rid}: 相册 {len(al)} 张，超过 20")
        times = []
        for p in al:
            if not re.fullmatch(r"\d{4}-\d\d-\d\d \d\d:\d\d", p.get("time", "")):
                errors.append(f"{rid}: 时间格式 {p.get('time')}")
                continue
            t = dt.datetime.strptime(p["time"], "%Y-%m-%d %H:%M")
            times.append(t)
            if t.date() > today:
                errors.append(f"{rid}: {p['name']} 拍在今天之后")
            if not p.get("city") or not p.get("name"):
                errors.append(f"{rid}: 缺 city / name")
            if p["image"].startswith("xm_"):
                if p["image"][3:-4] not in attr:
                    errors.append(f"{rid}: {p['image']} 不在 attribution.json")
            else:
                used_pages.add(p["image"][:-4])
                if p["image"][:-4] not in pages:
                    errors.append(f"{rid}: 没有页面 {p['image'][:-4]}.html")
                want = DATES.get(p["image"][:-4])
                if want and want not in text_of(pages.get(p["image"][:-4], "")):
                    errors.append(f"{rid}: 截图 {p['image']} 上没有 {want}")
            if not os.path.exists(os.path.join(IMG, p["image"])):
                warns.append(f"缓存里没有 {p['image']}")
        if times != sorted(times):
            errors.append(f"{rid}: 相册没按时间排")
        days = {p["time"][:10] for p in al}
        cities = {p["city"] for p in al}
        a = r["answers"]
        if r["type"] == "when" and (len(a) != 1 or a[0] not in days or a[0] > r["today"]):
            errors.append(f"{rid}: when 答案 {a} 不是相册里的某一天")
        if r["type"] == "count" and (len(a) != 1 or not str(a[0]).isdigit() or int(a[0]) < 1):
            errors.append(f"{rid}: count 答案 {a}")
        if r["type"] == "where" and (not a or not set(a) <= cities):
            errors.append(f"{rid}: where 答案 {a} 不在相册城市 {sorted(cities)} 里")
        if r["type"] == "exists" and a not in (["yes"], ["no"]):
            errors.append(f"{rid}: exists 答案 {a}")
        if r["type"] == "none" and a:
            errors.append(f"{rid}: none 题不该有答案")
    for name, raw in pages.items():
        if name not in used_pages:
            errors.append(f"页面 {name} 没有题用")
        for b in BANNED:
            if b in text_of(raw):
                errors.append(f"页面 {name} 出现真实品牌 {b}")
    n = len(rows)
    if not 0.12 <= kinds.get("none", 0) / max(1, n) <= 0.18:
        warns.append(f"none 占 {kinds.get('none', 0)}/{n}")
    for w in sorted(set(warns))[:10]:
        print("警告：", w)
    for e in errors:
        print("错：", e)
    print(f"album: {n} 题，{len(albums)} 本相册（{', '.join(f'{k} {len(v)} 张' for k, v in albums.items())}），"
          f"题型 {dict(sorted(kinds.items()))}，{len(pages)} 个页面 —— {'OK' if not errors else f'{len(errors)} 处错'}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
