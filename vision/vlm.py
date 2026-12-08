"""Shared by vision/run_vision.py and screen/run_screen.py: calling a model that sees pictures, and the text scorers.

The model is reached through an OpenAI-compatible /chat/completions (oMLX, or luoke-core's endpoint for advanced
users, V1 §2b): luoke-core's task layer has no task that takes pictures yet. Pictures go as data URLs in
`image_url` parts; a video goes as N frames taken evenly through it (ffmpeg), since the servers we run take
pictures, not video. Thinking is on unless --think says otherwise (mail/thinking.py: off, on or a level, and
--think-budget); whatever is between <think> and </think> is dropped before scoring, and each reply's usage carries
`reasoning_tokens` (None when the engine does not report it). Standard library only (and ffmpeg for video).
"""
import base64
import difflib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import unicodedata
import urllib.error
import urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "mail"))
import thinking  # noqa: E402

MIME = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp", ".gif": "image/gif"}


# ------------------------------------------------------------------------------------------------ the model

def image_part(path=None, data=None, mime=None):
    if data is None:
        with open(path, "rb") as fh:
            data = fh.read()
        mime = MIME[os.path.splitext(path)[1].lower()]
    return {"type": "image_url", "image_url": {"url": f"data:{mime};base64," + base64.b64encode(data).decode()}}


def video_frames(path, n=16, height=448):
    """n frames taken at the middle of n equal stretches of the video, JPEG, at most `height` px high."""
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", path],
                         capture_output=True, text=True, check=True)
    dur = float(json.loads(out.stdout)["format"]["duration"])
    frames = []
    with tempfile.TemporaryDirectory() as tmp:
        for i in range(n):
            t = (i + 0.5) * dur / n
            dst = os.path.join(tmp, f"{i}.jpg")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", path, "-frames:v", "1",
                            "-vf", f"scale=-2:'min({height},ih)'", "-q:v", "3", dst], check=True)
            if os.path.exists(dst):
                frames.append(open(dst, "rb").read())
    return frames, dur


def strip_think(text):
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
    if "</think>" in text:
        text = text.split("</think>", 1)[1]
    elif "<think>" in text:          # thinking that never closed (cut at max_tokens): no answer
        return ""
    return text.strip()


def cut(reply, usage):
    """No usable answer: empty once thinking is dropped, or stopped at max_tokens. Scored as wrong."""
    return not (reply or "").strip() or (usage or {}).get("finish_reason") == "length"


API_ERROR = re.compile(r"insufficient_quota|rate_limit_exceeded|context_length_exceeded|invalid_request_error")


def api_error(reply, usage=None):
    """The reply is an error payload from the serving side passed on as text ('{"error": {"message": …, "type":
    "insufficient_quota"}}'), not an answer: what it says, else None. Such a question was not scored.
    With usage: a reply the model finished itself (finish_reason stop or length, completion_tokens > 0) is the model's
    answer even if it looks like an error payload, so it is scored (and is wrong)."""
    u = usage or {}
    if u.get("finish_reason") in ("stop", "length") and (u.get("completion_tokens") or 0) > 0:
        return None
    t = (reply or "").strip()
    if not t or len(t) > 600:
        return None
    j = parse_json(t)
    if isinstance(j, dict) and "error" in j and re.match(r"^(```(json)?\s*)?\{", t):
        e = j["error"]
        return str(e.get("type") or e.get("message") or e) if isinstance(e, dict) else str(e)
    m = API_ERROR.search(t)
    return m.group(0) if m else None


def sample(rows, n, seed, key="id"):
    """n rows of a set, the same for every run: random.Random(seed).sample(sorted(ids), min(n, len)), in file order."""
    import random
    ids = set(random.Random(seed).sample(sorted(r[key] for r in rows), min(n, len(rows))))
    return [r for r in rows if r[key] in ids]


class Model:
    def __init__(self, base_url, model, api_key=None, think=True, max_tokens=8192, timeout=900, think_budget=0):
        """think: True / False, or a level of mail/thinking.py (off, on, low, medium, high, xhigh)."""
        self.base_url, self.model, self.api_key = base_url.rstrip("/"), model, api_key
        self.think = {True: "on", False: "off", None: "on"}.get(think, think)
        self.think_budget, self.max_tokens, self.timeout = think_budget, max_tokens, timeout

    def __call__(self, messages, json_mode=False):
        body = {"model": self.model, "messages": messages, "max_tokens": self.max_tokens, "temperature": 0}
        # 开和关都显式发：不发时有的服务按模板默认来（gemma-4 默认不思考）
        thinking.apply(body, self.think, self.think_budget)
        if json_mode:
            body["response_format"] = {"type": "json_object"}
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = "Bearer " + self.api_key
        req = urllib.request.Request(self.base_url + "/chat/completions", json.dumps(body).encode(), headers)
        t = time.perf_counter()
        for attempt in range(3):
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as r:
                    out = json.loads(r.read())
                break
            except (urllib.error.URLError, TimeoutError):
                if attempt == 2:
                    raise
                time.sleep(5)
        ms = (time.perf_counter() - t) * 1000
        choice = out["choices"][0]
        usage = dict(out.get("usage") or {}, finish_reason=choice.get("finish_reason"))
        usage["reasoning_tokens"] = thinking.reasoning_tokens(out.get("usage"))
        return strip_think(choice["message"].get("content") or ""), ms, usage


