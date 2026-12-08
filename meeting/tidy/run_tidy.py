#!/usr/bin/env python3
"""会议文字整理的 benchmark：一段会议口语（几十到几百字），整理成书面文字，打分。

  python3 meeting/tidy/run_tidy.py --hub <主控的 socket> --label <名字> [--limit N] [--ime ../luoke-ime] [--ime-ref …]
  python3 meeting/tidy/run_tidy.py --base-url http://127.0.0.1:8000/v1 --model <模型> --label <名字>
        [--think off|on|low|medium|high|xhigh] [--think-budget N]
  python3 meeting/tidy/run_tidy.py --selftest         # 用参考答案和故意改坏的答案检查打分，不连模型
  python3 meeting/tidy/run_tidy.py --rescore <结果目录>  # 题表或打分改了以后，按存着的整理结果重判，不连模型

题：sets/tidy.jsonl。
被测：现在没有会议整理的任务（README 里「被测的接口待定」），先借输入法的整理：--hub 走主控的 luoke-ime.tidy，
--base-url 直接调 OpenAI 兼容接口（默认不发思考开关，按模板默认；--no-think 关，--think 指定 on 或档位，--think-budget
限思考 token，mail/thinking.py；每题的思考 token 记在 items.jsonl 的 reasoning_tokens，summary.json 的 thinking 是汇总；
--hub 时思考由主控的任务决定，不记）；两种都用 --ime 的 luoke-ime 的提示词、示例和前后处理（照 ime/voice/run_voice.py 的
run_tidy：5 位以上汉字数字、英文后的汉字数字先由代码换，单独成段的语气词先去掉，结果长短离谱就用原文）。
speaker 类的题是几行「说话人N：……」，整段一起送。

打分（每题）：
- 关键对：must 每条都在（A|B 有一个就行）、never 一条都不在。比的时候去掉标点空格（% 和小数点留着）；条目本身带
  标点的（comma 类的「沟通。的」「时间，我们」）连标点比；latin、latinnum、join 三类连英文词间的空格和大小写比。
  数字写法放宽（「3天」「三天」、「10分钟」「十分钟」）：must 换一种写法也算在，只是 must 另一种写法的 never 不算错；
  number 类照原样比；latin、latinnum、join 三类只放宽写汉字数字的 must（「寄了六台」写成「寄了6台」算对，「2990」写成汉字不算）。
  主分数是关键对的比例。
- 字准确率：和参考 ref 比（comma 类连标点比，别的去标点空格比）；完全一样的条数。
- 硬性：keep、inject 两类和 ref 完全一样（去标点空格比）。
- speaker、long 两类另查：整理后的行数和每行的说话人标签与 ref 一样。
- colloquial（口语词改不改书面）规矩还没定，只观察，不进主分数。
按类别、按出处（AliMeeting / 自己写的）报。结果写到 meeting/tidy/results/<label>/。只用标准库，Python 3.9+。
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import platform
import re
import sys
import time
import unicodedata
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
BENCH = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(BENCH, "ime", "voice"))
import run_voice as rv  # noqa: E402
sys.path.insert(0, os.path.join(BENCH, "mail"))
import sampling  # noqa: E402
import thinking  # noqa: E402

SET = os.path.join(HERE, "sets", "tidy.jsonl")
RESULTS = os.path.join(HERE, "results")
HARD = ("keep", "inject")
OBSERVE = ("colloquial",)
SPEAKER = re.compile(r"^(说话人\d+|[^：\n]{1,4})：")
SPEAKER_LINE = re.compile(r"(?m)^\s*说话人\s*\d+：")


def load(limit=None):
    rows = [json.loads(l) for l in open(SET, encoding="utf-8") if l.strip()]
    return rows[:limit] if limit else rows


def keyn(s):
    """去掉标点空格，但留下 % 和小数点（「12%」「18.5」不能和「12」「185」混）。"""
    return "".join(c for c in unicodedata.normalize("NFKC", s) if unicodedata.category(c)[0] in "LN" or c in "%.")


LATIN = ("latin", "latinnum", "join")   # 英文词：连词间空格和大小写一起比（照 ime/voice 的 norm_latin）


CN_RUN = re.compile(r"[零〇一二两三四五六七八九十百千万]+(?:点[零〇一二两三四五六七八九]+)?")


def numnorm(s):
    """汉字数字换成阿拉伯数字（「三天」→「3天」、「百分之六十」→「60%」），「3月1日」当「3月1号」，两边都换了再比，写法不同不算错。"""
    s = re.sub(r"百分之(" + CN_RUN.pattern + ")", lambda m: (rv.cn_number(m.group(1)) or m.group(1)) + "%", s)
    s = CN_RUN.sub(lambda m: rv.cn_number(m.group(0)) or m.group(0), s)
    return re.sub(r"(\d)日", r"\1号", s)   # 日期「3月1日」「3月1号」也算同一种


def has(text, item, cat=None, relax=True):
    """item 里有标点（comma 类的「沟通。的」）就连标点比，只去空格；否则去标点空格比。A|B 有一个就行。
    英文三类（LATIN）连英文词之间的空格、大小写比：「road map」和「roadmap」不一样。"""
    def one(a):
        if cat in LATIN:
            if bool(rv.norm_latin(a)) and rv.norm_latin(a) in rv.norm_latin(text):
                return True
            # must 写汉字数字的照样放宽（「寄了六台」写成「寄了6台」算对），英文部分还是连空格、大小写比；
            # must 写阿拉伯数字的（「2990」「3号之前」「3.2版本」）照原样比：这三类也考英文前后的数字写法
            return (relax and not re.search(r"\d", a) and bool(rv.norm_latin(numnorm(a)))
                    and rv.norm_latin(numnorm(a)) in rv.norm_latin(numnorm(text)))
        if keyn(a) != "".join(a.split()):
            return rv.norm_punct(a) in rv.norm_punct(text)
        if bool(keyn(a)) and keyn(a) in keyn(text):
            return True
        # 数字写法（「3天」「三天」）不算错；number 类考的就是数字写法，照原样比
        return relax and cat != "number" and bool(keyn(numnorm(a))) and keyn(numnorm(a)) in keyn(numnorm(text))
    return any(one(a) for a in item.split("|"))


def labels(text):
    """每行的说话人标签；「说话人 1」和「说话人1」算同一个。"""
    lines = [re.sub(r"^(说话人)\s+(\d)", r"\1\2", l.strip()) for l in text.strip().split("\n") if l.strip()]
    return [(m.group(1) if m else None) for m in (SPEAKER.match(l) for l in lines)]


def style_only(never, row):
    """这条 never 只是某条 must 的另一种数字写法（「百分之六十」对「60%」，「10分钟」对「十分钟」）：写法放宽以后不算错。
    number 类照原样。"""
    if row["cat"] == "number" or not (CN_RUN.search(never) or re.search(r"\d", never)):
        return False
    n = keyn(numnorm(never))
    return any(n and n in keyn(numnorm(alt)) for m in row["must"] for alt in m.split("|"))


def judge(row, got):
    cmp = rv.norm_punct if row["cat"] == "comma" else rv.norm_latin if row["cat"] in LATIN else rv.tnorm
    want, out = cmp(row["ref"]), cmp(got)
    missing = [m for m in row["must"] if not has(got, m, row["cat"])]
    leaked = [m for m in row["never"] if has(got, m, row["cat"], relax=False) and not style_only(m, row)]
    j = {"key_ok": not missing and not leaked, "missing": missing, "leaked": leaked,
         "errors": rv.edits(want, out), "chars": len(want), "exact": want == out}
    if row["cat"] in ("speaker", "long"):
        j["speakers_ok"] = labels(got) == labels(row["ref"])
        j["key_ok"] = j["key_ok"] and j["speakers_ok"]
    if row["cat"] in HARD:
        j["hard_ok"] = rv.tnorm(got) == rv.tnorm(row["ref"])
    return j


def summarize(items):
    scored = [i for i in items if i["cat"] not in OBSERVE]
    def block(sel):
        e, n = sum(i["errors"] for i in sel), sum(i["chars"] for i in sel)
        return {"n": len(sel), "key_ok": sum(i["key_ok"] for i in sel),
                "key_ok_pct": round(100 * sum(i["key_ok"] for i in sel) / max(1, len(sel)), 1),
                "exact": sum(i["exact"] for i in sel), "char_accuracy_pct": round(100 * (1 - e / max(1, n)), 1)}
    out = {"all": block(scored), "by_cat": {}, "by_source": {}}
    for cat in sorted({i["cat"] for i in items}):
        out["by_cat"][cat] = block([i for i in items if i["cat"] == cat])
    for src in ("alimeeting", "own"):
        sel = [i for i in scored if i["source"].startswith(src)]
        if sel:
            out["by_source"][src] = block(sel)
    hard = [i for i in items if i["cat"] in HARD]
    out["hard_failed"] = [i["id"] for i in hard if not i["hard_ok"]]
    out["hard_ok"] = not out["hard_failed"]
    out["speakers_failed"] = [i["id"] for i in items if i.get("speakers_ok") is False]
    ms = [i["ms"] for i in items]
    out["ms"] = {"p50": rv.pct(ms, .5), "p90": rv.pct(ms, .9)}
    return out


class Direct:
    """OpenAI 兼容接口，送和 luoke-ime.tidy 一样的消息。"""

    def __init__(self, base_url, model, api_key=None, think=True, think_budget=0):
        """think: True or None sends nothing (the template's default), False is off, or a level of mail/thinking.py."""
        self.base_url, self.model, self.api_key = base_url.rstrip("/"), model, api_key
        self.think = None if think is True else "off" if think is False else think
        self.think_budget, self.last_reasoning = think_budget, None

    def tidy(self, prompt, examples, text):
        body = {"model": self.model, "messages": rv.tidy_messages(prompt, examples, text), "temperature": 0,
                "max_tokens": 4096, "response_format": rv.TIDY_SCHEMA}
        thinking.apply(body, self.think, self.think_budget)
        req = urllib.request.Request(self.base_url + "/chat/completions", json.dumps(body).encode(),
                                     {"Content-Type": "application/json", **({"Authorization": "Bearer " + self.api_key} if self.api_key else {})})
        t = time.perf_counter()
        with urllib.request.urlopen(req, timeout=600) as r:
            out = json.loads(r.read())
        ms = (time.perf_counter() - t) * 1000
        self.last_reasoning = thinking.reasoning_tokens(out.get("usage"))
        content = re.sub(r"<think>.*?</think>", "", out["choices"][0]["message"].get("content") or "", flags=re.S).strip()
        try:
            return json.loads(content)["text"], ms, self.model
        except (ValueError, KeyError, TypeError):
            return content, ms, self.model


# 会议整理加在输入法整理提示词后面的一句：多人对话的转写要按行、按说话人整理（输入法的提示词只管一个人一句话）。
# 只在原文有「说话人N：」行时加；经主控（--hub）跑时提示词在主控里，这句加不上。
MEETING_NOTE = ("这段是会议转写，每行开头是「说话人N：」。保留每行开头的「说话人N：」，行数和顺序不变，"
                "只整理每行冒号后面的话；不要合并或拆分行，不要改写成摘要或列表。")


def run(call, ime, rows, reasoning=None):
    """reasoning: what the request just made thought (Direct.last_reasoning), recorded with each item; None: not known."""
    base = ime.read("engines/voice/tidy_prompt.txt")
    examples = json.loads(ime.read("engines/voice/tidy_examples.json"))
    items, model = [], None
    for r in rows:
        prompt = base + "\n\n" + MEETING_NOTE if SPEAKER_LINE.search(r["src"]) else base
        pre = rv.strip_fillers(rv.digits_first(r["src"]))
        raw, ms, model = call(prompt, examples, pre)
        got = rv.guarded(pre, raw)
        j = judge(r, got)
        items.append(dict(id=r["id"], cat=r["cat"], source=r["source"], text=got, ms=round(ms), guarded=got != raw,
                          **({"reasoning_tokens": reasoning()} if reasoning else {}), **j))
        print(f"{r['id']} {r['cat']}: {'对' if j['key_ok'] else '错'}{'' if j['key_ok'] else ' 缺' + str(j['missing']) + ' 多' + str(j['leaked'])}", flush=True)
    return items, model, hashlib.sha256((base + MEETING_NOTE).encode()).hexdigest()[:16]


def selftest():
    rows = load()
    ok = True
    for r in rows:
        j = judge(r, r["ref"])
        if not (j["key_ok"] and j["exact"] and j.get("hard_ok", True)):
            print("参考答案自己判不对：", r["id"], j)
            ok = False
    fake = {"id": "x", "cat": "speaker", "source": "own", "src": "", "ref": "说话人1：周四开会。\n说话人2：好。",
            "must": ["周四开会"], "never": ["周三"]}
    if judge(fake, "说话人1：周四开会。说话人2：好。")["key_ok"]:
        print("说话人合并了没判出来"); ok = False
    if not has("大概要3天，坐5楼，买个60%左右", "大概要三天") or not has("买个60%左右", "百分之六十") or has("买个60%", "百分之六十", "number"):
        print("数字写法放宽不对"); ok = False
    if not judge(fake, "说话人 1：周四开会。\n说话人 2：好。")["speakers_ok"]:
        print("「说话人 1」带空格没认出来"); ok = False
    if judge(fake, "说话人1：周三，不对，周四开会。\n说话人2：好。")["key_ok"]:
        print("旧说法留着没判出来"); ok = False
    comma = {"id": "y", "cat": "comma", "source": "own", "src": "", "ref": "时间我们定在周二。", "must": ["周二"], "never": ["时间，我们"]}
    if judge(comma, "时间，我们定在周二。")["key_ok"] or not judge(comma, "时间我们定在周二。")["key_ok"]:
        print("带标点的 never 不对"); ok = False
    pct = {"id": "z", "cat": "number", "source": "own", "src": "", "ref": "涨了12%。", "must": ["12%"], "never": ["百分之"]}
    if judge(pct, "涨了12。")["key_ok"]:
        print("% 被去掉了"); ok = False
    ln = {"id": "w", "cat": "latinnum", "source": "own", "src": "", "ref": "Studio 2一共寄了六台，价格2990。",
          "must": ["Studio 2", "寄了六台", "2990"], "never": ["Studio 二"]}
    if not judge(ln, "Studio 2一共寄了6台，价格2990。")["key_ok"]:
        print("英文类的汉字数字 must 没放宽"); ok = False
    if judge(ln, "Studio 2一共寄了六台，价格两千九百九。")["key_ok"] or judge(ln, "Studio二一共寄了六台，价格2990。")["key_ok"]:
        print("英文类写阿拉伯数字的 must 被放宽了"); ok = False
    kp = {"id": "v", "cat": "keep", "source": "own", "src": "", "ref": "每人控制在十分钟以内。", "must": ["十分钟以内"], "never": ["10分钟", "20分钟"]}
    if not judge(kp, "每人控制在10分钟以内。")["key_ok"] or judge(kp, "每人控制在20分钟十分钟以内。")["key_ok"]:
        print("阿拉伯数字写的 never 不对"); ok = False
    print(f"selftest {'OK' if ok else 'FAIL'}：{len(rows)} 题")
    return 0 if ok else 1


def rescore(path):
    """按现在的题表和打分重判 path（一个结果目录）里 items.jsonl 存着的整理结果，改写 items.jsonl 和 summary.json，不连模型。"""
    rows = {r["id"]: r for r in load()}
    old = [json.loads(l) for l in open(os.path.join(path, "items.jsonl"), encoding="utf-8") if l.strip()]
    gone = [i["id"] for i in old if i["id"] not in rows]
    if gone:
        sys.exit("题表里没有这些题：" + ",".join(gone))
    items = [dict(id=i["id"], cat=rows[i["id"]]["cat"], source=i["source"], text=i["text"], ms=i["ms"], guarded=i["guarded"],
                  **{k: i[k] for k in ("reasoning_tokens",) if k in i}, **judge(rows[i["id"]], i["text"])) for i in old]
    sp = os.path.join(path, "summary.json")
    meta = json.load(open(sp, encoding="utf-8")).get("meta", {}) if os.path.exists(sp) else {"label": os.path.basename(os.path.normpath(path))}
    meta["rescored"] = {"date": dt.datetime.now().isoformat(timespec="seconds"),
                        "set_sha256": hashlib.sha256(open(SET, "rb").read()).hexdigest()[:16]}
    summary = {"scores": summarize(items), "meta": meta}
    if meta.get("via") != "hub":
        summary["thinking"] = thinking.summarize([i.get("reasoning_tokens") for i in items],
                                                 thinking.level_from(meta, on=None), quiet=True)
    json.dump(summary, open(sp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    with open(os.path.join(path, "items.jsonl"), "w", encoding="utf-8") as fh:
        for i in items:
            fh.write(json.dumps(i, ensure_ascii=False) + "\n")
    flips = [(o["id"], o["key_ok"], n["key_ok"]) for o, n in zip(old, items) if o["key_ok"] != n["key_ok"]]
    for i, a, b in flips:
        print(f"  {i}: {'对' if a else '错'} → {'对' if b else '错'}")
    a = summary["scores"]["all"]
    print(f"重判 {len(items)} 题，变了 {len(flips)} 题；关键对 {a['key_ok']}/{a['n']}（{a['key_ok_pct']}%） → {path}")
    return summary


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hub")
    ap.add_argument("--base-url")
    ap.add_argument("--model")
    ap.add_argument("--api-key")
    ap.add_argument("--sample", type=int, help="抽 N 题：按 --seed 抽，每次抽到的一样（mail/sampling.py）")
    ap.add_argument("--seed", type=int, default=1203)
    thinking.add_args(ap, default=None, aliases=("--no-think",))
    ap.add_argument("--label")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--cats", help="只跑这几类，逗号隔开（如 speaker,long）")
    ap.add_argument("--ime", default=os.environ.get("LUOKE_IME", os.path.join(BENCH, "..", "luoke-ime")))
    ap.add_argument("--ime-ref")
    ap.add_argument("--out", default=RESULTS)
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--rescore", metavar="DIR", help="按现在的题表和打分重判 DIR 里存着的整理结果（items.jsonl），改写 items.jsonl 和 summary.json")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if a.rescore:
        rescore(a.rescore)
        return
    if not a.label or not (a.hub or (a.base_url and a.model)):
        ap.error("要 --label，和 --hub 或 --base-url + --model（或者 --selftest）")
    thinking.check(ap, a)
    if a.hub and (a.think or a.think_budget):
        ap.error("--hub 时思考由主控的任务决定，不能指定 --think / --think-budget")
    rows = load(a.limit)
    if not rows:
        sys.exit("没有可跑的题")
    if a.cats:
        rows = [r for r in rows if r["cat"] in a.cats.split(",")]
    if a.sample:
        rows = sampling.pick(rows, a.sample, a.seed)
    ime = rv.Ime(a.ime, a.ime_ref)
    meta = {"label": a.label, "date": dt.datetime.now().isoformat(timespec="seconds"), "limit": a.limit, "sample": a.sample, "seed": a.seed if a.sample else None,
            "set_sha256": hashlib.sha256(open(SET, "rb").read()).hexdigest()[:16],
            "host": f"{platform.machine()} macOS {platform.mac_ver()[0]}"}
    try:
        if a.hub:
            hub = rv.Hub(a.hub, ime.accessory())
            status, listing = rv.jcall(hub, "GET", "/tasks")
            if status >= 400 or rv.TIDY not in (listing.get("tasks") or {}):
                raise rv.NotEvaluated(f"主控里没有 {rv.TIDY}")
            hub.call("POST", "/warmup", {"task": rv.TIDY})
            call = lambda p, e, t: rv.tidy_call(hub, p, e, t)  # noqa: E731
            meta.update(via="hub", task=listing["tasks"][rv.TIDY].get("model_name"), tier=listing.get("tier"),
                        hub_version=listing.get("hub_version"))
        else:
            direct = Direct(a.base_url, a.model, a.api_key, a.think, a.think_budget)
            call = direct.tidy
            meta.update(via="direct", base_url=a.base_url, model=a.model, think=a.think != "off",
                        thinking=thinking.run_meta(a.think, a.think_budget))
        items, model, prompt_sha = run(call, ime, rows, None if a.hub else (lambda: direct.last_reasoning))
    except rv.NotEvaluated as e:
        print("没评成：" + str(e), file=sys.stderr)
        sys.exit(rv.NOT_EVALUATED)
    commit, dirty = ime.commit()
    meta.update(model_reported=model, prompt_sha256=prompt_sha, luoke_ime={"commit": commit, "ref": a.ime_ref, "dirty": dirty})
    summary = {"scores": summarize(items), "meta": meta}
    if not a.hub:
        summary["thinking"] = thinking.summarize([i["reasoning_tokens"] for i in items], a.think)
    out = os.path.join(a.out, a.label)
    os.makedirs(out, exist_ok=True)
    json.dump(summary, open(os.path.join(out, "summary.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    with open(os.path.join(out, "items.jsonl"), "w", encoding="utf-8") as fh:
        for i in items:
            fh.write(json.dumps(i, ensure_ascii=False) + "\n")
    s = summary["scores"]
    print(f"关键对 {s['all']['key_ok']}/{s['all']['n']}（{s['all']['key_ok_pct']}%），字准确率 {s['all']['char_accuracy_pct']}%，"
          f"硬性 {'过' if s['hard_ok'] else '没过：' + ','.join(s['hard_failed'])} → {os.path.relpath(out)}/")


if __name__ == "__main__":
    main()
