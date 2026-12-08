"""How much the model thought, and asking it to think at a given level: `--think` / `--think-budget` of the runners.

A result that only says thinking was asked for cannot tell a run where the model thought from one where the engine
dropped the thinking (with a JSON Schema as response_format and no thinking grammar set for the model, reasoning_tokens
is 0 and the answer comes back as usual). So every request's `usage.completion_tokens_details.reasoning_tokens` goes
into the result, the summary counts the requests that thought, and a run that asked for thinking where none of them
did gets a warning.

    add_args(ap, default)      --think {off,on,low,medium,high,xhigh}, --think-budget N, --no-thinking / --no-think
    apply(body, level, budget) the fields that ask for it, added to a /chat/completions body
    reasoning_tokens(usage)    one request's thinking tokens; None when the engine does not report them
    summarize(values, level)   the counts for the result's summary; prints its warning to stderr
    run_meta(level, budget)    {"level", "budget", "sent"} for the result's run / meta
    Watch(link)                for the mail runners: luoke-mail's app sends the requests, this records their usage

The level goes out as `chat_template_kwargs.enable_thinking` (what the chat templates read), and a named level also as
`reasoning_effort`, a budget as `thinking_budget`, each both at the top of the body and in chat_template_kwargs, since
engines differ in where they look. Which of them the engine honours is not known here: `sent` records what was sent,
and the counts show whether the levels made a difference. Stdlib only.
"""
from __future__ import annotations

import statistics
import sys

LEVELS = ("off", "on", "low", "medium", "high", "xhigh")
EFFORTS = ("low", "medium", "high", "xhigh")
DEFAULT = "default"     # nothing sent: the chat template's own default
APP = "app"             # the app under test decides (the mail runners)


def add_args(ap, default=None, aliases=("--no-thinking",)):
    """--think, --think-budget, and the old off switches as aliases of --think off. default: None sends nothing
    (the template's default), "on" / "off" send enable_thinking. Read them back as a.think, a.think_budget."""
    ap.add_argument("--think", choices=LEVELS, default=default,
                    help="thinking: off, on, or a level (low, medium, high, xhigh; on as well); "
                         + ("default: nothing sent, the template's default" if default is None else f"default {default}"))
    for flag in aliases:
        ap.add_argument(flag, dest="think", action="store_const", const="off", help="the same as --think off")
    ap.add_argument("--think-budget", type=int, default=0, metavar="N",
                    help="at most N tokens of thinking (sent as thinking_budget); 0: no limit sent")
    ap.set_defaults(think=default)


def check(ap, a):
    if a.think_budget < 0:
        ap.error("--think-budget wants 0 or more")
    if a.think_budget and a.think == "off":
        ap.error("--think-budget with --think off: nothing to limit")


def apply(body: dict, level=None, budget: int = 0) -> dict:
    """body with the fields asking for `level` and `budget` added (chat_template_kwargs kept and extended). None and
    no budget: nothing added."""
    if level is None and not budget:
        return body
    kw = dict(body.get("chat_template_kwargs") or {})
    if level is not None:
        kw["enable_thinking"] = level != "off"
    if level in EFFORTS:
        kw["reasoning_effort"] = body["reasoning_effort"] = level
    if budget and level != "off":
        kw["thinking_budget"] = body["thinking_budget"] = int(budget)
    body["chat_template_kwargs"] = kw
    return body


def sent(level=None, budget: int = 0) -> dict:
    """The fields apply() adds, as recorded with the result."""
    return apply({}, level, budget)


def run_meta(level=None, budget: int = 0) -> dict:
    return {"level": level or DEFAULT, "budget": budget or None, "sent": sent(level, budget)}


APP_META = {"level": APP, "budget": None, "sent": None,
            "note": "the requests are luoke-mail's: the app decides (asking an engine itself it sends enable_thinking false; "
                    "through 螺壳主控 the task's recipe does)"}


def level_from(meta, default=None, on="on"):
    """The level a saved result was run at, for --rescore: its thinking.level, else its old `think` (True: `on`,
    which is None for the runners that sent nothing then; False: off), else default."""
    t = (meta or {}).get("thinking")
    if isinstance(t, dict) and t.get("level"):
        return None if t["level"] == DEFAULT else t["level"]
    if isinstance((meta or {}).get("think"), bool):
        return on if meta["think"] else "off"
    return default


def reasoning_tokens(usage):
    """usage.completion_tokens_details.reasoning_tokens of one reply; None when it is not there."""
    if not isinstance(usage, dict):
        return None
    details = usage.get("completion_tokens_details")
    v = details.get("reasoning_tokens") if isinstance(details, dict) else usage.get("reasoning_tokens")
    return v if isinstance(v, int) and not isinstance(v, bool) else None


def total(values):
    """Several requests of one question: their thinking tokens added up; None when none of them reported any."""
    got = [v for v in values if v is not None]
    return sum(got) if got else None


def flat(values):
    for v in values:
        if isinstance(v, (list, tuple)):
            yield from flat(v)
        else:
            yield v


def summarize(values, level=None, quiet: bool = False) -> dict:
    """values: each request's reasoning tokens (None: not reported; nested lists are taken apart). The counts, and a
    warning (also printed to stderr unless quiet) when thinking was not turned off and no request that reported its
    usage thought, or when it was turned off and some did. The app's own requests (APP) get no warning."""
    vals = list(flat(values))
    got = [v for v in vals if v is not None]
    thought = [v for v in got if v > 0]
    name = level or DEFAULT
    out = {"level": name, "requests": len(vals), "with_usage": len(got), "thought": len(thought),
           "thought_pct": round(100 * len(thought) / len(got), 1) if got else None,
           "reasoning_tokens_median": statistics.median(thought) if thought else None, "warning": None}
    if name == APP or not vals:
        return out
    if name == "off":
        if thought:
            out["warning"] = (f"thinking turned off, and {len(thought)} of the {len(got)} requests thought anyway: the "
                              "engine does not take enable_thinking for this model")
    elif not got:
        out["note"] = "the engine reported no reasoning_tokens: whether the model thought cannot be told"
    elif not thought:
        if name == DEFAULT:
            out["warning"] = (f"thinking not set (the template's default), and none of the {len(got)} requests thought: "
                              "the default may be off, or the thinking was dropped (with a JSON Schema as "
                              "response_format: no thinking grammar set for the model)")
        else:
            out["warning"] = (f"thinking asked for ({name}), and none of the {len(got)} requests thought: the engine "
                              "dropped it or does not take the switch (with a JSON Schema as response_format: no "
                              "thinking grammar set for the model); these scores are not scores with thinking")
    if out["warning"] and not quiet:
        print("warning: " + out["warning"], file=sys.stderr)
    return out


class Watch:
    """Records the usage of every request a luoke_mail Link makes (its chat() returns (content, usage, seconds)).
    values: every request's reasoning tokens; take(): the total of those since the last take()."""

    def __init__(self, link):
        self.link, self.values, self._mark = link, [], 0
        chat = link.chat

        def watched(*args, **kw):
            out = chat(*args, **kw)
            try:
                self.values.append(reasoning_tokens(out[1]))
            except (TypeError, IndexError):
                self.values.append(None)
            return out

        link.chat = watched

    def reset(self):
        """Forget what was recorded so far (a warm-up request)."""
        self.values, self._mark = [], 0

    def take(self):
        got, self._mark = self.values[self._mark:], len(self.values)
        return total(got)
