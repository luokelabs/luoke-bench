#!/usr/bin/env python3
"""说话人分离（谁在什么时候说话）的打分：DER，和「按段说话人数」。

  python3 meeting/asr2/der.py --hyp <目录或 .rttm 文件> [--ref meeting/asr2/rttm] [--collar 0.25] [--out 结果.json]
  python3 meeting/asr2/der.py --selftest

参考答案：meeting/asr2/rttm/<场次>.rttm（build2.py 从 AliMeeting 测试集 20 场的 TextGrid 说话人层生成；同一人
重叠的句子合并）。被测系统的输出也是 RTTM（`SPEAKER <场次> 1 <开始> <时长> <NA> <NA> <说话人> <NA> <NA>`），一场一个
文件或全放一个文件都行，按第 2 列的场次对；说话人名随便起，打分时自动配对。

DER（diarization error rate）= (漏检 + 误检 + 说话人混淆) / 参考里说话的总时长，按 NIST md-eval 的口径：
- 参考每段的开头、结尾前后各 collar 秒（默认 0.25）不计分；
- 重叠语音计入（两个人同时说，参考时长算两份）；
- 参考和被测的说话人一对一配对，取总重合时长最大的配法（匈牙利算法）；
- 每一帧：漏检 = max(0, 参考人数 − 被测人数)，误检 = max(0, 被测人数 − 参考人数)，
  混淆 = min(参考人数, 被测人数) − 配对上且都在说的人数。
- 按 10 毫秒一帧算（和 md-eval 的精确时间差不到 0.01%）。整体 DER 是各场错误时长之和 / 参考时长之和。

按段说话人数：用 asr 的切段（asr/sets/alimeeting_test.jsonl 的 pieces，10–30 秒一段），每段数有几个人说了
至少 0.5 秒（参考和被测同一条规则），报完全数对的段的比例、平均差几个人、参考人数 × 被测人数的分布。
只用标准库，Python 3.9+。
"""
import argparse
import glob
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.join(HERE, "rttm")
PIECES = os.path.join(os.path.dirname(HERE), "asr", "sets", "alimeeting_test.jsonl")
STEP = 0.01
MIN_TALK = 0.5


def read_rttm(paths):
    """{场次: [(开始, 结束, 说话人)]}"""
    out = {}
    for path in paths:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                f = line.split()
                if not f or f[0] != "SPEAKER":
                    continue
                s, d = float(f[3]), float(f[4])
                if d > 0:
                    out.setdefault(f[1], []).append((s, s + d, f[7]))
    return out


def rttm_paths(p):
    return sorted(glob.glob(os.path.join(p, "*.rttm"))) if os.path.isdir(p) else [p]


def write_rttm(fh, file_id, segs):
    for s, e, spk in sorted(segs):
        fh.write(f"SPEAKER {file_id} 1 {s:.3f} {e - s:.3f} <NA> <NA> {spk} <NA> <NA>\n")


def frames(t):
    return int(round(t / STEP))


def activity(segs, n):
    """{说话人: bytearray(帧)}"""
    act = {}
    for s, e, spk in segs:
        a = act.setdefault(spk, bytearray(n))
        i, j = max(0, frames(s)), min(n, frames(e))
        if j > i:
            a[i:j] = b"\1" * (j - i)
    return act


def hungarian(w):
    """w[i][j] 是收益（i 行 j 列，行数 ≤ 列数也行，不够的补零）；返回 {i: j} 使总收益最大。"""
    n = max(len(w), max((len(r) for r in w), default=0))
    if n == 0:
        return {}
    big = max((x for r in w for x in r), default=0)
    cost = [[big - (w[i][j] if i < len(w) and j < len(w[i]) else 0) for j in range(n)] for i in range(n)]
    inf = float("inf")
    u, v, p, way = [0] * (n + 1), [0] * (n + 1), [0] * (n + 1), [0] * (n + 1)
    for i in range(1, n + 1):
        p[0], j0 = i, 0
        minv, used = [inf] * (n + 1), [False] * (n + 1)
        while True:
            used[j0] = True
            i0, delta, j1 = p[j0], inf, 0
            for j in range(1, n + 1):
                if not used[j]:
                    cur = cost[i0 - 1][j - 1] - u[i0] - v[j]
                    if cur < minv[j]:
                        minv[j], way[j] = cur, j0
                    if minv[j] < delta:
                        delta, j1 = minv[j], j
            for j in range(n + 1):
                if used[j]:
                    u[p[j]] += delta
                    v[j] -= delta
                else:
                    minv[j] -= delta
            j0 = j1
            if p[j0] == 0:
                break
        while j0:
            j1 = way[j0]
            p[j0] = p[j1]
            j0 = j1
    return {p[j] - 1: j - 1 for j in range(1, n + 1) if p[j]}


