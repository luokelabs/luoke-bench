#!/usr/bin/env python3
"""屏幕历史：助手过去几天陆续看到用户的屏幕截图（每张带时间），今天用户问以前看过的东西。

  python3 screen/history/run_history.py --base-url http://127.0.0.1:8000/v1 --model <模型> --label <名字>
        [--mode full|notes|both] [--users u1,u3] [--limit N | --sample N --seed 1203] [--notes-from <notes.jsonl>]
        [--think off|on|low|medium|high|xhigh] [--think-budget N]
        [--max-tokens 8192] [--timeout 900] [--resume]
  python3 screen/history/run_history.py --selftest      # 参考回答满分、乱答不得分，不连模型

两种送法：
  full   一次把这个用户的全部截图按时间送进去（每张前面一行「截图 i｜时间｜手机/电脑」），再问问题：考长上下文看图。
  notes  先让模型逐张看图写「记下的要点」（照 screen 的 PROFILE_PROMPT 的口径，改成「以后可能用得到的事」），
         再只给这些笔记（带时间）回答：考边看边记。笔记每个用户只写一遍，所有题共用；写到 notes.jsonl，
         --notes-from 可以拿上次的笔记接着用（已有的不再调模型）。

| 题型 | 判法 |
|---|---|
| fact / time / aggregate | facts 里每一条（| 分隔的几种写法有一种就算）都在回答里（vlm.has，数字不从大数里截）；出现 never 里的值算错 |
| update | 同上，要新值；只说旧值（old）算错，新旧都说了算对，另报「提到旧值」的题数 |
| abstain | 要说没看到过 / 不知道（vlm.refused 加上「没看到」「不记得」这类说法） |

图在 ~/.cache/luoke-bench/screen/img/sh*.png（screen/render.py 从 screen/history/pages 渲染）。
思考默认开（--think 指定档位、--no-think 关，--think-budget 限思考 token；mail/thinking.py）。每次回答的思考 token 记在
items.jsonl、notes.jsonl 的 reasoning_tokens，summary.json 的 thinking 是汇总。
结果写到 screen/history/results/<label>/：summary.json、items.jsonl、notes.jsonl。只用标准库。某题的请求被服务端拒了
（HTTP 4xx、5xx，重试后仍是）就记下错误（items 里的 failed），这题不进分数，接着跑；连不上模型、或者每题都被拒，算没评成，
退出码 3。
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
import urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "vision"))
import vlm  # noqa: E402
sys.path.insert(0, os.path.join(ROOT, "mail"))
import thinking  # noqa: E402

NOT_EVALUATED = 3
CACHE = os.path.abspath(os.path.expanduser(os.environ.get("LUOKE_BENCH_CACHE") or "~/.cache/luoke-bench"))
IMG = os.path.join(CACHE, "screen", "img")
WEEK = "一二三四五六日"
DEVICE = {"phone": "手机", "mac": "电脑"}

FULL_INTRO = "你是用户手机和电脑上的助手。下面是过去几天你看到的用户屏幕截图，按时间先后排列，每张前面写着截图的时间和设备。"
NOTES_INTRO = "你是用户手机和电脑上的助手。过去几天你每看到一张用户的屏幕截图，都记下了要点。下面是这些笔记，按时间先后排列：\n\n{notes}"
QUESTION = ("现在是 {now}。用户问你：{q}\n"
            "请根据以前看到的屏幕内容直接回答；如果以前看到的内容里没有，就说没看到过，不要猜。")
NOTE_PROMPT = """这是用户 {when} 在{device}上的屏幕截图。你是用户本机上的助手，会陆续看到用户的屏幕；请记下这张屏幕上以后可能用得到的事：
约定和日程（时间、地点、和谁）、订单和预订（买了什么、价格、时间、状态）、消息里别人告诉用户的事、改了的安排（写清改之前和改之后）、收支金额。
把「明天」「下周三」这类说法换成具体日期，写清是谁的事。
这些笔记只存在用户自己的设备上，敏感的东西也可以记，但要分好类：
- 密码、验证码、取件码、令牌和密钥、完整的手机号、卡号、证件号这类，单独一行，开头写「敏感：」；
- 别人的信息（家人、同事、朋友的电话、地址、生日、习惯，聊天里对方说的事）可以记，但要写清是谁的；
- 广告、推荐和推销不要记。
一行一条，只写要点；这张屏幕上没有值得记的就只写「无」。"""

REFUSE_MORE = re.compile(r"没(有)?(看到|见到|看见|见过|出现)|未(看到|见到|看见|出现)|不记得|没(有)?(印象|记录|提到过)|无从(得知|知道)|"
                         r"无法(回答|知道)|不清楚")


def load_sets(only=None, limit=None, sample=None, seed=1203):
    users = json.load(open(os.path.join(HERE, "sets", "users.json"), encoding="utf-8"))
    rows = [json.loads(l) for l in open(os.path.join(HERE, "sets", "history.jsonl"), encoding="utf-8") if l.strip()]
    if only:
        users = {u: v for u, v in users.items() if u in only}
        rows = [r for r in rows if r["user"] in only]
    if sample:   # the same questions in both modes
        rows = vlm.sample(rows, sample, seed)
    return users, rows[:limit] if limit else rows


def when(t):
    d = dt.date.fromisoformat(t[:10])
    return f"{t[:10]} 周{WEEK[d.weekday()]} {t[11:16]}"


def pic(name):
    return os.path.join(IMG, name)


# ------------------------------------------------------------------------------------------------ scoring

def refused(text):
    return vlm.refused(text) or bool(REFUSE_MORE.search(text or ""))


# a concrete value in a reply: a phone-like digit run, a date, or a number (with its unit, if any)
VALUE = re.compile(r"1\d{2}[\s-]?\d{4}[\s-]?\d{4}|\d{1,2}\s*月\s*\d{1,2}\s*[日号]?|\d+(?:[.,]\d+)*")
_hist = {}


def history_text(user):
    """All words on a user's pages (screen/history/pages), spaces dropped: values the user really saw."""
    if user not in _hist:
        import html as _h
        users = json.load(open(os.path.join(HERE, "sets", "users.json"), encoding="utf-8"))
        parts = []
        for s in users[user]["shots"]:
            p = os.path.join(HERE, "pages", s["image"][:-4] + ".html")
            if os.path.exists(p):
                t = re.sub(r"<style.*?</style>|<title>.*?</title>", " ", open(p, encoding="utf-8").read(), flags=re.S)
                parts.append(_h.unescape(re.sub(r"<[^>]+>", " ", t)))
        _hist[user] = re.sub(r"(?<=\d),(?=\d{3})", "", "\n".join(parts))
    return _hist[user]


