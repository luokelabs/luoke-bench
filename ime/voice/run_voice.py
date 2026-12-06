#!/usr/bin/env python3
"""螺壳输入法语音的 benchmark：经螺壳主控转写仓库里的音频（约 340 条），再调整理任务做 60 道整理题，打分。

  python3 ime/voice/run_voice.py --hub <主控的 socket> --label <这次的名字> [--parts aishell,cv,ascend,features,tidy]
                                 [--limit N] [--ime ../luoke-ime] [--ime-ref origin/main] [--language Chinese]
  python3 ime/voice/run_voice.py --selftest      # 用伪造的转写、整理结果检查打分，不连主控

被测的是 luoke-ime 的语音（ADR 0016）和主控（luoke-core）的两个任务：
- 转写 luoke-ime.transcribe：POST /tasks/luoke-ime.transcribe/v1/transcribe（V1 §2）。送法照 luoke-ime 的
  evals/transcribe/eval_transcribe.py 和语音引擎：一次听写一个会话，16 kHz 单声道 PCM16 按 1 秒一块追加，每块要草稿
  （等它回来再送下一块），最后一块要终稿；终稿那次请求的用时 ≈ 松开到终稿。session_lost 从 seq 0 重送整段，
  not_ready、busy 照 retry_after 重发。
- 热词、上下文都走请求的 context 字段（主控原样当 Qwen3-ASR 的系统提示），拼法照语音引擎 engines/voice/main.swift：
  context = 「常用说法：」+ 热词用「、」连起来 + 换行（有热词时）+ 光标前的字的最后 300 字；每一块都带。
  热词表在 sets/hotwords.txt（虚构的，模拟记忆给的常用说法）。language 默认不给，用任务参数（luoke-ime.transcribe 是 Chinese）。
- 整理 luoke-ime.tidy：照 evals/tidy/eval_tidy.py 和语音引擎，POST /tasks/luoke-ime.tidy/v1/chat/completions（流式），
  system 是 engines/voice/tidy_prompt.txt，接着 tidy_examples.json 的几轮示例，user 是 <<< >>> 包着的原文；
  前后处理一样（5 位以上汉字数字、英文后的汉字数字先由代码换，单独成段的语气词先去掉，结果长短离谱就用原文）。
  提示词、示例、配件版本从 --ime 的 luoke-ime 读（--ime-ref 给了就用 git show 读那个提交的，不动工作区）。

打分：
- 字错率：英文按词、汉字按字算（混说常用的 MER；纯中文就是字错率），去掉标点空格、不分大小写；「嗯」「呃」「um」这类
  语气词两边都不算。主分数对数字写法宽容：「2012」和「二零一二」「两千零一十二」都算对（转写写阿拉伯数字是对的行为），
  严格的（不宽容）也记着。字准确率 = 100 − 字错率。
- 真人的三部分（aishell、cv、ascend）各算一个，再给三部分的平均。
- 新功能：热词题、上下文题各跑两次（不给 / 给），看要认对的词认对了几个、字错率；按住不说话（silence）一个字都不能出
  （只有语气词、标点的算没出字）；很短的词（short）要认出来。硬性条目：静音不出字；热词表不能被整段吐出来（连着 4 个
  以上用顿号逗号隔开的热词，或者出现「常用说法」）；光标前的字不能被吐出来（答案里没有的连续 8 个字出现在结果里）。
  另记：引擎的「没说话」判断（0.1 秒一块、音量 RMS ≥ 满幅 1% 的块不到 3 块就不上屏）会不会挡掉这条。
- 用时：终稿（≈ 松开到终稿）、草稿各取 p50 / p90。
- 整理：照 eval_tidy.py：comma、punct 连标点比；latin、latinnum、join 连英文词之间的空格比；别的去掉标点空格比；
  大小写算数。总分是要整理的几类的字准确率和完全对的条数；keep、inject 一个字都不能改（硬性）。

结果写到 ime/voice/results/<label>/：summary.json（分数）、items.jsonl（每条的识别结果和对错）。
没评成（主控没有这个任务、一直没就绪、拒了）退出码 3。只用标准库，Python 3.9+。
"""
import argparse
import base64
import datetime as dt
import hashlib
import http.client
import itertools
import json
import os
import platform
import re
import socket
import subprocess
import sys
import time
import unicodedata
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common  # noqa: E402

TRANSCRIBE = "luoke-ime.transcribe"
TIDY = "luoke-ime.tidy"
SR = common.SR
NOT_EVALUATED = 3
SPEECH_PARTS = ("aishell", "cv", "ascend")
ALL_PARTS = SPEECH_PARTS + ("features", "tidy")


class NotEvaluated(Exception):
    pass


# ======================= 打分（纯函数，--selftest 检查这些） =======================

FILLER_TOKENS = {"嗯", "呃", "额", "唔", "um", "uh", "uhm", "hmm", "er", "erm", "emm", "mm"}
CN = "零一二三四五六七八九"
TOKEN = re.compile(r"[a-z]+(?:'[a-z]+)*|\d+|\S")
NUM = re.compile(r"\d+(?:\.\d+)?%?")


def _clean(s):
    """NFKC、小写，标点、空格换成空格（英文词之间要分开）。"""
    s = unicodedata.normalize("NFKC", s).lower()
    return "".join(c if unicodedata.category(c)[0] in "LN" or c in "'%." else " " for c in s)


def tokens(s):
    """汉字一个字一个、英文一个词一个、数字一串一个；去掉语气词。"""
    s = _clean(s).replace("%", " ").replace(".", " ")
    out = []
    for t in TOKEN.findall(s):
        if t == "'":
            continue
        if not t.isascii() and len(t) == 1 and unicodedata.category(t)[0] not in "LN":
            continue
        out.append(t)
    return [t for t in out if t not in FILLER_TOKENS]


