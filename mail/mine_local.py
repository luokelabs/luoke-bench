#!/usr/bin/env python3
r"""Ask a model the candidate questions desensitize.py made from the user's own mail, and mark the ones worth a person's
look: where the model now disagrees with what the app answered back then, or with another model.

  LUOKE_MAIL=<luoke-mail at the app's commit> python3 mail/mine_local.py --cands <dir>/triage_candidates.json \
      --hub ~/Library/Application\ Support/luoke-core/run/hub.sock --label 9b --out <dir>/answers
  … --base-url http://<host>:8000/v1 --model gemma-4-26b-a4b-it-8bit --label gemma26b --out <dir>/answers
  python3 mail/mine_local.py --cands … --out <dir>/answers --report        # which candidates to look at

Asked the app's way (triage.analyze with the candidate's day, memory block, rule and me@inbox.example as the user's
address), on the replaced text. Answers -> <out>/<label>.json; the report lists, per candidate, the app's verdict
and each model's action / suspicious / due date, disagreements first. Nothing here is a question yet: a person writes
the expected answer for the ones kept, and they move into sets/ then.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mailrepo  # noqa: E402

FIELDS = ("action", "suspicious", "due_date")


def ask(a) -> None:
    mailrepo.setup()
    from luoke_mail import engines, hub, triage   # noqa: E402
    # one at a time, as run_triage.py --hub does: not paced like the app's own background work
    link = hub.Hub(a.hub, "user-waiting") if a.hub else engines.Direct(a.base_url, a.model, a.api_key)
    cands = json.load(open(a.cands, encoding="utf-8"))
    path = os.path.join(a.out, a.label + ".json")
    done = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    os.makedirs(a.out, exist_ok=True)
    for i, c in enumerate(cands, 1):
        if c["tag"] in done:
            continue
        rule = c.get("rule") and {**c["rule"], "value": "（用户的规则）"}
        today = dt.date.fromisoformat(c["today"]) if c.get("today") else None
        t0 = time.time()
        try:
            got = triage.analyze(c["mail"], link, c.get("about") or "", "中文", today, "me@inbox.example", rule)
            done[c["tag"]] = {k: got.get(k) for k in FIELDS + ("priority", "category", "summary", "reason", "risks")}
        except Exception as ex:                       # noqa: BLE001
            done[c["tag"]] = {"error": str(ex)[:200]}
        done[c["tag"]]["seconds"] = round(time.time() - t0, 1)
        print(f"{i}/{len(cands)} {c['tag']} app={c['app_verdict'].get('action')} now={done[c['tag']].get('action')} "
              f"{done[c['tag']]['seconds']}s", flush=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(done, f, ensure_ascii=False, indent=1)
    os.chmod(path, 0o600)


def report(a) -> None:
    cands = json.load(open(a.cands, encoding="utf-8"))
    runs = {os.path.basename(p)[:-5]: json.load(open(os.path.join(a.out, p), encoding="utf-8"))
            for p in sorted(os.listdir(a.out)) if p.endswith(".json")}
    rows = []
    for c in cands:
        app = c["app_verdict"]
        seen = {"app": tuple(app.get(k) if k != "suspicious" else bool(app.get(k)) for k in FIELDS)}
        for lab, ans in runs.items():
            if c["tag"] in ans and "error" not in ans[c["tag"]]:
                x = ans[c["tag"]]
                seen[lab] = tuple(x.get(k) if k != "suspicious" else bool(x.get(k)) for k in FIELDS)
        actions = {v[0] for v in seen.values()}
        sus = {v[1] for v in seen.values()}
        rows.append((len(actions) > 1 or len(sus) > 1, c["tag"], seen))
    rows.sort(key=lambda r: (not r[0], r[1]))
    n = sum(1 for r in rows if r[0])
    print(f"{n} of {len(rows)} candidates disagree on the action or on suspicious ({', '.join(['app'] + list(runs))})")
    for flag, tag, seen in rows[:a.top]:
        print(("* " if flag else "  ") + tag + "  " + "  ".join(f"{k}={v[0]}{'/可疑' if v[1] else ''}{'/' + str(v[2]) if v[2] else ''}"
                                                          for k, v in seen.items()))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cands", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--label")
    ap.add_argument("--hub", help="the hub's socket (the recipe's model, as the app asks)")
    ap.add_argument("--base-url")
    ap.add_argument("--model")
    ap.add_argument("--api-key", default=os.environ.get("LUOKE_API_KEY"))
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--top", type=int, default=400)
    a = ap.parse_args()
    if a.report:
        return report(a)
    if not a.label or not (a.hub or (a.base_url and a.model)):
        ap.error("--label, and --hub or --base-url with --model")
    ask(a)


if __name__ == "__main__":
    main()