def der_one(ref, hyp, collar=0.25):
    """一场。返回秒数：total、miss、fa、conf，及 der（%）、配对。"""
    end = max([e for _, e, _ in ref] + [e for _, e, _ in hyp] + [0])
    n = frames(end) + 1
    scored = bytearray(b"\1" * n)
    c = frames(collar)
    if c:
        for s, e, _ in ref:
            for t in (frames(s), frames(e)):
                i, j = max(0, t - c), min(n, t + c)
                scored[i:j] = bytes(j - i)
    ra, ha = activity(ref, n), activity(hyp, n)
    rs, hs = sorted(ra), sorted(ha)
    w = [[0] * len(hs) for _ in rs]            # 计分帧里两人都在说的帧数
    rl = [ra[r] for r in rs]
    hl = [ha[h] for h in hs]
    for k in range(n):
        if not scored[k]:
            continue
        on_r = [i for i, a in enumerate(rl) if a[k]]
        if not on_r:
            continue
        on_h = [j for j, a in enumerate(hl) if a[k]]
        for i in on_r:
            for j in on_h:
                w[i][j] += 1
    pair = {i: j for i, j in hungarian(w).items() if i < len(rs) and j < len(hs)}
    total = miss = fa = conf = 0
    for k in range(n):
        if not scored[k]:
            continue
        on_r = [i for i, a in enumerate(rl) if a[k]]
        on_h = {j for j, a in enumerate(hl) if a[k]}
        nr, nh = len(on_r), len(on_h)
        if not nr and not nh:
            continue
        nc = sum(1 for i in on_r if pair.get(i) in on_h)
        total += nr
        miss += max(0, nr - nh)
        fa += max(0, nh - nr)
        conf += min(nr, nh) - nc
    sec = lambda x: round(x * STEP, 2)  # noqa: E731
    return {"total": sec(total), "miss": sec(miss), "fa": sec(fa), "conf": sec(conf),
            "der_pct": round(100 * (miss + fa + conf) / max(1, total), 2),
            "ref_speakers": len(rs), "hyp_speakers": len(hs),
            "mapping": {rs[i]: hs[j] for i, j in pair.items()}}


def speakers_in(segs, a, b):
    talk = {}
    for s, e, spk in segs:
        o = min(e, b) - max(s, a)
        if o > 0:
            talk[spk] = talk.get(spk, 0) + o
    return sum(1 for t in talk.values() if t >= MIN_TALK - 1e-9)


def piece_counts(ref, hyp, pieces):
    """pieces: {场次: [[开始, 结束, …], …]}"""
    rows = []
    for mid, ps in pieces.items():
        if mid not in ref:
            continue
        for p in ps:
            rows.append((mid, speakers_in(ref[mid], p[0], p[1]), speakers_in(hyp.get(mid, []), p[0], p[1])))
    dist = {}
    for _, r, h in rows:
        dist[f"{r}->{h}"] = dist.get(f"{r}->{h}", 0) + 1
    return {"pieces": len(rows), "exact_pct": round(100 * sum(r == h for _, r, h in rows) / max(1, len(rows)), 2),
            "mean_abs_diff": round(sum(abs(r - h) for _, r, h in rows) / max(1, len(rows)), 3),
            "ref_to_hyp": dict(sorted(dist.items()))}


def load_pieces(path=PIECES):
    return {r["id"]: r["pieces"] for r in map(json.loads, open(path, encoding="utf-8"))}


def score(ref, hyp, collar=0.25, pieces=None):
    per = {mid: der_one(ref[mid], hyp.get(mid, []), collar) for mid in sorted(ref)}
    tot = {k: round(sum(p[k] for p in per.values()), 2) for k in ("total", "miss", "fa", "conf")}
    t = max(1e-9, tot["total"])
    out = {"all": dict(tot, der_pct=round(100 * (tot["miss"] + tot["fa"] + tot["conf"]) / t, 2),
                       miss_pct=round(100 * tot["miss"] / t, 2), fa_pct=round(100 * tot["fa"] / t, 2),
                       conf_pct=round(100 * tot["conf"] / t, 2)),
           "collar": collar, "by_meeting": per, "missing": sorted(set(ref) - set(hyp)),
           "extra": sorted(set(hyp) - set(ref))}
    if pieces:
        out["piece_speakers"] = piece_counts(ref, hyp, pieces)
    return out


