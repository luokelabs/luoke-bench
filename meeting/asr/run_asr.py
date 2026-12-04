#!/usr/bin/env python3
"""会议录音转写的 benchmark：AliMeeting 远场第 1 通道，按段（约 30 秒）经螺壳主控的转写任务，算字准确率。

  python3 meeting/asr/run_asr.py --hub <主控的 socket> --label <名字> [--parts test,eval] [--limit N] [--ids R8002_M8002,…]
  python3 meeting/asr/run_asr.py --selftest            # 用伪造的转写检查切段和打分，不连主控

音频先用 meeting/get_audio.py（或 asr/build.py）放到 <cache>/meeting/audio/。段落在 sets/alimeeting_<part>.jsonl
（build.py 切的：每段 10–30 秒，段和段首尾相接，尽量切在没人说话的地方）。

送法：被测的是主控（luoke-core）的 luoke-ime.transcribe（V1 §2，一次听写最长 120 秒）——现在没有会议专用的转写任务，
就借输入法这个。每段是一次听写：16 kHz 单声道 PCM16 按 4 秒一块追加（want=none），最后一块要终稿（want=final）；
不要草稿（会议转写不用上屏）。不带 context；language 默认不给，用任务参数。配件头照输入法（--ime 的 luoke-ime 版本）。

打分：和 ime/voice/run_voice.py 同一套（import 它的 score_text）：去标点空格、不分大小写，汉字按字、英文按词，
「嗯」「呃」这类语气词两边都不算，阿拉伯数字和汉字数字写法互相算对（严格的另记）。每场的字错率 = 这场各段的错之和 /
这场各段答案字数之和；整体同样按字数加权。按场、按 test / eval、按人数（2、3、4 人）报。说话人分离不考。
已知的小误差：跨段的那几句（build.py 打印的秒数，约 0.3% 的语音）会两边各错一点。

结果写到 meeting/asr/results/<label>/：summary.json（分数）、items.jsonl（每段的转写和错数）。转写结果用于
summary 的「从录音」：meeting/summary/run_summary.py --asr <label>。没评成退出码 3。只用标准库，Python 3.9+，要 ffmpeg 或 afconvert。
"""
import argparse
import base64
import datetime as dt
import hashlib
import json
import os
import platform
import sys
import time
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
BENCH = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(BENCH, "ime", "voice"))
import common  # noqa: E402  ime/voice/common.py：音频转换
import run_voice as rv  # noqa: E402  打分、主控

CACHE = os.path.abspath(os.path.expanduser(os.environ.get("LUOKE_BENCH_CACHE") or "~/.cache/luoke-bench"))
AUDIO = os.path.join(CACHE, "meeting", "audio")
SETS = os.path.join(HERE, "sets")
RESULTS = os.path.join(HERE, "results")
SR = 16000
BLOCK = SR * 2 * 4          # 4 秒一块
TASK = rv.TRANSCRIBE


def load(parts, ids=None, limit=None):
    rows = []
    for part in parts:
        with open(os.path.join(SETS, f"alimeeting_{part}.jsonl"), encoding="utf-8") as fh:
            rows += [json.loads(line) for line in fh]
    if ids:
        rows = [r for r in rows if r["id"] in ids]
    return rows[:limit] if limit else rows


def set_sha(parts):
    h = hashlib.sha256()
    for part in parts:
        with open(os.path.join(SETS, f"alimeeting_{part}.jsonl"), "rb") as fh:
            h.update(fh.read())
    return h.hexdigest()[:16]


def piece_pcm(pcm, a, b):
    return pcm[int(a * SR) * 2:int(b * SR) * 2]


def transcribe(hub, pcm, language=None):
    """一段 = 一次听写：4 秒一块 want=none 追加，最后一块 want=final。返回 (文字, 终稿毫秒, 模型)。"""
    blocks = [pcm[i:i + BLOCK] for i in range(0, len(pcm), BLOCK)] or [b""]
    for _ in range(3):
        session = uuid.uuid4().hex
        lost = False
        for seq, blk in enumerate(blocks):
            want = "final" if seq == len(blocks) - 1 else "none"
            body = {"session": session, "seq": seq, "audio": base64.b64encode(blk).decode(), "want": want}
            if language:
                body["language"] = language
            status, r, ms = rv.request(hub, body)
            if r.get("code") == "session_lost":
                lost = True
                break
            if status >= 400:
                raise rv.NotEvaluated(f"主控拒了转写：{status} {r}")
            if want == "final":
                return r.get("text") or "", ms, r.get("model")
        if not lost:
            break
    raise rv.NotEvaluated("主控一直答 session_lost")


def judge(ref, hyp):
    return rv.score_text(ref, hyp)


def summarize(items, rows):
    def acc(sel):
        e = sum(i["errors"] for i in sel)
        se = sum(i["strict_errors"] for i in sel)
        n = sum(i["n"] for i in sel)
        return {"pieces": len(sel), "ref_chars": n, "char_accuracy_pct": round(100 * (1 - e / max(1, n)), 2),
                "cer_pct": round(100 * e / max(1, n), 2), "strict_cer_pct": round(100 * se / max(1, n), 2)}
    speakers = {r["id"]: r["speakers"] for r in rows}
    out = {"all": acc(items), "by_part": {}, "by_speakers": {}, "by_meeting": {}}
    for part in sorted({i["part"] for i in items}):
        out["by_part"][part] = acc([i for i in items if i["part"] == part])
    for k in sorted(set(speakers.values())):
        sel = [i for i in items if speakers[i["id"]] == k]
        if sel:
            out["by_speakers"][str(k)] = acc(sel)
    for mid in sorted({i["id"] for i in items}):
        out["by_meeting"][mid] = acc([i for i in items if i["id"] == mid])
    ms = [i["final_ms"] for i in items if i.get("final_ms") is not None]
    secs = [i["end"] - i["start"] for i in items]
    out["final_ms"] = {"p50": rv.pct(ms, .5), "p90": rv.pct(ms, .9)}
    out["audio_secs"] = round(sum(secs), 1)
    out["real_time_factor"] = round(sum(ms) / 1000 / max(1, sum(secs)), 3) if ms else None
    return out


