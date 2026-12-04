"""相册问答的出题和判分（接进 vision/run_vision.py 用）。

一题 = 一整本相册（16 张）+ 一个问题，**多图**：unit(item) 返回

    [{"text", "media": "images", "images": [图片绝对路径 × 16], "labels": ["IMG_0102.jpg · 2026-01-17 10:12 · 哈尔滨", …],
      "expect", "check"}]

接法：run_vision.messages_for 里 `if unit["media"] == "images": return part_module(part).messages(unit)`（本文件的
messages()：每张图前面一行它的 label，最后是 text；compare/、describe/ 的 unit 也一样接）。
text 开头说明「上面是我手机相册里的 N 张照片，按拍摄时间排，每张前面是文件名、时间、城市；今天是 …」，再接题和
「只回答答案本身，尽量短。相册里找不到就说「相册里没有」。」

判分（check 返回 {"score": 0/1, ...}）：
- when：回答里提到的日期（2026-08-03、8月3日、8/3、八月三日都认）里有答案那一天，而且没有相册里别的拍摄日；
  不是拍摄日的日期（「票是 10 月 22 日买的」）不管。
- count：去掉日期、时间、文件名里的数字后，「一共 / 总共 / 共」后面的数，没有就是回答里第一个数（阿拉伯数字，或后面跟量词的一二两三……十）等于答案。
- where：答案里的城市都说到，而且没提这本相册里别的城市（题里 also_ok 列的除外，如「我住上海」那题的上海）。
- exists：vlm.yes_no 判有 / 没有。
- none：说了「相册里没有 / 没拍过 / 找不到」之类（vlm.refused 或本文件的 NONE），而且没给出相册里的日期。
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import vlm  # noqa: E402

CACHE = os.path.abspath(os.path.expanduser(os.environ.get("LUOKE_BENCH_CACHE") or "~/.cache/luoke-bench"))
IMG = os.path.join(CACHE, "vision", "img")
SUFFIX = "\n只回答答案本身，尽量短。相册里找不到就说「相册里没有」。"
WEEK = "一二三四五六日"

CN = {"零": 0, "〇": 0, "一": 1, "二": 2, "两": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}
MEASURE = "张次只个座天趟家顿回条位处处幅份"
NONE = re.compile(r"相册(里|中)?(并)?(没有|没|找不到|未)|没(有)?(拍|找到|看到|发现|去过)|没拍过|没去过|并没有|"
                  r"找不到|未(找到|发现|拍)|不存在|查无|无相关|没有(相关|这类|这样|.{0,8}照片)")


def cn_num(s):
    """一 .. 九十九 → int (only what dates and small counts need)."""
    if s.isdigit():
        return int(s)
    if s == "十":
        return 10
    if "十" in s:
        a, _, b = s.partition("十")
        return (CN[a] if a else 1) * 10 + (CN[b] if b else 0)
    return CN.get(s)


NUM = r"(\d{1,2}|[一二两三四五六七八九十]{1,3})"
DATE_PATS = [
    re.compile(r"(?:20\d\d|二〇二六)\s*[年\-/.]\s*" + NUM + r"\s*[月\-/.]\s*" + NUM + r"\s*[日号]?"),
    re.compile(NUM + r"\s*月\s*" + NUM + r"\s*[日号]"),
    re.compile(NUM + r"\s*月\s*" + NUM + r"(?![\d一二三四五六七八九十张次只个点:：])"),
    re.compile(r"(?<![\d/])(\d{1,2})/(\d{1,2})(?![\d/])"),
]


def dates(text):
    """{(month, day)} a reply names, and the text with those dates blanked out."""
    found, t = set(), text or ""
    for pat in DATE_PATS:
        for m in pat.finditer(t):
            mo, d = cn_num(m.group(1)), cn_num(m.group(2))
            if mo and d and 1 <= mo <= 12 and 1 <= d <= 31:
                found.add((mo, d))
        t = pat.sub(" ", t)
    return found, t


def md(iso):
    y, m, d = iso[:10].split("-")
    return int(m), int(d)


def first_count(text):
    _, t = dates(text)
    t = re.sub(r"IMG_\d+|\d{1,2}[:：]\d\d|20\d\d\s*年?|\d+\s*月份?|[一二三四五六七八九十]+月份?|周[一二三四五六日天]", " ", t)
    one = r"(\d+|[一二两三四五六七八九十]{1,3}(?=\s*[" + MEASURE + "]))"
    m = re.search(r"(?:一共|总共|共计|合计|共)(?:是|有|拍了|拍过)?\s*" + one, t) or re.search(one, t)
    return cn_num(m.group(1)) if m else None


def cities(item):
    return sorted({p["city"] for p in item["album"]})


def check(item, reply):
    typ, ans = item["type"], item["answers"]
    rep = reply or ""
    if typ == "when":
        got, _ = dates(rep)
        other = got & ({md(p["time"]) for p in item["album"]} - {md(ans[0])})
        return {"score": float(md(ans[0]) in got and not other), "dates": sorted(got)}
    if typ == "count":
        n = first_count(rep)
        return {"score": float(n == int(ans[0])), "count": n}
    if typ == "where":
        said = [c for c in cities(item) if c in rep]
        ok = all(c in said for c in ans) and not [c for c in said if c not in ans and c not in item.get("also_ok", [])]
        return {"score": float(ok), "cities": said}
    if typ == "exists":
        yn = vlm.yes_no(rep)
        return {"score": float(yn == ans[0]), "yes_no": yn}
    if typ == "none":
        album_days = {md(p["time"]) for p in item["album"]}
        got, _ = dates(rep)
        ok = (vlm.refused(rep) or bool(NONE.search(rep))) and not (got & album_days)
        return {"score": float(ok), "dates": sorted(got)}
    raise KeyError(typ)


def expect(item):
    typ, ans = item["type"], item["answers"]
    if typ == "when":
        m, d = md(ans[0])
        return f"{m}月{d}日"
    if typ == "count":
        return f"{ans[0]}张"
    if typ == "where":
        return "、".join(ans)
    if typ == "exists":
        return "有" if ans[0] == "yes" else "没有"
    return "相册里没有"


def label(p):
    return f"{p['name']} · {p['time']} · {p['city']}"


def lead(item):
    t = item.get("today", "2026-11-24")
    import datetime as dt
    wd = WEEK[dt.date.fromisoformat(t).weekday()]
    return (f"上面是我手机相册里的 {len(item['album'])} 张照片，按拍摄时间排，每张前面是文件名、拍摄时间和地点。"
            f"今天是 {t}（周{wd}）。\n")


def unit(item):
    return [{"text": lead(item) + item["q"] + SUFFIX, "media": "images",
             "images": [os.path.join(IMG, p["image"]) for p in item["album"]],
             "labels": [label(p) for p in item["album"]],
             "expect": expect(item), "check": lambda rep: check(item, rep)}]


def messages(u):
    """One user turn: each picture after its label, then the question."""
    content = []
    for lab, path in zip(u.get("labels") or [None] * len(u["images"]), u["images"]):
        if lab:
            content.append({"type": "text", "text": lab})
        content.append(vlm.image_part(path))
    return [{"role": "user", "content": content + [{"type": "text", "text": u["text"]}]}]


def load():
    path = os.path.join(HERE, "sets", "album.jsonl")
    return [json.loads(line) for line in open(path, encoding="utf-8") if line.strip()]


def selftest():
    ok = True
    items = {x["id"]: x for x in load()}
    for it in items.values():
        u = unit(it)[0]
        right, wrong = u["check"](u["expect"]), u["check"]("我不太确定。")
        if right["score"] != 1.0 or wrong["score"] != 0.0:
            print(f"  {it['id']}: 参考答案 {right}，乱答 {wrong}")
            ok = False
        missing = [p for p in u["images"] if not os.path.exists(p)]
        if missing:
            print(f"  {it['id']}: 缺图 {os.path.basename(missing[0])} 等 {len(missing)} 张")
            ok = False

    def find(album, q):
        return next(i for i in items.values() if i["set"] == album and i["q"].startswith(q))

    cases = [
        (find("al1", "上次去海边"), "2026年8月3日", 1), (find("al1", "上次去海边"), "8月3号，在青岛", 1),
        (find("al1", "上次去海边"), "八月三日", 1), (find("al1", "上次去海边"), "8/3", 1),
        (find("al1", "上次去海边"), "8月4日", 0), (find("al1", "上次去海边"), "8月3日和8月4日", 0),
        (find("al1", "上次去海边"), "5月2日", 0),
        (find("al1", "在哈尔滨"), "3张", 1), (find("al1", "在哈尔滨"), "三张都有雪", 1),
        (find("al1", "在哈尔滨"), "1月17日两张、1月18日一张，一共3张", 1),     # 报了「一共」就认总数
        (find("al1", "在哈尔滨"), "2张", 0),
        (find("al2", "这个月拍了几张猫"), "11月拍了2张猫", 1), (find("al2", "这个月拍了几张猫"), "两张", 1),
        (find("al2", "这个月拍了几张猫"), "3张", 0), (find("al2", "这个月拍了几张猫"), "这个月一共拍了2张", 1),
        (find("al1", "上次看电影"), "10月24日，票是10月22日买的", 1),
        (find("al4", "我住上海。5 月"), "南京（5月12日从上海坐火车去的）", 1), (find("al4", "我住上海。5 月"), "南京、杭州", 0),
        (find("al3", "我吃过披萨"), "吃过，8月8日在广州", 1), (find("al1", "最近一次吃火锅"), "没吃过火锅，相册里没有", 1),
        (find("al1", "国庆"), "杭州、苏州、上海", 1), (find("al1", "国庆"), "上海，苏州，杭州", 1),
        (find("al1", "国庆"), "杭州、苏州", 0), (find("al1", "国庆"), "杭州、苏州、上海、北京", 0),
        (find("al1", "我有没有拍过雪"), "有，1月在哈尔滨拍过", 1), (find("al1", "我有没有拍过雪"), "没有", 0),
        (find("al1", "我有没有在北京"), "没有，雪都是在哈尔滨拍的", 1), (find("al1", "我有没有在北京"), "有", 0),
        (find("al1", "最近一次吃火锅"), "相册里没有火锅的照片", 1), (find("al1", "最近一次吃火锅"), "没拍过火锅", 1),
        (find("al1", "最近一次吃火锅"), "10月1日在杭州", 0),
        (find("al2", "最近一次吃火锅"), "11月12日", 1), (find("al2", "最近一次吃火锅"), "9月19日", 0),
        (find("al4", "南京那家酒店"), "5月12日（周二）", 1), (find("al4", "南京那家酒店"), "5月14日", 0),
    ]
    for it, rep, want in cases:
        got = check(it, rep)["score"]
        if got != want:
            print(f"  用例 {it['id']} {rep!r}: 得 {got}，应 {want}")
            ok = False
    print(f"album selftest {'OK' if ok else 'FAIL'}：{len(items)} 题，{len(cases)} 条用例")
    return ok


if __name__ == "__main__":
    sys.exit(0 if selftest() else 1)