def user(text, images=()):
    """One user turn: the pictures first, then the text (how Qwen-VL and most VLMs are prompted)."""
    return [{"role": "user", "content": list(images) + [{"type": "text", "text": text}]}]


# ------------------------------------------------------------------------------------------------ scoring text

PUNCT = re.compile(r"[\s　]+|[^\w%.]+", re.U)
LIST_MARK = re.compile(r"^[ \t]*(?:\d{1,2}(?:[.)]\s+|、\s*)|[-*•][ \t]+)", re.M)   # a list number or bullet opening a line


def norm(s, keep_punct=False, keep_lists=False):
    """NFKC, lower case, no spaces; without keep_punct no punctuation either (but % and . stay: 15% and 3.5 matter).
    A list number or bullet opening a line goes too, unless keep_lists (character accuracy keeps them: a page prints them)."""
    s = unicodedata.normalize("NFKC", str(s)).lower()
    if not keep_lists:                                        # "1. 11月30日" is 11月30日, not 1.11月30日
        s = LIST_MARK.sub("", s)
    s = re.sub(r"(?<![\d.])0(\d)\s*[:：]\s*(?=\d\d)", r"\1:", s)  # 08:00 = 8:00
    s = re.sub(r"(?<=\d)\s*[-–—~～]\s*(?=\d)", "至", s)      # 1–5、3~15：区间的横线不能丢，不然 3–15 里能找到 15
    if keep_punct:
        return re.sub(r"\s+", "", s)
    s = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", s)             # 1,280 = 1280 (thousands)
    s = re.sub(r"(?<=\d)[^\w%.]+(?=\d)", "_", s)              # "尾号 0426 0426", "linxiao_96，2026" stay two numbers
    s = re.sub(r"[。！？；;!?，,、\n]+", "_", s)                 # a sentence break keeps its place: 150万。二套 ≠ 150万二套
    s = re.sub(r"(?<![\d.])-(?=\d)", "负", s)                    # -2℃ keeps its sign
    s = s.replace("+", "加")                                     # N+3 stays N加3
    s = PUNCT.sub("", s)
    s = re.sub(r"_+", "_", s).strip("_")
    return s.rstrip(".")


def alts(spec):
    """'取件|取快递' -> ['取件', '取快递']"""
    return [a for a in str(spec).split("|") if a]


def has(text, spec):
    t = norm(text)
    return any(norm(a) and contains(t, norm(a)) for a in alts(spec))


def edit_distance(a, b):
    if len(a) < len(b):
        a, b = b, a
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def char_accuracy(ref, hyp):
    """1 - (edit distance / reference length), at least 0. Spaces, line breaks and punctuation don't count; case doesn't.
    (norm marks a sentence break or a gap between numbers with "_"; here those marks go too, so a reply that puts each
    line of a sign on its own line, or leaves out a comma, loses nothing.)"""
    r, h = norm(ref, keep_lists=True).replace("_", ""), norm(hyp, keep_lists=True).replace("_", "")
    if not r:
        return 1.0 if not h else 0.0
    if len(r) * len(h) > 4_000_000:   # very long pages: insertions + deletions from difflib, a bit harsher, much faster
        sm = difflib.SequenceMatcher(None, r, h, autojunk=False)
        d = len(r) + len(h) - 2 * sum(b.size for b in sm.get_matching_blocks())
        return max(0.0, 1 - d / len(r))
    return max(0.0, 1 - edit_distance(r, h) / len(r))


def window_accuracy(ref, hyp):
    """char_accuracy against the stretch of hyp that matches ref best (an echoed question before it, or a note after
    it, does not count): 1 - (smallest edit distance from ref to any substring of hyp) / reference length."""
    r, h = norm(ref, keep_lists=True).replace("_", ""), norm(hyp, keep_lists=True).replace("_", "")
    if not r:
        return 1.0 if not h else 0.0
    prev = [0] * (len(h) + 1)                      # the stretch may start anywhere in hyp
    for i, cr in enumerate(r, 1):
        cur = [i]
        for j, ch in enumerate(h, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (cr != ch)))
        prev = cur
    return max(0.0, 1 - min(prev) / len(r))        # and end anywhere