def selftest():
    ok = True

    def check(name, cond, got):
        nonlocal ok
        if not cond:
            ok = False
            print(f"不对：{name} {got}")

    # 手算的小例子
    ref = [(0, 10, "A"), (5, 15, "B")]
    r = der_one(ref, [(0, 10, "x"), (10, 15, "y")], collar=0)
    check("漏检 5 秒", r["miss"] == 5 and r["fa"] == 0 and r["conf"] == 0 and r["der_pct"] == 25, r)
    r = der_one(ref, [(0, 15, "x")], collar=0)
    check("漏检 5 + 混淆 5", r["miss"] == 5 and r["conf"] == 5 and r["der_pct"] == 50, r)
    r = der_one(ref, [(0, 10, "x"), (5, 15, "y"), (20, 22, "z")], collar=0)
    check("误检 2 秒", r["fa"] == 2 and r["der_pct"] == 10, r)
    r = der_one(ref, [(0.2, 10.2, "x"), (5.2, 15.2, "y")], collar=0.25)
    check("collar 内的偏差不算", r["der_pct"] == 0, r)
    r = der_one(ref, [(0.2, 10.2, "x"), (5.2, 15.2, "y")], collar=0)
    check("collar=0 偏差要算", r["der_pct"] > 0, r)
    check("匈牙利", hungarian([[1, 5, 0], [4, 1, 0], [0, 0, 3]]) == {0: 1, 1: 0, 2: 2}, hungarian([[1, 5, 0], [4, 1, 0], [0, 0, 3]]))

    paths = rttm_paths(REF)
    check("参考 RTTM 20 场", len(paths) == 20, len(paths))
    ref = read_rttm(paths)
    pieces = load_pieces()
    sets_spk = {r["id"]: r["speakers"] for r in map(json.loads, open(PIECES, encoding="utf-8"))}
    check("参考的人数和 asr/sets 一致", all(len({s[2] for s in ref[m]}) == sets_spk[m] for m in ref),
          {m: len({s[2] for s in ref[m]}) for m in ref})
    some = {m: ref[m] for m in sorted(ref)[:3]}
    s = score(some, some, pieces=pieces)
    check("参考对自己 DER=0", s["all"]["der_pct"] == 0, s["all"])
    check("参考对自己 按段人数全对", s["piece_speakers"]["exact_pct"] == 100, s["piece_speakers"])
    renamed = {m: [(a, b, "spk_" + str(sorted({x[2] for x in v}).index(c) * 7)) for a, b, c in v] for m, v in some.items()}
    s = score(some, renamed)
    check("换说话人名 DER=0", s["all"]["der_pct"] == 0, s["all"])
    rng = random.Random(1)
    shuffled = {m: [(a, b, rng.choice(sorted({x[2] for x in v}))) for a, b, _ in v] for m, v in some.items()}
    s = score(some, shuffled)
    check("逐句打乱说话人 DER 高（> 30%）", s["all"]["der_pct"] > 30 and s["all"]["conf_pct"] > 30, s["all"])
    one = {m: [(a, b, "solo") for a, b, _ in v] for m, v in some.items()}
    s = score(some, one, pieces=pieces)
    check("全算一个人 按段人数不全对", s["piece_speakers"]["exact_pct"] < 50, s["piece_speakers"])
    print(f"der selftest {'OK' if ok else 'FAIL'}")
    return ok


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hyp")
    ap.add_argument("--ref", default=REF)
    ap.add_argument("--collar", type=float, default=0.25)
    ap.add_argument("--out")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    if not a.hyp:
        ap.error("要 --hyp（或者 --selftest）")
    ref = read_rttm(rttm_paths(a.ref))
    hyp = read_rttm(rttm_paths(a.hyp))
    s = score(ref, hyp, a.collar, load_pieces())
    for mid, r in s["by_meeting"].items():
        print(f"{mid}: DER {r['der_pct']}%（参考 {r['ref_speakers']} 人，被测 {r['hyp_speakers']} 人）")
    x = s["all"]
    print(f"整体 DER {x['der_pct']}%  = 漏检 {x['miss_pct']}% + 误检 {x['fa_pct']}% + 混淆 {x['conf_pct']}%"
          f"（collar {a.collar} 秒）；按段人数全对 {s['piece_speakers']['exact_pct']}%")
    if s["missing"]:
        print(f"被测缺这几场（全算漏检）：{', '.join(s['missing'])}")
    if a.out:
        with open(a.out, "w", encoding="utf-8") as fh:
            json.dump(s, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
