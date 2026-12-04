#!/usr/bin/env python3
"""Two results on the same questions, compared item by item, with the statistics.

  python3 stats/paired.py BASE.json CANDIDATE.json          one pair of result files (triage or scan)
  python3 stats/paired.py --repeat A.json B.json C.json     the same run repeated: how many answers differ

For a pair it prints, per group of questions: both scores with a 95% interval (bootstrap over the questions, 2000
resamples), how many questions went from right to wrong and from wrong to right, the exact McNemar test on those two
counts, and the interval of the difference (the same resampled questions for both). For scan results the F2 is
computed from the summed tp/fp/fn, and the right/wrong count is "the whole question exact".

Reads the files run_triage.py and run_judge.py write. Stdlib only. Exit code 2 when the question sets differ.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys

RESAMPLES = 2000
NOT_ANSWERS = {"seconds", "tokens_in", "tokens_out", "prompt_tokens", "completion_tokens"}


def load(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    if not isinstance(d, dict) or not isinstance(d.get("results"), list) or not d["results"]:
        raise SystemExit(f"{path}: no results in it")
    d["_path"] = path
    return d


def kind(d: dict) -> str:
    r = d["results"][0]
    if "tag" in r:
        return "triage"
    if "id" in r and "verdict" in r:
        return "scan"
    raise SystemExit(f"{d.get('_path')}: neither a triage result (run_triage.py) nor a scan result (run_judge.py)")


def units(d: dict) -> dict:
    """{group: {question id: outcome}}. A triage outcome is right or wrong: the action for scored questions, everything
    the question checks for observed ones (the runner lists the wrong ones). A scan outcome is the question's verdict."""
    if kind(d) == "scan":
        return {"scan": {r["id"]: r["verdict"] for r in d["results"]}}
    wrong = set((d.get("score") or {}).get("watch_wrong") or [])
    out: dict = {"scored": {}, "observed": {}}
    for r in d["results"]:
        if r.get("watch"):
            out["observed"][r["tag"]] = r["tag"] not in wrong and not r.get("error")
        else:
            out["scored"][r["tag"]] = bool(r.get("action_ok"))
    return {g: u for g, u in out.items() if u}


def right(v) -> bool:
    return bool(v["exact"]) if isinstance(v, dict) else bool(v)


def accuracy(vs: list) -> float:
    return sum(1 for v in vs if right(v)) / len(vs)


def f2(vs: list) -> float:
    tp, fp, fn = (sum(v[k] for v in vs) for k in ("tp", "fp", "fn"))
    if tp + fp + fn == 0:
        return 1.0
    return 5 * tp / (5 * tp + 4 * fn + fp)


def measure(group: str):
    return ("F2", f2) if group == "scan" else ("right", accuracy)


def mcnemar(lost: int, gained: int) -> float:
    """Exact two-sided: the chance of a split at least this uneven when a change is as likely either way."""
    n = lost + gained
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(math.comb(n, k) for k in range(min(lost, gained) + 1)) / 2 ** n)


