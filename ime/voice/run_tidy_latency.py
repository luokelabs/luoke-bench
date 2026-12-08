#!/usr/bin/env python3
"""螺壳输入法的语音整理要等多久：直接对着一个引擎量，不经主控。

  python3 ime/voice/run_tidy_latency.py --base-url http://127.0.0.1:8000/v1 --model Qwen3.5-9B-4bit --label <名字>
          [--ime ../luoke-ime] [--reps 3] [--parts warm,after-other,busy,cold] [--out ime/voice/results/latency]
          [--think off|on|low|medium|high|xhigh] [--think-budget N]

换底座模型时，答得对不对由整理题（run_voice.py --parts tidy）看；这里只看快慢。请求和输入法发的一样：
system 是 luoke-ime 的 engines/voice/tidy_prompt.txt，接着 tidy_examples.json 的几轮示例，user 是 <<< >>> 包着的原文，
带 JSON Schema，流式，temperature 0，不思考（chat_template_kwargs 里 enable_thinking 为假；--think 可以换成开或某一档、
--think-budget 限思考 token，只管整理的请求，见 mail/thinking.py）。每条整理记下思考 token（reasoning_tokens），结果的
thinking 是档位、上限、实际发的字段和汇总。原文是这里写死的 9 段（短、中、长各 3 段，都是编的），不是整理题，不看对错。

量四种情形，每种每段 --reps 遍：

  warm         模型装着、刚做过一次整理、引擎上没有别的请求。平时连着说话的样子
  after-other  每次整理之前先让引擎做完一条别的任务（另一个系统提示的长请求）。看整理的前缀还接不接得上
  busy         一条别的任务正在出字时整理到了。看要不要等它
  cold         模型卸掉、重新装上以后的第一次整理（每遍一次，只用中等长度的一段）。连装模型的时间一起记

每次记：从发出到第一个字（首字）、到最后一个字（整句）、出了几个 token、提示词里有几个 token 是从前缀缓存接上的。
输入法拿到完整的 JSON 才上屏，所以主要看整句；首字用来分清慢在读提示还是慢在出字。

引擎的密钥从环境变量 LUOKE_API_KEY 读。只用标准库。结果写 <out>/<label>.json。
"""
from __future__ import annotations

import argparse
import http.client
import json
import os
import platform
import statistics
import subprocess
import sys
import threading
import time
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "mail"))
import thinking  # noqa: E402
SCHEMA = {"type": "json_schema", "json_schema": {"name": "tidy", "schema": {
    "type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"], "additionalProperties": False}}}

# 编的口述原文，带语气词和改口。短的像一句回复，中的像一条消息，长的像口述一段话。
TEXTS = {
    "short": [
        "嗯，好的，我知道了。",
        "那个，明天下午三点开会。",
        "呃，文件我发你邮箱了。",
    ],
    "medium": [
        "就是那个，周报我今天晚上写完，呃，明天早上，不对，明天中午之前发给你，然后你看一下有没有要改的地方。",
        "嗯，我跟他们确认过了，机票是下周四上午的，大概九点四十起飞，然后酒店那边，那个，还没回复，我下午再催一下。",
        "呃，这个版本主要改了两个地方，一个是登录页面，另一个是，就是那个导出功能，然后测试的话我们周五之前能做完。",
    ],
    "long": [
        "嗯，跟大家同步一下这周的进度。那个，首先是接口这边，我们上周定的三个接口，呃，现在做完了两个，剩下的那个，就是批量导入的，因为要等对方给字段说明，"
        "所以可能要拖到下周二。然后是前端，页面基本都画完了，就是，就是有几个弹窗的样式还要调。另外呢，测试环境昨天晚上重启过一次，大概停了二十分钟，"
        "原因还在查，嗯，查清楚了我再跟大家说。最后提醒一下，周五下午两点有评审，不对，是两点半，大家把材料提前发到群里。好，就这些。",
        "呃，关于搬家的事我想了一下，大概是这样安排。那个，周六上午先把书和衣服打包，然后下午，下午叫搬家公司过来，他们说大概四点能到，费用的话是八百块，"
        "如果有大件要加两百。嗯，然后新房子那边，钥匙我周五去拿，宽带约的是周日上午装，呃，物业说要提前一天登记，所以周六我还得去一趟物业。"
        "还有就是，冰箱里的东西这几天尽量吃完，别到时候还要搬。你看看还有什么我漏掉的。",
        "嗯，这次出差总结一下。我们一共见了三家客户，第一家，就是做物流的那家，他们对报价基本没意见，但是要求交付时间提前两周，呃，这个我回去要跟生产确认。"
        "第二家呢，主要是技术上的问题，他们现在用的系统比较老，对接起来，对接起来可能要多花一个月。然后第三家，那个，还在比较阶段，说月底之前给答复。"
        "费用方面，机票加酒店一共花了六千三百块，发票我都留着，下周一交给财务。总的来说还算顺利，后面主要是跟进第一家的合同。",
    ],
}