def run(hub, rows, language):
    items = []
    for row in rows:
        path = os.path.join(AUDIO, row["id"] + ".flac")
        if not os.path.exists(path):
            raise SystemExit(f"没有音频 {path}：先跑 meeting/get_audio.py")
        pcm = common.to_pcm(path)
        if row.get("pcm_sha256") and hashlib.sha256(pcm).hexdigest() != row["pcm_sha256"]:
            raise SystemExit(f"{row['id']}：音频和题表对不上（pcm_sha256）")
        t0 = time.time()
        for k, (a, b, ref) in enumerate(row["pieces"]):
            text, ms, model = transcribe(hub, piece_pcm(pcm, a, b), language)
            items.append(dict(id=row["id"], part=row["part"], k=k, start=a, end=b, ref=ref, text=text,
                              final_ms=round(ms), model=model, **judge(ref, text)))
        done = [i for i in items if i["id"] == row["id"]]
        e, n = sum(i["errors"] for i in done), sum(i["n"] for i in done)
        print(f"{row['id']}: {len(done)} 段  字准确率 {100 * (1 - e / max(1, n)):.1f}%  {time.time() - t0:.0f} s", flush=True)
    return items


def selftest():
    rows = load(["test"], limit=1)
    row = rows[0]
    ok = True
    ps = row["pieces"]
    if any(b - a > 30.01 for a, b, _ in ps) or any(ps[i][1] != ps[i + 1][0] for i in range(len(ps) - 1)):
        print("切段不对：超过 30 秒或段之间有缝"); ok = False
    items = []
    for k, (a, b, ref) in enumerate(ps):
        hyp = ref if k % 2 == 0 else ref[:-2] + "嗯，"     # 一半全对，一半少两个字
        items.append(dict(id=row["id"], part="test", k=k, start=a, end=b, ref=ref, text=hyp, final_ms=100, **judge(ref, hyp)))
    s = summarize(items, rows)
    want_errors = sum(min(2, len(rv.tokens(ref[-2:]))) for k, (_, _, ref) in enumerate(ps) if k % 2)
    got = sum(i["errors"] for i in items)
    if got != want_errors:
        print(f"错数不对：{got} != {want_errors}"); ok = False
    num = judge("一共二十三个人，十二点开会", "一共23个人，12点开会")
    if num["errors"] != 0 or num["strict_errors"] == 0:
        print("数字写法宽容不对", num); ok = False
    print(f"selftest {'OK' if ok else 'FAIL'}：{row['id']} {len(ps)} 段，伪造结果字准确率 {s['all']['char_accuracy_pct']}%")
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hub")
    ap.add_argument("--label")
    ap.add_argument("--parts", default="test,eval")
    ap.add_argument("--ids", help="只跑这几场，逗号隔开")
    ap.add_argument("--limit", type=int, help="只跑前 N 场（试跑用）")
    ap.add_argument("--ime", default=os.environ.get("LUOKE_IME", os.path.join(BENCH, "..", "luoke-ime")))
    ap.add_argument("--language")
    ap.add_argument("--out", default=RESULTS)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if not a.hub or not a.label:
        ap.error("要 --hub 和 --label（或者 --selftest）")
    parts = [p for p in a.parts.split(",") if p]
    rows = load(parts, set(a.ids.split(",")) if a.ids else None, a.limit)
    common.tool()
    ime = rv.Ime(a.ime)
    hub = rv.Hub(a.hub, ime.accessory())
    try:
        status, listing = rv.jcall(hub, "GET", "/tasks")
        tasks = listing.get("tasks") or {}
        if status >= 400 or TASK not in tasks:
            raise rv.NotEvaluated(f"主控里没有 {TASK}")
        hub.call("POST", "/warmup", {"task": TASK})
        transcribe(hub, b"\0\0" * SR, a.language)          # 第一次要编内核，不算
        items = run(hub, rows, a.language)
    except rv.NotEvaluated as e:
        print("没评成：" + str(e), file=sys.stderr, flush=True)
        sys.exit(rv.NOT_EVALUATED)
    summary = summarize(items, rows)
    summary["meta"] = {"label": a.label, "date": dt.datetime.now().isoformat(timespec="seconds"), "parts": parts,
                       "sets_sha256": set_sha(parts), "task": {k: tasks[TASK].get(k) for k in ("status", "model_name", "params", "combo")},
                       "tier": listing.get("tier"), "hub_version": listing.get("hub_version"), "accessory": hub.accessory,
                       "model": next((i["model"] for i in items if i.get("model")), None), "language": a.language,
                       "host": f"{platform.machine()} macOS {platform.mac_ver()[0]}", "ids": a.ids, "limit": a.limit}
    out = os.path.join(a.out, a.label)
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=1)
    with open(os.path.join(out, "items.jsonl"), "w", encoding="utf-8") as fh:
        for i in items:
            fh.write(json.dumps(i, ensure_ascii=False) + "\n")
    s = summary["all"]
    print(f"整体字准确率 {s['char_accuracy_pct']}%（严格字错率 {s['strict_cer_pct']}%），{s['pieces']} 段；"
          f"终稿 p50/p90 {summary['final_ms']['p50']}/{summary['final_ms']['p90']} ms → {os.path.relpath(out)}/")


if __name__ == "__main__":
    main()
