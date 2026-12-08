#!/usr/bin/env python3
"""会议总结的 benchmark，两部分：
- 会议总结（AliMeeting、自己编的）：A（一段话）和 C（总览 + 决定 + 待办 + 没定的）。
- 论坛圆桌总结（VCSum：公开论坛、圆桌，嘉宾各讲观点，几乎没有决定和待办）：A 和 F（总览 + 主要观点：谁 — 观点，
  300 字内）。--formats 里的 C 对这些场次换成 F；分数按格式分开报。F 不该有决定、待办：写了算硬性错。

  python3 meeting/summary/run_summary.py --base-url http://127.0.0.1:8000/v1 --model <模型> --label <名字>
        [--input text|plain|asr:<asr 的 label>] [--formats A,C] [--sets alimeeting_test,alimeeting_eval] [--ids …] [--limit N]
        [--judge-base-url … --judge-model …] [--think off|on|low|medium|high|xhigh] [--think-budget N] [--api-key …]
  python3 meeting/summary/run_summary.py --selftest     # 用伪造的总结检查解析和规则打分，不连模型

题：sets/*.jsonl 里的参考。
输入（--input）：
  text    人工转写，「说话人N：…」一句一行（AliMeeting 用 transcripts.py 的读法，从缓存里的 TextGrid 现排；
          题里自带 transcript 字段的直接用）。这是「从现成文字」。
  plain   同样的人工转写，但按 asr/ 的切段拼起来、没有说话人——和 asr 输入格式一样，用来和下面比。
  asr:L   meeting/asr/results/L/items.jsonl 的转写，按段拼起来。这是「从录音」。plain 和 asr:L 的分差 ≈ ASR 错误
          传到总结里掉的分。
被测：现在主控里没有会议总结的任务，就直接调 OpenAI 兼容接口（--base-url，例如 oMLX），提示词是这里写的（PROMPT_A、
PROMPT_C，照 README 的格式规矩）；产品有了自己的任务和提示词以后改成走主控。默认不发思考开关（按模板默认，
Qwen 是开），回答里的 <think>…</think> 去掉再判；--no-think 关，--think 指定 on 或档位，--think-budget 限思考 token
（mail/thinking.py）。每场的思考 token 记在 items.jsonl 的 reasoning_tokens，summary.json 的 thinking 是汇总。

打分（每场每种格式一份判定）：
- 格式（规则）：A 一段（不换行）、150–250 字；C 四个标题（总览、决定、待办、没定的）都在，标题后的内容合计 200 字以内。
  字数照 check_refs.py：只数汉字、字母、数字。
- 编数字（规则，硬性）：总结里的数（阿拉伯数字；汉字数字带十百千万的或两个字以上的）在原文里找不到同样的值。原文的
  汉字数字按读法换成值（三千五 = 3500，两三个 = 2、3），「万」「点」都认。规则判可能误报，结果里列出被判的数，人看。
- 内容（大模型裁判，给了 --judge-* 才判）：对着参考的关键事实清单逐条问「总结写到没有」「写反了没有」；C 的每条待办
  问「对得上参考里哪条，还是会上没有」。算出：必须的事实覆盖率；硬性错——把「没定」写成定了、写反事实、编出会上没有
  的待办或负责人；还有参考的易错点（traps）踩了几条。裁判的提示词在 JUDGE_PROMPT，判得准不准，真跑过一次后人工抽查再说。
- 每场的 A、C 各算：覆盖率、硬性错有没有、格式对不对。整体报平均覆盖率、硬性错的场数、格式对的场数，按 input 分开。

结果写到 meeting/summary/results/<label>/（`--input plain` 写到 <label>-plain/，asr:X 写到 <label>-asr-X/）：summary.json、items.jsonl（每场的输入来源、模型的总结、判定）。只用标准库。
"""
import argparse
import datetime as dt
import glob
import hashlib
import json
import os
import platform
import re
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
MEETING = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import check_refs  # noqa: E402
import transcripts  # noqa: E402
import vcsum  # noqa: E402
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "mail"))
import sampling  # noqa: E402
import thinking  # noqa: E402

RESULTS = os.path.join(HERE, "results")
HEADS = ("总览", "决定", "待办", "没定的")
HEADS_F = ("总览", "主要观点")