# 别的任务：系统提示和整理的不一样，长度和一条邮件分类请求差不多，答复长。只为了占着引擎、换掉前缀。
OTHER_SYSTEM = ("你是一个整理会议记录的助手。读用户给的记录，逐条列出每个人答应要做的事、截止的时间和还没定下来的问题。"
                "每一条单独一行，写清是谁、做什么、什么时候之前。记录里没有提到的不要补。") + \
    "".join(f"\n规则 {i}：第 {i} 类事项按出现的先后列出，写明负责人和时间，没有写时间的标成「未定」，重复出现的只留最后一次的说法。" for i in range(1, 25))
OTHER_USER = "会议记录：" + "".join(
    f"第 {i} 项，小组 {i} 汇报了本周的进展，约定下周 {['一', '二', '三', '四', '五'][i % 5]} 之前交初稿，遗留的问题由组长跟进。" for i in range(1, 13))


def say(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


class Engine:
    def __init__(self, base_url: str, model: str):
        u = urllib.parse.urlparse(base_url)
        self.host, self.port, self.prefix, self.model = u.hostname, u.port or 80, u.path.rstrip("/"), model
        self.key = os.environ.get("LUOKE_API_KEY") or ""

    def conn(self, timeout=900):
        return http.client.HTTPConnection(self.host, self.port, timeout=timeout)

    def headers(self):
        h = {"Content-Type": "application/json"}
        if self.key:
            h["Authorization"] = "Bearer " + self.key
        return h

    def post(self, path: str, body=None):
        c = self.conn()
        t = time.perf_counter()
        c.request("POST", self.prefix + path, json.dumps(body or {}), self.headers())
        r = c.getresponse()
        raw = r.read()
        c.close()
        return r.status, raw, time.perf_counter() - t

    def get(self, path: str):
        c = self.conn(30)
        c.request("GET", self.prefix + path, headers=self.headers())
        r = c.getresponse()
        raw = r.read()
        c.close()
        return r.status, raw

    def chat(self, messages: list, response_format=None, max_tokens: int = 1024, started: threading.Event | None = None,
             think: str = "off", think_budget: int = 0) -> dict:
        """一条流式请求。记从发出到第一个字、到最后一个字的秒数。started 在第一个字出来时置上。"""
        body = {"model": self.model, "messages": messages, "stream": True, "temperature": 0, "max_tokens": max_tokens,
                "stream_options": {"include_usage": True}}
        thinking.apply(body, think, think_budget)
        if response_format:
            body["response_format"] = response_format
        c = self.conn()
        t0 = time.perf_counter()
        c.request("POST", self.prefix + "/chat/completions", json.dumps(body, ensure_ascii=False).encode(), self.headers())
        r = c.getresponse()
        if r.status != 200:
            raw = r.read()
            c.close()
            raise SystemExit(f"引擎拒了请求：{r.status} {raw[:300]!r}")
        first, text, usage = None, "", {}
        for line in r:
            line = line.decode("utf-8", "replace").strip()
            if not line.startswith("data:") or line[5:].strip() == "[DONE]":
                continue
            chunk = json.loads(line[5:])
            usage = chunk.get("usage") or usage
            for ch in chunk.get("choices") or []:
                piece = (ch.get("delta") or {}).get("content") or ""
                if piece and first is None:
                    first = time.perf_counter() - t0
                    if started:
                        started.set()
                text += piece
        total = time.perf_counter() - t0
        c.close()
        if started:
            started.set()
        return {"first": first, "total": total, "text": text, "prompt_tokens": usage.get("prompt_tokens"),
                "completion_tokens": usage.get("completion_tokens"), "reasoning_tokens": thinking.reasoning_tokens(usage),
                "cached_tokens": (usage.get("prompt_tokens_details") or {}).get("cached_tokens")}


def tidy_messages(prompt: str, examples: list, text: str) -> list:
    wrap = lambda t: "<<<\n" + t + "\n>>>"  # noqa: E731
    out = [{"role": "system", "content": prompt}]
    for src, want in examples:
        out += [{"role": "user", "content": wrap(src)}, {"role": "assistant", "content": json.dumps({"text": want}, ensure_ascii=False)}]
    return out + [{"role": "user", "content": wrap(text)}]


def other_messages() -> list:
    return [{"role": "system", "content": OTHER_SYSTEM}, {"role": "user", "content": OTHER_USER}]


def row(part: str, size: str, i: int, rep: int, r: dict, **more) -> dict:
    ok = True
    try:
        json.loads(r["text"])["text"]
    except (ValueError, KeyError, TypeError):
        ok = False
    out = {"part": part, "size": size, "text": i, "rep": rep, "first_s": round(r["first"], 3) if r["first"] is not None else None,
           "total_s": round(r["total"], 3), "prompt_tokens": r["prompt_tokens"], "completion_tokens": r["completion_tokens"],
           "reasoning_tokens": r["reasoning_tokens"], "cached_tokens": r["cached_tokens"], "json_ok": ok, "answer": r["text"]}
    out.update(more)
    return out


def machine() -> dict:
    def sysctl(name):
        try:
            return subprocess.run(["/usr/sbin/sysctl", "-n", name], capture_output=True, text=True).stdout.strip()
        except OSError:
            return ""
    mem = sysctl("hw.memsize")
    return {"cpu": sysctl("machdep.cpu.brand_string"), "memory_gb": round(int(mem) / 2 ** 30) if mem.isdigit() else None,
            "os": platform.mac_ver()[0], "load": os.getloadavg()[0], "memory_pressure_level": sysctl("kern.memorystatus_vm_pressure_level")}


def pct(xs: list, q: float) -> float | None:
    xs = sorted(x for x in xs if x is not None)
    if not xs:
        return None
    return round(xs[min(len(xs) - 1, int(q * len(xs)))], 3)


def summarize(rows: list) -> dict:
    out = {}
    for part in dict.fromkeys(r["part"] for r in rows):
        for size in dict.fromkeys(r["size"] for r in rows if r["part"] == part):
            rs = [r for r in rows if r["part"] == part and r["size"] == size]
            out.setdefault(part, {})[size] = {
                "n": len(rs), "total_p50": round(statistics.median(r["total_s"] for r in rs), 3), "total_p90": pct([r["total_s"] for r in rs], 0.9),
                "first_p50": pct([r["first_s"] for r in rs], 0.5),
                "completion_tokens_p50": pct([r["completion_tokens"] for r in rs], 0.5),
                "prompt_tokens_p50": pct([r["prompt_tokens"] for r in rs], 0.5),
                "cached_tokens_min": min((r["cached_tokens"] or 0) for r in rs), "json_bad": sum(1 for r in rs if not r["json_ok"]),
                **({"load_s_p50": pct([r["load_s"] for r in rs], 0.5)} if "load_s" in rs[0] else {}),
                **({"waited_for_other": sum(1 for r in rs if r.get("other_done_first")) } if "other_done_first" in rs[0] else {}),
            }
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base-url", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--label", required=True)
    ap.add_argument("--ime", default=os.environ.get("LUOKE_IME") or os.path.join(HERE, "..", "..", "..", "luoke-ime"))
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--parts", default="warm,after-other,busy,cold")
    ap.add_argument("--out", default=os.path.join(HERE, "results", "latency"))
    ap.add_argument("--note", action="append", default=[])
    thinking.add_args(ap, default="off", aliases=())
    a = ap.parse_args()
    thinking.check(ap, a)
    parts = a.parts.split(",")

    with open(os.path.join(a.ime, "engines", "voice", "tidy_prompt.txt"), encoding="utf-8") as f:
        prompt = f.read()
    with open(os.path.join(a.ime, "engines", "voice", "tidy_examples.json"), encoding="utf-8") as f:
        examples = json.load(f)
    ime_commit = subprocess.run(["git", "-C", a.ime, "rev-parse", "--short=12", "HEAD"], capture_output=True, text=True).stdout.strip() or None
    eng = Engine(a.base_url, a.model)
    status, raw, load_s = eng.post(f"/models/{a.model}/load")
    if status != 200:
        raise SystemExit(f"装不上模型：{status} {raw[:200]!r}")
    meta = {"label": a.label, "model": a.model, "date": time.strftime("%Y-%m-%d"), "machine": machine(), "ime_commit": ime_commit,
            "reps": a.reps, "parts": parts, "notes": a.note}
    try:
        meta["engine"] = json.loads(eng.get("/status")[1])
    except (ValueError, OSError):
        meta["engine"] = None
    tidy = lambda text, **kw: eng.chat(tidy_messages(prompt, examples, text), SCHEMA, think=a.think, think_budget=a.think_budget, **kw)  # noqa: E731
    items = [(size, i, t) for size, ts in TEXTS.items() for i, t in enumerate(ts)]
    rows = []

    if "warm" in parts:
        say("warm")
        tidy(TEXTS["short"][0])                                   # 不计：把前缀放进缓存
        for rep in range(a.reps):
            for size, i, text in items:
                rows.append(row("warm", size, i, rep, tidy(text)))
    if "after-other" in parts:
        say("after-other")
        tidy(TEXTS["short"][0])
        for rep in range(a.reps):
            for size, i, text in items:
                eng.chat(other_messages(), max_tokens=200)
                rows.append(row("after-other", size, i, rep, tidy(text)))
    if "busy" in parts:
        say("busy")
        tidy(TEXTS["short"][0])
        for rep in range(a.reps):
            for size, i, text in items:
                started, box = threading.Event(), {}
                th = threading.Thread(target=lambda: box.update(r=eng.chat(other_messages(), max_tokens=600, started=started)))
                th.start()
                started.wait(120)                                  # 等别的任务出了第一个字，整理这时到
                t_sent = time.perf_counter()
                r = tidy(text)
                done_at = time.perf_counter()
                other_alive = th.is_alive()
                th.join()
                rows.append(row("busy", size, i, rep, r, other_done_first=not other_alive,
                                other_tokens=box["r"]["completion_tokens"], sent_to_done_s=round(done_at - t_sent, 3)))
    if "cold" in parts:
        say("cold")
        for rep in range(a.reps):
            eng.post(f"/models/{a.model}/unload")
            status, raw, load_s = eng.post(f"/models/{a.model}/load")
            if status != 200:
                raise SystemExit(f"重新装模型失败：{status} {raw[:200]!r}")
            r = tidy(TEXTS["medium"][rep % 3])
            rows.append(row("cold", "medium", rep % 3, rep, r, load_s=round(load_s, 3)))

    meta["machine_after"] = machine()
    out = dict(meta, summary=summarize(rows), thinking=dict(thinking.run_meta(a.think, a.think_budget),
                                                              **thinking.summarize([r["reasoning_tokens"] for r in rows], a.think)),
               results=rows)
    os.makedirs(a.out, exist_ok=True)
    path = os.path.join(a.out, a.label + ".json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print()
    for part, sizes in out["summary"].items():
        for size, s in sizes.items():
            extra = f"  装模型 {s['load_s_p50']} 秒" if "load_s_p50" in s else ""
            extra += f"  别的任务先完的 {s['waited_for_other']}/{s['n']}" if "waited_for_other" in s else ""
            print(f"{part:12s} {size:7s} 整句 p50 {s['total_p50']:6.2f} 秒  p90 {s['total_p90']:6.2f}  首字 p50 {s['first_p50']}  "
                  f"出 {s['completion_tokens_p50']} token  提示 {s['prompt_tokens_p50']}，缓存接上最少 {s['cached_tokens_min']}{extra}")
    print("\n写到", path)
    if any(not r["json_ok"] for r in rows):
        print("! 有答复不是合格的 JSON：", sum(1 for r in rows if not r["json_ok"]), "条")


if __name__ == "__main__":
    sys.exit(main())
