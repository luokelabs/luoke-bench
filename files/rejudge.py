#!/usr/bin/env python3
"""Score a results file of run_files.py again with the judge as it is now; the model is not asked again.

    python3 files/rejudge.py files/results/archive/rules/<label>.json [more.json ...]

Each file is rewritten in place: every question's `verdict`, and `score`, `score_checked`, `levels`, `groups`.
What the model answered is left as it was. The file gets `rejudged` (the date). Refuses a file whose questions
are not the ones in sets/ now (`set_sha256`).
"""
from __future__ import annotations

import datetime
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "mail"))   # runmeta

import judge  # noqa: E402
import runmeta  # noqa: E402


def rejudge(path: str, sets: str = os.path.join(HERE, "sets")) -> dict:
    with open(path, encoding="utf-8") as f:
        out = json.load(f)
    with open(os.path.join(sets, out["set"] + ".json"), encoding="utf-8") as f:
        made = json.load(f)
    if runmeta.items_sha256(made["items"]) != out["set_sha256"]:
        raise SystemExit(f"{path}: asked with other questions than sets/{out['set']}.json holds now")
    by_id = {i["id"]: i for i in made["items"]}
    items = [by_id[r["id"]] for r in out["results"]]
    for r, item in zip(out["results"], items):
        failed = "error" in r                                  # no answer came back: stays a failure
        r["verdict"] = judge.JUDGE[out["set"]](item, None if failed else r["answered"])
    verdicts = [r["verdict"] for r in out["results"]]
    total = judge.TOTAL[out["set"]]

    def part(keep) -> dict:
        chosen = [(i, v) for i, v in zip(items, verdicts) if keep(i)]
        return total([i for i, _ in chosen], [v for _, v in chosen])

    checked = set(made.get("checked") or [])
    out["score"] = total(items, verdicts)
    out["score_checked"] = part(lambda i: i["id"] in checked) if checked else None
    out["levels"] = {str(n): part(lambda i, n=n: i["level"] == n) for n in sorted({i["level"] for i in items})}
    out["groups"] = {g: part(lambda i, g=g: i["group"] == g) for g in sorted({i["group"] for i in items})}
    out["rejudged"] = datetime.date.today().isoformat()
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
        f.write("\n")
    return out


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    for p in sys.argv[1:]:
        s = rejudge(p)["score"]
        print(p, {k: v for k, v in s.items() if not isinstance(v, dict)})
