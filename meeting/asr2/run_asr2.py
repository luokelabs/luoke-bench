#!/usr/bin/env python3
"""会议转写·音质、中英夹杂、说话人：音质变体（线上会议、电话、手机放桌上）和中英夹杂短句。说话人分离的打分在 der.py。

  python3 meeting/asr2/run_asr2.py --hub <主控的 socket> --label <名字> [--sets variants,ascend] [--variants online,phone,table]
         [--orig-from <asr 的 label>] [--no-orig] [--ids R8002_M8002,…]
  python3 meeting/asr2/run_asr2.py --selftest           # 题表、切段、对比和 der.py 的自检，不连主控

音频先用 meeting/asr2/get_audio2.py（或 build2.py）放到 <cache>/meeting/audio2/；原版对照用 meeting/audio/（get_audio.py）。

送法和打分全照 meeting/asr/run_asr.py（import 它的 transcribe、judge = run_voice.score_text、summarize）：每段一次听写，
4 秒一块追加，最后一块要终稿；字准确率 = 1 − 字错率，按字数加权，数字写法宽容（严格的另记）。

- variants：6 场（2、3、4 人各 2 场）× 3 种音质，段和答案和 asr/sets 里同场的完全一样，所以可以逐段和原版比。
  原版：默认同一次跑里把这 6 场的原录音也跑一遍（variant = orig）；给 --orig-from <label> 就从
  meeting/asr/results/<label>/items.jsonl 取这 6 场的结果（要是同一个主控、同一个模型跑的），--no-orig 不比。
  报：每种音质的字准确率、比原版掉了多少（同场同段，百分点）、按人数、按场。
- ascend：ASCEND 测试集的中英夹杂句子 40 条（4–12 秒，一条一段），报字准确率（英文按词算）。

结果写到 meeting/asr2/results/<label>/：summary.json、items.jsonl。没评成退出码 3。只用标准库，Python 3.9+。
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import platform
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
MEETING = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(MEETING, "asr"))
sys.path.insert(0, HERE)
import run_asr  # noqa: E402  meeting/asr/run_asr.py：transcribe、judge、summarize，以及 ime/voice 的 common、run_voice
import der  # noqa: E402

rv, common = run_asr.rv, run_asr.common
CACHE = run_asr.CACHE
AUDIO, AUDIO2 = run_asr.AUDIO, os.path.join(CACHE, "meeting", "audio2")
SETS = os.path.join(HERE, "sets")
RESULTS = os.path.join(HERE, "results")
VARIANTS = ["online", "phone", "table"]
SETFILES = {"variants": "variants.jsonl", "ascend": "ascend_mixed.jsonl"}


def load(sets, variants=None, ids=None):
    rows = []
    for s in sets:
        with open(os.path.join(SETS, SETFILES[s]), encoding="utf-8") as fh:
            rows += [json.loads(line) for line in fh]
    if variants:
        rows = [r for r in rows if r["part"] == "ascend" or r["variant"] in variants]
    if ids:
        rows = [r for r in rows if r["id"] in ids]
    return rows


def orig_rows(rows):
    """variants 里出现的场次的原版（asr/sets 那一行，variant=orig）。"""
    mids = sorted({r["id"] for r in rows if r["part"] != "ascend"})
    base = {r["id"]: r for r in run_asr.load(["test"])}
    return [dict(base[m], variant="orig") for m in mids]


def audio_path(row):
    if row["variant"] == "orig":
        return os.path.join(AUDIO, row["id"] + ".flac")
    if row["part"] == "ascend":
        return os.path.join(AUDIO2, row["id"] + ".flac")
    return os.path.join(AUDIO2, f"{row['id']}__{row['variant']}.flac")


def set_sha(sets):
    h = hashlib.sha256()
    for s in sets:
        with open(os.path.join(SETS, SETFILES[s]), "rb") as fh:
            h.update(fh.read())
    return h.hexdigest()[:16]


def run(hub, rows, language):
    items = []
    for row in rows:
        path = audio_path(row)
        if not os.path.exists(path):
            raise SystemExit(f"没有音频 {path}：先跑 meeting/asr2/get_audio2.py（原版用 meeting/get_audio.py）")
        pcm = common.to_pcm(path)
        if hashlib.sha256(pcm).hexdigest() != row["pcm_sha256"]:
            raise SystemExit(f"{row['id']} {row['variant']}：音频和题表对不上（pcm_sha256）")
        t0 = time.time()
        done = []
        for k, (a, b, ref) in enumerate(row["pieces"]):
            text, ms, model = run_asr.transcribe(hub, run_asr.piece_pcm(pcm, a, b), language)
            done.append(dict(id=row["id"], variant=row["variant"], part=row["part"], k=k, start=a, end=b, ref=ref,
                             text=text, final_ms=round(ms), model=model, **run_asr.judge(ref, text)))
        items += done
        e, n = sum(i["errors"] for i in done), sum(i["n"] for i in done)
        print(f"{row['id']} {row['variant']}: {len(done)} 段  字准确率 {100 * (1 - e / max(1, n)):.1f}%  "
              f"{time.time() - t0:.0f} s", flush=True)
    return items


def acc(sel):
    e, n = sum(i["errors"] for i in sel), sum(i["n"] for i in sel)
    return round(100 * (1 - e / max(1, n)), 2)


def summarize(items, rows):
    """按 variant 分开调 run_asr.summarize；variants 的再和原版同场同段比。"""
    out = {"by_variant": {}, "vs_orig": {}}
    spk_rows = [dict(r, id=r["id"]) for r in rows]
    for v in sorted({i["variant"] for i in items}):
        sel = [i for i in items if i["variant"] == v]
        sub = run_asr.summarize(sel, [r for r in spk_rows if r["variant"] == v] or spk_rows)
        out["by_variant"][v] = sub
    orig = {(i["id"], i["k"]): i for i in items if i["variant"] == "orig"}
    if orig:
        for v in sorted({i["variant"] for i in items} - {"orig", "mixed"}):
            sel = [i for i in items if i["variant"] == v and (i["id"], i["k"]) in orig]
            if not sel:
                continue
            base = [orig[(i["id"], i["k"])] for i in sel]
            per = {}
            for mid in sorted({i["id"] for i in sel}):
                a = [i for i in sel if i["id"] == mid]
                b = [orig[(i["id"], i["k"])] for i in a]
                per[mid] = {"orig": acc(b), v: acc(a), "drop_pts": round(acc(b) - acc(a), 2)}
            worse = sum(1 for i in sel if i["errors"] > orig[(i["id"], i["k"])]["errors"])
            out["vs_orig"][v] = {"pieces": len(sel), "orig": acc(base), v: acc(sel),
                                 "drop_pts": round(acc(base) - acc(sel), 2),
                                 "pieces_worse_pct": round(100 * worse / len(sel), 1), "by_meeting": per}
    return out


def from_label(label, mids):
    path = os.path.join(run_asr.RESULTS, label, "items.jsonl")
    if not os.path.exists(path):
        raise SystemExit(f"没有 {path}")
    got = [dict(json.loads(x), variant="orig") for x in open(path, encoding="utf-8")]
    got = [i for i in got if i["id"] in mids]
    missing = set(mids) - {i["id"] for i in got}
    if missing:
        raise SystemExit(f"{label} 里没有这几场：{sorted(missing)}")
    return got


def selftest():
    ok = True

    def check(name, cond, got=""):
        nonlocal ok
        if not cond:
            ok = False
            print(f"不对：{name} {got}")

    rows = load(["variants", "ascend"])
    var = [r for r in rows if r["part"] != "ascend"]
    asc = [r for r in rows if r["part"] == "ascend"]
    base = {r["id"]: r for r in run_asr.load(["test"])}
    check("variants 18 行（6 场 × 3 种）", len(var) == 18 and {r["variant"] for r in var} == set(VARIANTS), len(var))
    mids = sorted({r["id"] for r in var})
    by_n = {}
    for m in mids:
        by_n[base[m]["speakers"]] = by_n.get(base[m]["speakers"], 0) + 1
    check("2、3、4 人各 2 场", by_n == {2: 2, 3: 2, 4: 2}, by_n)
    for r in var:
        b = base[r["id"]]
        check(f"{r['id']} {r['variant']} 的段和答案同 asr/sets", r["pieces"] == b["pieces"])
        check(f"{r['id']} {r['variant']} 时长同原版", abs(r.get("secs", 0) - b["secs"]) < 0.01, (r.get("secs"), b["secs"]))
        check(f"{r['id']} {r['variant']} 对齐（≤ 2 ms）", abs(r.get("info", {}).get("lag_ms", 99)) <= 2, r.get("info"))
        check(f"{r['id']} {r['variant']} 有 pcm_sha256", len(r.get("pcm_sha256", "")) == 64)
    check("ascend 40 条", len(asc) == 40, len(asc))
    for r in asc:
        (a, b, ref), = r["pieces"]
        check(f"{r['id']} 一段、≤ 30 秒、有中有英", a == 0 and b == r["secs"] <= 30 and ref
              and any("a" <= c.lower() <= "z" for c in ref) and any("一" <= c <= "鿿" for c in ref), r["pieces"])
    check("ascend 编号不重", len({r["id"] for r in asc}) == len(asc))
    check("ascend 来源不重", len({r["source"] for r in asc}) == len(asc))

    # 伪造结果：原版全对，online 每段少两个字，phone 一半段少两个字，table 和原版一样
    items = []
    for r in orig_rows(var) + var[:]:
        for k, (a, b, ref) in enumerate(r["pieces"]):
            hyp = ref
            if r["variant"] == "online" or (r["variant"] == "phone" and k % 2):
                hyp = ref[:-2]
            items.append(dict(id=r["id"], variant=r["variant"], part=r["part"], k=k, start=a, end=b, ref=ref,
                              text=hyp, final_ms=100, **run_asr.judge(ref, hyp)))
    s = summarize(items, orig_rows(var) + var)
    check("原版 100%", s["by_variant"]["orig"]["all"]["char_accuracy_pct"] == 100, s["by_variant"]["orig"]["all"])
    on, ph, tb = s["vs_orig"]["online"], s["vs_orig"]["phone"], s["vs_orig"]["table"]
    check("online 掉分 > phone 掉分 > 0", on["drop_pts"] > ph["drop_pts"] > 0, (on["drop_pts"], ph["drop_pts"]))
    check("table 不掉分", tb["drop_pts"] == 0 and tb["pieces_worse_pct"] == 0, tb)
    check("逐场都有", len(on["by_meeting"]) == 6, on["by_meeting"].keys())
    check("按人数", set(s["by_variant"]["online"]["by_speakers"]) == {"2", "3", "4"}, s["by_variant"]["online"]["by_speakers"].keys())
    mixed = run_asr.judge("上海这种城市会有更多opportunity", "上海这种城市会有更多 opportunities")
    check("中英夹杂：英文按词算（错一个词算 1 个错）", mixed["errors"] == 1 and mixed["n"] == 11, mixed)
    same = run_asr.judge("对他当时是我的idol", "对，他当时是我的 Idol。")
    check("中英夹杂：标点、空格、大小写不算", same["errors"] == 0, same)
    check("der.py 自检", der.selftest())
    print(f"selftest {'OK' if ok else 'FAIL'}：variants {len(var)} 行 {sum(len(r['pieces']) for r in var)} 段，"
          f"ascend {len(asc)} 条；伪造结果 online 掉 {on['drop_pts']} 点、phone 掉 {ph['drop_pts']} 点")
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hub")
    ap.add_argument("--label")
    ap.add_argument("--sets", default="variants,ascend")
    ap.add_argument("--variants", default=",".join(VARIANTS))
    ap.add_argument("--ids", help="只跑这几场 / 这几条，逗号隔开")
    ap.add_argument("--orig-from", help="原版用 meeting/asr/results/<label> 的结果，不再跑")
    ap.add_argument("--no-orig", action="store_true")
    ap.add_argument("--ime", default=os.environ.get("LUOKE_IME", os.path.join(run_asr.BENCH, "..", "luoke-ime")))
    ap.add_argument("--language")
    ap.add_argument("--out", default=RESULTS)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if not a.hub or not a.label:
        ap.error("要 --hub 和 --label（或者 --selftest）")
    sets = [s for s in a.sets.split(",") if s]
    rows = load(sets, [v for v in a.variants.split(",") if v], set(a.ids.split(",")) if a.ids else None)
    origs = [] if a.no_orig or a.orig_from else orig_rows(rows)
    common.tool()
    ime = rv.Ime(a.ime)
    hub = rv.Hub(a.hub, ime.accessory())
    try:
        status, listing = rv.jcall(hub, "GET", "/tasks")
        tasks = listing.get("tasks") or {}
        if status >= 400 or run_asr.TASK not in tasks:
            raise rv.NotEvaluated(f"主控里没有 {run_asr.TASK}")
        hub.call("POST", "/warmup", {"task": run_asr.TASK})
        run_asr.transcribe(hub, b"\0\0" * run_asr.SR, a.language)
        items = run(hub, origs + rows, a.language)
    except rv.NotEvaluated as e:
        print("没评成：" + str(e), file=sys.stderr, flush=True)
        sys.exit(rv.NOT_EVALUATED)
    if a.orig_from:
        items += from_label(a.orig_from, {r["id"] for r in rows if r["part"] != "ascend"})
        origs = orig_rows(rows)
    summary = summarize(items, origs + rows)
    summary["meta"] = {"label": a.label, "date": dt.datetime.now().isoformat(timespec="seconds"), "sets": sets,
                       "sets_sha256": set_sha(sets), "orig_from": a.orig_from,
                       "task": {k: tasks[run_asr.TASK].get(k) for k in ("status", "model_name", "params", "combo")},
                       "tier": listing.get("tier"), "hub_version": listing.get("hub_version"),
                       "accessory": hub.accessory, "model": next((i["model"] for i in items if i.get("model")), None),
                       "language": a.language, "host": f"{platform.machine()} macOS {platform.mac_ver()[0]}",
                       "ids": a.ids, "variants": a.variants}
    out = os.path.join(a.out, a.label)
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=1)
    with open(os.path.join(out, "items.jsonl"), "w", encoding="utf-8") as fh:
        for i in items:
            fh.write(json.dumps(i, ensure_ascii=False) + "\n")
    for v, s in summary["by_variant"].items():
        d = summary["vs_orig"].get(v)
        extra = f"，比原版掉 {d['drop_pts']} 点（{d['pieces_worse_pct']}% 的段变差）" if d else ""
        print(f"{v}: 字准确率 {s['all']['char_accuracy_pct']}%，{s['all']['pieces']} 段{extra}")
    print(f"→ {os.path.relpath(out)}/")


if __name__ == "__main__":
    main()
