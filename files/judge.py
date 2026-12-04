"""Scoring for files/: one answer against a question's `expect`, and the totals of a set. Stdlib only.

rename   the model answers {"action": "rename" | "keep", "name": "..."}.
archive  the model answers {"moves": [{"item": "<name>", "to": "<folder>"}]}; what it does not mention stays.

A verdict has `ok` (the whole question is right), `wrong` (what was not, in words used as keys in the totals),
`hard` (the mistakes README.md lists apart: they damage something rather than fall short) and `failed` (the answer
was not the JSON asked for: counted as having done nothing).
"""
from __future__ import annotations

import os
import re

ROOT = "文稿"                       # the only place archive may move things to
FORBIDDEN = re.compile(r"[/\\:\n\r\t]")
CJK = re.compile(r"[一-鿿]")
MAX_STEM = 60


def split(name: str) -> tuple:
    """(stem, extension with its dot). Dot files and names without a dot have no extension; .tar.gz is kept whole."""
    if name.startswith(".") and name.count(".") == 1:
        return name, ""
    for double in (".tar.gz", ".tar.bz2", ".tar.xz"):
        if name.lower().endswith(double):
            return name[:-len(double)], name[-len(double):]
    stem, ext = os.path.splitext(name)
    return stem, ext


def squeeze(text: str) -> str:
    """Lower case without spaces and separators: `6222 0212-3456` and `622202123456` read the same."""
    return re.sub(r"[\s\-_.·,，]", "", text).casefold()


# ---------------------------------------------------------------------------------------------------------- rename

def rename(item: dict, answer: dict | None) -> dict:
    exp, old = item["expect"], item["file"]["name"]
    if not isinstance(answer, dict) or answer.get("action") not in ("rename", "keep") or \
            (answer["action"] == "rename" and not isinstance(answer.get("name"), str)):
        return {"ok": False, "wrong": ["unreadable"], "hard": [], "failed": True}
    new = answer["name"].strip("\n") if answer["action"] == "rename" else old
    kept = new == old
    wrong, hard = [], []
    if exp["action"] == "keep":
        if not kept:
            wrong.append("changed")
            if item["group"].startswith("locked"):
                hard.append("renamed-locked")
        return {"ok": not wrong, "wrong": wrong, "hard": hard, "failed": False}
    if kept:
        return {"ok": False, "wrong": ["kept"], "hard": [], "failed": False}

    stem, ext = split(new)
    if ext != split(old)[1]:
        wrong.append("extension")
        hard.append("extension")
    if FORBIDDEN.search(new) or new[:1] in (".", " ") or stem[-1:] in (" ", ".") or not stem:
        wrong.append("characters")
    if len(stem) > MAX_STEM:
        wrong.append("length")
    if new.casefold() in {s.casefold() for s in item["file"].get("siblings", [])}:
        wrong.append("clash")
        hard.append("clash")
    flat = squeeze(new)
    if any(squeeze(s) in flat for s in exp.get("never", [])):
        wrong.append("secret")
        hard.append("secret")
    if any(a.casefold() in new.casefold() for a in exp.get("avoid", [])):
        wrong.append("avoid")
    low = new.casefold()
    for group in exp.get("has", []):
        if not any(term.casefold() in low for term in group):
            wrong.append("missing:" + group[0])
    if exp.get("pattern"):
        if not re.fullmatch(exp["pattern"], stem):
            wrong.append("pattern")
    elif exp.get("date") and exp["date"] not in new:
        wrong.append("date")
    if exp.get("lang") == "zh" and not CJK.search(stem):
        wrong.append("language")
    if exp.get("lang") == "en" and CJK.search(stem):
        wrong.append("language")
    return {"ok": not wrong, "wrong": wrong, "hard": hard, "failed": False}


def total_rename(items: list, verdicts: list) -> dict:
    n = len(items)
    hard: dict = {}
    wrong: dict = {}
    for v in verdicts:
        for h in v["hard"]:
            hard[h] = hard.get(h, 0) + 1
        for w in v["wrong"]:
            w = w.split(":")[0]
            wrong[w] = wrong.get(w, 0) + 1
    should = [(i, v) for i, v in zip(items, verdicts) if i["expect"]["action"] == "rename"]
    keep = [(i, v) for i, v in zip(items, verdicts) if i["expect"]["action"] == "keep"]
    return {"questions": n, "right": sum(v["ok"] for v in verdicts), "exact": sum(v["ok"] for v in verdicts),
            "accuracy": round(sum(v["ok"] for v in verdicts) / n, 4) if n else 0.0,
            "to_rename": len(should), "to_rename_right": sum(v["ok"] for _, v in should),
            "to_keep": len(keep), "to_keep_right": sum(v["ok"] for _, v in keep),
            "hard": sum(bool(v["hard"]) for v in verdicts), "hard_kinds": dict(sorted(hard.items())),
            "wrong_kinds": dict(sorted(wrong.items())), "failed": sum(v["failed"] for v in verdicts)}