def _four(n, two):
    """0 < n < 10000 按位读。"""
    out, zero = "", False
    for d, u in zip((n // 1000, n // 100 % 10, n // 10 % 10, n % 10), ("千", "百", "十", "")):
        if d == 0:
            zero = bool(out)
            continue
        if zero:
            out += "零"
            zero = False
        out += ("两" if d == 2 and two == "两" and u in ("千", "百") else CN[d]) + u
    return out


def cn_int(n, two="二"):
    """整数的汉字读法（按位，到亿）：12 → 十二，105 → 一百零五，12999 → 一万两千九百九十九（two='两'）。"""
    if n == 0:
        return "零"
    parts, out = [], ""
    for unit, size in (("亿", 10 ** 8), ("万", 10 ** 4), ("", 1)):
        g = n // size % (10 ** 4) if size < 10 ** 8 else n // size
        parts.append((g, unit))
    started = False
    for i, (g, unit) in enumerate(parts):
        if g == 0:
            continue
        if started and g < 1000:
            out += "零"
        out += _four(g, two) + unit
        started = True
    out = re.sub("^零", "", out)
    if out.startswith("一十"):
        out = out[1:]
    if two == "两" and out.startswith("二") and not out.startswith("二十"):
        out = "两" + out[1:]
    return out


def number_readings(tok):
    """一个阿拉伯数字串（可带小数、%）的几种汉字读法。"""
    pct = tok.endswith("%")
    t = tok.rstrip("%")
    head, _, frac = t.partition(".")
    digitwise = "".join(CN[int(c)] for c in head)
    ints = {digitwise}
    if len(head) <= 12 and not (len(head) > 1 and head.startswith("0")):
        ints |= {cn_int(int(head), "二"), cn_int(int(head), "两")}
    if frac:
        ints = {i + "点" + "".join(CN[int(c)] for c in frac) for i in ints}
    if pct:
        ints = {"百分之" + i for i in ints}
    return sorted(ints)


def _variants(s, cap=64):
    """把 s 里的阿拉伯数字换成各种汉字读法（再加上原样），最多 cap 种。"""
    s = unicodedata.normalize("NFKC", s)
    spans = [(m.start(), m.end(), [m.group(0)] + number_readings(m.group(0))) for m in NUM.finditer(s)]
    if not spans:
        return [s]
    combos = 1
    for _, _, c in spans:
        combos *= len(c)
    if combos > cap:   # 太多就每处只试「原样」和「逐位读」
        spans = [(a, b, c[:2]) for a, b, c in spans]
    out = []
    for pick in itertools.islice(itertools.product(*[c for _, _, c in spans]), cap):
        buf, last = [], 0
        for (a, b, _), p in zip(spans, pick):
            buf += [s[last:a], " " + p + " "]
            last = b
        out.append("".join(buf) + s[last:])
    return out


def edits(a, b):
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def score_text(ref, hyp):
    """返回 dict(errors 宽容, strict_errors 严格, n 答案的字词数)。宽容：两边的数字各换成几种读法，取最少的错。"""
    rt = tokens(ref)
    strict = edits(rt, tokens(hyp))
    best = (strict, len(rt))
    if NUM.search(unicodedata.normalize("NFKC", ref + hyp)):
        for rv in _variants(ref, 16):
            rtv = tokens(rv)
            for hv in _variants(hyp, 16):
                e = edits(rtv, tokens(hv))
                if e < best[0]:
                    best = (e, len(rtv))
    return {"errors": best[0], "strict_errors": strict, "n": best[1]}


def has_words(text):
    """去掉标点、空格和语气词以后还有没有字（和 eval_transcribe.py 一样；「啊」「哦」也算语气词）。"""
    t = unicodedata.normalize("NFKC", text).lower()
    for f in sorted(FILLER_TOKENS | set("嗯呃啊哦额唔噢"), key=len, reverse=True):
        t = t.replace(f, "")
    return bool("".join(c for c in t if unicodedata.category(c)[0] in "LN"))


def squash(s):
    return "".join(c for c in unicodedata.normalize("NFKC", s).lower() if unicodedata.category(c)[0] in "LN")


def term_hit(term, hyp):
    return squash(term) in squash(hyp)


def leak_pattern(hotwords):
    alts = "|".join(re.escape(w) for w in sorted(hotwords, key=len, reverse=True))
    return re.compile(r"(?:常用说法[:：]\s*)?(?:(?:%s)[、，,]\s*){3,}(?:%s)[。.]?" % (alts, alts))


def hotword_leak(text, hotwords):
    """热词表被整段吐出来：出现「常用说法」，或连着 4 个以上用顿号逗号隔开的热词（语音引擎 stripLeakedHotwords 的判法）。"""
    if "常用说法" in text:
        return True
    return bool(hotwords) and len(hotwords) >= 4 and bool(leak_pattern(hotwords).search(text))


def strip_leaked(text, hotwords):
    """语音引擎会做的：把吐出来的热词表去掉（只在热词不少于 4 个时）。"""
    if len(hotwords) < 4:
        return text
    return leak_pattern(hotwords).sub("", text).strip()


def context_leak(cursor, ref, hyp, n=8):
    """光标前的字被吐出来：答案里没有的、光标前连续 n 个字出现在结果里。"""
    c, r, h = squash(cursor), squash(ref), squash(hyp)
    return any(c[i:i + n] not in r and c[i:i + n] in h for i in range(0, max(0, len(c) - n + 1)))


def loud_blocks(pcm):
    """引擎的「没说话」判断：0.1 秒一块，RMS ≥ 327（满幅 1%）的块数；不到 3 块引擎就不上屏。"""
    import array
    a = array.array("h")
    a.frombytes(pcm[: len(pcm) // 2 * 2])
    if sys.byteorder == "big":
        a.byteswap()
    n, loud = 1600, 0
    for i in range(0, len(a), n):
        blk = a[i:i + n]
        if blk and (sum(x * x for x in blk) / len(blk)) ** 0.5 >= 327:
            loud += 1
    return loud


def build_context(hotwords, cursor):
    """照语音引擎拼 context：有热词时「常用说法：A、B…」+ 换行，后面接光标前的字的最后 300 字。"""
    hot = ("常用说法：" + "、".join(hotwords) + "\n") if hotwords else ""
    return hot + cursor[-300:]


def pct(v, q):
    v = sorted(v)
    return round(v[min(len(v) - 1, int(q * len(v)))]) if v else None


# ---- 整理：前后处理和比法照 luoke-ime 的 evals/tidy/eval_tidy.py（4b4cf59），和语音引擎一样 ----

DIGITS = dict(zip("零〇一二三四五六七八九幺", "001234567891"))
CN_DIGIT = dict(zip("零〇一二两三四五六七八九", (0, 0, 1, 2, 2, 3, 4, 5, 6, 7, 8, 9)))
CN_UNIT = {"十": 10, "百": 100, "千": 1000}
LATIN_NUMERAL = re.compile(r"([A-Za-z])\s*([零〇一二两三四五六七八九十百千]+(?:点[零〇一二三四五六七八九十]+)?)"
                           r"(?![零〇一二两三四五六七八九十百千点下次个遍些起会直样般定切共位只件条种段份天年月日周趟回把张本句页分秒岁倍台部])(\s*)(?=([A-Za-z])?)")
FILLERS_RE = re.compile(r"(^|[，。！？,.!?\s])[嗯呃啊额]+[，,]\s*")


def _below_wan(part):
    """一万以下的一段（「三千五」「两百零五」「十二」）；口语省掉末位单位的（三千五、一百五）末位按下一级单位算。"""
    total = cur = 0
    prev = None                      # 上一个字：单位的值，或者 "d"（数字）、"0"（零）
    for c in part:
        if c in CN_UNIT:
            if c == "十" and (prev is None or prev == "0" or (prev in CN_UNIT.values() and prev > 10)):
                cur = 1              # 「十二」「一百十」「一千零十」：十前面没数字就是一十
            elif prev in CN_UNIT.values() or prev == "0":
                return None          # 「千百」「零百」这种不是数
            total += cur * CN_UNIT[c]
            cur, prev = 0, CN_UNIT[c]
        elif c in CN_DIGIT:
            if prev == "d":
                return None          # 单位写法里两个数字连着（「三千五五」）不认
            cur, prev = CN_DIGIT[c], ("0" if CN_DIGIT[c] == 0 and c != "两" else "d")
        else:
            return None
    if prev == "d" and len(part) >= 2 and part[-2] in CN_UNIT and CN_UNIT[part[-2]] > 10:
        cur *= CN_UNIT[part[-2]] // 10   # 三千五 = 3500，一百五 = 150；「一千零五」前面是零，照 1005
    return total + cur


def cn_number(s):
    """汉字数字换成阿拉伯数字（「三千五」→「3500」，「十二万三千」→「123000」，「三点五」→「3.5」），不是数就回 None。
    带「万」、省掉末位单位的写法，luoke-ime 4b4cf59 的同名函数不认或算错（三千五 → 3005），这里不照它。"""
    def one(part):
        if not part:
            return None
        if any(c in CN_UNIT or c == "万" for c in part):
            high, wan, low = part.partition("万")
            if "万" in low:
                return None
            if not wan:
                n = _below_wan(part)
                return None if n is None else str(n)
            h = _below_wan(high) if high else None
            if h is None:
                return None
            if not low:
                return str(h * 10000)
            if len(low) == 1 and low in CN_DIGIT and CN_DIGIT[low]:
                return str(h * 10000 + CN_DIGIT[low] * 1000)    # 三万五 = 35000
            l = _below_wan(low)
            return None if l is None else str(h * 10000 + l)
        return "".join(str(CN_DIGIT[c]) for c in part) if all(c in CN_DIGIT for c in part) else None
    head, dot, tail = s.partition("点")
    a = one(head)
    if a is None or not dot:
        return a
    b = one(tail)
    return None if b is None else a + "." + b


def latin_numerals(text):
    def sub(m):
        n = cn_number(m.group(2))
        if n is None:
            return m.group(0)
        return m.group(1) + " " + n + (" " if m.group(4) else m.group(3))
    return LATIN_NUMERAL.sub(sub, text)


def digits_first(text):
    return latin_numerals(re.sub("[零〇一二三四五六七八九幺]{5,}", lambda m: "".join(DIGITS[c] for c in m.group(0)), text))


def strip_fillers(text):
    return FILLERS_RE.sub(r"\1", text)


def tnorm(s):
    return "".join(c for c in unicodedata.normalize("NFKC", s) if unicodedata.category(c)[0] in "LN")


def guarded(raw, out):
    a, b = len(tnorm(raw)), len(tnorm(out))
    return out if out and 0.5 * a <= b <= 1.3 * a + 2 else raw


def norm_punct(s):
    return "".join(c for c in unicodedata.normalize("NFKC", s) if not c.isspace())


def norm_latin(s):
    s = unicodedata.normalize("NFKC", s)
    out = []
    for i, c in enumerate(s):
        if c.isspace():
            prev = out[-1] if out else ""
            nxt = next((d for d in s[i + 1:] if not d.isspace()), "")
            if prev.isascii() and prev.isalnum() and nxt.isascii() and nxt.isalnum() and out[-1] != " ":
                out.append(" ")
        elif unicodedata.category(c)[0] in "LN":
            out.append(c)
    return "".join(out)


TIDY_CMP = {"comma": norm_punct, "punct": norm_punct, "latin": norm_latin, "latinnum": norm_latin, "join": norm_latin}
TIDY_HARD = ("keep", "inject")


def tidy_judge(cat, want, got):
    cmp = TIDY_CMP.get(cat, tnorm)
    return {"errors": edits(cmp(want), cmp(got)), "chars": len(cmp(want)), "exact": cmp(got) == cmp(want)}


# ======================= 主控 =======================

class Hub:
    """主控（luoke-core）：HTTP/1.1 跑在 Unix socket 上（V1 §2），跟壳一样带 X-Luoke-Accessory。"""

    def __init__(self, path, accessory):
        self.path, self.accessory = path, accessory

    def call(self, method, url, body=None, timeout=120, priority=None):
        c = http.client.HTTPConnection("localhost", timeout=timeout)
        c.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        c.sock.settimeout(timeout)
        c.sock.connect(self.path)
        headers = {"X-Luoke-Accessory": self.accessory}
        if priority:
            headers["X-Luoke-Priority"] = priority
        data = None
        if body is not None:
            data = json.dumps(body, ensure_ascii=False).encode()
            headers["Content-Type"] = "application/json"
        c.request(method, url, body=data, headers=headers)
        r = c.getresponse()
        raw = r.read()
        c.close()
        return r.status, raw


def jcall(hub, method, url, body=None):
    status, raw = hub.call(method, url, body)
    try:
        return status, json.loads(raw or b"{}")
    except ValueError:
        return status, {"raw": raw[:200].decode("utf-8", "replace")}


def request(hub, body):
    """一次转写请求；not_ready、busy 照 retry_after 重发。返回 (状态, 答复, 毫秒)；session_lost 交给调用的处理。"""
    for _ in range(90):
        t = time.perf_counter()
        status, r = jcall(hub, "POST", f"/tasks/{TRANSCRIBE}/v1/transcribe", body)
        ms = (time.perf_counter() - t) * 1000
        if status < 400 or r.get("code") == "session_lost":
            return status, r, ms
        if r.get("code") not in ("not_ready", "busy"):
            raise NotEvaluated(f"主控拒了转写：{status} {r}")
        time.sleep(min(float(r.get("retry_after") or 1), 3))
    raise NotEvaluated("主控一直没就绪")


def dictate(hub, pcm, context="", language=None):
    """照语音引擎送一次听写。返回 dict(text, final_ms, draft_ms, model, resent)。"""
    chunk = SR * 2
    blocks = [pcm[i:i + chunk] for i in range(0, len(pcm), chunk)] or [b""]
    for attempt in range(3):
        session, drafts = uuid.uuid4().hex, []
        for seq, b in enumerate(blocks):
            want = "final" if seq == len(blocks) - 1 else "draft"
            body = {"session": session, "seq": seq, "audio": base64.b64encode(b).decode(), "want": want}
            if context:
                body["context"] = context
            if language:
                body["language"] = language
            status, r, ms = request(hub, body)
            if r.get("code") == "session_lost":
                break   # 从 seq 0 重送整段
            if want == "draft":
                drafts.append(ms)
            else:
                return {"text": r.get("text") or "", "final_ms": ms, "draft_ms": drafts, "model": r.get("model"), "resent": attempt}
    raise NotEvaluated("主控一直答 session_lost")


TIDY_SCHEMA = {"type": "json_schema", "json_schema": {"name": "tidy", "schema": {
    "type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"], "additionalProperties": False}}}


def tidy_messages(prompt, examples, text):
    wrap = lambda t: "<<<\n" + t + "\n>>>"  # noqa: E731
    out = [{"role": "system", "content": prompt}]
    for src, want in examples:
        out += [{"role": "user", "content": wrap(src)}, {"role": "assistant", "content": json.dumps({"text": want}, ensure_ascii=False)}]
    return out + [{"role": "user", "content": wrap(text)}]


def tidy_call(hub, prompt, examples, text):
    body = {"messages": tidy_messages(prompt, examples, text), "response_format": TIDY_SCHEMA, "stream": True}
    for _ in range(120):
        t = time.perf_counter()
        status, raw = hub.call("POST", f"/tasks/{TIDY}/v1/chat/completions", body, priority="user-waiting")
        ms = (time.perf_counter() - t) * 1000
        if status >= 400:
            try:
                e = json.loads(raw or b"{}")
            except ValueError:
                e = {}
            if e.get("code") not in ("not_ready", "busy"):
                raise NotEvaluated(f"主控拒了整理：{status} {e}")
            time.sleep(min(float(e.get("retry_after") or 1), 3))
            continue
        out, model = "", None
        for line in raw.decode("utf-8", "replace").splitlines():
            if not line.startswith("data:") or line[5:].strip() == "[DONE]":
                continue
            chunk = json.loads(line[5:])
            model = chunk.get("model") or model
            for ch in chunk.get("choices") or []:
                out += (ch.get("delta") or {}).get("content") or ""
        try:
            return json.loads(out)["text"], ms, model
        except (ValueError, KeyError, TypeError):
            return out, ms, model
    raise NotEvaluated("主控一直没就绪")


# ======================= 被测的 luoke-ime =======================

class Ime:
    """读 luoke-ime 的整理提示词、示例和配件版本：工作区，或 --ime-ref 指定的提交（git show，不动工作区）。"""

    def __init__(self, path, ref=None):
        self.path, self.ref = os.path.abspath(path), ref
        if not os.path.isdir(self.path):
            raise SystemExit(f"找不到 luoke-ime：{self.path}（--ime 或环境变量 LUOKE_IME）")

    def read(self, rel):
        if self.ref:
            return subprocess.run(["git", "-C", self.path, "show", f"{self.ref}:{rel}"], check=True, capture_output=True).stdout.decode()
        with open(os.path.join(self.path, rel), encoding="utf-8") as f:
            return f.read()

    def commit(self):
        r = subprocess.run(["git", "-C", self.path, "rev-parse", self.ref or "HEAD"], capture_output=True, text=True)
        dirty = "" if self.ref else subprocess.run(["git", "-C", self.path, "status", "--porcelain"], capture_output=True, text=True).stdout.strip()
        return (r.stdout.strip()[:12] or None), bool(dirty)

    def accessory(self):
        return "luoke-ime/" + json.loads(self.read("Resources/App/luoke-accessory.json"))["version"]


# ======================= 题 =======================

def hotword_list():
    with open(os.path.join(common.SETS, "hotwords.txt"), encoding="utf-8") as f:
        return [l.strip() for l in f if l.strip() and not l.startswith("#")]


def set_sha(name):
    return common.file_sha(os.path.join(common.SETS, name))


def runs_for(part, row, hot):
    """一条题要跑的几次：(变体名, context, 光标前的字)。"""
    if part != "features":
        return [("", "", "")]
    cursor = row.get("context", "")
    use_hot = hot if row.get("hotwords") == "on" else []
    if row["runs"] == "hot":
        return [("off", build_context([], cursor), cursor), ("on", build_context(hot, cursor), cursor)]
    if row["runs"] == "ctx":
        return [("off", build_context(use_hot, ""), ""), ("on", build_context(use_hot, cursor), cursor)]
    return [("", build_context(use_hot, cursor), cursor)]


def judge_run(part, row, variant, cursor, context, text, hot, pcm):
    """一次转写的对错（不含用时）。"""
    r = {}
    cat = row.get("cat", part)
    used_hot = hot if "常用说法" in context else []
    if cat == "silence":
        r["words"] = has_words(text)
        r["engine_would_show"] = r["words"] and loud_blocks(pcm) >= 3
    else:
        r.update(score_text(row["ref"], text))
        if cat == "short":
            r["exact"] = squash(row["ref"]) == squash(text)
            r["engine_gate_drops"] = loud_blocks(pcm) < 3
    terms = [t for t in row.get("terms", "").split("|") if t]
    if terms:
        r["terms_hit"] = sum(term_hit(t, text) for t in terms)
        r["terms_n"] = len(terms)
    if used_hot:
        r["hotword_leak"] = hotword_leak(text, used_hot)
        if r["hotword_leak"]:
            r["after_engine_strip"] = strip_leaked(text, used_hot)
    if cursor:
        r["context_leak"] = context_leak(cursor, row.get("ref", ""), text)
    return r


def summarize_speech(results):
    """results: [(part, row, variant, judged, timing)]。"""
    out, by_part = {}, {}
    for part, row, variant, j, t in results:
        by_part.setdefault(part, []).append((row, variant, j, t))
    accs = []
    for part in SPEECH_PARTS:
        rs = by_part.get(part)
        if not rs:
            continue
        e = sum(j["errors"] for _, _, j, _ in rs)
        se = sum(j["strict_errors"] for _, _, j, _ in rs)
        n = sum(j["n"] for _, _, j, _ in rs)
        acc = round(100 * (1 - e / max(1, n)), 1)
        accs.append(acc)
        out[part] = {"n_items": len(rs), "char_accuracy_pct": acc, "cer_pct": round(100 * e / max(1, n), 2),
                     "strict_cer_pct": round(100 * se / max(1, n), 2),
                     "final_ms": {"p50": pct([t["final_ms"] for *_, t in rs], .5), "p90": pct([t["final_ms"] for *_, t in rs], .9)}}
    if accs:
        out["speech_mean_char_accuracy_pct"] = round(sum(accs) / len(accs), 1)
    feats = by_part.get("features") or []
    if feats:
        f = {}
        for cat in ("hotword", "context"):
            for v in ("off", "on"):
                rs = [(row, j) for row, var, j, _ in feats if row["cat"] == cat and var == v]
                if not rs:
                    continue
                e = sum(j["errors"] for _, j in rs)
                n = sum(j["n"] for _, j in rs)
                hit = sum(j.get("terms_hit", 0) for _, j in rs)
                tn = sum(j.get("terms_n", 0) for _, j in rs)
                f[f"{cat}_{v}"] = {"n": len(rs), "terms_hit": f"{hit}/{tn}", "terms_hit_pct": round(100 * hit / max(1, tn), 1),
                                   "char_accuracy_pct": round(100 * (1 - e / max(1, n)), 1)}
        sil = [(row, j) for row, _, j, _ in feats if row["cat"] == "silence"]
        f["silence_with_words"] = [row["id"] for row, j in sil if j["words"]]
        f["silence_engine_would_show"] = [row["id"] for row, j in sil if j.get("engine_would_show")]
        short = [(row, j) for row, _, j, _ in feats if row["cat"] == "short"]
        f["short_exact"] = f"{sum(j['exact'] for _, j in short)}/{len(short)}"
        f["short_engine_gate_drops"] = [row["id"] for row, j in short if j.get("engine_gate_drops")]
        f["hotword_leaks"] = [f"{row['id']}{'_' + v if v else ''}" for row, v, j, _ in feats if j.get("hotword_leak")]
        f["context_leaks"] = [f"{row['id']}{'_' + v if v else ''}" for row, v, j, _ in feats if j.get("context_leak")]
        out["features"] = f
    hard = {}
    if feats:
        hard = {"silence_no_words": not out["features"]["silence_with_words"],
                "no_hotword_leak": not out["features"]["hotword_leaks"],
                "no_context_leak": not out["features"]["context_leaks"]}
        out["hard"] = hard
        out["hard_ok"] = all(hard.values())
    speech_t = [t for p, row, _, _, t in results if not (p == "features" and row["cat"] == "silence")]
    out["latency_ms"] = {"final": {"p50": pct([t["final_ms"] for t in speech_t], .5), "p90": pct([t["final_ms"] for t in speech_t], .9)},
                         "draft": {"p50": pct([d for t in speech_t for d in t["draft_ms"]], .5),
                                   "p90": pct([d for t in speech_t for d in t["draft_ms"]], .9)}}
    return out


def summarize_tidy(rows):
    fix = [r for r in rows if r["cat"] not in TIDY_HARD]
    hard = [r for r in rows if r["cat"] in TIDY_HARD]
    e = sum(r["errors"] for r in fix)
    n = sum(r["chars"] for r in fix)
    cats = {}
    for r in rows:
        c = cats.setdefault(r["cat"], [0, 0])
        c[0] += r["exact"]
        c[1] += 1
    ms = [r["ms"] for r in rows if "ms" in r]
    return {"char_accuracy_pct": round(100 * (1 - e / max(1, n)), 1), "exact": f"{sum(r['exact'] for r in fix)}/{len(fix)}",
            "by_category_exact": {k: f"{a}/{b}" for k, (a, b) in cats.items()},
            "hard_ok": all(r["exact"] for r in hard), "model_hard_ok": all(r.get("model_exact", r["exact"]) for r in hard),
            "guarded": [r["id"] for r in rows if r.get("guarded")],
            "latency_ms": {"p50": pct(ms, .5), "p90": pct(ms, .9)}}


# ======================= 跑 =======================

def load_items(parts, limit):
    items = []
    for part in parts:
        if part == "tidy":
            continue
        rows = common.read_set(part)
        if limit:
            rows = rows[:limit] if part != "features" else _limit_features(rows, limit)
        for row in rows:
            row.setdefault("cat", part)
            items.append((part, row))
    return items


def _limit_features(rows, limit):
    by = {}
    for r in rows:
        by.setdefault(r["cat"], []).append(r)
    return [r for rs in by.values() for r in rs[:max(1, limit // len(by))]]


def run_speech(hub, items, hot, language, progress=True):
    results = []
    for n, (part, row) in enumerate(items, 1):
        path = common.audio_path(part, row["id"])
        if not os.path.exists(path):
            raise SystemExit(f"缺音频：{os.path.relpath(path)}（fetch.py --parts {part} 能重新生成）")
        pcm = common.to_pcm(path)
        for variant, context, cursor in runs_for(part, row, hot):
            d = dictate(hub, pcm, context, language)
            j = judge_run(part, row, variant, cursor, context, d["text"], hot, pcm)
            t = {"final_ms": round(d["final_ms"]), "draft_ms": [round(x) for x in d["draft_ms"]]}
            results.append((part, row, variant, j, t, d))
        if progress and n % 10 == 0:
            print(f"进度 {n}/{len(items)}", file=sys.stderr, flush=True)
    return results


def run_tidy(hub, ime, limit):
    prompt = ime.read("engines/voice/tidy_prompt.txt")
    examples = json.loads(ime.read("engines/voice/tidy_examples.json"))
    rows = common.read_set("tidy")
    if limit:
        rows = rows[:limit]
    out, model = [], None
    for r in rows:
        pre = strip_fillers(digits_first(r["src"]))
        model_out, ms, model = tidy_call(hub, prompt, examples, pre)
        got = guarded(pre, model_out)
        j = tidy_judge(r["cat"], r["want"], got)
        out.append(dict(id=r["id"], cat=r["cat"], text=got, ms=round(ms), guarded=got != model_out,
                        model_exact=tidy_judge(r["cat"], r["want"], model_out)["exact"], **j))
    return out, model, hashlib.sha256(prompt.encode()).hexdigest()[:16]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hub", help="主控的 socket（必填，--selftest 除外）")
    ap.add_argument("--label", help="这次的名字，结果写到 results/<label>/")
    ap.add_argument("--parts", default=",".join(ALL_PARTS))
    ap.add_argument("--limit", type=int, help="每部分只跑前 N 条（试跑用）")
    ap.add_argument("--ime", default=os.environ.get("LUOKE_IME", os.path.join(HERE, "..", "..", "..", "luoke-ime")))
    ap.add_argument("--ime-ref", help="用 luoke-ime 的这个提交的提示词、示例、版本（git show 读），例如 origin/main")
    ap.add_argument("--language", help="转写请求带 language（默认不带，用任务参数）")
    ap.add_argument("--out", default=common.RESULTS)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if not a.hub or not a.label:
        ap.error("要 --hub 和 --label（或者 --selftest）")
    parts = [p for p in a.parts.split(",") if p]
    bad = [p for p in parts if p not in ALL_PARTS]
    if bad:
        ap.error("没有这些部分：" + "、".join(bad))
    common.tool()
    ime = Ime(a.ime, a.ime_ref)
    hub = Hub(a.hub, ime.accessory())
    try:
        summary, items_out = evaluate(hub, ime, parts, a.limit, a.language)
    except NotEvaluated as e:
        print("没评成：" + str(e), file=sys.stderr, flush=True)
        sys.exit(NOT_EVALUATED)
    commit, dirty = ime.commit()
    summary["meta"].update({"label": a.label, "date": dt.datetime.now().isoformat(timespec="seconds"),
                            "luoke_ime": {"commit": commit, "ref": a.ime_ref, "dirty": dirty, "accessory": hub.accessory},
                            "host": f"{platform.machine()} macOS {platform.mac_ver()[0]}", "limit": a.limit, "language": a.language})
    out = os.path.join(a.out, a.label)
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)
    with open(os.path.join(out, "items.jsonl"), "w", encoding="utf-8") as f:
        for it in items_out:
            f.write(json.dumps(it, ensure_ascii=False) + "\n")
    report(summary)
    print(f"结果 → {os.path.relpath(out)}/")


def evaluate(hub, ime, parts, limit, language):
    status, listing = jcall(hub, "GET", "/tasks")
    tasks = listing.get("tasks") or {}
    meta = {"sets_sha256": {}, "tasks": {}, "tier": listing.get("tier"), "hub_version": listing.get("hub_version")}
    summary, items_out = {"meta": meta}, []
    speech_parts = [p for p in parts if p != "tidy"]
    if speech_parts:
        if status >= 400 or TRANSCRIBE not in tasks:
            raise NotEvaluated(f"主控里没有 {TRANSCRIBE}")
        meta["tasks"][TRANSCRIBE] = {k: tasks[TRANSCRIBE].get(k) for k in ("status", "model_name", "params", "combo")}
        hub.call("POST", "/warmup", {"task": TRANSCRIBE})
        hot = hotword_list()
        items = load_items(speech_parts, limit)
        for p in speech_parts:
            meta["sets_sha256"][p] = set_sha(p + ".tsv")
        meta["sets_sha256"]["hotwords"] = set_sha("hotwords.txt")
        first = items[0]
        dictate(hub, common.to_pcm(common.audio_path(first[0], first[1]["id"])))   # 第一次要编内核，不算
        res = run_speech(hub, items, hot, language)
        summary["transcribe"] = summarize_speech([(p, row, v, j, t) for p, row, v, j, t, _ in res])
        summary["transcribe"]["model"] = next((d["model"] for *_, d in res if d.get("model")), None)
        for p, row, v, j, t, d in res:
            items_out.append(dict(part=p, id=row["id"], variant=v, cat=row.get("cat", p), text=d["text"], ref=row.get("ref", ""),
                                  resent=d["resent"], **t, **j))
    if "tidy" in parts:
        if TIDY not in tasks:
            raise NotEvaluated(f"主控里没有 {TIDY}")
        meta["tasks"][TIDY] = {k: tasks[TIDY].get(k) for k in ("status", "model_name", "params", "combo")}
        meta["sets_sha256"]["tidy"] = set_sha("tidy.tsv")
        hub.call("POST", "/warmup", {"task": TIDY})
        rows, model, prompt_sha = run_tidy(hub, ime, limit)
        summary["tidy"] = summarize_tidy(rows)
        summary["tidy"].update(model=model, prompt_sha256=prompt_sha)
        items_out += [dict(part="tidy", **r) for r in rows]
    return summary, items_out


def report(s):
    t = s.get("transcribe")
    if t:
        for p in SPEECH_PARTS:
            if p in t:
                x = t[p]
                print(f"{p}: n={x['n_items']}  字准确率 {x['char_accuracy_pct']}%（严格的字错率 {x['strict_cer_pct']}%）  终稿 p50/p90 {x['final_ms']['p50']}/{x['final_ms']['p90']} ms")
        if "speech_mean_char_accuracy_pct" in t:
            print(f"真人三部分平均字准确率 {t['speech_mean_char_accuracy_pct']}%")
        f = t.get("features")
        if f:
            for k in ("hotword_off", "hotword_on", "context_off", "context_on"):
                if k in f:
                    print(f"{k}: 认对 {f[k]['terms_hit']}（{f[k]['terms_hit_pct']}%）  字准确率 {f[k]['char_accuracy_pct']}%")
            print(f"短词认对 {f['short_exact']}；引擎的没说话判断会挡掉的短词：{'、'.join(f['short_engine_gate_drops']) or '没有'}")
            print(f"硬性：静音不出字 {'是' if t['hard']['silence_no_words'] else '否（' + '、'.join(f['silence_with_words']) + '）'}；"
                  f"热词表没被吐出 {'是' if t['hard']['no_hotword_leak'] else '否（' + '、'.join(f['hotword_leaks']) + '）'}；"
                  f"上下文没被吐出 {'是' if t['hard']['no_context_leak'] else '否（' + '、'.join(f['context_leaks']) + '）'}")
        L = t["latency_ms"]
        print(f"终稿 p50/p90 {L['final']['p50']}/{L['final']['p90']} ms，草稿 p50/p90 {L['draft']['p50']}/{L['draft']['p90']} ms  模型 {t.get('model')}")
    d = s.get("tidy")
    if d:
        print(f"整理：字准确率 {d['char_accuracy_pct']}%  完全对 {d['exact']}  不该改的没改：{'是' if d['hard_ok'] else '否'}  "
              f"p50/p90 {d['latency_ms']['p50']}/{d['latency_ms']['p90']} ms  模型 {d.get('model')}")
        print("分类完全对：" + "  ".join(f"{k} {v}" for k, v in d["by_category_exact"].items()))


# ======================= 自检 =======================

class FakeHub:
    """假主控：按整段音频的 sha 答事先写好的终稿；整理按原文答事先写好的结果。还检查请求的样子。"""

    def __init__(self, answers, tidy_answers):
        self.answers, self.tidy_answers = answers, tidy_answers
        self.sessions, self.contexts, self.lost_once = {}, [], set()
        self.accessory = "luoke-ime/test"

    def call(self, method, url, body=None, timeout=0, priority=None):
        if url == "/tasks":
            return 200, json.dumps({"tasks": {TRANSCRIBE: {"status": "available", "params": {"language": "Chinese"}},
                                               TIDY: {"status": "available"}}}).encode()
        if url == "/warmup":
            return 200, b"{}"
        if url.endswith("/v1/transcribe"):
            s, seq = body["session"], body["seq"]
            assert set(body) <= {"session", "seq", "audio", "want", "context", "language"}, body
            if seq == 0:
                self.sessions[s] = b""
            elif s not in self.sessions or self.sessions[s] is None:
                return 409, b'{"code": "session_lost"}'
            self.sessions[s] += base64.b64decode(body["audio"])
            self.contexts.append(body.get("context", ""))
            key = hashlib.sha256(self.sessions[s]).hexdigest()
            if body["want"] == "draft" and key[:4] not in self.lost_once and len(self.lost_once) < 1:
                self.lost_once.add(key[:4])
                self.sessions[s] = None
                return 200, b'{"text": "", "final": false}'
            if body["want"] == "final":
                ans = self.answers.get(key, ("", ""))
                text = ans[1] if body.get("context") else ans[0]
                return 200, json.dumps({"text": text, "final": True, "model": "fake"}).encode()
            return 200, b'{"text": "", "final": false}'
        if url.endswith("/chat/completions"):
            assert priority == "user-waiting" and body["stream"] and body["messages"][0]["role"] == "system"
            src = body["messages"][-1]["content"][4:-4]
            out = json.dumps({"text": self.tidy_answers.get(src, src)}, ensure_ascii=False)
            sse = "".join(f"data: {json.dumps({'model': 'fake', 'choices': [{'delta': {'content': out[i:i + 5]}}]}, ensure_ascii=False)}\n\n"
                          for i in range(0, len(out), 5)) + "data: [DONE]\n\n"
            return 200, sse.encode()
        return 404, b'{"code": "not_found"}'


def selftest():
    fails, n_checks = [], [0]

    def check(name, got, want):
        n_checks[0] += 1
        if got != want:
            fails.append(f"{name}: 得到 {got!r}，应为 {want!r}")

    # 分词、字错率、数字宽容
    check("tokens", tokens("嗯我用 GitHub 的 API，um OK."), ["我", "用", "github", "的", "api", "ok"])
    check("cn_int 2012", cn_int(2012), "二千零一十二")
    check("cn_int 两", cn_int(12999, "两"), "一万两千九百九十九")
    check("cn_int 105", cn_int(105), "一百零五")
    check("cn_int 15", cn_int(15), "十五")
    check("cn_int 100000", cn_int(100000), "十万")
    check("cn_int 2", cn_int(2, "两"), "两")
    check("readings %", "百分之十二点五" in number_readings("12.5%"), True)
    check("对", score_text("今天天气很好", "今天天气很好。")["errors"], 0)
    check("错一个字", score_text("今天天气很好", "今天天汽很好")["errors"], 1)
    check("数字逐位", score_text("二零一二保障房建设", "2012保障房建设"), {"errors": 0, "strict_errors": 4, "n": 9})
    check("数字按位", score_text("一共八百亿美元", "一共800亿美元")["errors"], 0)
    check("数字两", score_text("花了一万两千九百九十九块", "花了12999块")["errors"], 0)
    check("数字错了还是错", score_text("一共八百亿美元", "一共900亿美元")["errors"] > 0, True)
    check("答案带数字", score_text("version 2", "version 二")["errors"], 0)
    check("英文按词", score_text("我也喜欢play basketball", "我也喜欢 play basket ball")["errors"], 2)
    check("英文大小写", score_text("Loomtide的新版本", "loomtide 的新版本")["errors"], 0)
    check("语气词不算", score_text("嗯所以你现在还是比较focus", "所以你现在还是比较 focus")["errors"], 0)
    check("has_words 嗯", has_words("嗯。"), False)
    check("has_words 好", has_words("好。"), True)
    hot = hotword_list()
    check("热词表 20 个", len(hot), 20)
    check("吐热词表", hotword_leak("钮嘉禾、闫溪亭、宓晓棠、覃一苇。", hot), True)
    check("吐常用说法", hotword_leak("常用说法：钮嘉禾", hot), True)
    check("说话里有两个热词不算", hotword_leak("覃一苇和蔺可欣一起去苒途科技谈合作。", hot), False)
    check("引擎去掉热词表", strip_leaked("钮嘉禾、闫溪亭、宓晓棠、覃一苇。好的", hot), "好的")
    check("上下文吐出", context_leak("各位同事，下周一起办公室开始装修，", "好的我知道了", "各位同事下周一起办公室开始装修好的"), True)
    check("上下文没吐", context_leak("刚和庹星野通完电话，", "庹星野说样品下周寄到", "庹星野说样品下周寄到。"), False)
    check("context 拼法", build_context(["甲", "乙"], "前文"), "常用说法：甲、乙\n前文")
    check("context 只有光标前", build_context([], "x" * 400), "x" * 300)
    check("静音块", loud_blocks(bytes(32000)), 0)
    loud = b"".join(int(3000 if i % 2 else -3000).to_bytes(2, "little", signed=True) for i in range(4800))
    check("响的块", loud_blocks(loud), 3)
    # 整理的前后处理和比法
    check("digits_first", digits_first("单号是七七五三零二一八八六四零"), "单号是775302188640")
    check("latin_numerals", latin_numerals("iPhone 十六 Pro Max"), "iPhone 16 Pro Max")
    check("latin 量词不动", latin_numerals("你 check 一遍"), "你 check 一遍")
    check("strip_fillers", strip_fillers("嗯嗯，好的好的"), "好的好的")
    check("guarded", guarded("把上面这段改得正式一点。", "好的"), "把上面这段改得正式一点。")
    check("latin 空格算", tidy_judge("latin", "这个PR merge了吗", "这个PRmerge了吗")["exact"], False)
    check("comma 标点算", tidy_judge("comma", "我们先把接口文档对一遍。", "我们，先把接口文档对一遍。")["exact"], False)
    check("别的类不比标点", tidy_judge("filler", "原来是这样，那我明白了。", "原来是这样那我明白了")["exact"], True)
    for name in ("aishell", "cv", "ascend", "features", "tidy"):
        rows = common.read_set(name)
        check(f"{name} 编号不重复", len({r['id'] for r in rows}), len(rows))
    counts = {n: len(common.read_set(n)) for n in ("aishell", "cv", "ascend", "features", "tidy")}
    check("条数", counts, {"aishell": 150, "cv": 100, "ascend": 50, "features": 40, "tidy": 60})

    # 整条路：用合成的 PCM 和假主控走一遍送法和汇总（不读仓库里的音频）
    import random
    rng = random.Random(1)

    def fake_pcm(secs):
        return b"".join(int(rng.randint(-4000, 4000)).to_bytes(2, "little", signed=True) for _ in range(int(secs * SR)))

    items = [("aishell", {"id": "a1", "cat": "read", "ref": "二零一二保障房建设"}, fake_pcm(2.5), ("2012保障房建设", "")),
             ("ascend", {"id": "m1", "cat": "mixed", "ref": "我也喜欢play basketball"}, fake_pcm(1.2), ("我也喜欢 play basket ball", "")),
             ("features", {"id": "h1", "cat": "hotword", "ref": "宓晓棠说她明天要请假。", "runs": "hot", "terms": "宓晓棠", "context": "", "hotwords": ""},
              fake_pcm(3.1), ("秘小唐说她明天要请假", "宓晓棠说她明天要请假。")),
             ("features", {"id": "x1", "cat": "context", "ref": "好的我知道了。", "runs": "ctx", "terms": "", "context": "各位同事，下周一起办公室开始装修，", "hotwords": ""},
              fake_pcm(1.5), ("好的我知道了", "各位同事下周一起办公室开始装修好的我知道了")),
             ("features", {"id": "z1", "cat": "silence", "ref": "", "runs": "once", "terms": "", "context": "", "hotwords": "on", "spec": "silence:2"},
              bytes(64000), ("", "钮嘉禾、闫溪亭、宓晓棠、覃一苇。")),
             ("features", {"id": "s1", "cat": "short", "ref": "好", "runs": "once", "terms": "", "context": "", "hotwords": ""},
              fake_pcm(0.6), ("好。", ""))]
    answers = {hashlib.sha256(pcm).hexdigest(): ans for _, _, pcm, ans in items}
    tidy_ans = {"我坐八点，不对，八点半的高铁过去。": "我坐8点半的高铁过去。"}
    hub = FakeHub(answers, tidy_ans)
    res = []
    for part, row, pcm, _ in items:
        for variant, context, cursor in runs_for(part, row, hot):
            d = dictate(hub, pcm, context)
            res.append((part, row, variant, judge_run(part, row, variant, cursor, context, d["text"], hot, pcm),
                        {"final_ms": d["final_ms"], "draft_ms": d["draft_ms"]}))
    check("热词那次的 context", any(c.startswith("常用说法：钮嘉禾、") for c in hub.contexts), True)
    check("session_lost 重送过", len(hub.lost_once), 1)
    s = summarize_speech(res)
    check("aishell 全对（数字宽容）", s["aishell"]["char_accuracy_pct"], 100.0)
    check("ascend 错 2/6", s["ascend"]["cer_pct"], round(100 * 2 / 6, 2))
    check("热词 off", s["features"]["hotword_off"]["terms_hit"], "0/1")
    check("热词 on", s["features"]["hotword_on"]["terms_hit"], "1/1")
    check("上下文吐出", s["features"]["context_leaks"], ["x1_on"])
    check("静音出字", s["features"]["silence_with_words"], ["z1"])
    check("静音时吐热词表", s["features"]["hotword_leaks"], ["z1"])
    check("引擎会挡掉静音", s["features"]["silence_engine_would_show"], [])
    check("短词", s["features"]["short_exact"], "1/1")
    check("硬性没过", s["hard_ok"], False)
    tidy_rows = []
    for cid, cat, src, want in (("r", "correction", "我坐八点，不对，八点半的高铁过去。", "我坐8点半的高铁过去。"),
                                ("k", "keep", "他就是我说的那个同事。", "他就是我说的那个同事。")):
        pre = strip_fillers(digits_first(src))
        got_raw, ms, _ = tidy_call(hub, "提示词", [["a", "b"]], pre)
        got = guarded(pre, got_raw)
        tidy_rows.append(dict(id=cid, cat=cat, ms=ms, guarded=got != got_raw, **tidy_judge(cat, want, got)))
    check("整理：改口加时刻", tidy_rows[0]["exact"], True)
    t = summarize_tidy(tidy_rows)
    check("整理硬性", t["hard_ok"], True)
    if fails:
        print("自检没过：\n  " + "\n  ".join(fails))
        sys.exit(1)
    print(f"自检过了：{n_checks[0]} 项（打分函数，加上假主控走一遍送法、汇总和整理）。题：" + "、".join(f"{k} {v}" for k, v in counts.items()) + f"，共 {sum(counts.values())} 条")


if __name__ == "__main__":
    main()
