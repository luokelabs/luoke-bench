"""VCSum (github.com/hahahawu/VCSum, MIT; Wu et al., Findings of ACL 2023): the 26 meetings of long_test and 4
single-speaker talks of long_train (EXTRA), with the real people and organisations swapped for made-up ones.

    python3 -I meeting/summary/vcsum.py get                  # download the two files at the pinned commit into the cache
    python3 -I meeting/summary/vcsum.py dump DIR [--numbered] # write <id>.txt transcripts (names swapped) for reading
    python3 -I meeting/summary/vcsum.py check                # every swap applies; no listed real name is left

VCSum's transcripts are of public forums and round tables (Bilibili videos), already machine-transcribed by the
authors. The speakers are real public guests and hosts, so names.json lists, per meeting, each real name of a person,
company, school, media outlet or event as it is written in the transcript (ASR variants included) and the made-up name
it becomes; "*" holds swaps for every meeting. Then vcsum_fixes.json, found by review, replaces strings of the swapped text (leftover names, swaps that hit an
ordinary word). The swap is one pass of string replacement (longest first at each place; a swap's output is never swapped again),
applied to the
transcript and to VCSum's own summary (our A reference for these meetings). The original stays in the cache
(<cache>/meeting/vcsum/); run_summary.py builds the input with transcript(id).

    python3 -I meeting/summary/vcsum.py freeze               # write sets/vcsum_swapped.jsonl (names already swapped)

Without names.json (a copy that has only sets/vcsum_swapped.jsonl), transcript() and summary() read the swapped file
and need no download. Re-run freeze after changing names.json or vcsum_fixes.json. The public copy has
vcsum_swapped.jsonl but not names.json or vcsum_fixes.json, which hold the real names.

Turn numbers ([#12]) are VCSum's utterance index from 0; the facts' `where` of these meetings uses them.
"""
import argparse
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.abspath(os.path.expanduser(os.environ.get("LUOKE_BENCH_CACHE") or "~/.cache/luoke-bench"))
DIR = os.path.join(CACHE, "meeting", "vcsum")
COMMIT = "8e51d72e4e6f3af4074fd5b260b6f6d2e75e86c7"
FILES = {"long_test.txt": 20593, "long_train.txt": 148347, "overall_context.txt": 10598249}
# Single-speaker talks (a lecture, a market commentary) taken from VCSum's train split to have more of them: the test
# split has only three (31, 165, 191). We only evaluate, so a train meeting is as good a question as a test one.
EXTRA = ["5", "149", "183", "238"]
NAMES = os.path.join(HERE, "sets", "vcsum_names.json")
FIXES = os.path.join(HERE, "sets", "vcsum_fixes.json")   # after the swap: [swapped text, fixed text], in order
SWAPPED = os.path.join(HERE, "sets", "vcsum_swapped.jsonl")   # what `freeze` writes: transcripts with the names swapped


def get():
    os.makedirs(DIR, exist_ok=True)
    for name, size in FILES.items():
        dst = os.path.join(DIR, name)
        if os.path.exists(dst) and os.path.getsize(dst) == size:
            continue
        url = f"https://raw.githubusercontent.com/hahahawu/VCSum/{COMMIT}/vcsum_data/{name}"
        subprocess.run(["curl", "-sSfL", "-o", dst + ".part", url], check=True)
        if os.path.getsize(dst + ".part") != size:
            sys.exit(f"{name}: unexpected size")
        os.replace(dst + ".part", dst)
    print(f"VCSum {COMMIT[:7]} -> {DIR}")


_cache = {}


def _load():
    if not _cache and not os.path.exists(NAMES) and os.path.exists(SWAPPED):   # no name list: read the swapped copy
        test = {r["id"]: r for r in map(json.loads, open(SWAPPED, encoding="utf-8"))}
        _cache.update(test=test, names={}, fixes={}, frozen=True)
    if not _cache:
        path = os.path.join(DIR, "long_test.txt")
        if not os.path.exists(path):
            raise SystemExit("VCSum not downloaded: python3 -I meeting/summary/vcsum.py get")
        test = {r["id"]: r for r in map(json.loads, open(path, encoding="utf-8"))}
        for r in map(json.loads, open(os.path.join(DIR, "long_train.txt"), encoding="utf-8")):
            if r["id"] in EXTRA:
                test[r["id"]] = r
        for line in open(os.path.join(DIR, "overall_context.txt"), encoding="utf-8"):
            r = json.loads(line)
            if r["id"] in test:
                test[r["id"]].update(context=r["context"], speaker=r["speaker"])
        names = json.load(open(NAMES, encoding="utf-8")) if os.path.exists(NAMES) else {}
        fixes = json.load(open(FIXES, encoding="utf-8")) if os.path.exists(FIXES) else {}
        _cache.update(test=test, names=names, fixes=fixes)
    return _cache