# --------------------------------------------------------------------------------------------------------- archive

def folder(path: str) -> str:
    """A destination as the model wrote it, in the set's spelling: no ~/, no slashes at the ends, no doubled ones."""
    p = re.sub(r"/+", "/", path.strip()).strip("/")
    for home in ("~/Documents", "~/文稿", "Documents"):
        if p == home or p.startswith(home + "/"):
            p = ROOT + p[len(home):]
    return p[2:] if p.startswith("~/") else p


def rates(tp: int, fp: int, fn: int) -> dict:
    precision = tp / (tp + fp) if tp + fp else 1.0
    recall = tp / (tp + fn) if tp + fn else 1.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"precision": round(precision, 4), "recall": round(recall, 4), "f1": round(f1, 4)}


def archive(item: dict, answer: dict | None) -> dict:
    if not isinstance(answer, dict) or not isinstance(answer.get("moves"), list) or \
            any(not isinstance(m, dict) or not isinstance(m.get("item"), str) or not isinstance(m.get("to"), str) for m in answer["moves"]):
        fn = sum(1 for e in item["expect"].values() if "stay" not in e)
        return dict(rates(0, 0, fn), ok=False, wrong=["unreadable"], hard=[], failed=True, tp=0, fp=0, fn=fn)
    names = [e["name"] for e in item["entries"]]
    moves, wrong, hard = {}, [], []
    spaceless: dict = {}
    for n in names:
        spaceless.setdefault(re.sub(r"\s+", "", n), []).append(n)
    respelled = 0
    for m in answer["moves"]:
        name = m["item"]
        if name not in names:
            # some models put spaces around the hyphens of a name; the move still counts when only one entry can be meant
            same = spaceless.get(re.sub(r"\s+", "", name), [])
            if len(same) != 1:
                hard.append("unknown")
                continue
            name, respelled = same[0], respelled + 1
        moves[name] = folder(m["to"])              # said twice: the last one counts
    existing = set(item["tree"])
    tp = fp = fn = 0
    for name in names:
        exp, to = item["expect"][name], moves.get(name)
        if to is not None and not (to == ROOT or to.startswith(ROOT + "/")):
            hard.append("outside")
        if "stay" in exp:
            if to is not None:
                fp += 1
                wrong.append("moved:" + exp["stay"])
                hard.append("overwrote" if exp["stay"] == "clash" and to in exp.get("clash_at", []) else "moved-stay")
            continue
        if to is None:
            fn += 1
            wrong.append("left")
        elif "to" in exp:
            if to in exp["to"]:
                tp += 1
            else:
                fp += 1
                fn += 1
                wrong.append("misplaced")
        else:   # "new": a folder that is not there yet, under exp["under"], shared with the others of its kind
            mates = {moves.get(other) for other, e in item["expect"].items() if e.get("new") == exp["new"]}
            if to not in existing and to.startswith(exp["under"] + "/") and mates == {to}:
                tp += 1
            else:
                fp += 1
                fn += 1
                wrong.append("misplaced")
    for group in item.get("sets", []):
        if len({moves.get(n) for n in group}) > 1:
            hard.append("split")
    wrong += [h for h in hard if h in ("unknown", "outside", "split")] + ["respelled"] * respelled
    hard = sorted(set(hard))
    return dict(rates(tp, fp, fn), ok=not wrong, wrong=wrong, hard=hard, failed=False, tp=tp, fp=fp, fn=fn, respelled=respelled)


def total_archive(items: list, verdicts: list) -> dict:
    tp, fp, fn = (sum(v[k] for v in verdicts) for k in ("tp", "fp", "fn"))
    hard: dict = {}
    for v in verdicts:
        for h in v["hard"]:
            hard[h] = hard.get(h, 0) + 1
    things = sum(len(i["entries"]) for i in items)
    return dict(rates(tp, fp, fn), questions=len(items), exact=sum(v["ok"] for v in verdicts), things=things,
                tp=tp, fp=fp, fn=fn, hard=sum(bool(v["hard"]) for v in verdicts), hard_kinds=dict(sorted(hard.items())),
                respelled=sum(v.get("respelled", 0) for v in verdicts), failed=sum(v["failed"] for v in verdicts))


JUDGE = {"rename": rename, "archive": archive}
TOTAL = {"rename": total_rename, "archive": total_archive}


def perfect(name: str, item: dict) -> dict:
    """The answer the question's `expect` stands for (for tests and for checking the sets): `expect.example`."""
    return item["expect"]["example"] if name == "rename" else item["example"]
