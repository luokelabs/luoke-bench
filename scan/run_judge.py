#!/usr/bin/env python3
"""Ask a model the questions of a scan/ set and score its answers against luoke-scan's rules.

    python3 scan/run_judge.py --base-url http://127.0.0.1:8000/v1 --model Qwen3.5-9B-4bit --label 9b \\
        --set posture --mode bare
        [--mode rules]            the rules' criteria in the prompt as well (prompts.py)
        [--schema-in-prompt]      the JSON Schema's text in the system message too (see mail/README.md: for engines
                                  that only constrain the output, when comparing with ones that write it in themselves)
        [--think off|on|low|medium|high|xhigh]   ask the engine for thinking at this level (mail/thinking.py);
                                  default: nothing sent, the template's own default. --no-thinking: --think off
        [--think-budget N]        at most N tokens of thinking (sent as thinking_budget)
        [--limit N] [--api-key K] [--note key=value]... [--out DIR] [--overwrite]

One request a question: /v1/chat/completions with the set's JSON Schema as response_format, temperature 0. The model
answers {"findings": [{"target", "kind", "severity", "verdict"}]}; nothing to report is an empty list.

Results -> scan/results/<set>/<mode>/<label>.json: the score, every question's verdict and what the model reported,
`set_sha256` (the questions as asked), the luoke-scan commit whose rules gave the answers (`run.app`), this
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


def load(name: str, sets: str) -> dict:
    with open(os.path.join(sets, name + ".json"), encoding="utf-8") as f:
        return json.load(f)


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


def findings(text: str) -> list | None:
    """The findings of an answer; None when it is not the JSON asked for."""
    try:
        got = json.loads(text)
    except ValueError:
        return None
    if not isinstance(got, dict) or not isinstance(got.get("findings"), list):
        return None
    return got["findings"]


def request(name: str, mode: str, item: dict, kinds: list, *, model: str, schema_in_prompt: bool, max_tokens: int,
            no_thinking: bool = False, no_response_format: bool = False, think: str | None = None, think_budget: int = 0) -> dict:
    schema = prompts.schema(kinds)
    messages = prompts.messages(name, mode, item["facts"])
    if schema_in_prompt:
        messages = schema_prompt.with_schema(messages, schema)
    body = {"model": model, "messages": messages, "temperature": 0, "max_tokens": max_tokens, "stream": False,
            "response_format": {"type": "json_schema", "json_schema": {"name": "findings", "strict": True, "schema": schema}}}
    thinking.apply(body, "off" if no_thinking else think, think_budget)
    if no_response_format:
        del body["response_format"]
    return body


def report(label: str, name: str, mode: str, s: dict) -> str:
    return (f"{label} · {name} · {mode}: recall {s['recall']:.3f}  precision {s['precision']:.3f}  F2 {s['f2']:.3f}  "
            f"all right {s['exact']}/{s['questions']}  high-severity missed {s['high_missed']}/{s['high']}  "
            f"severity {s['severity']:.3f}  verdict {s['verdict']:.3f}  false alarm on nothing-to-report "
            f"{s['nothing_to_report_false_alarm']}/{s['nothing_to_report']}  unreadable {s['failed']}")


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
    ap.add_argument("--no-response-format", action="store_true",
                    help="send no response_format: for a model that only thinks when the engine does not constrain its output")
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
    made = load(a.name, a.sets)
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
    if a.no_response_format:
        notes["response_format"] = "off"
    run = {"app": {"path": "luoke-scan", "commit": made["scan"]["commit"][:12], "version": made["scan"]["version"], "seed": made["seed"]},
           "bench": runmeta.checkout(ROOT), "engine": runmeta.engine(a.base_url, a.api_key), "notes": notes,
           "thinking": thinking.run_meta(a.think, a.think_budget)}

    results, verdicts, reported = [], [], []
    for n, item in enumerate(items, 1):
        body = request(a.name, a.mode, item, made["kinds"], model=a.model, schema_in_prompt=a.schema_in_prompt,
                       think=a.think, think_budget=a.think_budget, max_tokens=a.max_tokens, no_response_format=a.no_response_format)
        text, usage, seconds, error = "", {}, 0.0, None
        try:
            text, usage, seconds = ask(a.base_url, a.api_key, body, a.timeout)
        except (urllib.error.URLError, OSError, KeyError, IndexError, ValueError) as e:
            error = f"{type(e).__name__}: {e}"[:200]
        got = None if error else findings(text)
        v = judge.judge(item["answer"], got)
        verdicts.append(v)
        reported.append(got)
        r = {"id": item["id"], "group": item["group"], "reported": got, "verdict": v, "seconds": round(seconds, 2),
             "prompt_tokens": usage.get("prompt_tokens"), "completion_tokens": usage.get("completion_tokens"),
             "reasoning_tokens": thinking.reasoning_tokens(usage)}
        if error:
            r["error"] = error
        elif got is None:
            r["unreadable"] = text[:300]
        results.append(r)
        print(f"{n}/{len(items)} {item['id']} tp {v['tp']} fp {v['fp']} fn {v['fn']}" + ("  UNREADABLE" if v["failed"] else ""), flush=True)

    score = judge.total(items, verdicts)
    out = {"label": label, "model": a.model, "set": a.name, "mode": a.mode, "set_sha256": runmeta.items_sha256(every),
           "limit": a.limit, "sample": a.sample, "seed": a.seed if a.sample else None, "machine": {"cpu": platform.machine(), "system": platform.platform()}, "run": run, "score": score,
           "thinking": thinking.summarize([r["reasoning_tokens"] for r in results if "error" not in r], a.think),
           "groups": {g: judge.total([i for i in items if i["group"] == g], [v for i, v in zip(items, verdicts) if i["group"] == g])
                      for g in sorted({i["group"] for i in items})},
           "seconds": round(sum(r["seconds"] for r in results), 1), "results": results}
    hand = judge.by_hand(items, reported)
    if hand:
        out["by_hand"] = hand
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(report(label, a.name, a.mode, score))
    if hand:
        print(f"on the {hand['model']['questions']} questions a person set the answer of: model F2 {hand['model']['f2']:.3f}, rules F2 {hand['rules']['f2']:.3f}")
    print("saved", path)
    return out


if __name__ == "__main__":
    main()