def swaps(mid):
    names = _load()["names"]
    pairs = list(names.get("*", [])) + list(names.get(mid, []))
    return sorted(pairs, key=lambda p: -len(p[0]))


def swap(text, mid):
    """One pass, longest first at each place: what a swap writes is never swapped again."""
    pairs = dict(swaps(mid))
    if not pairs:
        return text
    pattern = re.compile("|".join(re.escape(r) for r in sorted(pairs, key=len, reverse=True)))
    text = pattern.sub(lambda m: pairs[m.group(0)], text)
    for old, new in _load()["fixes"].get(mid, []):   # second pass, found by review: leftovers, swaps that misfired
        text = text.replace(old, new)
    return text


def ids():
    return sorted(_load()["test"], key=int)


def transcript(mid, numbered=False):
    r = _load()["test"][mid]
    if _load().get("frozen"):
        return "".join(("[#%d] " % i if numbered else "") + line + "\n" for i, line in enumerate(r["lines"]))
    order, lines = {}, []
    for i, (turn, spk) in enumerate(zip(r["context"], r["speaker"])):
        who = "说话人%d" % order.setdefault(spk, len(order) + 1)
        lines.append(("[#%d] " % i if numbered else "") + who + "：" + "".join(turn))
    return swap("\n".join(lines) + "\n", mid)


def summary(mid):
    r = _load()["test"][mid]
    return r["summary"] if _load().get("frozen") else swap(r["summary"], mid)


def freeze():
    """Write the swapped transcripts and summaries to SWAPPED, for the public copy, which has no names.json."""
    with open(SWAPPED, "w", encoding="utf-8") as fh:
        for mid in ids():
            lines = transcript(mid).rstrip("\n").split("\n")
            assert "".join("[#%d] " % i + l + "\n" for i, l in enumerate(lines)) == transcript(mid, True), mid
            fh.write(json.dumps({"id": mid, "lines": lines, "summary": summary(mid)}, ensure_ascii=False) + "\n")
    print(f"{len(ids())} meetings -> {SWAPPED}")


def check():
    data = _load()
    bad = 0
    for mid in ids():
        raw = "\n".join("".join(t) for t in data["test"][mid]["context"]) + data["test"][mid]["summary"]
        out = transcript(mid) + summary(mid)
        fakes = "".join(f for _, f in swaps(mid)) + "".join(new for _, new in data["fixes"].get(mid, []))
        for real, fake in swaps(mid):
            if real in out and real not in fakes:
                print(f"{mid}: {real!r} still there (inside a longer swap's result?)")
                bad += 1
        unused = [real for real, _ in data["names"].get(mid, []) if real not in raw]
        saved = data["fixes"].pop(mid, [])
        plain = transcript(mid) + summary(mid)
        data["fixes"][mid] = saved
        unused += [f"fix {old!r}" for old, _ in saved if old not in plain]
        if unused:
            print(f"{mid}: not in the transcript: {unused}")
            bad += 1
    print(f"{len(ids())} meetings, {sum(len(v) for v in data['names'].values())} swaps, {bad} problems")
    sys.exit(1 if bad else 0)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("get")
    d = sub.add_parser("dump")
    d.add_argument("dir")
    d.add_argument("--numbered", action="store_true")
    d.add_argument("--raw", action="store_true", help="without the swaps")
    sub.add_parser("check")
    sub.add_parser("freeze")
    a = ap.parse_args()
    if a.cmd == "get":
        get()
    elif a.cmd == "check":
        check()
    elif a.cmd == "freeze":
        freeze()
    else:
        os.makedirs(a.dir, exist_ok=True)
        if a.raw:
            _load()["names"].clear()
        for mid in ids():
            with open(os.path.join(a.dir, f"vcsum_{mid}.txt"), "w", encoding="utf-8") as fh:
                fh.write(transcript(mid, a.numbered))
            with open(os.path.join(a.dir, f"vcsum_{mid}.summary.txt"), "w", encoding="utf-8") as fh:
                fh.write(summary(mid) + "\n")
        print(f"{len(ids())} meetings -> {a.dir}")


if __name__ == "__main__":
    main()