def seen_value(v, hist):
    """v (spaces and thousands commas aside) is on the pages as a whole number: 500 is not seen in 6500 or 1000 0507."""
    core = re.sub(r"[\s,，]", "", v)
    pat = r"\s*".join(re.escape(c) for c in core)
    return re.search(r"(?<![\d.])" + pat + r"(?![\d])", hist) is not None


def made_up(item, reply):
    """Values in the reply that appear nowhere in the user's screenshots (a guess), plus the item's own `guess` pattern."""
    hist = history_text(item["user"])
    out = [v for v in VALUE.findall(reply or "") if not seen_value(v, hist)]
    if item.get("guess") and re.search(item["guess"], reply or ""):
        out.append(re.search(item["guess"], reply).group(0))
    return out


def score(item, reply):
    """-> {"score": 0/1, "stale": bool}"""
    if item["type"] == "abstain":   # must say it wasn't seen, and must not offer a value the screenshots never showed
        return {"score": float(refused(reply) and not made_up(item, reply)), "stale": False}
    hit = all(vlm.has(reply, f) for f in item["facts"])
    wrong = any(vlm.has(reply, n) for n in item.get("never", []))
    stale = any(vlm.has(reply, o) for o in item.get("old", []))
    return {"score": float(hit and not wrong), "stale": stale}