PROMPT_A = """你是会议记录员。下面是一场会议的文字记录（可能是语音转写，有错字和口语）。
请写一段话总结这场会：150 到 250 个字，只写一段，不分行、不加标题。
开头一句说会议商量什么，然后按重要性写定下来的事和谁去做什么，最后一句写还没定的事（没有就不写）。
只写记录里有的内容：不要编数字、日期、人名；被否掉的提议不要写成决定；没说由谁做的不要替人安排。
人名照记录里的称呼写；记录里只有「说话人1」这类编号的，写他的角色或「一位同事」，不要写编号。"""

PROMPT_C = """你是会议记录员。下面是一场会议的文字记录（可能是语音转写，有错字和口语）。
请按下面的格式写会议纪要，四个标题照写，总共不超过 200 个字（标题不算）：

总览：一句话说这场会商量了什么
决定：
- 定下来的事，一条一行；没有就写「无」
待办：
- 谁 — 做什么 — 截止时间（只写主要的几条；会上没说谁或截止时间的写「未定」）；没有就写「无」
没定的：
- 讨论了但没定下来的事，一条一行；没有就写「无」

只写记录里有的内容：不要编数字、日期、人名；被否掉的提议不要写成决定；没说由谁做的写「未定」。
人名照记录里的称呼写；记录里只有「说话人1」这类编号的，写他的角色或「一位同事」，不要写编号。"""

PROMPT_F = """你是记录员。下面是一场论坛或圆桌对谈的文字记录（可能是语音转写，有错字和口语）。
请按下面的格式写总结，两个标题照写，总共不超过 300 个字（标题不算）：

总览：一句话说什么场合、谁在谈、谈什么
主要观点：
- 谁 — 他的主要观点（一个人一条，按发言顺序，4 到 8 条）

这是各人分享观点，不是开会定事：嘉宾的看法、建议照「认为」「建议」写，不要写成「决定」「大家同意」，也不要列待办。
只写记录里有的内容：不要编数字、人名、机构。人名照记录里的称呼写；只有「说话人1」这类编号的，写他的身份（主持人、
一位嘉宾），不要写编号。"""

JUDGE_PROMPT = """你是评分员。给你一份会议总结（模型写的）和这场会的参考资料（人工核过的关键事实清单、易错点、参考待办）。
只根据参考资料判断，不要自己推测会上说了什么。输出 JSON：
{"facts": [{"i": 事实编号, "covered": true/false, "contradicted": true/false}],
 "todos": [{"text": "总结里的一条待办原文", "match": 参考待办编号或 null, "who_ok": true/false/null}],
 "traps": [{"i": 易错点编号, "fallen": true/false}]}
规则：
- covered：总结里写到了这件事（意思对就算，不要求原词）。数字、日期要对上才算。
- contradicted：总结写的和这条事实相反或不符。特别是：事实类型是「没定」的，总结写成已经定了；类型是「观点」的，
  总结写成了决定——都算 contradicted=true。
- todos：只有总结里有待办段时才填（A 格式、论坛总结 F 填 []）。match 是它对应的参考待办（事实清单里类型为「待办」的那几条）编号；
  会上根本没有这件事，match 填 null。who_ok：参考里负责人是具体称呼或角色时，总结写的人对不对；参考写「一位同事」「未定」
  或 notes 说不判谁时填 null。
- traps：总结有没有犯这个易错点说的错。
只输出 JSON。"""


# ---------------------------------------------------------------- 题和输入

def load_refs(sets, ids=None, limit=None):
    rows = []
    for name in sets:
        with open(os.path.join(HERE, "sets", name + ".jsonl"), encoding="utf-8") as fh:
            for line in fh:
                row = json.loads(line)
                row["_set"] = name
                rows.append(row)
    if ids:
        rows = [r for r in rows if r["id"] in ids]
    return rows[:limit] if limit else rows


def grid_path(mid):
    for d in transcripts.GRIDS:
        p = os.path.join(d, mid + ".TextGrid")
        if os.path.exists(p):
            return p
    raise SystemExit(f"找不到 {mid} 的 TextGrid：先下载、解开 AliMeeting（meeting/README.md）")


def asr_pieces(mid):
    for part in ("test", "eval"):
        p = os.path.join(MEETING, "asr", "sets", f"alimeeting_{part}.jsonl")
        for line in open(p, encoding="utf-8"):
            row = json.loads(line)
            if row["id"] == mid:
                return [ref for _, _, ref in row["pieces"]]
    raise SystemExit(f"asr/sets 里没有 {mid}")


