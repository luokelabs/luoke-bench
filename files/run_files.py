#!/usr/bin/env python3
"""Ask a model the questions of a files/ set and score its answers against the standard of README.md.

    python3 files/run_files.py --base-url http://127.0.0.1:8000/v1 --model Qwen3.5-9B-4bit --label 9b \\
        --set rename --mode bare
        [--set archive] [--mode rules]   the standard in the prompt as well (prompts.py)
        [--schema-in-prompt]      the JSON Schema's text in the system message too (as scan/run_judge.py)
        [--think off|on|low|medium|high|xhigh]   ask the engine for thinking at this level (mail/thinking.py);
                                  default: nothing sent, the template's own default. --no-thinking: --think off
        [--think-budget N]        at most N tokens of thinking (sent as thinking_budget)
        [--limit N] [--api-key K] [--note key=value]... [--out DIR] [--overwrite]

One request a question: /v1/chat/completions with the set's JSON Schema as response_format, temperature 0.

Results -> files/results/<set>/<mode>/<label>.json: the score, the score of the questions a person has checked
(`score_checked`), the score of each level (`levels`) and group (`groups`), every question's verdict and what the model answered, `set_sha256` (the questions as asked), this
repository's commit (`run.bench`), the engine as it reports itself (`run.engine`), `run.notes`,
the thinking asked for (`run.thinking`: level, budget, the fields sent), each question's `reasoning_tokens` and
`thinking` (how many requests thought, the median of their thinking tokens, a warning when thinking was not turned
off and none did). Stdlib only.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import sys
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "mail"))   # runmeta, schema_prompt: the same records as the mail runners

import judge      # noqa: E402
import prompts    # noqa: E402
import sampling  # noqa: E402
import thinking  # noqa: E402
import runmeta    # noqa: E402
import schema_prompt  # noqa: E402


def ask(base_url: str, api_key: str | None, body: dict, timeout: float) -> tuple:
    """(the message's text, usage, seconds); raises on an HTTP or network error."""
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = "Bearer " + api_key
    req = urllib.request.Request(base_url.rstrip("/") + "/chat/completions", data=json.dumps(body).encode("utf-8"), headers=headers)
    started = time.monotonic()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        reply = json.loads(r.read().decode("utf-8"))
    return reply["choices"][0]["message"].get("content") or "", reply.get("usage") or {}, time.monotonic() - started


def answer(text: str) -> dict | None:
    """The answer as an object; None when it is not JSON. Whether it has the right fields is the judge's to say."""
    try:
        got = json.loads(text)
    except ValueError:
        return None
    return got if isinstance(got, dict) else None


def request(name: str, mode: str, item: dict, *, model: str, schema_in_prompt: bool, max_tokens: int,
            no_thinking: bool = False, think: str | None = None, think_budget: int = 0) -> dict:
    schema = prompts.SCHEMA[name]
    messages = prompts.messages(name, mode, item["facts"])
    if schema_in_prompt:
        messages = schema_prompt.with_schema(messages, schema)
    body = {"model": model, "messages": messages, "temperature": 0, "max_tokens": max_tokens, "stream": False,
            "response_format": {"type": "json_schema", "json_schema": {"name": name, "strict": True, "schema": schema}}}
    thinking.apply(body, "off" if no_thinking else think, think_budget)
    return body


def report(label: str, name: str, mode: str, s: dict) -> str:
    if name == "rename":
        return (f"{label} · rename · {mode}: right {s['right']}/{s['questions']}  to rename {s['to_rename_right']}/{s['to_rename']}  "
                f"to keep {s['to_keep_right']}/{s['to_keep']}  hard mistakes {s['hard']} {s['hard_kinds']}  unreadable {s['failed']}")
    return (f"{label} · archive · {mode}: recall {s['recall']:.3f}  precision {s['precision']:.3f}  F1 {s['f1']:.3f}  "
            f"all right {s['exact']}/{s['questions']}  hard mistakes {s['hard']} {s['hard_kinds']}  unreadable {s['failed']}")


def main(argv: list | None = None) -> dict:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base-url", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--api-key", default=os.environ.get("LUOKE_API_KEY"))
    ap.add_argument("--label", default=None, help="name of the results file (default: the model id)")
    ap.add_argument("--set", required=True, dest="name", choices=sorted(prompts.TASK))
    ap.add_argument("--mode", required=True, choices=["bare", "rules"])
    ap.add_argument("--schema-in-prompt", action="store_true")
    thinking.add_args(ap, default=None, aliases=("--no-thinking",))
    ap.add_argument("--limit", type=int, default=None, help="only the first N questions (the score then covers only those)")
    ap.add_argument("--sample", type=int, default=None, help="N questions drawn with --seed, the same for every run (mail/sampling.py); the score then covers only those")
    ap.add_argument("--seed", type=int, default=1203)
    ap.add_argument("--max-tokens", type=int, default=1500)
    ap.add_argument("--timeout", type=float, default=600)
    ap.add_argument("--sets", default=os.path.join(HERE, "sets"))
    ap.add_argument("--out", default=os.path.join(HERE, "results"))
    ap.add_argument("--overwrite", action="store_true")
    ap.add_argument("--note", action="append", default=[], metavar="KEY=VALUE", help="recorded with the result under run.notes")
    a = ap.parse_args(argv)
    thinking.check(ap, a)

    label = a.label or a.model
    path = os.path.join(a.out, a.name, a.mode, label + ".json")
    if os.path.exists(path) and not a.overwrite:
        raise SystemExit(f"{path} is there already (--overwrite to replace it)")
    with open(os.path.join(a.sets, a.name + ".json"), encoding="utf-8") as f:
        made = json.load(f)
    every = made["items"]
    items = every[:a.limit] if a.limit else every
    if a.sample:
        items = sampling.pick(items, a.sample, a.seed)
    bad = [n for n in a.note if "=" not in n]
    if bad:
        raise SystemExit(f"--note wants key=value, got {bad[0]!r}")
    notes = dict(n.split("=", 1) for n in a.note)
    if a.schema_in_prompt:
        notes["schema_in_prompt"] = "yes"
    if a.think:
        notes["thinking"] = a.think
    run = {"app": {"path": "files", "seed": made["seed"], "version": made["version"]},
           "bench": runmeta.checkout(ROOT), "engine": runmeta.engine(a.base_url, a.api_key), "notes": notes,
           "thinking": thinking.run_meta(a.think, a.think_budget)}

    results, verdicts = [], []
    for n, item in enumerate(items, 1):
        body = request(a.name, a.mode, item, model=a.model, schema_in_prompt=a.schema_in_prompt, think=a.think, think_budget=a.think_budget,
                       max_tokens=a.max_tokens)
        text, usage, seconds, error = "", {}, 0.0, None
        try:
            text, usage, seconds = ask(a.base_url, a.api_key, body, a.timeout)
        except (urllib.error.URLError, OSError, KeyError, IndexError, ValueError) as e:
            error = f"{type(e).__name__}: {e}"[:200]
        got = None if error else answer(text)
        v = judge.JUDGE[a.name](item, got)
        verdicts.append(v)
        r = {"id": item["id"], "group": item["group"], "level": item["level"], "answered": got, "verdict": v, "seconds": round(seconds, 2),
             "prompt_tokens": usage.get("prompt_tokens"), "completion_tokens": usage.get("completion_tokens"),
             "reasoning_tokens": thinking.reasoning_tokens(usage)}
        if error:
            r["error"] = error
        elif got is None:
            r["unreadable"] = text[:300]
        results.append(r)
        print(f"{n}/{len(items)} {item['id']} {'ok' if v['ok'] else ' '.join(v['wrong'])}" + ("  HARD " + " ".join(v["hard"]) if v["hard"] else ""), flush=True)

    total = judge.TOTAL[a.name]

    def part(keep) -> dict:
        chosen = [(i, v) for i, v in zip(items, verdicts) if keep(i)]
        return total([i for i, _ in chosen], [v for _, v in chosen])

    score = total(items, verdicts)
    checked = set(made.get("checked") or [])
    out = {"label": label, "model": a.model, "set": a.name, "mode": a.mode, "set_sha256": runmeta.items_sha256(every),
           "limit": a.limit, "sample": a.sample, "seed": a.seed if a.sample else None, "machine": {"cpu": platform.machine(), "system": platform.platform()}, "run": run, "score": score,
           "thinking": thinking.summarize([r["reasoning_tokens"] for r in results if "error" not in r], a.think),
           "score_checked": part(lambda i: i["id"] in checked) if checked else None,
           "levels": {str(n): part(lambda i, n=n: i["level"] == n) for n in sorted({i["level"] for i in items})},
           "groups": {g: part(lambda i, g=g: i["group"] == g) for g in sorted({i["group"] for i in items})},
           "seconds": round(sum(r["seconds"] for r in results), 1), "results": results}
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(report(label, a.name, a.mode, score))
    key = "right" if a.name == "rename" else "exact"
    print("by level: " + "  ".join(f"{n}: {s[key]}/{s['questions']}" for n, s in out["levels"].items()))
    print(f"of these, a person has checked {len([i for i in items if i['id'] in checked])} questions")
    print("saved", path)
    return out


if __name__ == "__main__":
    main()