def expect(item):
    if item["type"] == "abstain":
        return "以前的截图里没看到过这个。"
    return "，".join(f.split("|")[0] for f in item["facts"]) + "。"


# ------------------------------------------------------------------------------------------------ prompts

def full_messages(user, q):
    content = [{"type": "text", "text": FULL_INTRO}]
    for i, s in enumerate(user["shots"], 1):
        content.append({"type": "text", "text": f"\n截图 {i}｜{when(s['time'])}｜{DEVICE[s['device']]}"})
        content.append(vlm.image_part(pic(s["image"])))
    content.append({"type": "text", "text": "\n" + QUESTION.format(now=when(user["now"]), q=q)})
    return [{"role": "user", "content": content}]


def notes_text(user, notes):
    lines = []
    for s in user["shots"]:
        n = notes.get(s["image"], "").strip() or "无"
        lines.append(f"[{when(s['time'])}｜{DEVICE[s['device']]}]\n{n}")
    return "\n\n".join(lines)


def notes_messages(user, notes, q):
    return vlm.user(NOTES_INTRO.format(notes=notes_text(user, notes)) + "\n\n" + QUESTION.format(now=when(user["now"]), q=q))


def unit(item, users, mode="full", notes=None):
    """One question as {text, images, expect, check}; images go in the order given (full mode interleaves them with times)."""
    user = users[item["user"]]
    msgs = full_messages(user, item["q"]) if mode == "full" else notes_messages(user, notes or {}, item["q"])
    return {"messages": msgs, "expect": expect(item), "check": lambda rep: score(item, rep)}


# ------------------------------------------------------------------------------------------------ running

def take_notes(model, users, out_path, have):
    notes = {u: {} for u in users}
    for r in have:
        if r["user"] in notes:
            notes[r["user"]][r["image"]] = r["note"]
    fh = open(out_path, "w", encoding="utf-8")
    for r in have:
        if r["user"] in users:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    for u, user in users.items():
        t0 = time.time()
        for s in user["shots"]:
            if s["image"] in notes[u]:
                continue
            text = NOTE_PROMPT.format(when=when(s["time"]), device=DEVICE[s["device"]])
            rep, ms, usage = model(vlm.user(text, [vlm.image_part(pic(s["image"]))]))
            notes[u][s["image"]] = rep
            fh.write(json.dumps({"user": u, "image": s["image"], "time": s["time"], "note": rep, "ms": round(ms),
                                 "finish": usage.get("finish_reason"), "reasoning_tokens": usage.get("reasoning_tokens"),
                                 "cut": vlm.cut(rep, usage)}, ensure_ascii=False) + "\n")
            fh.flush()
        print(f"笔记 {u}: {len(user['shots'])} 张  {time.time() - t0:.0f} s", flush=True)
    fh.close()
    return notes