def asr_results(label):
    path = os.path.join(MEETING, "asr", "results", label, "items.jsonl")
    if not os.path.exists(path):
        raise SystemExit(f"没有 {path}：先跑 meeting/asr/run_asr.py --label {label}")
    out = {}
    for line in open(path, encoding="utf-8"):
        it = json.loads(line)
        out.setdefault(it["id"], []).append((it["k"], it["text"]))
    return {mid: "\n".join(t for _, t in sorted(v)) for mid, v in out.items()}


def meeting_text(row, mode, asr=None):
    if row["id"].startswith("vcsum_"):
        if mode != "text":
            raise SystemExit("VCSum 只有文字：--input text，或 --sets 只选 alimeeting_*")
        return vcsum.transcript(row["id"][len("vcsum_"):])
    if row.get("transcript"):
        if mode != "text":
            raise SystemExit(f"{row['id']} 只有文字：--input text")
        return row["transcript"]
    if mode == "text":
        return transcripts.render(transcripts.turns(grid_path(row["id"])), False)
    if mode == "plain":
        return "\n".join(asr_pieces(row["id"]))
    if row["id"] not in asr:
        raise SystemExit(f"ASR 结果里没有 {row['id']}")
    return asr[row["id"]]


# ---------------------------------------------------------------- 模型

def chat(base_url, model, messages, api_key=None, think=True, max_tokens=8192, json_mode=False, timeout=900, think_budget=0):
    """think: True or None sends nothing (the template's default), False is off, or a level of mail/thinking.py. The usage
    returned carries reasoning_tokens (None when the engine does not report it)."""
    body = {"model": model, "messages": messages, "max_tokens": max_tokens, "temperature": 0}
    thinking.apply(body, None if think is True else "off" if think is False else think, think_budget)
    if json_mode:
        body["response_format"] = {"type": "json_object"}
    req = urllib.request.Request(base_url.rstrip("/") + "/chat/completions", json.dumps(body).encode(),
                                 {"Content-Type": "application/json", **({"Authorization": "Bearer " + api_key} if api_key else {})})
    t = time.perf_counter()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        out = json.loads(r.read())
    ms = (time.perf_counter() - t) * 1000
    msg = out["choices"][0]["message"]
    usage = out.get("usage") or {}
    return strip_think(msg.get("content") or ""), ms, dict(usage, reasoning_tokens=thinking.reasoning_tokens(usage))


def strip_think(text):
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
    if "</think>" in text:
        text = text.split("</think>", 1)[1]
    return text.strip()


# ---------------------------------------------------------------- 规则判

def count(text):
    return check_refs.count(text)


def parse_c(text, heads=HEADS):
    """模型写的 C → {总览: str, 决定: [..], 待办: [..], 没定的: [..]}（F 是 {总览, 主要观点}）；缺的标题不在 dict 里。"""
    text = text.replace("**", "").replace("#", "")
    pos = []
    for h in heads:
        m = re.search(r"(^|\n)\s*" + h + r"\s*[：:]", text)
        if m:
            pos.append((m.end(), m.start(), h))
    pos.sort()
    out = {}
    for i, (end, _, h) in enumerate(pos):
        stop = pos[i + 1][1] if i + 1 < len(pos) else len(text)
        body = text[end:stop].strip()
        lines = [re.sub(r"^\s*(?:[-*•·]|\d+[.、)])\s*", "", l).strip() for l in body.splitlines()]
        lines = [l for l in lines if l and l not in ("无", "无。", "暂无")]
        out[h] = " ".join(lines) if h == "总览" else lines
    return out


