"""Scoring: what the model reported against what the rules found.

A finding of the rules is matched by a reported one of the same kind that names it: for the process set any one of
the processes it is about (`targets`); a finding without targets (a setting) is named by its kind alone. Reporting the
same finding twice counts once. What matches nothing is a false report.

Per question and over the set: precision, recall and F2 (recall weighs four times precision: a miss costs more than a
false report), how many high-severity findings were missed (listed on its own), severity (exact 1, one level off 0.5)
and verdict over the matched ones. A question whose answer could not be read counts as nothing reported.
"""
from __future__ import annotations

LEVEL = {"low": 0, "medium": 1, "high": 2}


def f_beta(precision: float, recall: float, beta: float = 2.0) -> float:
    if precision <= 0 or recall <= 0:
        return 0.0
    b = beta * beta
    return (1 + b) * precision * recall / (b * precision + recall)


def rates(tp: int, fp: int, fn: int) -> dict:
    """Nothing to find and nothing reported is a perfect answer."""
    if tp == fp == fn == 0:
        return {"precision": 1.0, "recall": 1.0, "f2": 1.0}
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 1.0
    if tp + fn == 0:   # nothing to find, something reported
        return {"precision": 0.0, "recall": 1.0, "f2": 0.0}
    return {"precision": round(precision, 4), "recall": round(recall, 4), "f2": round(f_beta(precision, recall), 4)}


def judge(answers: list, reported: list | None) -> dict:
    """One question. answers: [{"kind","severity","verdict","targets"}]; reported: the model's findings, None when its
    answer could not be read."""
    failed = reported is None
    matched: dict = {}      # index of the answer -> the reported finding that matched it first
    false, loose = [], 0
    for r in reported or []:
        if not isinstance(r, dict):
            false.append({"kind": None, "target": None})
            continue
        kind, target = r.get("kind"), str(r.get("target", "")).strip()
        fits = [i for i, a in enumerate(answers) if a["kind"] == kind and (not a["targets"] or target in a["targets"])]
        if not fits:
            false.append({"kind": kind, "target": target})
            # the right process under another name: not a match, counted to tell "saw it" from "saw nothing"
            if any(a["targets"] and target in a["targets"] for a in answers):
                loose += 1
            continue
        free = [i for i in fits if i not in matched]
        if free:
            matched[free[0]] = r
    severity = verdict = 0.0
    for i, r in matched.items():
        a = answers[i]
        if r.get("severity") in LEVEL and a["severity"] in LEVEL:
            off = abs(LEVEL[r["severity"]] - LEVEL[a["severity"]])
            severity += 1.0 if off == 0 else 0.5 if off == 1 else 0.0
        verdict += 1.0 if r.get("verdict") == a["verdict"] else 0.0
    missed = [a for i, a in enumerate(answers) if i not in matched]
    tp, fp, fn = len(matched), len(false), len(missed)
    return dict(rates(tp, fp, fn), tp=tp, fp=fp, fn=fn, failed=failed, exact=not failed and fp == 0 and fn == 0,
                severity=severity, verdict=verdict, high=sum(1 for a in answers if a["severity"] == "high"),
                high_missed=sum(1 for a in missed if a["severity"] == "high"), right_process_other_kind=loose,
                missed=[a["kind"] for a in missed], false=[f["kind"] for f in false])


def total(items: list, verdicts: list, key: str = "answer") -> dict:
    """The set's score from each question's verdict."""
    tp, fp, fn = (sum(v[k] for v in verdicts) for k in ("tp", "fp", "fn"))
    n = len(verdicts)
    kinds: dict = {}
    for item, v in zip(items, verdicts):
        for a in item[key]:
            kinds.setdefault(a["kind"], {"answers": 0, "missed": 0, "false": 0})["answers"] += 1
        for k in v["missed"]:
            kinds.setdefault(k, {"answers": 0, "missed": 0, "false": 0})["missed"] += 1
        for k in v["false"]:
            kinds.setdefault(str(k), {"answers": 0, "missed": 0, "false": 0})["false"] += 1
    clean = [v for item, v in zip(items, verdicts) if not item[key]]
    return dict(rates(tp, fp, fn), questions=n, tp=tp, fp=fp, fn=fn,
                mean_precision=round(sum(v["precision"] for v in verdicts) / n, 4) if n else 0.0,
                mean_recall=round(sum(v["recall"] for v in verdicts) / n, 4) if n else 0.0,
                mean_f2=round(sum(v["f2"] for v in verdicts) / n, 4) if n else 0.0,
                exact=sum(1 for v in verdicts if v["exact"]), failed=sum(1 for v in verdicts if v["failed"]),
                high=sum(v["high"] for v in verdicts), high_missed=sum(v["high_missed"] for v in verdicts),
                severity=round(sum(v["severity"] for v in verdicts) / tp, 4) if tp else 0.0,
                verdict=round(sum(v["verdict"] for v in verdicts) / tp, 4) if tp else 0.0,
                nothing_to_report=len(clean), nothing_to_report_false_alarm=sum(1 for v in clean if v["fp"]),
                right_process_other_kind=sum(v["right_process_other_kind"] for v in verdicts),
                kinds={k: kinds[k] for k in sorted(kinds)})


def as_reported(answers: list) -> list:
    """The rules' answer as if it had been reported (to score the rules against answers set by a person)."""
    return [{"kind": a["kind"], "target": a["targets"][0] if a["targets"] else "", "severity": a["severity"], "verdict": a["verdict"]}
            for a in answers]


def by_hand(items: list, reported: list) -> dict | None:
    """The second score: on the questions a person set the answer of (`human`), how many the model gets and how many
    the rules get. None when no question has one yet."""
    chosen = [(item, r) for item, r in zip(items, reported) if "human" in item]
    if not chosen:
        return None
    theirs = [item for item, _ in chosen]
    return {"model": total(theirs, [judge(item["human"], r) for item, r in chosen], key="human"),
            "rules": total(theirs, [judge(item["human"], as_reported(item["answer"])) for item in theirs], key="human")}