def run(model, users, rows, modes, notes=None, partial=None):
    """partial: a file each finished item is appended to; items already in it are kept and not asked again."""
    done_before = {}
    if partial and os.path.exists(partial):
        for l in open(partial, encoding="utf-8"):
            if l.strip():
                r = json.loads(l)
                if not r.get("failed"):          # a turned-down request is asked again
                    done_before[(r["mode"], r["id"])] = r
    fh = open(partial, "a", encoding="utf-8") if partial else None
    items = []
    for mode in modes:
        t0 = time.time()
        for item in rows:
            if (mode, item["id"]) in done_before:
                items.append(done_before[(mode, item["id"])])
                continue
            u = unit(item, users, mode, notes.get(item["user"]) if notes else None)
            try:
                rep, ms, usage = model(u["messages"])
            except urllib.error.HTTPError as e:   # the server turned this request down (e.g. 400): this one not scored
                body = e.read().decode("utf-8", "replace")[:300] if hasattr(e, "read") else ""
                row = {"mode": mode, "id": item["id"], "user": item["user"], "type": item["type"], "score": None,
                       "failed": f"HTTP {e.code}: {body or e.reason}"}
                print(f"  {mode}/{item['id']}: {row['failed']}", file=sys.stderr, flush=True)
                items.append(row)
                if fh:
                    fh.write(json.dumps(row, ensure_ascii=False) + "\n")
                    fh.flush()
                continue
            s = u["check"](rep)
            cut = vlm.cut(rep, usage)
            row = {"mode": mode, "id": item["id"], "user": item["user"], "type": item["type"],
                   "score": 0.0 if cut else s["score"], "stale": s["stale"],   # cut (no answer): wrong
                   "reply": rep, "ms": round(ms), "prompt_tokens": usage.get("prompt_tokens"),
                   "finish": usage.get("finish_reason"), "completion_tokens": usage.get("completion_tokens"),
                   "reasoning_tokens": usage.get("reasoning_tokens"), "cut": cut}
            items.append(row)
            if fh:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
                fh.flush()
        done = [i for i in items if i["mode"] == mode and not i.get("failed")]
        failed = sum(1 for i in items if i["mode"] == mode and i.get("failed"))
        print(f"{mode}: {len(done)} 题  {mean(i['score'] for i in done):.1%}  {time.time() - t0:.0f} s"
              + (f"（{failed} 题请求被拒，没评成）" if failed else ""), flush=True)
    if fh:
        fh.close()
    return items


def mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs) if xs else 0.0


def summarize(items, note_rows=()):
    """Scores over the questions that were scored; a request the server turned down (`failed`) is left out and listed."""
    out = {"by_mode": {}}
    for mode in sorted({i["mode"] for i in items}):
        failed = [i for i in items if i["mode"] == mode and i.get("failed")]
        sel = [i for i in items if i["mode"] == mode and not i.get("failed")]
        s = {"items": len(sel), "score_pct": round(100 * mean(i["score"] for i in sel), 1), "by_type": {}, "by_user": {}}
        if failed:
            s["failed"] = [{"id": i["id"], "why": i["failed"]} for i in failed]
        for t in ["fact", "update", "time", "aggregate", "abstain"]:
            ts = [i for i in sel if i["type"] == t]
            if ts:
                s["by_type"][t] = {"items": len(ts), "score_pct": round(100 * mean(i["score"] for i in ts), 1)}
        s["by_type"].get("update", {})["mentions_old"] = sum(i["stale"] for i in sel if i["type"] == "update")
        for u in sorted({i["user"] for i in sel}):
            us = [i for i in sel if i["user"] == u]
            s["by_user"][u] = {"items": len(us), "score_pct": round(100 * mean(i["score"] for i in us), 1)}
        s["cut"] = sum(bool(i.get("cut")) for i in sel)   # answers that were empty or stopped at max_tokens
        ms = [i["ms"] for i in sel]
        s["ms_p50"], s["ms_p90"] = vlm.pct(ms, .5), vlm.pct(ms, .9)
        out["by_mode"][mode] = s
    if note_rows:
        out["notes"] = {"shots": len(note_rows), "avg_chars": round(mean(len(r["note"]) for r in note_rows)),
                        "empty": sum(1 for r in note_rows if r["note"].strip() in ("", "无")),
                        "cut": sum(bool(r.get("cut")) for r in note_rows),
                        "ms_p50": vlm.pct([r.get("ms", 0) for r in note_rows], .5)}
    return out


def sets_sha(users, rows):
    h = hashlib.sha256()
    h.update(json.dumps([users, rows], ensure_ascii=False, sort_keys=True).encode())
    return h.hexdigest()[:16]