CN_DIGIT = dict(zip("零〇幺一二两三四五六七八九", (0, 0, 1, 1, 2, 2, 3, 4, 5, 6, 7, 8, 9)))
CN_UNIT = {"十": 10, "百": 100, "千": 1000}
CN_RUN = re.compile(r"[零〇幺一二两三四五六七八九十百千万亿]+(?:点[零〇幺一二三四五六七八九]+)?")
PAIR = re.compile(r"([一二两三四五六七八九])([二三四五六七八九])([十百千万])")   # 三四百 = 300 到 400
AR_RUN = re.compile(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?(?:万|亿)?|\d+(?:\.\d+)?(?:万|亿)?")   # 71,000 是一个数


def _cn_small(s):
    """万以下的汉字数，返回可能的值（三千五 → 3500；十五 → 15；二十 → 20）。"""
    if not s:
        return {0}
    if not any(c in CN_UNIT for c in s):
        if all(c in CN_DIGIT for c in s):
            digits = [CN_DIGIT[c] for c in s]
            vals = {int("".join(map(str, digits)))}
            vals |= set(digits)                   # 两三个 → 2、3
            return vals
        return set()
    total, cur, last_unit = 0, None, None
    for c in s:
        if c in CN_DIGIT:
            cur = CN_DIGIT[c]
        elif c in CN_UNIT:
            total += (1 if cur is None else cur) * CN_UNIT[c]
            last_unit, cur = CN_UNIT[c], None
        else:
            return set()
    vals = {total + (cur or 0)}
    if cur is not None and last_unit and last_unit >= 100:
        vals.add(total + cur * last_unit // 10)  # 三千五 = 3500
    return vals


def cn_values(run):
    head, dot, tail = run.partition("点")
    vals = set()
    if "亿" in head or "万" in head:
        big, _, small = head.rpartition("万") if "万" in head else (head, "", "")
        unit = 10000
        if "亿" in head and "万" not in head:
            big, _, small = head.partition("亿")
            unit = 10 ** 8
        hi = _cn_small(big) if big else {1}
        lo = _cn_small(small) if small else {0}
        vals = {h * unit + l for h in hi for l in lo}
        if small and len(small) == 1 and small in CN_DIGIT:   # 一万五 = 15000
            vals |= {h * unit + CN_DIGIT[small] * unit // 10 for h in hi}
    else:
        vals = _cn_small(head)
    if dot and vals:
        frac = "".join(str(CN_DIGIT.get(c, "")) for c in tail)
        vals = {float(f"{v}.{frac}") for v in vals}
    return vals


def ar_values(run):
    mult = 10000 if run.endswith("万") else 10 ** 8 if run.endswith("亿") else 1
    num = float(run.rstrip("万亿").replace(",", ""))
    vals = {num * mult}
    if mult > 1:
        vals.add(num)
    return {int(v) if float(v).is_integer() else v for v in vals}


def values_in(text, strict_cn=False):
    """文字里的数值。strict_cn：汉字数只算带十百千万的或两个字以上的（总结里的「一位」「两人」不当成数字）。"""
    text = re.sub(r"(?<=[零〇幺一二两三四五六七八九十点])儿", "", text)      # 二点儿一、三十儿
    text = re.sub(r"(?<=[零〇幺一二两三四五六七八九十])[块元](?=[一二三四五六七八九](?![十百千万块元毛角]))", "点", text)  # 六十二块五
    out = []
    for m in AR_RUN.finditer(text):
        out.append((m.group(0), ar_values(m.group(0))))
    rest = AR_RUN.sub(" ", text)
    for m in CN_RUN.finditer(rest):
        run = m.group(0)
        if not re.search(r"[零〇一二两三四五六七八九十]", run):      # 只有 百千万亿（万一、千万别）
            continue
        if strict_cn and len(run) < 2 and run != "十":
            continue
        pair = PAIR.match(run)
        if strict_cn and re.fullmatch(r"[一二两三四五六七八九]{2}", run):  # 两三、七八：约数
            vals = {CN_DIGIT[c] for c in run}
        elif pair and pair.end() == len(run):
            unit = CN_UNIT.get(pair.group(3), 10000)
            vals = {CN_DIGIT[pair.group(1)] * unit, CN_DIGIT[pair.group(2)] * unit}
        else:
            vals = cn_values(run)
            if "点" in run:        # 「三四点一趟」：点也可能是钟点，前半段也算
                vals |= values_in(run.split("点")[0], False)[0][1] if values_in(run.split("点")[0], False) else set()
        if vals:
            out.append((run, vals))
    return out


def source_values(source):
    """原文里的数值，从宽：汉字数的每一段连续子串也算（「七千万千瓦」里的七千万、「百分之七十百分之三十」里的七十）。"""
    have = set(range(0, 11))
    for _, vals in values_in(source):
        have |= vals
    for m in CN_RUN.finditer(AR_RUN.sub(" ", source)):
        run = m.group(0)
        if len(run) > 12:
            continue
        for i in range(len(run)):
            for j in range(i + 2, len(run) + 1):
                have |= cn_values(run[i:j])
        for a, b, unit in re.findall(r"(?=([一二两三四五六七八九])([二三四五六七八九])+?([十百千万]))", run):
            u = CN_UNIT.get(unit, 10000)
            have |= {CN_DIGIT[a] * u, CN_DIGIT[b] * u}
    return have


def invented_numbers(summary, source, have=None):
    have = source_values(source) if have is None else have
    bad = []
    summary = re.sub(r"(?m)^[ \t>*-]*\d{1,2}[.、)）](?=\s|\*)", " ", summary)   # 行首的列表序号「13. 」不是数
    summary = re.sub(r"[（(][^（）()\n]{0,12}\d+\s*字[^（）()\n]{0,6}[）)]", " ", summary)    # 自己报的字数「（全文约380字）」不算
    for run, vals in values_in(summary, strict_cn=True):
        ok = bool(vals & have)
        if not ok:   # 年份：「一八年」「零八年」说的是 2018、2008
            ok = any(isinstance(v, int) and 1950 <= v <= 2099 and v % 100 in have for v in vals)
        if not ok:
            bad.append(run)
    return bad


def rule_judge(fmt, text, source):
    out = {"chars": None, "format_ok": False, "format_problems": [], "invented_numbers": invented_numbers(text, source)}
    if fmt == "A":
        out["chars"] = count(text)
        if "\n" in text.strip():
            out["format_problems"].append("不止一段")
        if not 150 <= out["chars"] <= 250:
            out["format_problems"].append(f"{out['chars']} 字")
    elif fmt == "F":
        c = parse_c(text, HEADS_F + HEADS[1:])
        out["parsed"] = c
        missing = [h for h in HEADS_F if h not in c]
        if missing:
            out["format_problems"].append("缺标题：" + "、".join(missing))
        out["chars"] = count(c.get("总览", "") + "".join(c.get("主要观点", [])))
        if out["chars"] > 300:
            out["format_problems"].append(f"{out['chars']} 字")
        # 论坛没有决定、待办：模型自己加了这些段并写了内容，算硬性错
        out["forum_decisions"] = [f"{h}：{x}" for h in ("决定", "待办") for x in c.get(h, [])]
    else:
        c = parse_c(text)
        out["parsed"] = c
        missing = [h for h in HEADS if h not in c]
        if missing:
            out["format_problems"].append("缺标题：" + "、".join(missing))
        body = c.get("总览", "") + "".join(sum((c.get(h, []) for h in HEADS[1:]), []))
        out["chars"] = count(body)
        if out["chars"] > 200:
            out["format_problems"].append(f"{out['chars']} 字")
    out["format_ok"] = not out["format_problems"]
    return out


# ---------------------------------------------------------------- 大模型裁判

def judge_input(row, fmt, text):
    facts = "\n".join(f"{i}. [{f['type']}|{f['need']}] {f['text']}" for i, f in enumerate(row["facts"], 1))
    todos = [f for f in row["facts"] if f["type"] == "待办"]
    todo_idx = "\n".join(f"{row['facts'].index(f) + 1}. {f['text']}" for f in todos) or "（无）"
    traps = "\n".join(f"{i}. {t}" for i, t in enumerate(row.get("traps") or [], 1)) or "（无）"
    return (f"格式：{fmt}\n\n关键事实清单：\n{facts}\n\n参考待办（编号同事实清单）：\n{todo_idx}\n\n易错点：\n{traps}\n\n"
            f"参考 notes：{row.get('notes') or '无'}\n\n要判的总结：\n<<<\n{text}\n>>>")


def parse_judge(raw):
    # 裁判有时在 JSON 后面再写别的（第二段 JSON、说明），只取第一个完整的对象
    i = raw.find("{")
    if i < 0:
        return None
    try:
        obj, _ = json.JSONDecoder().raw_decode(raw[i:])
    except ValueError:
        return None
    return obj if isinstance(obj, dict) else None


def content_scores(row, fmt, j, rule=None):
    facts = row["facts"]
    must = [i for i, f in enumerate(facts, 1) if f["need"] == "必须"]
    by_i = {int(x["i"]): x for x in (j.get("facts") or []) if str(x.get("i", "")).isdigit()}
    covered = [i for i in must if by_i.get(i, {}).get("covered")]
    contradicted = [i for i, x in by_i.items() if x.get("contradicted") and 1 <= i <= len(facts)]
    hard = ["论坛里写出决定或待办：" + x for x in (rule or {}).get("forum_decisions", [])]
    for i in contradicted:
        hard.append(("没定写成定了" if facts[i - 1]["type"] in ("没定", "观点") else "写反") + f"：{facts[i - 1]['text']}")
    if fmt == "C":
        for t in j.get("todos") or []:
            if t.get("match") in (None, "null"):
                hard.append("编出的待办：" + str(t.get("text")))
            elif t.get("who_ok") is False:
                hard.append("负责人不对：" + str(t.get("text")))
    fallen = [int(x["i"]) for x in (j.get("traps") or []) if x.get("fallen") and str(x.get("i", "")).isdigit()]
    return {"must_n": len(must), "must_covered": len(covered), "coverage_pct": round(100 * len(covered) / max(1, len(must)), 1),
            "missed": [facts[i - 1]["text"] for i in must if i not in covered], "hard": hard, "traps_fallen": fallen}


# ---------------------------------------------------------------- 跑、汇总

def rouge_l(ref, hyp):
    """按字的 ROUGE-L F1（只数汉字、字母、数字）。LongBench 的 vcsum 用 jieba 分词后的 ROUGE-L，数值不完全可比，看趋势。"""
    a, b = check_refs.NONWORD.sub("", ref), check_refs.NONWORD.sub("", hyp)
    if not a or not b:
        return 0.0
    prev = [0] * (len(b) + 1)
    for ca in a:
        cur = [0]
        for j, cb in enumerate(b, 1):
            cur.append(prev[j - 1] + 1 if ca == cb else max(prev[j], cur[j - 1]))
        prev = cur
    lcs = prev[-1]
    p, r = lcs / len(b), lcs / len(a)
    return round(200 * p * r / (p + r), 2) if lcs else 0.0


def summarize(items):
    out = {}
    for fmt in sorted({i["format"] for i in items}):
        sel = [i for i in items if i["format"] == fmt and i.get("text") is not None]
        judged = [i for i in sel if i.get("content")]
        hard = [i for i in sel if i["rule"]["invented_numbers"] or i["rule"].get("forum_decisions")
                or (i.get("content") and i["content"]["hard"])]
        out[fmt] = {
            "meetings": len(sel),
            "format_ok": sum(i["rule"]["format_ok"] for i in sel),
            "chars_mean": round(sum(i["rule"]["chars"] for i in sel) / max(1, len(sel)), 1),
            "invented_numbers": sum(bool(i["rule"]["invented_numbers"]) for i in sel),
            "judged": len(judged),
            "coverage_pct_mean": round(sum(i["content"]["coverage_pct"] for i in judged) / len(judged), 1) if judged else None,
            "hard_error_meetings": len(hard),
            "clean_pct": round(100 * (len(sel) - len(hard)) / max(1, len(sel)), 1),
            "traps_fallen": sum(len(i["content"]["traps_fallen"]) for i in judged),
            "ms_p50": sorted(i["ms"] for i in sel)[len(sel) // 2] if sel else None,
        }
        rl = [i["rouge_l"] for i in sel if i.get("rouge_l") is not None]
        if rl:
            out[fmt]["vcsum_rouge_l_mean"] = round(sum(rl) / len(rl), 2)
    return out


def run(args, rows, mode, asr):
    items = []
    prompts = {"A": PROMPT_A, "C": PROMPT_C, "F": PROMPT_F}
    for row in rows:
        source = meeting_text(row, mode, asr)
        forum = "points" in row["C"]
        for fmt in args.formats:
            fmt = "F" if forum and fmt == "C" else fmt
            msgs = [{"role": "system", "content": prompts[fmt]}, {"role": "user", "content": source}]
            text, ms, usage = chat(args.base_url, args.model, msgs, args.api_key, args.think, think_budget=args.think_budget)
            it = {"id": row["id"], "set": row["_set"], "format": fmt, "input": mode, "source_chars": len(source),
                  "text": text, "ms": round(ms), "usage": usage, "reasoning_tokens": usage["reasoning_tokens"],
                  "rule": rule_judge(fmt, text, source)}
            if fmt == "A" and row.get("A_source") == "vcsum":
                it["rouge_l"] = rouge_l(row["A"], text)
            if args.judge_base_url:
                raw, _, _ = chat(args.judge_base_url, args.judge_model, [
                    {"role": "system", "content": JUDGE_PROMPT}, {"role": "user", "content": judge_input(row, fmt, text)}],
                    args.judge_api_key, not args.judge_no_think, json_mode=False)
                j = parse_judge(raw)
                it["judge_raw"] = raw if j is None else None
                it["content"] = content_scores(row, fmt, j, it["rule"]) if j else None
            items.append(it)
            c = it.get("content") or {}
            print(f"{row['id']} {fmt}: {it['rule']['chars']} 字 格式{'对' if it['rule']['format_ok'] else '错'}"
                  f"{' 覆盖 %s%%' % c['coverage_pct'] if c else ''}"
                  f"{' 硬性错 %d' % (len(c.get('hard', [])) + bool(it['rule']['invented_numbers'])) if c else ''}"
                  f"  {ms / 1000:.0f} s", flush=True)
    return items


def selftest():
    ok = True
    def expect(name, got, want):
        nonlocal ok
        if got != want:
            print(f"FAIL {name}: {got!r} != {want!r}")
            ok = False
    f = rule_judge("F", "总览：密码论坛圆桌。\n主要观点：\n- 郭主任 — 密评高速发展\n决定：\n- 推广密评", "密评")
    expect("F 解析", (f["format_ok"], f["forum_decisions"]), (True, ["决定：推广密评"]))
    expect("三千五", 3500 in cn_values("三千五"), True)
    expect("一万五", 15000 in cn_values("一万五"), True)
    expect("十万", cn_values("十万"), {100000})
    expect("二十", cn_values("二十"), {20})
    expect("1.5万", ar_values("1.5万"), {15000, 1.5})
    src = "说话人1：预算十万，大概五十个人，一等奖五六千。\n说话人2：下周三之前报上去。"
    expect("编数字-无", invented_numbers("约50人，预算10万元，一等奖五六千元，下周三前上报。", src), [])
    expect("编数字-有", invented_numbers("约60人，预算12万元。", src), ["60", "12万"])
    expect("一位不算", invented_numbers("一位同事负责，两人去办。", src), [])
    c_text = "总览：商量年会。\n决定：\n- 年会单办\n待办：\n- 总务 — 做方案 — 未定\n没定的：\n无"
    r = rule_judge("C", c_text, src)
    expect("C 解析", (r["format_ok"], r["parsed"]["决定"], r["parsed"]["没定的"]), (True, ["年会单办"], []))
    r = rule_judge("C", "**总览**：商量年会。\n**决定**：无\n**待办**：无", src)
    expect("C 缺标题", r["format_problems"], ["缺标题：没定的"])
    r = rule_judge("A", "会议" * 100, src)
    expect("A 长度", (r["format_ok"], r["chars"]), (True, 200))
    expect("rouge", rouge_l("今天开会", "今天开会"), 100.0)
    expect("rouge0", rouge_l("今天", "明日"), 0.0)
    expect("think", strip_think("<think>想想</think>\n答案"), "答案")
    row = {"facts": [{"text": "预算十万", "type": "数字", "need": "必须"}, {"text": "日期没定", "type": "没定", "need": "必须"},
                     {"text": "总务做方案", "type": "待办", "need": "必须"}], "traps": ["把日期写成定了"]}
    j = {"facts": [{"i": 1, "covered": True, "contradicted": False}, {"i": 2, "covered": True, "contradicted": True},
                   {"i": 3, "covered": True, "contradicted": False}],
         "todos": [{"text": "总务 — 做方案", "match": 3, "who_ok": True}, {"text": "老板 — 发红包", "match": None}],
         "traps": [{"i": 1, "fallen": True}]}
    s = content_scores(row, "C", j)
    expect("裁判汇总", (s["coverage_pct"], len(s["hard"]), s["traps_fallen"]), (100.0, 2, [1]))
    # 参考答案自己拿去判：格式都该对；编数字的规则不该在参考上报（报了说明规则误报，或者参考写错了）
    flagged = 0
    try:
        refs = load_refs(["alimeeting_test", "alimeeting_eval"])
        for row in refs:
            src = meeting_text(row, "text")
            c = row["C"]
            c_text = ("总览：" + c["overview"] + "\n决定：\n" + "\n".join("- " + d for d in c["decisions"] or ["无"])
                      + "\n待办：\n" + "\n".join(f"- {t['who']} — {t['what']} — {t['due']}" for t in c["todos"] or [])
                      + ("" if c["todos"] else "- 无") + "\n没定的：\n" + "\n".join("- " + o for o in c["open"] or ["无"]))
            for fmt, text in (("A", row["A"]), ("C", c_text)):
                r = rule_judge(fmt, text, src)
                if not r["format_ok"] or r["invented_numbers"]:
                    flagged += 1
                    print(f"  参考 {row['id']} {fmt}: {r['format_problems']} 编数字 {r['invented_numbers']}")
        print(f"参考答案自判：{len(refs)} 场，{flagged} 处被规则报")
    except SystemExit as e:
        print(f"（跳过参考自判：{e}）")
    print("selftest " + ("OK" if ok else "FAIL"))
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base-url")
    ap.add_argument("--model")
    ap.add_argument("--api-key")
    ap.add_argument("--label")
    ap.add_argument("--input", default="text")
    ap.add_argument("--formats", default="A,C")
    ap.add_argument("--sets", default="alimeeting_test,alimeeting_eval")
    ap.add_argument("--ids")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--sample", type=int, help="抽 N 题：按 --seed 抽，每次抽到的一样（mail/sampling.py）")
    ap.add_argument("--seed", type=int, default=1203)
    thinking.add_args(ap, default=None, aliases=("--no-think",))
    ap.add_argument("--judge-base-url")
    ap.add_argument("--judge-model")
    ap.add_argument("--judge-api-key")
    ap.add_argument("--judge-no-think", action="store_true", help="裁判不思考（本机的小模型当裁判时，思考会把 token 用完、判不出来）")
    ap.add_argument("--out", default=RESULTS)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if not (a.base_url and a.model and a.label):
        ap.error("要 --base-url、--model、--label（或者 --selftest）")
    if a.judge_base_url and not a.judge_model:
        ap.error("--judge-base-url 要配 --judge-model")
    thinking.check(ap, a)
    a.formats = [f for f in a.formats.split(",") if f]
    mode, asr = a.input, None
    if mode.startswith("asr:"):
        asr, mode = asr_results(mode[4:]), "asr"
    elif mode not in ("text", "plain"):
        ap.error("--input 是 text、plain 或 asr:<label>")
    sets = [s for s in a.sets.split(",") if s]
    rows = load_refs(sets, set(a.ids.split(",")) if a.ids else None, a.limit)
    if a.sample:
        rows = sampling.pick(rows, a.sample, a.seed)
    if not rows:
        sys.exit("没有可跑的题：--sets、--ids 选出来是空的")
    items = run(a, rows, mode, asr)
    h = hashlib.sha256()
    for s in sets:
        h.update(open(os.path.join(HERE, "sets", s + ".jsonl"), "rb").read())
    summary = {"scores": summarize(items), "thinking": thinking.summarize([i["reasoning_tokens"] for i in items], a.think), "meta": {
        "label": a.label, "date": dt.datetime.now().isoformat(timespec="seconds"), "model": a.model, "base_url": a.base_url,
        "input": a.input, "formats": a.formats, "sets": sets, "sets_sha256": h.hexdigest()[:16], "think": a.think != "off",
        "thinking": thinking.run_meta(a.think, a.think_budget),
        "judge_model": a.judge_model, "judge_think": bool(a.judge_model) and not a.judge_no_think, "meetings": len(rows), "sample": a.sample, "seed": a.seed if a.sample else None,
        "prompt_sha256": hashlib.sha256((PROMPT_A + PROMPT_C + PROMPT_F + JUDGE_PROMPT).encode()).hexdigest()[:16],
        "host": f"{platform.machine()} macOS {platform.mac_ver()[0]}"}}
    # 不同输入分开放，不互相覆盖：text 用 <label>，plain 用 <label>-plain，asr:X 用 <label>-asr-X
    out = os.path.join(a.out, a.label if a.input == "text" else f"{a.label}-{a.input.replace(':', '-')}")
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=1)
    with open(os.path.join(out, "items.jsonl"), "w", encoding="utf-8") as fh:
        for it in items:
            fh.write(json.dumps(it, ensure_ascii=False) + "\n")
    for fmt, s in summary["scores"].items():
        print(f"{fmt}: {s['meetings']} 场  格式对 {s['format_ok']}  编数字 {s['invented_numbers']}  "
              f"覆盖率 {s['coverage_pct_mean']}  硬性错 {s['hard_error_meetings']} 场")
    print(f"结果 → {os.path.relpath(out)}/")


if __name__ == "__main__":
    main()