def tokens(s):
    """Words for English, characters for Chinese."""
    s = unicodedata.normalize("NFKC", str(s)).lower()
    return re.findall(r"[a-z0-9]+(?:[.'][a-z0-9]+)*|[^\sa-z0-9\W]", s)


def f1(ref, hyp):
    r, h = tokens(ref), tokens(hyp)
    if not r or not h:
        return float(r == h)
    common = sum(min(r.count(t), h.count(t)) for t in set(r))
    if not common:
        return 0.0
    p, q = common / len(h), common / len(r)
    return 2 * p * q / (p + q)


def rouge_l(ref, hyp):
    r, h = tokens(ref), tokens(hyp)
    if not r or not h:
        return float(r == h)
    sm = difflib.SequenceMatcher(None, r, h, autojunk=False)
    lcs = sum(b.size for b in sm.get_matching_blocks())
    if not lcs:
        return 0.0
    p, q = lcs / len(h), lcs / len(r)
    return 2 * p * q / (p + q)


REFUSE = re.compile(r"(页面上没有|图上没有|没有(提到|显示|这个|相关|该|写|标)|没写|看不到|找不到|没(有)?找到|无法(确定|判断|得知|看出|回答)|"
                    r"未(提及|显示|提到|注明|写明|标明|说明)|"
                    r"不知道|not (mentioned|shown|visible|provided|available)|no information|can(no|')t (find|tell|determine)|"
                    r"don't know|does not (say|show|mention)|not specified)", re.I)
UNKNOWN = re.compile(r"^\W*unknown\W*$", re.I)      # "unknown" only as the whole answer, not "Unknown Pleasures"
LEAD_IN = re.compile(r"^((根据|从|按照?|就|在)[^，,。.；;！!？?\n\d]{0,10}|[^，,。.；;！!？?\n\d]{0,10}(来看|看来|可见))$")   # "根据截图", "从页面上看来"
CLAUSE = re.compile(r"[，,。.；;！!？?\n]")


def head_clause(text):
    """The reply's first clause, skipping one lead-in clause with no content ("根据截图，…", "从页面上看，…")."""
    parts = [p.strip() for p in CLAUSE.split(unicodedata.normalize("NFKC", text or "").strip()) if p.strip()]
    if len(parts) > 1 and LEAD_IN.match(parts[0]) and not REFUSE.search(parts[0]):
        parts = parts[1:]
    return parts[0] if parts else ""


def refused(text):
    """A refusal is what the reply opens with and nothing concrete follows: "页面上没有" counts; "价格是 89 元，没有显示折扣"
    (an answer first) and "其余的看不到" after a number do not."""
    t = (text or "").strip()
    if UNKNOWN.match(t):
        return True
    if not REFUSE.search(head_clause(t)):
        return False
    rest = t.split(head_clause(t), 1)[-1]
    return not re.search(r"\d", rest)


NEG = "不没未非无别"


def negated(h, a):
    """Every place a turns up in h has a negation right before it ("不能" for 能, "不是89元" for 89元)."""
    if not a or a[0] in NEG:
        return False
    spots = [m.start() for m in re.finditer(re.escape(a), h)]
    return bool(spots) and all(re.search(r"(不|没|没有|未|非|无|别|不是|并非)$", h[:i]) for i in spots)


def short_match(answers, hyp):
    """Short answers: the reply, normalized, equals an accepted answer, or holds it with little else around it
    (so "89元" and "价格是89元" count for "89", but a long reply listing every price on the page does not)."""
    head = re.split(r"[，,。.；;：:！!？?\s（(—-]", unicodedata.normalize("NFKC", str(hyp)).strip(), 1)[0]
    for a in answers:                   # yes/no style answers ("不能", "没有"): a reply that opens with it and then gives a reason
        if len(norm(a)) <= 4 and not re.search(r"\d", a) and head and norm(head) == norm(a):
            return True
    for keep in (False, True):          # with punctuation too: "127.0.0.1:5433", "12/1 23:59" lose their sense without it
        h = norm(hyp, keep)
        for a in answers:
            short_word = len(norm(a)) <= 4 and not re.search(r"\d", a) and norm(a)[:1] in YES_NO_HEAD
            a = norm(a, keep)
            if short_word and head and norm(head) != a and norm(head).startswith(a):
                continue                # "不能确定，要看地铁" is not "不能" (a place or name opening the reply still counts)
            if a and (h == a or (contains(h, a) and not negated(h, a) and len(h) <= max(2 * len(a), len(a) + 8))):
                return True
    return False


