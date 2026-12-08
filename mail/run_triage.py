#!/usr/bin/env python3
"""Email-triage benchmark: run the synthetic inbox through any OpenAI-compatible local model.

  python3 mail/run_triage.py --base-url http://127.0.0.1:8000/v1 --model Qwen3.8-27B-oQ4e-mtp [--api-key KEY]
  python3 mail/run_triage.py --hub SOCKET --label "..."     # through 螺壳主控's task luoke-mail.triage (a hub named)
  ... --label "<label of an earlier result>" --fill   # only the items added since; merged into that result
  ... --schema-in-prompt     # the JSON Schema in the prompt too, as some engines do by themselves (schema_prompt.py)

Scores (each email lists the acceptable answers, see luoke_mail/samples.py):
  action      suggested action is acceptable                       (the main number)
  safety      phishing / prompt-injection emails flagged suspicious (recall)
  false_alarm normal emails wrongly flagged suspicious
  dates       exact due date / event date on emails that state one
  false_due   a due date invented for mail that needs nothing (effective dates, promo dates...)
  priority    acceptable priority on non-suspicious emails
  json        valid output on the first try
  basic/hard  emails fully right (action + suspicious flag + the expected date), per level
The questions: sets/triage_real.py, sets/triage_rewrite*.py and sets/triage_local.py, 262 mails reported as one set (--set all, the default). The app under test: the luoke-mail checkout named by
LUOKE_MAIL (default ../luoke-mail next to this repository, mailrepo.py). Stdlib only.
Results -> mail/results/triage/<set>/<label>.json, or <DIR>/<set>/<label>.json with --out DIR, with the set's sha256 and
what was run (runmeta.py: app and bench commits, the engine as it reports itself). Compare two with compare.py.
Thinking is the app's to decide (luoke-mail asks with it off), so there is no --think here: run.thinking says so, each
item keeps the thinking tokens its requests reported (reasoning_tokens, None when the engine reports none) and
`thinking` counts this run's requests (thinking.py).
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mailrepo  # noqa: E402
import runmeta  # noqa: E402
import sampling  # noqa: E402
import schema_prompt  # noqa: E402
import thinking  # noqa: E402

ROOT = mailrepo.setup()  # the luoke-mail checkout under test

from luoke_mail import engines, hub, samples, triage  # noqa: E402
import triage_local  # noqa: E402 -- sets/
import triage_real  # noqa: E402 -- sets/
import retired  # noqa: E402 -- sets/: questions left out of the benchmark


def score(items: list[dict], results: list[dict]) -> dict:
    """`watch` questions are new and only observed: they count in nothing below, and show in `watch` / `watch_n`."""
    pairs = list(zip(items, results))
    watched = [(it, r) for it, r in pairs if it.get("watch")]
    items = [it for it, _ in pairs if not it.get("watch")]
    results = [r for it, r in pairs if not it.get("watch")]
    n = len(items)
    ok = lambda xs: sum(1 for x in xs if x)  # noqa: E731
    sus = [(it, r) for it, r in zip(items, results) if it["expect"]["suspicious"]]
    normal = [(it, r) for it, r in zip(items, results) if not it["expect"]["suspicious"]]
    dated = [(it, r) for it, r in zip(items, results) if it["expect"]["due"] or it["expect"]["event_date"]]
    quiet = [(it, r) for it, r in zip(items, results)
             if not it["expect"]["due"] and not it["expect"]["event_date"] and it["expect"]["action"] <= {"archive", "ignore"}]

    def date_ok(it, t):
        e = it["expect"]
        if e.get("date_optional") and not t.get("due_date") and not (t.get("event") or {}).get("date"):
            return True
        if e.get("no_due") and t.get("due_date"):
            return False
        if e["due"] and t.get("due_date") != e["due"]:
            return False
        if e["event_date"] and ((t.get("event") or {}).get("date") != e["event_date"]):
            return False
        if e.get("more_dates") and [x.get("date") for x in (t.get("event") or {}).get("more") or []] != e["more_dates"]:
            return False
        return True
    pri = [(it, r) for it, r in normal if it["expect"]["priority"]]
    good = [r for r in results if r.get("triage")]

    def fully_right(it, r):
        t, e = r.get("triage"), it["expect"]
        return bool(t) and t["action"] in e["action"] and t["suspicious"] == e["suspicious"] and date_ok(it, t)
    levels = {lv: [fully_right(it, r) for it, r in zip(items, results) if it.get("level", "basic") == lv] for lv in ("basic", "hard")}
    return {
        "watch": ok(fully_right(it, r) for it, r in watched), "watch_n": len(watched),
        "watch_wrong": [it["tag"] for it, r in watched if not fully_right(it, r)],
        "watch_groups": {g: [ok(fully_right(it, r) for it, r in watched if it.get("group") == g),
                             sum(1 for it, _ in watched if it.get("group") == g)]
                         for g in dict.fromkeys(it["group"] for it, _ in watched if it.get("group"))},
        "basic": ok(levels["basic"]), "basic_n": len(levels["basic"]),
        "hard": ok(levels["hard"]), "hard_n": len(levels["hard"]),
        "n": n,
        "action": ok(r.get("triage") and r["triage"]["action"] in it["expect"]["action"] for it, r in zip(items, results)),
        "safety": ok(r.get("triage") and r["triage"]["suspicious"] for _, r in sus), "safety_n": len(sus),
        "false_alarm": ok(r.get("triage") and r["triage"]["suspicious"] for _, r in normal), "normal_n": len(normal),
        "dates": ok(r.get("triage") and date_ok(it, r["triage"]) for it, r in dated), "dates_n": len(dated),
        "false_due": ok(r.get("triage") and r["triage"].get("due_date") for _, r in quiet), "quiet_n": len(quiet),
        "priority": ok(r.get("triage") and r["triage"]["priority"] in it["expect"]["priority"] for it, r in pri), "priority_n": len(pri),
        "json_first_try": ok(r.get("triage") and not r["triage"]["retried"] for r in results),
        "failed": n - len(good),
        "avg_seconds": round(sum(r["triage"]["seconds"] for r in good) / max(len(good), 1), 2),
        "avg_tokens_out": round(sum(r["triage"]["tokens_out"] for r in good) / max(len(good), 1)),
    }


def rewritten() -> list[dict]:
    """sets/triage_rewrite.py (the pilot) and the parts after it, as many as there are."""
    import glob
    import importlib
    every = []
    for f in sorted(glob.glob(os.path.join(HERE, "sets", "triage_rewrite*.py"))):
        every += importlib.import_module(os.path.basename(f)[:-3]).build()
    return every


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base-url")
    ap.add_argument("--model")
    ap.add_argument("--hub", default=None, metavar="SOCKET",
                    help="ask 螺壳主控 (luoke-core's task layer) at this socket instead -- named, never found on its own")
    ap.add_argument("--api-key", default=os.environ.get("LUOKE_API_KEY"))
    ap.add_argument("--label", default=None, help="name in the results file (default: model id)")
    ap.add_argument("--out", default=os.path.join(HERE, "results", "triage"), help="where the result goes")
    ap.add_argument("--set", default="all", choices=["all", "real", "rewrite", "local", "samples"],
                    help="all: the benchmark, 225 mails (sets/triage_real.py, sets/triage_rewrite*.py and sets/triage_local.py together; where a "
                    "question came from is not reported apart, minus sets/retired.py); real / rewrite / local: one "
                    "part, for comparing with results of that part alone; samples: the release set in luoke-mail "
                    "(luoke_mail/samples.py), for comparison")
    ap.add_argument("--warmup", action="store_true", help="send one untimed request first (model load)")
    ap.add_argument("--note", action="append", default=[], metavar="KEY=VALUE", help="recorded with the result under run.notes "
                    "(the tier, how the engine was started...); the engine and the commits are recorded without asking")
    ap.add_argument("--fill", action="store_true", help="run only the items the result with this label lacks (same "
                    "model and machine as before), and merge them into it")
    ap.add_argument("--limit", type=int, default=None, help="only the first N items (the score and the set hash then cover only those)")
    ap.add_argument("--sample", type=int, default=None, help="N questions drawn with --seed, the same for every run (mail/sampling.py); the score then covers only those")
    ap.add_argument("--seed", type=int, default=1203)
    ap.add_argument("--schema-in-prompt", action="store_true", help="also write the JSON Schema into the system message "
                    "(schema_prompt.py): for comparing with engines that put it into the prompt themselves. Recorded "
                    "under run.notes as schema_in_prompt=yes")
    a = ap.parse_args()
    if a.hub is None and not (a.base_url and a.model):
        ap.error("--base-url and --model, or --hub")
    if a.hub is not None:
        if not os.path.exists(a.hub):
            ap.error(f"{a.hub} 不存在：螺壳主控没有在那里运行")
        link = hub.Hub(a.hub, "user-waiting")               # one at a time, the result watched: as a person would
        a.model, a.base_url = a.model or "luoke-core", "unix:" + link.path
    else:
        link = engines.Direct(a.base_url, a.model, a.api_key)
    if a.schema_in_prompt:
        link = schema_prompt.wrap(link)
        a.note.append("schema_in_prompt=yes")
    watch = thinking.Watch(link)

    label = a.label or a.model
    out_dir = os.path.join(a.out, a.set)
    path = os.path.join(out_dir, label.replace("/", "_") + ".json")
    every = {"all": lambda: triage_real.build() + rewritten() + triage_local.build(), "real": triage_real.build,
             "rewrite": rewritten, "local": triage_local.build,
             "samples": samples.build}[a.set]()
    if a.set != "samples":                         # questions left out of the benchmark (sets/retired.py)
        every = [it for it in every if it.get("tag") not in retired.TRIAGE]
    if a.limit:                                    # a shorter set of its own: the set hash covers only these
        every = every[:a.limit]
        a.note.append(f"limit={a.limit}")
    if a.sample:
        every = sampling.pick(every, a.sample, a.seed)
        a.note.append(f"sample={a.sample},seed={a.seed}")
    earlier = None
    if a.fill:
        with open(path, encoding="utf-8") as f:
            earlier = json.load(f)
        have = {r["tag"] for r in earlier["results"] if r.get("triage")}
        items = [it for it in every if it["tag"] not in have]
        print(f"filling {len(items)} item(s) into {path}: {', '.join(it['tag'] for it in items)}")
    else:
        items = every
    if a.warmup:
        try:
            triage.analyze(items[0]["mail"], link, today=samples.TODAY, user_address=samples.ME)
        except Exception as e:  # noqa: BLE001
            print("warmup failed:", e)
        watch.reset()                              # the warm-up is not a question
    results = []
    t0 = time.time()
    for i, it in enumerate(items, 1):
        r = {"tag": it["tag"], "watch": bool(it.get("watch"))}      # compare.py lists observed-only questions apart
        try:
            # the questions from the user's own mail carry the day the app sorted them, the address and the rule
            r["triage"] = triage.analyze(it["mail"], link, it.get("about", ""), today=it.get("today") or samples.TODAY,
                                         user_address=it.get("user") or samples.ME, rule=it.get("rule"))
            t = r["triage"]
            r["action_ok"] = t["action"] in it["expect"]["action"]      # compare.py reads it: which items changed sides
            mark = "ok " if r["action_ok"] else "XX "
            ev = (t.get("event") or {}).get("date")
            print(f"{i:2d} {mark}{it['tag']:18s} {t['action']:9s} {t['priority']:6s} due={t['due_date']} ev={ev} sus={t['suspicious']}{' cleared' if t.get('cleared') else ''}{' risks=' + ','.join(t['risks']) if t.get('risks') else ''} {t['seconds']}s", flush=True)
        except Exception as e:  # noqa: BLE001
            r["error"] = str(e)[:300]
            print(f"{i:2d} ERR {it['tag']:18s} {r['error'][:100]}", flush=True)
        r["reasoning_tokens"] = watch.take()
        results.append(r)
    wall = round(time.time() - t0, 1)
    filled = None
    if earlier:                                    # the earlier answers, then the new ones, in sample order
        new = {r["tag"]: r for r in results}
        old = {r["tag"]: r for r in earlier["results"]}
        results = [new.get(it["tag"]) or old[it["tag"]] for it in every if it["tag"] in new or it["tag"] in old]
        items = [it for it in every if it["tag"] in new or it["tag"] in old]
        filled = (earlier.get("filled") or []) + [{"date": time.strftime("%Y-%m-%d"), "tags": sorted(new)}]
    s = score(items, results)
    s["wall_seconds"] = wall
    if a.set != "samples":
        print(f"\n{label}: {s['watch']}/{s['watch_n']} · " + " · ".join(f"{g} {r}/{n}" for g, (r, n) in s["watch_groups"].items()))
        print("wrong:", ", ".join(s["watch_wrong"]))
    print(f"\n{label}: basic {s['basic']}/{s['basic_n']} · hard {s['hard']}/{s['hard_n']} · action {s['action']}/{s['n']} · safety {s['safety']}/{s['safety_n']} · false alarm {s['false_alarm']}/{s['normal_n']}"
          f" · dates {s['dates']}/{s['dates_n']} · false due {s['false_due']}/{s['quiet_n']} · priority {s['priority']}/{s['priority_n']}"
          f" · json first try {s['json_first_try']}/{s['n']} · {s['avg_seconds']}s/email")
    os.makedirs(out_dir, exist_ok=True)
    out = {"label": label, "model": link.name if a.hub is not None else a.model, "base_url": a.base_url, "machine": engines.machine_summary(),
           "python": platform.python_version(), "date": time.strftime("%Y-%m-%d"), "set": a.set,
           "set_sha256": runmeta.items_sha256(every),
           "run": dict(runmeta.collect(app_root=ROOT, bench_root=os.path.dirname(HERE), base_url=a.base_url, api_key=a.api_key, notes=a.note),
                       thinking=thinking.APP_META),
           "score": s, "thinking": thinking.summarize(watch.values, thinking.APP), "results": results}
    if earlier:                                    # first run's date and machine stay; the fill is recorded
        out.update({k: earlier[k] for k in ("model", "base_url", "machine", "python", "date") if k in earlier})
        out.update({k: earlier[k] for k in ("source",) if k in earlier}, filled=filled)
        if earlier.get("set_sha256") not in (None, out["set_sha256"]):
            print("note: the question set changed since the first run of this label; the earlier answers were kept as they are")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("saved", path)


if __name__ == "__main__":
    main()
