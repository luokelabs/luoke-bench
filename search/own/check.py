"""Checks the question sets against a built corpus (`python3 make_corpus.py --check`):

1. every expected file is in the corpus, and a page range or seconds range is inside the file;
2. a range made from a recording's segment still matches this build's seconds (off by more than 1 s is reported:
   another macOS may speak faster);
3. questions with `since` / `until` / `kinds` (set filter): each expected file's time and kind satisfy them;
4. the file name doesn't give the answer away: no two-character piece (or Latin word) of the question is in the
   expected file's name, except in questions that are about names (tags starting with `names`, `short-name`) or
   pieces listed in the question's `name_ok`;
5. Office files carry no title, PDFs no title.
Prints a summary per set; returns 1 if anything is wrong.
"""
import datetime as dt
import json
import math
import os
import re
import zipfile

STOP = set("的 了 是 在 我 那 这 个 张 份 段 里 有 和 跟 要 吗 呢 什么 哪 怎么 多少 时候 那个 这个 那张 那份 那段 里面 上面 写的 讲的 说的 "
           "一下 一个 时候 哪个 哪天 哪里 几点 几号 是谁 多久".split())
NAME_TAGS = ("names", "short-name")
# Words that name a kind and are also in every name macOS gives that kind (新录音 12.m4a, 新建 Microsoft Word 文档.docx):
# they say what kind the answer is, not which file.
KIND_WORDS = {"录音", "文档"}


def pieces(q):
    out = set()
    for word in re.findall(r"[A-Za-z0-9]{2,}", q):
        out.add(word.lower())
    for run in re.findall(r"[一-鿿]+", q):
        for i in range(len(run) - 1):
            out.add(run[i:i + 2])
    return {p for p in out if p not in STOP}


def office_title(path):
    try:
        with zipfile.ZipFile(path) as z:
            core = z.read("docProps/core.xml").decode("utf-8")
    except (KeyError, zipfile.BadZipFile):
        return ""
    m = re.search(r"<dc:title>(.*?)</dc:title>", core)
    return m.group(1) if m else ""


def main(out, sets_dir):
    with open(os.path.join(out, ".manifest.json"), encoding="utf-8") as f:
        man = json.load(f)
    files, segments = man["files"], man["segments"]
    bad = 0
    total = refusals = 0
    used = set()
    seen_q = {}
    for fn in sorted(os.listdir(sets_dir)):
        if not fn.endswith(".json"):
            continue
        with open(os.path.join(sets_dir, fn), encoding="utf-8") as f:
            data = json.load(f)
        assert data["base"] == "~/DigUpTestbed/own", fn
        n = len(data["queries"])
        none = sum(1 for q in data["queries"] if not q["expect"])
        total += n
        refusals += none
        problems = []
        for q in data["queries"]:
            if q["q"] in seen_q:
                problems.append(f"same question in {seen_q[q['q']]}: {q['q']}")
            seen_q[q["q"]] = fn
            for e in q["expect"]:
                path, _, rng = e.partition("@")
                used.add(path)
                info = files.get(path)
                if info is None or not os.path.exists(os.path.join(out, path)):
                    problems.append(f"missing {path} ({q['q']})")
                    continue
                if rng:
                    a, b = map(float, rng.split("-"))
                    if "pages" in info:
                        if not (1 <= a <= b <= info["pages"]):
                            problems.append(f"pages {rng} outside 1-{info['pages']}: {path}")
                    elif "seconds" in info:
                        if not (0 <= a < b <= math.ceil(info["seconds"]) + 1):
                            problems.append(f"seconds {rng} outside 0-{info['seconds']}: {path}")
                    else:
                        problems.append(f"range on a file without pages or seconds: {e}")
            for name in q.get("seg", []):
                a, b = segments[name]
                hits = [e for e in q["expect"] if "@" in e]
                if not any(abs(float(e.split("@")[1].split("-")[0]) - math.floor(a)) <= 1 and
                           abs(float(e.split("@")[1].split("-")[1]) - math.ceil(b)) <= 1 for e in hits):
                    problems.append(f"segment {name} is {a}-{b} s in this build, the set says {hits} ({q['q']})")
            if "since" in q or "until" in q or "kinds" in q:
                since = dt.date.fromisoformat(q["since"]) if "since" in q else None
                until = dt.date.fromisoformat(q["until"]) if "until" in q else None
                for e in q["expect"]:
                    path = e.split("@")[0]
                    info = files.get(path)
                    if not info:
                        continue
                    day = dt.datetime.fromisoformat(info["time"]).date()
                    if since and day < since or until and day > until:
                        problems.append(f"{path} ({day}) outside {q.get('since')}..{q.get('until')}: {q['q']}")
                    if "kinds" in q and info["kind"] not in q["kinds"]:
                        problems.append(f"{path} is {info['kind']}, not {q['kinds']}: {q['q']}")
            if q.get("empty"):
                lo = dt.date.fromisoformat(q["since"])
                hi = dt.date.fromisoformat(q["until"])
                there = [r for r, i in files.items() if i["kind"] in q["kinds"]
                         and lo <= dt.datetime.fromisoformat(i["time"]).date() <= hi]
                if there:
                    problems.append(f"said to be empty but has {there[:3]}: {q['q']}")
            tag = q.get("tag") or ""
            if not tag.startswith(NAME_TAGS):
                allowed = set(q.get("name_ok", [])) | KIND_WORDS
                for e in q["expect"]:
                    stem = os.path.splitext(os.path.basename(e.split("@")[0]))[0].lower()
                    leak = sorted(p for p in pieces(q["q"]) - allowed if p in stem)
                    if leak:
                        problems.append(f"name gives away {leak}: {q['q']} -> {os.path.basename(e)}")
        print(f"{fn:20} {n:4} questions, {none:3} without an answer, {len(problems)} problems")
        for p in problems:
            print("   ", p)
        bad += len(problems)
    for rel, info in files.items():
        full = os.path.join(out, rel)
        if rel.endswith((".docx", ".xlsx", ".pptx")) and office_title(full):
            print("   title in", rel)
            bad += 1
        if rel.endswith(".pdf"):
            with open(full, "rb") as f:
                head = f.read()
            m = re.search(rb"/Title\s*\(([^)]*)\)", head)
            if m and m.group(1).strip() and m.group(1) not in (b"untitled",):
                print("   PDF title in", rel, m.group(1)[:40])
                bad += 1
    kinds = {}
    for info in files.values():
        kinds[info["kind"]] = kinds.get(info["kind"], 0) + 1
    print(f"total {total} questions, {refusals} without an answer; {len(files)} files {kinds}; "
          f"{len(used)} files are answers")
    return 1 if bad else 0
