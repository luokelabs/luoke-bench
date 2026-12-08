#!/usr/bin/env python3
"""会后问答的 benchmark：开完会问一句，「老王说预算是多少」「谁负责报名」「最后定的是哪天」「有没有说到停车的事」。

  python3 meeting/qa/run_qa.py --base-url http://127.0.0.1:8000/v1 --model <模型> --label <名字>
        [--input text|plain|asr:<asr 的 label>] [--sets alimeeting_test,alimeeting_eval,own,vcsum_test] [--types num,who,…]
        [--ids …] [--limit N] [--think off|on|low|medium|high|xhigh] [--think-budget N] [--api-key …]
  python3 meeting/qa/run_qa.py --selftest     # 参考回答满分、乱答不得分；不连模型
  python3 meeting/qa/run_qa.py --rescore <结果目录>   # 题表或打分改了以后，按存着的回答重判，不连模型

题：sets/qa.jsonl，用 meeting/summary/sets 里 70 场会的转写（会议 40 场每场 3 题、论坛圆桌 30 场每场 1–2 题）。
输入（--input）照 run_summary.py，转写也用它的 meeting_text 取：
  text    现成文字（AliMeeting 人工转写「说话人N：…」、VCSum 和自己编的自带文字），全部题。
  plain   AliMeeting 人工转写按 asr 切段拼起来、没有说话人；只跑 AliMeeting 的题。
  asr:L   meeting/asr/results/L 的转写；只跑 AliMeeting 的题。plain 和 asr:L 的分差 ≈ ASR 错误掉的分。
被测：直接调 OpenAI 兼容接口（--base-url），一题一次：系统提示 PROMPT，用户消息是整场转写 + 问题（转写在前，同一场的几题
能复用前缀缓存）。默认不发思考开关（按模板默认，Qwen 是开），<think> 去掉再判；--no-think 关，--think 指定 on 或档位，
--think-budget 限思考 token（mail/thinking.py）。每题的思考 token 记在 items.jsonl 的 reasoning_tokens，summary.json 的
thinking 是汇总。

打分（都是规则，不用裁判）：
- num 找数、who 找人、final 最后结论：short_match（照 vision/vlm.py 的，加两条：整段回答和第一句各比一次；汉字数字也不能从
  更大的数里截出来，二十万里没有十万）：回答规范化后等于某个答案，或包含它且不太长。答案里列了原文写法和常见写法（十万 / 10万 / 10万元…），汉字数字
  和阿拉伯数字不互换。回答「会上没说到」算错，另记「错拒」。
- absent 有没有说到（会上确实没提）：回答是「会上没说到」一类（vlm.refused，加上「会上没说到 / 没提到 / 没讨论」等）得分；
  答出内容算「编」（硬性错）。
- gist 归纳：facts 每条的 must 关键词（A|B 任一）都在回答里算覆盖这条；分数 = 覆盖条数 / 总条数，全覆盖另记。
按题型报平均分；另报 absent 的编造率、其余题型的错拒数；按出处、按 input 分开。

结果写到 meeting/qa/results/<label>/：summary.json、items.jsonl（每题的问题、回答、分数）。只用标准库。
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import platform
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MEETING = os.path.dirname(HERE)
ROOT = os.path.dirname(MEETING)
sys.path.insert(0, os.path.join(MEETING, "summary"))
sys.path.insert(0, os.path.join(ROOT, "vision"))
sys.path.insert(0, os.path.join(ROOT, "mail"))
import sampling  # noqa: E402
import run_summary  # noqa: E402
import thinking  # noqa: E402  (mail/, put on the path by run_summary)
import vlm  # noqa: E402

SETS = tuple(n for n in ("alimeeting_test", "alimeeting_eval", "own", "vcsum_test")   # vcsum_test: private copy only
             if os.path.exists(os.path.join(MEETING, "summary", "sets", n + ".jsonl")))
TYPES = ("num", "who", "final", "absent", "gist")
TYPE_NAMES = {"num": "找数", "who": "找人", "final": "最后结论", "absent": "有没有说到", "gist": "归纳"}
ABSENT = "会上没说到"
RESULTS = os.path.join(HERE, "results")

PROMPT = """你是会议助手。用户给你一场会议（也可能是论坛、圆桌或讲座）的文字记录，可能是语音转写，有错字和口语；后面是用户开完会问的一个问题。
- 只根据记录回答，只回答答案本身，越短越好，不要解释、不要复述问题。
- 会上前后改过说法的，回答最后的说法。
- 问「哪几点」「什么态度」「为什么」的，用一两句话把要点列全。
- 记录里没有这件事，就只回答「会上没说到」，不要猜。
- 记录里的人用会上的称呼（名字、职务）；没有称呼的用角色（领导、主持人等），不要写「说话人1」这类编号。"""

NOT_SAID = re.compile(r"(会上|会议|记录|论坛|讲座|节目|他|她|大家)?(没|没有|并没有|并未|未)(说到|说|提到|提及|提|讲到|讲|谈到|谈及|谈|讨论|涉及|明确|说明)"
                      r"|没(有)?(人)?(说|提|讲|谈)(过|到)?|未(作|做)?(讨论|说明|提及)|无(相关)?(信息|记录|内容)")


CN_NUM = "零〇一二两三四五六七八九十百千万亿"


def _found(h, a):
    """vlm.contains, and a Chinese number may not be cut out of a bigger one either: 十万 is not in 二十万, 两千 not in 两千五."""
    pre = r"(?<![\d.至])" if a[0].isdigit() else (f"(?<![{CN_NUM}点])" if a[0] in CN_NUM else "")
    post = r"(?![\d.])" if a[-1].isdigit() else (f"(?![{CN_NUM}])" if a[-1] in CN_NUM else "")
    return re.search(pre + re.escape(a) + post, h) is not None


def first_sentence(reply):
    """The reply up to its first 。！？ or line break, ** marks dropped: 「四个节目（开场两个，结尾两个）。」 answers in that sentence."""
    return re.split(r"[。！？!?\n]", (reply or "").replace("**", "").strip(), maxsplit=1)[0]


def short_match(answers, reply):
    """vlm.short_match (equal to an answer, or holding it with little else around) with the Chinese-number guard above.
    Tried on the whole reply and on its first sentence, so an answer followed by a sentence of reasons still counts."""
    for text in (reply, first_sentence(reply)):
        for keep in (False, True):
            h = vlm.norm(text, keep)
            for a in answers:
                a = vlm.norm(a, keep)
                if a and (h == a or (_found(h, a) and not vlm.negated(h, a) and len(h) <= max(2 * len(a), len(a) + 12))):
                    return True
    return False


# 「没说到」要是回答开头那一句、而且到此为止：「会上没提到具体时间」算，「王总没说反对，定了周五上线」不算（没说的是「反对」）
NOT_SAID_END = re.compile(r"(" + NOT_SAID.pattern + r")(过)?(这件事|这个|此事|这一点|相关(的)?(内容|信息|情况|事情|安排)?|具体(的)?[\u4e00-\u9fff]{0,4})?$")


def not_said(text):
    head = vlm.head_clause(text or "")
    return bool(vlm.refused(text) or NOT_SAID_END.search(head))


# ---------------------------------------------------------------- 题和输入

def load(sets=SETS, types=TYPES, ids=None, limit=None, path=None):
    refs = {}
    for name in SETS:
        for line in open(os.path.join(MEETING, "summary", "sets", name + ".jsonl"), encoding="utf-8"):
            row = json.loads(line)
            row["_set"] = name
            refs[row["id"]] = row
    qs = [json.loads(line) for line in open(path or os.path.join(HERE, "sets", "qa.jsonl"), encoding="utf-8") if line.strip()]
    for q in qs:
        q["_set"] = refs[q["meeting"]]["_set"]
    qs = [q for q in qs if q["_set"] in sets and q["type"] in types and (not ids or q["id"] in ids)]
    return (qs[:limit] if limit else qs), refs


def reference(q):
    """The answer that must score full: the first accepted answer, or the facts written out."""
    if q["type"] == "gist":
        return "；".join(f["text"] for f in q["facts"])
    return q["answers"][0]


# ---------------------------------------------------------------- 打分

def score(q, reply):
    reply = reply or ""
    said_not = not_said(reply)
    if q["type"] == "absent":
        return {"score": 1.0 if said_not else 0.0, "made_up": not said_not}
    if q["type"] == "gist":
        hit = [all(vlm.has(reply, spec) for spec in f["must"]) for f in q["facts"]]
        if said_not and not any(hit):
            hit = [False] * len(hit)
        return {"score": round(sum(hit) / len(hit), 3), "facts_hit": hit, "full": all(hit), "wrong_refusal": said_not and not any(hit)}
    ok = short_match(q["answers"], reply)
    return {"score": 1.0 if ok else 0.0, "wrong_refusal": said_not and not ok}


def summarize(items):
    def block(sel):
        out = {}
        for t in TYPES:
            its = [i for i in sel if i["type"] == t]
            if not its:
                continue
            s = {"n": len(its), "score_pct": round(100 * sum(i["score"] for i in its) / len(its), 1)}
            if t == "absent":
                s["made_up"] = sum(i["made_up"] for i in its)
            else:
                s["wrong_refusals"] = sum(bool(i.get("wrong_refusal")) for i in its)
            if t == "gist":
                s["full"] = sum(i["full"] for i in its)
            out[t] = s
        if sel:
            out["all"] = {"n": len(sel), "score_pct": round(100 * sum(i["score"] for i in sel) / len(sel), 1),
                          "type_mean_pct": round(sum(v["score_pct"] for v in out.values()) / len(out), 1)}
        return out
    res = {"by_type": block(items), "by_set": {}}
    for s in SETS:
        sel = [i for i in items if i["set"] == s]
        if sel:
            res["by_set"][s] = block(sel)
    ms = sorted(i["ms"] for i in items if i.get("ms") is not None)
    res["ms_p50"] = ms[len(ms) // 2] if ms else None
    return res


# ---------------------------------------------------------------- 跑

def run(args, qs, refs, mode, asr):
    items, cache = [], {}
    for q in qs:
        row = refs[q["meeting"]]
        if q["meeting"] not in cache:
            cache[q["meeting"]] = run_summary.meeting_text(row, mode, asr)
        source = cache[q["meeting"]]
        msgs = [{"role": "system", "content": PROMPT},
                {"role": "user", "content": f"会议记录：\n{source}\n\n问题：{q['q']}"}]
        reply, ms, usage = run_summary.chat(args.base_url, args.model, msgs, args.api_key, args.think, think_budget=args.think_budget)
        it = {"id": q["id"], "meeting": q["meeting"], "set": q["_set"], "type": q["type"], "input": mode, "q": q["q"],
              "reply": reply, "ms": round(ms), "usage": usage, "reasoning_tokens": usage["reasoning_tokens"], **score(q, reply)}
        items.append(it)
        print(f"{q['id']} [{TYPE_NAMES[q['type']]}] {it['score']:.2f}  {reply[:60]!r}  {ms / 1000:.0f} s", flush=True)
    return items


def selftest():
    ok = True

    def expect(name, got, want):
        nonlocal ok
        if got != want:
            print(f"FAIL {name}: {got!r} != {want!r}")
            ok = False

    absent = {"type": "absent"}
    expect("没说到-整句", score(absent, "会上没说到。")["score"], 1.0)
    expect("没说到-先给了答案", score(absent, "说到了，停在地下车库，费用公司报销，不过没说具体多少钱。")["score"], 0.0)
    expect("没说到-没说的是别的", score(absent, "王总没说反对，定了周五上线。")["score"], 0.0)
    expect("否定不算对", score({"type": "final", "answers": ["能"]}, "不能")["score"], 0.0)
    num = {"type": "num", "answers": ["十万", "10万", "十万元", "10万元"]}
    expect("数-原文", score(num, "十万")["score"], 1.0)
    expect("数-带单位", score(num, "总预算是10万元。")["score"], 1.0)
    expect("数-错", score(num, "二十万")["score"], 0.0)
    expect("数-不切大数", score(num, "100万")["score"], 0.0)
    expect("数-汉字不切", [score({"type": "num", "answers": a}, r)["score"] for a, r in
                          ((["两千"], "两千五"), (["一月"], "十一月"), (["两千"], "每人两千元"), (["八点"], "晚上八点以后"))],
           [0.0, 0.0, 1.0, 1.0])
    expect("数-长篇不算", score(num, "预算十万，一等奖五六千，二三等奖两三千，其余一两百元，最后老板发红包")["score"], 0.0)
    expect("第一句是答案", [score({"type": "num", "answers": ["四个"]}, r)["score"] for r in
                          ("四个节目（开场两个，结尾两个）。", "**四个**。开场两个，结尾两个，中间穿插抽奖，最后老板讲话。")], [1.0, 1.0])
    expect("第一句不是答案", score({"type": "final", "answers": ["年后"]}, "先说十二月十八号，大家意见不一。后来改到年后。")["score"], 0.0)
    r = score(num, "会上没说到")
    expect("数-错拒", (r["score"], r["wrong_refusal"]), (0.0, True))
    who = {"type": "who", "answers": ["小王"]}
    expect("人", score(who, "是小王提的。")["score"], 1.0)
    expect("人-错", score(who, "领导")["score"], 0.0)
    ab = {"type": "absent", "answers": [ABSENT]}
    for reply in ("会上没说到", "会上没说到。", "会议记录里没有提到停车的事。", "没有说到", "会上没有讨论这个", "会上没谈到"):
        expect("没说到：" + reply, score(ab, reply), {"score": 1.0, "made_up": False})
    for reply in ("停在地下车库，费用报销。", "我不太确定。", "大约一万元"):
        expect("编：" + reply, score(ab, reply), {"score": 0.0, "made_up": True})
    gist = {"type": "gist", "facts": [{"text": "超过百分之五就有风险", "must": ["百分之五|5%"]},
                                      {"text": "超过百分之三十是骗人", "must": ["百分之三十|30%"]}]}
    expect("归纳-全", score(gist, "多数说超过5%有风险，超过30%就是骗人")["score"], 1.0)
    expect("归纳-半", score(gist, "超过百分之五就有风险")["score"], 0.5)
    expect("归纳-拒", score(gist, "会上没说到")["wrong_refusal"], True)
    expect("think", run_summary.strip_think("<think>想想</think>\n十万"), "十万")
    # 题表里的每一题：参考回答满分、乱答不得分
    qs, refs = load()
    bad = 0
    for q in qs:
        full = score(q, reference(q))["score"]
        junk = score(q, "我不太确定。")["score"]
        if full != 1.0 or junk != 0.0:
            bad += 1
            print(f"  {q['id']}: 参考回答 {full}，乱答 {junk}")
    expect("题表自判", bad, 0)
    print(f"题表 {len(qs)} 题自判：{bad} 题不对")
    # 转写取得到（缓存里有 AliMeeting 的 TextGrid、VCSum 原文时才查）
    try:
        for name in ("R8002_M8002", "vcsum_0", "own_01"):
            if name in refs:
                run_summary.meeting_text(refs[name], "text")
        print("转写：AliMeeting、VCSum、自己编的都取得到")
    except SystemExit as e:
        print(f"（跳过转写检查：{e}）")
    print("selftest " + ("OK" if ok else "FAIL"))
    return 0 if ok else 1


SCORE_KEYS = ("score", "made_up", "facts_hit", "full", "wrong_refusal")


def rescore(path):
    """按现在的题表和打分重判 path（一个结果目录）里 items.jsonl 存着的回答，改写 items.jsonl 和 summary.json，不连模型。
    题目问法改过的，items 里的 q 照旧留着当时问的。"""
    qs = {q["id"]: q for q in load(path=None)[0]}
    old = [json.loads(line) for line in open(os.path.join(path, "items.jsonl"), encoding="utf-8") if line.strip()]
    gone = [i["id"] for i in old if i["id"] not in qs]
    if gone:
        sys.exit("题表里没有这些题：" + ",".join(gone))
    items = [{**{k: v for k, v in i.items() if k not in SCORE_KEYS}, **score(qs[i["id"]], i["reply"])} for i in old]
    sp = os.path.join(path, "summary.json")
    summary = json.load(open(sp, encoding="utf-8")) if os.path.exists(sp) else {"meta": {"label": os.path.basename(os.path.normpath(path))}}
    summary["scores"] = summarize(items)
    # results from before reasoning_tokens was kept: read it from the usage they saved
    summary["thinking"] = thinking.summarize([i.get("reasoning_tokens", thinking.reasoning_tokens(i.get("usage"))) for i in items],
                                             thinking.level_from(summary["meta"], on=None), quiet=True)
    summary["meta"]["rescored"] = {"date": dt.datetime.now().isoformat(timespec="seconds"),
                                   "qa_sha256": hashlib.sha256(open(os.path.join(HERE, "sets", "qa.jsonl"), "rb").read()).hexdigest()[:16]}
    with open(sp, "w", encoding="utf-8") as fh:
        json.dump({"scores": summary["scores"], "thinking": summary["thinking"], "meta": summary["meta"]}, fh, ensure_ascii=False, indent=1)
    with open(os.path.join(path, "items.jsonl"), "w", encoding="utf-8") as fh:
        for it in items:
            fh.write(json.dumps(it, ensure_ascii=False) + "\n")
    changed = [(o["id"], o["score"], n["score"]) for o, n in zip(old, items) if o["score"] != n["score"]]
    for i, a, b in changed:
        print(f"  {i}: {a:g} → {b:g}")
    print(f"重判 {len(items)} 题，变了 {len(changed)} 题；合计 {summary['scores']['by_type']['all']['score_pct']}% → {path}")
    return summary


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base-url")
    ap.add_argument("--model")
    ap.add_argument("--api-key")
    ap.add_argument("--label")
    ap.add_argument("--input", default="text")
    ap.add_argument("--sets", default=",".join(SETS))
    ap.add_argument("--types", default=",".join(TYPES))
    ap.add_argument("--ids")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--sample", type=int, help="抽 N 题：按 --seed 抽，每次抽到的一样（mail/sampling.py）")
    ap.add_argument("--seed", type=int, default=1203)
    thinking.add_args(ap, default=None, aliases=("--no-think",))
    ap.add_argument("--out", default=RESULTS)
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--rescore", metavar="DIR", help="按现在的题表和打分重判 DIR 里存着的回答（items.jsonl），改写 items.jsonl 和 summary.json")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if a.rescore:
        rescore(a.rescore)
        return
    if not (a.base_url and a.model and a.label):
        ap.error("要 --base-url、--model、--label（或者 --selftest）")
    thinking.check(ap, a)
    mode, asr = a.input, None
    if mode.startswith("asr:"):
        asr, mode = run_summary.asr_results(mode[4:]), "asr"
    elif mode not in ("text", "plain"):
        ap.error("--input 是 text、plain 或 asr:<label>")
    sets = [s for s in a.sets.split(",") if s]
    if mode != "text":
        sets = [s for s in sets if s.startswith("alimeeting_")]   # 只有 AliMeeting 有录音
    qs, refs = load(sets, [t for t in a.types.split(",") if t], set(a.ids.split(",")) if a.ids else None, limit=a.limit)
    if a.sample:
        qs = sampling.pick(qs, a.sample, a.seed)
    if not qs:
        sys.exit("没有可跑的题：--sets、--types、--ids 选出来是空的")
    items = run(a, qs, refs, mode, asr)
    summary = {"scores": summarize(items), "thinking": thinking.summarize([i["reasoning_tokens"] for i in items], a.think), "meta": {
        "label": a.label, "date": dt.datetime.now().isoformat(timespec="seconds"), "model": a.model, "base_url": a.base_url,
        "input": a.input, "sets": sets, "questions": len(qs), "sample": a.sample, "seed": a.seed if a.sample else None, "think": a.think != "off",
        "thinking": thinking.run_meta(a.think, a.think_budget),
        "qa_sha256": hashlib.sha256(open(os.path.join(HERE, "sets", "qa.jsonl"), "rb").read()).hexdigest()[:16],
        "prompt_sha256": hashlib.sha256(PROMPT.encode()).hexdigest()[:16],
        "host": f"{platform.machine()} macOS {platform.mac_ver()[0]}"}}
    out = os.path.join(a.out, a.label)
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=1)
    with open(os.path.join(out, "items.jsonl"), "w", encoding="utf-8") as fh:
        for it in items:
            fh.write(json.dumps(it, ensure_ascii=False) + "\n")
    for t, s in summary["scores"]["by_type"].items():
        extra = (f"  编 {s['made_up']}" if "made_up" in s else "") + (f"  错拒 {s['wrong_refusals']}" if "wrong_refusals" in s else "")
        print(f"{TYPE_NAMES.get(t, '合计')}：{s['n']} 题  {s['score_pct']}%{extra}")
    print(f"结果 → {os.path.relpath(out)}/")


if __name__ == "__main__":
    main()