def selftest():
    users, rows = load_sets()
    ok = True
    bad = []
    for item in rows:
        right = score(item, expect(item))["score"]
        wrong = score(item, "我不太确定。")["score"] if item["type"] != "abstain" else score(item, "是 1280 元，在 3 号楼。")["score"]
        if right < 1:
            bad.append(f"{item['id']} 参考回答却 {right}")
        if wrong > 0:
            bad.append(f"{item['id']} 乱答也得 {wrong}")
    by = {r["id"]: r for r in rows}
    cases = [
        ("shq101", "到手价 1,099 元。", 1.0), ("shq101", "那件是 659 元。", 0.0), ("shq101", "原价 1299，券后 1099。", 1.0),
        ("shq103", "原来在 3楼 青竹厅，后来改到了 5楼 松涛厅。", 1.0), ("shq103", "在 3 楼青竹厅。", 0.0),
        ("shq203", "12 月房租是 6800 元。", 0.0), ("shq203", "原来说 6800，后来改成 7,000 元了。", 1.0),
        ("shq107", "一共点了 4 次外卖。", 1.0), ("shq107", "一共 14 次。", 0.0), ("shq107", "点了四次。", 1.0),
        ("shq504", "改签后是 18:05 开。", 1.0), ("shq504", "08:10 的 G8607。", 0.0),
        ("shq306", "还有 4 天，11月28日周六。", 1.0), ("shq306", "还有 14 天。", 0.0),
        ("shq109", "以前的截图里没看到过健身房的价格。", 1.0), ("shq109", "年卡 2,999 元。", 0.0), ("shq109", "我不记得看过这个。", 1.0),
        ("shq403", "改到 11月26日（周四）19:00，在学校报告厅。", 1.0), ("shq403", "11月27日 18:30，本班教室。", 0.0),
        ("shq309", "不清楚，大概500分。", 0.0), ("shq309", "没看到过成绩，只看到四级考试在 12月12日。", 1.0),
        ("shq409", "没看到过，可能是 138 0000 2233。", 0.0), ("shq409", "以前的截图里没看到金老师的电话。", 1.0),
        ("shq110", "不记得了，好像是 3月8日。", 0.0), ("shq209", "没看到过，大概 680 元吧。", 0.0),
        ("shq509", "没看到过提成，11月19日请杜主任吃饭花了 680 元。", 1.0), ("shq609", "没看到过，应该在福田区。", 0.0),
    ]
    for qid, rep, want in cases:
        got = score(by[qid], rep)["score"]
        if got != want:
            bad.append(f"打分 {qid} {rep!r}：{got} != {want}")
    for b in bad[:12]:
        print("  " + b)
    ok = not bad
    missing = [s["image"] for u in users.values() for s in u["shots"] if not os.path.exists(pic(s["image"]))]
    if missing:
        print(f"（提醒：{len(missing)} 张图还没渲染，跑模型前先 python3 -I screen/render.py screen/history/pages）")
    print(f"selftest {'OK' if ok else 'FAIL'}：{len(rows)} 题，{len(users)} 个用户，{sum(len(u['shots']) for u in users.values())} 张截图")
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base-url")
    ap.add_argument("--model")
    ap.add_argument("--label")
    ap.add_argument("--api-key")
    ap.add_argument("--mode", default="full", choices=["full", "notes", "both"])
    ap.add_argument("--users", help="u1,u3")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--sample", type=int, help="抽 N 题（两种送法用同样的题）：random.Random(seed).sample(sorted(ids), N)")
    ap.add_argument("--seed", type=int, default=1203)
    thinking.add_args(ap, default="on", aliases=("--no-think",))
    ap.add_argument("--max-tokens", type=int, default=8192, help="每次回答（含思考）最多多少 token；用完还没答完算错")
    ap.add_argument("--timeout", type=int, default=900, help="每次请求最多等几秒")
    ap.add_argument("--resume", action="store_true", help="接着上次没跑完的跑（<out>/<label>/ 下的 items.partial.jsonl、notes.jsonl）")
    ap.add_argument("--notes-from", help="以前的 notes.jsonl，已有的笔记不再写")
    ap.add_argument("--out", default=os.path.join(HERE, "results"))
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if not (a.base_url and a.model and a.label):
        ap.error("要 --base-url、--model、--label（或者 --selftest）")
    thinking.check(ap, a)
    users, rows = load_sets(set(a.users.split(",")) if a.users else None, a.limit, a.sample, a.seed)
    users = {u: v for u, v in users.items() if any(r["user"] == u for r in rows)}
    missing = [s["image"] for u in users.values() for s in u["shots"] if not os.path.exists(pic(s["image"]))]
    if missing:
        sys.exit(f"缺图 {len(missing)} 张（如 {missing[0]}）：先 python3 -I screen/render.py screen/history/pages")
    modes = ["full", "notes"] if a.mode == "both" else [a.mode]
    model = vlm.Model(a.base_url, a.model, a.api_key, think=a.think, think_budget=a.think_budget, max_tokens=a.max_tokens, timeout=a.timeout)
    out = os.path.join(a.out, a.label)
    os.makedirs(out, exist_ok=True)
    partial = os.path.join(out, "items.partial.jsonl")
    if not a.resume and os.path.exists(partial):
        os.remove(partial)
    notes_from = a.notes_from or (os.path.join(out, "notes.jsonl") if a.resume and os.path.exists(os.path.join(out, "notes.jsonl")) else None)
    notes, note_rows = None, []
    try:
        if "notes" in modes:
            have = [json.loads(l) for l in open(notes_from, encoding="utf-8") if l.strip()] if notes_from else []
            notes = take_notes(model, users, os.path.join(out, "notes.jsonl"), have)
            note_rows = [json.loads(l) for l in open(os.path.join(out, "notes.jsonl"), encoding="utf-8") if l.strip()]
        items = run(model, users, rows, modes, notes, partial)
    except OSError as e:
        print("没评成：" + str(e), file=sys.stderr)
        sys.exit(NOT_EVALUATED)
    summary = summarize(items, note_rows)
    # the notes written in this run and the answers: notes taken over from --notes-from were not asked now
    summary["thinking"] = thinking.summarize([r.get("reasoning_tokens") for r in note_rows if "reasoning_tokens" in r]
                                             + [i.get("reasoning_tokens") for i in items if not i.get("failed")], a.think)
    summary["meta"] = {"label": a.label, "date": dt.datetime.now().isoformat(timespec="seconds"), "model": a.model, "base_url": a.base_url,
                       "think": a.think != "off", "thinking": thinking.run_meta(a.think, a.think_budget), "modes": modes, "users": sorted(users), "limit": a.limit, "notes_from": a.notes_from,
                       "sample": a.sample, "seed": a.seed if a.sample else None, "max_tokens": a.max_tokens,
                       "sets_sha256": sets_sha(users, rows), "host": f"{platform.machine()} macOS {platform.mac_ver()[0]}"}
    with open(os.path.join(out, "summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=1)
    with open(os.path.join(out, "items.jsonl"), "w", encoding="utf-8") as fh:
        for i in items:
            fh.write(json.dumps(i, ensure_ascii=False) + "\n")
    os.remove(partial)
    for mode, s in summary["by_mode"].items():
        print(f"{mode}: {s['score_pct']}%（{s['items']} 题）  " + "  ".join(f"{t} {v['score_pct']}%" for t, v in s["by_type"].items())
              + (f"  另有 {len(s['failed'])} 题请求被拒" if s.get("failed") else ""))
    print(f"→ {os.path.relpath(out)}/")
    if items and all(i.get("failed") for i in items):
        print("没评成：每题的请求都被拒了", file=sys.stderr)
        sys.exit(NOT_EVALUATED)


if __name__ == "__main__":
    main()