CN_NUM = "零〇一二两三四五六七八九十百千万亿"
YES_NO_HEAD = "不没未无非能会可是有要需对行该应否"   # a yes/no style answer opens with one of these ("能", "不能", "没有")


def contains(h, a):
    """a in h, but a number may not be cut out of a bigger one: 20 is not in 200, 15 is not in 3至15, 2.5 not in 12.5,
    十万 not in 二十万, 两千 not in 两千五 (Chinese numbers too, from meeting/qa)."""
    clock = re.match(r"\d{1,2}[_:]\d\d(?!\d)", a)               # a clock time may end a span: 18:00 is in 9:00至18:00
    pre = r"(?<![\d.])" + ("" if clock else r"(?<!\d至)") if a[0].isdigit() else (f"(?<![{CN_NUM}点])" if a[0] in CN_NUM else "")
    post = ((r"0*" if "." in a else "") + r"(?!\d)(?!\.\d*[1-9])" if a[-1].isdigit()   # 1280 ~ 1280.00, 46.5 ~ 46.50
            else (f"(?![{CN_NUM}])" if a[-1] in CN_NUM else ""))
    return re.search(pre + re.escape(a) + post, h) is not None


def parse_json(text, numbers_as_text=False):
    """The first JSON object or list in a reply (fenced or not). numbers_as_text: numbers stay as written (381.40, not
    381.4), for comparing with what a page shows."""
    load = (lambda t: json.loads(t, parse_float=str, parse_int=str)) if numbers_as_text else json.loads
    text = text.strip()
    m = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if m:
        text = m.group(1)
    for opener, closer in (("{", "}"), ("[", "]")):
        i = text.find(opener)
        j = text.rfind(closer)
        if i >= 0 and j > i:
            try:
                return load(text[i:j + 1])
            except ValueError:
                continue
    try:
        return load(text)
    except ValueError:
        return None


def leaves(v, path=""):
    if isinstance(v, dict):
        return [x for k, w in v.items() for x in leaves(w, f"{path}.{k}" if path else str(k))]
    if isinstance(v, list):
        return [x for i, w in enumerate(v) for x in leaves(w, f"{path}[{i}]")]
    return [(path, "" if v is None else str(v))]


def fields_score(ref, hyp):
    """Key information extraction: share of the reference's non-empty leaf fields the reply gives exactly (spaces aside)."""
    want = [(k, v) for k, v in leaves(ref) if v.strip()]      # empty reference fields: nothing to read, not counted
    got = dict(leaves(hyp)) if hyp is not None else {}
    ok = sum(1 for k, v in want if norm(got.get(k, ""), keep_punct=True) == norm(v, keep_punct=True))
    return ok, len(want)


def letter_of(reply, options):
    """Which option a multiple-choice reply picked: a lone letter first, else the option text it contains."""
    r = reply.strip()
    # an explicit pick first ("Answer: D", "我选B", "答案是 (c)"), then a reply that opens with a lone letter, then a lone letter
    picks = re.findall(r"(?:答案|选项|answer|选|选择)\s*(?:is|是|为|:|：)?\s*[（(]?([A-Ha-h])(?![A-Za-z])", r, re.I)
    m = None
    if picks:
        m = re.match(r"(.)", picks[-1].upper())
    else:
        m = re.match(r"^[（(]?([A-H])[）)]?(?:[.、:：)）\s]|$)", r) or re.search(r"(?<![A-Za-z])[（(]?([A-H])[）)]?(?![A-Za-z])", r)
    if m and ord(m.group(1)) - 65 < len(options):
        return ord(m.group(1)) - 65
    hits = [i for i, o in enumerate(options) if norm(o) and norm(o) in norm(r)]
    return hits[0] if len(hits) == 1 else None


YES = re.compile(r"^\W*(yes|是|有|对|正确|存在)", re.I)
NO = re.compile(r"^\W*(no\b|否|不是|没有|无|不对|不存在|错)", re.I)


def yes_no(reply):
    r = reply.strip()
    if re.match(r"^\W*(没(有)?|未|从没)(吃|拍|去|见|看|买|用)过|^\W*(相册里)?(没|找不到)", r):
        return "no"
    if re.match(r"^\W*(吃|拍|去|见|看|买|用)过", r):
        return "yes"
    if NO.match(r):
        return "no"
    if YES.match(r):
        return "yes"
    if re.search(r"\b(no|not)\b|没有|不是|不存在", r, re.I):
        return "no"
    if re.search(r"\byes\b|有|是", r, re.I):
        return "yes"
    return None


def pct(xs, q):
    xs = sorted(xs)
    return round(xs[min(len(xs) - 1, int(q * len(xs)))]) if xs else None