def uneven_enough(n: int, alpha: float = 0.05) -> int | None:
    """Of n questions that changed sides, how many must go the same way for the test to call it a difference."""
    for k in range((n + 1) // 2, n + 1):
        if mcnemar(n - k, k) < alpha:
            return k
    return None


def interval(ids: list, stat, seed: int = 1) -> tuple:
    rnd = random.Random(seed)
    n = len(ids)
    xs = sorted(stat([ids[rnd.randrange(n)] for _ in range(n)]) for _ in range(RESAMPLES))
    return xs[int(RESAMPLES * 0.025)], xs[int(RESAMPLES * 0.975) - 1]


def one(group: str, u: dict) -> dict:
    name, f = measure(group)
    ids = list(u)
    lo, hi = interval(ids, lambda s: f([u[i] for i in s]))
    return {"measure": name, "n": len(ids), "value": f([u[i] for i in ids]), "low": lo, "high": hi,
            "right": sum(1 for i in ids if right(u[i]))}


def pair(group: str, a: dict, b: dict) -> dict:
    name, f = measure(group)
    ids = [i for i in a if i in b]
    if not ids:
        raise SystemExit(f"{group}: the two results share no question")
    lost = sorted(i for i in ids if right(a[i]) and not right(b[i]))
    gained = sorted(i for i in ids if right(b[i]) and not right(a[i]))
    lo, hi = interval(ids, lambda s: f([b[i] for i in s]) - f([a[i] for i in s]))
    return {"measure": name, "n": len(ids), "only_base": len(a) - len(ids), "only_candidate": len(b) - len(ids),
            "base": one(group, {i: a[i] for i in ids}), "candidate": one(group, {i: b[i] for i in ids}),
            "difference": f([b[i] for i in ids]) - f([a[i] for i in ids]), "low": lo, "high": hi,
            "lost": lost, "gained": gained, "p": mcnemar(len(lost), len(gained)),
            "needs": uneven_enough(len(lost) + len(gained))}


def compare(a: dict, b: dict) -> dict:
    if kind(a) != kind(b):
        raise SystemExit("one is a triage result and the other a scan result")
    ua, ub = units(a), units(b)
    notes = []
    sa, sb = a.get("set_sha256"), b.get("set_sha256")
    if sa and sb and sa != sb:
        notes.append(f"QUESTION SETS DIFFER ({sa[:12]} vs {sb[:12]}): the scores do not compare")
    elif not (sa and sb):
        notes.append("one of the results has no set_sha256: cannot tell whether the questions are the same")
    if a.get("mode") != b.get("mode"):
        notes.append(f"mode differs: {a.get('mode')} vs {b.get('mode')}")
    ea, eb = (((d.get("run") or {}).get("engine") or {}).get("server") for d in (a, b))
    if ea != eb:
        notes.append(f"engine differs: {ea} vs {eb}")
    return {"kind": kind(a), "base": a.get("label"), "candidate": b.get("label"), "notes": notes,
            "groups": {g: pair(g, ua[g], ub[g]) for g in ua if g in ub}}


def stripped(x):
    if isinstance(x, dict):
        return {k: stripped(v) for k, v in x.items() if k not in NOT_ANSWERS}
    if isinstance(x, list):
        return [stripped(v) for v in x]
    return x


def repeat(runs: list) -> dict:
    """The same run several times: which questions got a different answer, and which changed between right and wrong."""
    if len({kind(d) for d in runs}) != 1 or len({d.get("set_sha256") for d in runs}) != 1:
        raise SystemExit("not repetitions of one run: the kinds or the question sets differ")
    key = "tag" if kind(runs[0]) == "triage" else "id"
    rows = [{r[key]: r for r in d["results"]} for d in runs]
    us = [units(d) for d in runs]
    ids = list(rows[0])
    answers = sorted(i for i in ids if len({json.dumps(stripped(r.get(i)), sort_keys=True, ensure_ascii=False) for r in rows}) > 1)
    sides = sorted(i for g in us[0] for i in us[0][g] if len({right(u[g][i]) if i in u.get(g, {}) else None for u in us}) > 1)
    return {"runs": len(runs), "n": len(ids), "answers_differ": answers, "sides_differ": sides}


def show(c: dict) -> None:
    for n in c["notes"]:
        print("!", n)
    print(f"base {c['base']} · candidate {c['candidate']}")
    for g, p in c["groups"].items():
        fmt = (lambda v: f"{v:.3f}") if p["measure"] == "F2" else (lambda v: f"{v * 100:.1f}%")
        b, k = p["base"], p["candidate"]
        print(f"\n{g}: {p['n']} questions, {p['measure']}")
        for who, s in (("base", b), ("candidate", k)):
            count = f" ({s['right']}/{s['n']}" + (" exact)" if p["measure"] == "F2" else ")")
            print(f"  {who:10s}{fmt(s['value'])}{count}  95% {fmt(s['low'])} – {fmt(s['high'])}")
        print(f"  difference {'+' if p['difference'] >= 0 else ''}{fmt(p['difference'])}  95% {fmt(p['low'])} – {fmt(p['high'])}")
        changed = len(p["lost"]) + len(p["gained"])
        needs = f"; of {changed} changed, {p['needs']} one way would count" if p["needs"] else f"; {changed} changed is too few to tell either way"
        print(f"  right → wrong {len(p['lost'])}, wrong → right {len(p['gained'])}, McNemar p = {p['p']:.3f}{needs}")
        if p["lost"]:
            print("  lost:  ", ", ".join(p["lost"][:20]) + (" …" if len(p["lost"]) > 20 else ""))
        if p["gained"]:
            print("  gained:", ", ".join(p["gained"][:20]) + (" …" if len(p["gained"]) > 20 else ""))
        if p["only_base"] or p["only_candidate"]:
            print(f"  ! not in both: {p['only_base']} only in base, {p['only_candidate']} only in candidate")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+")
    ap.add_argument("--repeat", action="store_true", help="the files are repetitions of one run")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    if args.repeat:
        if len(args.files) < 2:
            ap.error("--repeat takes two or more files")
        r = repeat([load(p) for p in args.files])
        if args.json:
            print(json.dumps(r, ensure_ascii=False, indent=1))
        else:
            print(f"{r['runs']} runs, {r['n']} questions: {len(r['answers_differ'])} with a different answer, "
                  f"{len(r['sides_differ'])} changed between right and wrong")
            for name in ("answers_differ", "sides_differ"):
                if r[name]:
                    print(f"  {name}: " + ", ".join(r[name][:30]))
        return
    if len(args.files) != 2:
        ap.error("two files: the base, then the candidate")
    c = compare(load(args.files[0]), load(args.files[1]))
    if args.json:
        print(json.dumps(c, ensure_ascii=False, indent=1))
    else:
        show(c)
    sys.exit(2 if any(n.startswith("QUESTION SETS DIFFER") for n in c["notes"]) else 0)


if __name__ == "__main__":
    main()
