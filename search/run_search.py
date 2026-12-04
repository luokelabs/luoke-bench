"""Runs the public search benchmark against a luoke-search checkout and saves the scores.

    python3 search/run_search.py --check                       # questions and files only: no index, no model
    LUOKE_HUB_SOCKET=<a lab hub's socket> python3 search/run_search.py --label 32-lab [--block t2-zh] [--tier 32]

For each block: builds an index of that block's corpus in a data directory of its own (never the real
~/.luoke-search), runs `luoke-search eval` (first place, top 5, top 10, MRR) and `eval --refusal` with the block's
questions without an answer, and asks every question once more with `luoke-search search --json` for the ranked list
the graded scores need (nDCG@10, Recall@10 from sets/<block>.qrels.tsv). Results go to search/results/<label>/.

Where things are (environment):
  LUOKE_SEARCH             the luoke-search checkout (default ../luoke-search next to this repository)
  LUOKE_SEARCH_BIN         its command line (default <checkout>/.build/release/luoke-search, else .build/debug/…;
                           build it with `swift build` there)
  LUOKE_BENCH_CACHE        the corpora (get_corpus.py; default ~/.cache/luoke-bench/search)
  LUOKE_BENCH_SEARCH_DATA  where the benchmark's own data directories go (default ~/.cache/luoke-bench/search-data;
                           one per label and block: <here>/<label>/<block>)
  LUOKE_HUB_SOCKET         luoke-core to ask for vectors (a lab hub). Without it luoke-search searches by words only;
                           the installed luoke-core's socket is refused unless --allow-installed-hub.

own (search/own/, our own 510 questions on a made-up Mac home folder) is the seventh block: one index, its eight
sets scored apart. Its questions with kinds / since / until (sets/filter.json) are asked with `search --kind …
--since <day>T00:00:00+08:00 --until <day>T23:59:59+08:00` and scored here, since `eval` passes no filters; the days
were turned from "上个月" etc. by the question's author against its `now` (2026-11-10), which luoke-search has no
option for and doesn't need (it ranks nothing by age).

Only meaningful on a luoke-core tier that embeds pictures and sound (32, 128): xm3600-zh, and own's same-topic and
media (and the photo, recording and video questions in own's filter).
Standard library only (Python 3.9+).
"""
import argparse
import datetime
import json
import math
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
BLOCKS = {
    "xm3600-zh": {"lang": "zh", "kind": "image", "note": "images: only meaningful on the 32 and 128 tiers"},
    "mvision-zh": {"lang": "zh", "kind": "screenshot+pdf ocr", "note": ""},
    "vidore-en": {"lang": "en", "kind": "pdf", "note": ""},
    "t2-zh": {"lang": "zh", "kind": "passage", "note": ""},
    "miracl-zh": {"lang": "zh", "kind": "passage (wikipedia)", "note": ""},
    "miracl-en": {"lang": "en", "kind": "passage (wikipedia)", "note": ""},
    "own": {"lang": "zh", "kind": "personal Mac files (own/)",
            "note": "same-topic and media: pictures, recordings and video only mean something on the 32 and 128 tiers"},
}
# own/ (search/own/README.md): eight sets on one corpus, reported apart.
OWN_SETS = ["names", "screenshots", "pdf", "office", "same-topic", "filter", "media", "short"]
OWN_NOTES = {"same-topic": "pictures and recordings: 32 and 128 tiers", "media": "recordings and video: 32 and 128 tiers"}
OWN_NO_ANSWER_TAGS = {"none-near", "none-far", "none-filter"}
# luoke-search's starting refusal rule (evals/README.md, 2026-10-21): the line of `eval --refusal` reported first.
REFUSAL_RULE = "cosine ≥ text 0.7 / image 0.66 / audio 0.7 or every word"


def say(*parts):
    print(*parts, flush=True)


def real(path):
    return os.path.realpath(os.path.abspath(os.path.expanduser(path)))


def inside(path, folder):
    path, folder = real(path), real(folder)
    return path == folder or path.startswith(folder.rstrip("/") + "/")


# ----------------------------------------------------------------------------------------------------------- places

def checkout():
    return real(os.environ.get("LUOKE_SEARCH") or os.path.join(HERE, "..", "..", "luoke-search"))


def binary(root):
    if os.environ.get("LUOKE_SEARCH_BIN"):
        return real(os.environ["LUOKE_SEARCH_BIN"])
    for build in ("release", "debug"):
        candidate = os.path.join(root, ".build", build, "luoke-search")
        if os.path.exists(candidate):
            return candidate
    return None


def corpus_root():
    return real(os.environ.get("LUOKE_BENCH_CACHE") or "~/.cache/luoke-bench/search")


def data_root():
    return real(os.environ.get("LUOKE_BENCH_SEARCH_DATA") or "~/.cache/luoke-bench/search-data")


INSTALLED_HUB = "~/Library/Application Support/luoke-core/run/hub.sock"


def unsafe_data_directory(folder, corpus):
    """Why `folder` may not be a benchmark data directory, or None. The benchmark never touches the user's own index:
    not ~/.luoke-search (luoke-search's real one), not the one $LUOKE_SEARCH_HOME names, and not the corpus."""
    forbidden = [real("~/.luoke-search")]
    if os.environ.get("LUOKE_SEARCH_HOME"):
        forbidden.append(real(os.environ["LUOKE_SEARCH_HOME"]))
    for other in forbidden:
        if inside(folder, other) or inside(other, folder):
            return f"{folder} is or holds the user's own luoke-search data directory ({other})"
    if inside(folder, corpus) or inside(corpus, folder):
        return f"{folder} overlaps the corpus folder {corpus}"
    if real(folder) in (real("~"), "/"):
        return "the home folder itself"
    return None


def child_environment(data_directory):
    """The environment luoke-search runs in: its data directory named twice (--index and LUOKE_SEARCH_HOME), nothing
    that could move it elsewhere (CFFIXED_USER_HOME moves the home folder) and no testbed of the user's."""
    env = dict(os.environ)
    for name in ("CFFIXED_USER_HOME", "LUOKE_SEARCH_TESTBED", "LUOKE_SEARCH_PHOTOS", "LUOKE_SEARCH_OPENER"):
        env.pop(name, None)
    env["LUOKE_SEARCH_HOME"] = data_directory
    return env


# ------------------------------------------------------------------------------------------------------- the sets

def load_set(block, suffix=""):
    with open(os.path.join(HERE, "sets", f"{block}{suffix}.json"), encoding="utf-8") as handle:
        return json.load(handle)


def load_qrels(block):
    qrels = {}
    with open(os.path.join(HERE, "sets", f"{block}.qrels.tsv"), encoding="utf-8") as handle:
        next(handle)
        for line in handle:
            qid, document, grade = line.rstrip("\n").split("\t")
            qrels.setdefault(qid, {})[document] = int(grade)
    return qrels


def load_own(name):
    with open(os.path.join(HERE, "own", "sets", f"{name}.json"), encoding="utf-8") as handle:
        return json.load(handle)


def check_own(corpus, problems, lines):
    """own/: the eight sets, the corpus and its .manifest.json (kinds, times, pages, seconds) agree."""
    root = os.path.join(corpus, "own")
    manifest = {}
    try:
        with open(os.path.join(root, ".manifest.json"), encoding="utf-8") as handle:
            manifest = json.load(handle).get("files", {})
    except OSError:
        problems.append(f"own: no corpus at {root} (python3 search/get_corpus.py --block own)")
    except ValueError as error:
        problems.append(f"own: .manifest.json unreadable: {error}")
    on_disk = set()
    for folder, _, files in os.walk(root):
        for name in files:
            relative = os.path.relpath(os.path.join(folder, name), root)
            if relative != ".manifest.json":
                on_disk.add(relative)
    if manifest and set(manifest) != on_disk:
        problems.append(f"own: manifest lists {len(manifest)} files, {len(on_disk)} on disk")
    total = without = filtered = 0
    seen = set()
    for name in OWN_SETS:
        try:
            data = load_own(name)
        except (OSError, ValueError) as error:
            problems.append(f"own: can't read sets/{name}.json: {error}")
            continue
        if data.get("base") != "~/DigUpTestbed/own":
            problems.append(f"own/{name}: base is {data.get('base')!r}")
        for number, query in enumerate(data["queries"], 1):
            label = f"own/{name} #{number}"
            total += 1
            if (name, query["q"], tuple(query.get("kinds") or ()), query.get("since")) in seen:
                problems.append(f"{label}: asked twice")
            seen.add((name, query["q"], tuple(query.get("kinds") or ()), query.get("since")))
            if name not in (query.get("tags") or []):
                problems.append(f"{label}: tags {query.get('tags')} don't name its set")
            if not query["expect"]:
                without += 1
                if query.get("tag") not in OWN_NO_ANSWER_TAGS:
                    problems.append(f"{label}: no answer but tag {query.get('tag')!r}")
            elif query.get("tag") in OWN_NO_ANSWER_TAGS:
                problems.append(f"{label}: tag {query['tag']} with an answer")
            if is_filtered(query):
                filtered += 1
                bad = [k for k in query.get("kinds") or [] if k not in KINDS]
                if bad:
                    problems.append(f"{label}: unknown kinds {bad}")
                for key in ("since", "until"):
                    if query.get(key) and not re.match(r"^\d{4}-\d{2}-\d{2}$", query[key]):
                        problems.append(f"{label}: {key} {query[key]!r} is not a day")
            for item in query["expect"]:
                path, bounds = split_expect(item)
                if path not in on_disk:
                    problems.append(f"{label}: expects {path}, not in the corpus")
                    continue
                entry = manifest.get(path, {})
                if bounds and entry.get("pages") and bounds[1] > entry["pages"]:
                    problems.append(f"{label}: page {bounds[1]:g} of {path} ({entry['pages']} pages)")
                if bounds and entry.get("seconds") and bounds[0] > entry["seconds"]:
                    problems.append(f"{label}: second {bounds[0]:g} of {path} ({entry['seconds']} s)")
                if is_filtered(query) and entry:
                    if query.get("kinds") and entry.get("kind") not in query["kinds"]:
                        problems.append(f"{label}: {path} is {entry.get('kind')}, not {query['kinds']}")
                    day = (entry.get("time") or "")[:10]
                    if day and ((query.get("since") and day < query["since"]) or (query.get("until") and day > query["until"])):
                        problems.append(f"{label}: {path} dated {day}, outside {query.get('since')}…{query.get('until')}")
    lines.append(f"own: {total} questions in {len(OWN_SETS)} sets, {without} without an answer, {filtered} with kinds/dates, "
                 f"{len(on_disk)} files on disk (zh, {BLOCKS['own']['kind']}); {BLOCKS['own']['note']}")


def load_ids(block):
    with open(os.path.join(HERE, "ids", f"{block}.json"), encoding="utf-8") as handle:
        return json.load(handle)


def split_expect(text):
    """'file.pdf@3-3' -> ('file.pdf', (3.0, 3.0)); 'file.txt' -> ('file.txt', None), as luoke-search reads it."""
    if "@" in text:
        path, _, bounds = text.rpartition("@")
        parts = bounds.split("-")
        try:
            if len(parts) == 2 and float(parts[0]) <= float(parts[1]):
                return path, (float(parts[0]), float(parts[1]))
        except ValueError:
            pass
    return text, None


def page_counts(block):
    ids = load_ids(block)
    counts = dict(ids.get("pdf_pages", {}))
    for entry in ids.get("files", {}).values():
        if "pages" in entry:
            counts[entry["file"]] = entry["pages"]
    return counts, ids


def check(blocks, corpus):
    """Questions, qrels and files agree, and every expected file (and page) is in the corpus. No index, no model."""
    problems, lines = [], []
    for block in blocks:
        if block == "own":
            check_own(corpus, problems, lines)
            continue
        try:
            answerable, unanswerable = load_set(block), load_set(block, "-noanswer")
            qrels = load_qrels(block)
            pages, ids = page_counts(block)
        except (OSError, ValueError) as error:
            problems.append(f"{block}: can't read its sets: {error}")
            continue
        root = os.path.join(corpus, block)
        expected_base = "~/DigUpTestbed/" + block
        for data in (answerable, unanswerable):
            if data.get("base") != expected_base:
                problems.append(f"{block}: base is {data.get('base')!r}, not {expected_base!r}")
        on_disk = set()
        if os.path.isdir(root):
            for folder, subfolders, files in os.walk(root):
                for name in files:
                    on_disk.add(os.path.relpath(os.path.join(folder, name), root))
        else:
            problems.append(f"{block}: no corpus at {root} (python3 search/get_corpus.py --block {block})")
        if on_disk and len(on_disk) != ids.get("corpus_files"):
            problems.append(f"{block}: {len(on_disk)} files on disk, ids/{block}.json says {ids.get('corpus_files')}")
        hidden = [f for f in on_disk if any(part.startswith(".") for part in f.split("/"))]
        if hidden:
            problems.append(f"{block}: hidden files in the corpus (not indexed): {hidden[:3]}")
        seen = set()
        for query in answerable["queries"]:
            if query["id"] in seen:
                problems.append(f"{block}: question id {query['id']} twice")
            seen.add(query["id"])
            if not query["expect"]:
                problems.append(f"{block}: {query['id']} has no answer in the answerable set")
            for item in query["expect"]:
                path, bounds = split_expect(item)
                if on_disk and path not in on_disk:
                    problems.append(f"{block}: {query['id']} expects {path}, not in the corpus")
                if bounds and path in pages and bounds[1] > pages[path]:
                    problems.append(f"{block}: {query['id']} expects page {bounds[1]:g} of {path} ({pages[path]} pages)")
            relevant = [d for d, g in qrels.get(query["id"], {}).items() if g > 0]
            if not relevant:
                problems.append(f"{block}: {query['id']} has no relevant document in the qrels")
        for query in unanswerable["queries"]:
            if query["expect"]:
                problems.append(f"{block}: {query['id']} is in the no-answer set with an answer")
            if query["id"] in seen:
                problems.append(f"{block}: {query['id']} is both answerable and not")
        for qid, documents in qrels.items():
            for document in documents:
                path = document.rpartition("@")[0] if "@" in document and document.rpartition("@")[2].isdigit() else document
                if on_disk and path not in on_disk:
                    problems.append(f"{block}: qrels {qid} names {path}, not in the corpus")
        lines.append(f"{block}: {len(answerable['queries'])} questions, {len(unanswerable['queries'])} without an answer, "
                     f"{len(on_disk)} files on disk ({BLOCKS[block]['lang']}, {BLOCKS[block]['kind']})"
                     + (f"; {BLOCKS[block]['note']}" if BLOCKS[block]["note"] else ""))
    for line in lines:
        say(line)
    for problem in problems[:200]:
        say("PROBLEM", problem)
    if len(problems) > 200:
        say(f"… and {len(problems) - 200} more")
    say("check: " + ("ok" if not problems else f"{len(problems)} problems"))
    return not problems


# --------------------------------------------------------------------------------------------------------- scoring

def hit_keys(hit, base):
    """The keys a search hit can match in the qrels: 'path' and, for a page, 'path@page'."""
    path = hit.get("path")
    if not path:
        return None, None
    path = os.path.realpath(path)
    if not path.startswith(base + "/"):
        return None, None
    relative = path[len(base) + 1:]
    page = (hit.get("where") or {}).get("page")
    return relative, (f"{relative}@{page}" if page is not None else None)


def matches(expect_item, hit, base):
    """luoke-search's own rule (Evaluation.Expected): the path, and for a range the page or the time inside it."""
    path, bounds = split_expect(expect_item)
    relative, _ = hit_keys(hit, base)
    if relative is None or relative != path:
        return False
    if bounds is None:
        return True
    where = hit.get("where") or {}
    if where.get("page") is None and where.get("time") is None and (where.get("part") is not None or where.get("sheet") is not None):
        return True
    if where.get("page") is not None:
        return bounds[0] <= where["page"] <= bounds[1]
    if where.get("time") is not None:
        if where.get("end") is not None:
            return where["time"] < bounds[1] + 0.5 and where["end"] > bounds[0]
        return bounds[0] <= where["time"] <= bounds[1]
    return False


def graded(hits, grades, base, k=10):
    """nDCG@k (gain 2^grade − 1) and the ranked documents, each document counted once."""
    seen, gains = set(), []
    for hit in hits[:k]:
        relative, paged = hit_keys(hit, base)
        key = paged if paged in grades else relative
        if key is None or key in seen:
            gains.append(0)
            continue
        seen.add(key)
        gains.append(2 ** grades.get(key, 0) - 1)
    dcg = sum(g / math.log2(i + 2) for i, g in enumerate(gains))
    ideal = sorted((2 ** g - 1 for g in grades.values() if g > 0), reverse=True)[:k]
    idcg = sum(g / math.log2(i + 2) for i, g in enumerate(ideal))
    return (dcg / idcg) if idcg else 0.0


def recall(hits, expect, base, k=10):
    found = sum(1 for item in expect if any(matches(item, hit, base) for hit in hits[:k]))
    return found / len(expect) if expect else 0.0


def rank_of(hits, expect, base, k=10):
    for number, hit in enumerate(hits[:k], 1):
        if any(matches(item, hit, base) for item in expect):
            return number
    return None


def mean(values):
    values = list(values)
    return round(sum(values) / len(values), 4) if values else None


# ------------------------------------------------------------------------------------------------------------ runs

def run(command, env, log, timeout=None):
    started = time.time()
    with open(log, "a", encoding="utf-8") as handle:
        handle.write(f"\n$ {' '.join(command)}\n")
    result = subprocess.run(command, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                            timeout=timeout)
    with open(log, "a", encoding="utf-8") as handle:
        handle.write(result.stderr)
        handle.write(f"[exit {result.returncode}, {time.time() - started:.1f} s]\n")
    if result.returncode != 0:
        raise RuntimeError(f"{command[1]} failed ({result.returncode}): {result.stderr.strip()[-400:]}")
    return result.stdout


# luoke-search's ItemKind values, for the filter questions' "kinds".
KINDS = {"doc", "pdf", "screenshot", "image", "video", "audio", "photo"}
OWN_TZ = "+08:00"   # own/sets/filter.json: dates are days in China time (now 2026-11-10)


def filter_arguments(query):
    """`search` options for a question with kinds / since / until. The days become full ISO 8601 times in China time
    (luoke-search reads a bare day in the Mac's own time zone), both ends included."""
    out = []
    for kind in query.get("kinds") or []:
        out += ["--kind", kind]
    if query.get("since"):
        out += ["--since", f"{query['since']}T00:00:00{OWN_TZ}"]
    if query.get("until"):
        out += ["--until", f"{query['until']}T23:59:59{OWN_TZ}"]
    return out


def is_filtered(query):
    return bool(query.get("kinds") or query.get("since") or query.get("until"))


def search(tool, env, log, data_directory, query):
    command = [tool, "search", query["q"], "-n", "10", "--json", "--index", data_directory] + filter_arguments(query)
    return json.loads(run(command, env, log))


def index_block(block, tool, base, data_directory, args, env, log, record):
    if args.reuse_index and os.path.exists(os.path.join(data_directory, "index.noindex")):
        return
    say(f"{block}: indexing {base}")
    command = [tool, "index", base, "--index", data_directory, "--json"]
    if env.get("LUOKE_HUB_SOCKET"):
        command.append("--wait")
    if args.allow_battery:
        command.append("--allow-battery")
    started = time.time()
    record["index"] = json.loads(run(command, env, log))
    record["index_seconds"] = round(time.time() - started, 1)


def eval_reports(text):
    """`eval --json` prints {set file name: report}."""
    return json.loads(text)


def scores(entries):
    ranks = [e["rank"] for e in entries]
    out = {"questions": len(entries),
           "top1": mean(1 if r == 1 else 0 for r in ranks),
           "top5": mean(1 if r and r <= 5 else 0 for r in ranks),
           "top10": mean(1 if r else 0 for r in ranks),
           "mrr": mean(1 / r if r else 0 for r in ranks),
           "recall10": mean(e["recall10"] for e in entries)}
    if entries and "ndcg10" in entries[0]:
        out["ndcg10"] = mean(e["ndcg10"] for e in entries)
    return out


def ask(tool, env, log, data_directory, base, query, answerable, grades=None, qid=None):
    answer = search(tool, env, log, data_directory, query)
    hits = answer.get("hits", [])
    entry = {"id": qid or query.get("id"), "tag": query.get("tag"), "answerable": answerable,
             "filtered": is_filtered(query), "hits": len(hits), "confident": answer.get("confident"),
             "partial": answer.get("partialReason"), "took_ms": answer.get("tookMs"),
             "top": [(hit_keys(h, base)[1] or hit_keys(h, base)[0]) for h in hits[:10]]}
    if answerable:
        entry["rank"] = rank_of(hits, query["expect"], base)
        entry["recall10"] = round(recall(hits, query["expect"], base), 4)
        if grades is not None:
            entry["ndcg10"] = round(graded(hits, grades, base), 4)
    return entry


def no_answer_summary(entries):
    return {"questions": len(entries),
            "no_results": sum(1 for e in entries if e["hits"] == 0),
            "confident_false": sum(1 for e in entries if e["confident"] is False),
            "confident_unset": sum(1 for e in entries if e["confident"] is None)}


def refusal_summary(refusal):
    rules = {rule["rule"]: rule for rule in refusal.get("rules", [])}
    # luoke-search writes the counts snake_case (refused_without_answer); the summary reads them camelCase
    scores = rules.get(REFUSAL_RULE)
    if scores:
        scores = {"".join(w if i == 0 else w.capitalize() for i, w in enumerate(k.split("_"))): v for k, v in scores.items()}
    return {"rule": REFUSAL_RULE, "scores": scores,
            "questions_without_answer": sum(1 for r in refusal.get("records", []) if not r["answerable"])}


def run_block(block, tool, corpus, data_directory, out, args, env):
    if block == "own":
        return run_own(tool, corpus, data_directory, out, args, env)
    log = os.path.join(out, f"{block}.log")
    base = os.path.realpath(os.path.join(corpus, block))
    record = {"block": block, "lang": BLOCKS[block]["lang"], "kind": BLOCKS[block]["kind"],
              "note": BLOCKS[block]["note"], "data_directory": data_directory}
    index_block(block, tool, base, data_directory, args, env, log, record)
    status = json.loads(run([tool, "status", "--index", data_directory, "--json"], env, log))
    record["status"] = {"counts": status.get("counts"), "vectorSpace": status.get("vectorSpace"), "hub": status.get("hub")}
    sets = [os.path.join(HERE, "sets", f"{block}.json"), os.path.join(HERE, "sets", f"{block}-noanswer.json")]
    say(f"{block}: eval")
    reports = eval_reports(run([tool, "eval", sets[0], "--index", data_directory, "--testbed", corpus, "-n", "10",
                                "--json"], env, log))
    record["eval"] = reports[os.path.basename(sets[0])]
    say(f"{block}: eval --refusal")
    refusal = json.loads(run([tool, "eval", sets[0], sets[1], "--refusal", "--index", data_directory,
                              "--testbed", corpus, "-n", "10", "--json"], env, log))
    with open(os.path.join(out, f"{block}.refusal.json"), "w", encoding="utf-8") as handle:
        json.dump(refusal, handle, ensure_ascii=False, indent=1)
    record["refusal"] = refusal_summary(refusal)
    if not args.no_rank_lists:
        say(f"{block}: ranked lists for nDCG@10 and Recall@10")
        qrels = load_qrels(block)
        per_query = []
        for query in load_set(block)["queries"]:
            per_query.append(ask(tool, env, log, data_directory, base, query, True, qrels.get(query["id"], {})))
        for query in load_set(block, "-noanswer")["queries"]:
            per_query.append(ask(tool, env, log, data_directory, base, query, False))
        with open(os.path.join(out, f"{block}.queries.json"), "w", encoding="utf-8") as handle:
            json.dump(per_query, handle, ensure_ascii=False, indent=1)
        record["ranked"] = scores([e for e in per_query if e["answerable"]])
        record["no_answer"] = no_answer_summary([e for e in per_query if not e["answerable"]])
    with open(os.path.join(out, f"{block}.json"), "w", encoding="utf-8") as handle:
        json.dump(record, handle, ensure_ascii=False, indent=1)
    return record


def run_own(tool, corpus, data_directory, out, args, env):
    """own/: one index over the whole corpus, eight sets scored apart (by each question's `tags`, the set's name).
    `luoke-search eval` doesn't pass kinds or dates, so the questions that have them (filter.json) are asked with
    `search --kind … --since … --until …` and scored here: any expected file in the first k counts. A filter question
    without an answer (none-filter) is held back when that search finds nothing."""
    block = "own"
    log = os.path.join(out, "own.log")
    base = os.path.realpath(os.path.join(corpus, block))
    record = {"block": block, "lang": BLOCKS[block]["lang"], "kind": BLOCKS[block]["kind"],
              "note": BLOCKS[block]["note"], "data_directory": data_directory, "parts": {}}
    index_block(block, tool, base, data_directory, args, env, log, record)
    status = json.loads(run([tool, "status", "--index", data_directory, "--json"], env, log))
    record["status"] = {"counts": status.get("counts"), "vectorSpace": status.get("vectorSpace"), "hub": status.get("hub")}
    # The sets as eval takes them: per part the answerable questions without filters, and one file of all the
    # questions without an answer and without filters (for --refusal).
    derived = os.path.join(out, "own-sets")
    os.makedirs(derived, exist_ok=True)
    loaded = {name: load_own(name) for name in OWN_SETS}
    eval_files, refusal_rows, filtered = [], [], []
    for name, data in loaded.items():
        plain = []
        for number, query in enumerate(data["queries"], 1):
            query = dict(query, id=f"{name}-{number}")
            if is_filtered(query):
                filtered.append((name, query))
            elif query["expect"]:
                plain.append(query)
            else:
                refusal_rows.append(query)
        if plain:
            path = os.path.join(derived, f"{name}.json")
            with open(path, "w", encoding="utf-8") as handle:
                json.dump({"base": data["base"], "queries": plain}, handle, ensure_ascii=False, indent=1)
            eval_files.append(path)
    noanswer = os.path.join(derived, "noanswer.json")
    with open(noanswer, "w", encoding="utf-8") as handle:
        json.dump({"base": "~/DigUpTestbed/own", "queries": refusal_rows}, handle, ensure_ascii=False, indent=1)
    say("own: eval")
    reports = eval_reports(run([tool, "eval"] + eval_files + ["--index", data_directory, "--testbed", corpus,
                                                              "-n", "10", "--json"], env, log))
    say("own: eval --refusal")
    refusal = json.loads(run([tool, "eval"] + eval_files + [noanswer, "--refusal", "--index", data_directory,
                                                            "--testbed", corpus, "-n", "10", "--json"], env, log))
    with open(os.path.join(out, "own.refusal.json"), "w", encoding="utf-8") as handle:
        json.dump(refusal, handle, ensure_ascii=False, indent=1)
    record["refusal"] = refusal_summary(refusal)
    say(f"own: {len(filtered)} questions with kinds / dates, asked one by one")
    per_query = []
    for name, query in filtered:
        entry = ask(tool, env, log, data_directory, base, query, bool(query["expect"]), qid=query["id"])
        entry["part"] = name
        per_query.append(entry)
    if not args.no_rank_lists:
        say("own: ranked lists for Recall@10")
        for name, data in loaded.items():
            for number, query in enumerate(data["queries"], 1):
                if is_filtered(query):
                    continue
                entry = ask(tool, env, log, data_directory, base, query, bool(query["expect"]),
                            {item.rpartition("@")[0] if "@" in item else item: 1 for item in query["expect"]},
                            qid=f"{name}-{number}")
                entry["part"] = name
                per_query.append(entry)
    with open(os.path.join(out, "own.queries.json"), "w", encoding="utf-8") as handle:
        json.dump(per_query, handle, ensure_ascii=False, indent=1)
    for name in OWN_SETS:
        part = {"note": OWN_NOTES.get(name, "")}
        report = reports.get(f"{name}.json")
        mine = [e for e in per_query if e["part"] == name]
        answered = [e for e in mine if e["answerable"] and e["filtered"]]
        if report:
            part["eval"] = report["all"]
            part["by_tag"] = report.get("byTag")
        if answered:   # filter questions: scored here
            part["filtered"] = scores(answered)
        plain = [e for e in mine if e["answerable"] and not e["filtered"]]
        if plain:
            part["ranked"] = scores(plain)
        held = [e for e in mine if not e["answerable"] and e["filtered"]]
        if held:
            part["none_filter"] = {"questions": len(held), "held_back": sum(1 for e in held if e["hits"] == 0)}
        part["without_answer"] = sum(1 for q in loaded[name]["queries"] if not q["expect"])
        record["parts"][name] = part
    with open(os.path.join(out, "own.json"), "w", encoding="utf-8") as handle:
        json.dump(record, handle, ensure_ascii=False, indent=1)
    return record


def fmt(value):
    return "-" if value is None else value


def summary(records, meta, out):
    lines = [f"# 螺壳搜索 benchmark：{meta['label']}", "",
             f"- luoke-search {meta['luoke_search_commit']}，{meta['binary']}",
             f"- 主控：{meta['hub']}；档位：{meta['tier'] or '没写'}；{meta['started']}", ""]
    public = [r for r in records if r["block"] != "own"]
    for lang, title in (("zh", "中文"), ("en", "英文")):
        rows = [r for r in public if r["lang"] == lang]
        if not rows:
            continue
        lines += [f"## 公开集 · {title}", "",
                  "| 块 | 类型 | 题 | 第一名 | 前五 | 前十 | MRR | nDCG@10 | Recall@10 | 无答案题 | 拒掉（起步门槛） | 有答案被错拒 |",
                  "|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for r in rows:
            line, ranked, refusal = r["eval"]["all"], r.get("ranked", {}), (r["refusal"].get("scores") or {})
            lines.append("| {} | {} | {} | {} | {} | {} | {} | {} | {} | {} | {} | {} |".format(
                r["block"] + (" ¹" if r["note"] else ""), r["kind"], line["count"], line["top1"], line["top5"],
                line["top10"], line["mrr"], fmt(ranked.get("ndcg10")), fmt(ranked.get("recall10")),
                r["refusal"]["questions_without_answer"], fmt(refusal.get("refusedWithoutAnswer")),
                fmt(refusal.get("wronglyRefused"))))
        lines.append("")
    for r in records:
        if r["block"] != "own":
            continue
        refusal = r["refusal"].get("scores") or {}
        lines += ["## 自建 own（中文，一个索引，八项分开算）", "",
                  "| 小项 | 有答案的题 | 第一名 | 前五 | 前十 | MRR | Recall@10 | 无答案题 |",
                  "|---|---|---|---|---|---|---|---|"]
        for name, part in r["parts"].items():
            line = part.get("eval") or part.get("filtered") or {}
            count = line.get("count", line.get("questions", 0))
            recall10 = (part.get("ranked") or part.get("filtered") or {}).get("recall10")
            extra = ""
            if part.get("none_filter"):
                extra = f"（筛选后没结果的 {part['none_filter']['held_back']}/{part['none_filter']['questions']}）"
            lines.append("| {} | {} | {} | {} | {} | {} | {} | {}{} |".format(
                name + (" ¹" if part["note"] else "") + (" ²" if part.get("filtered") else ""), count,
                fmt(line.get("top1")), fmt(line.get("top5")), fmt(line.get("top10")), fmt(line.get("mrr")),
                fmt(recall10), part["without_answer"], extra))
        lines += ["", f"own 的拒答（不带筛选的无答案题 {r['refusal']['questions_without_answer']} 道，none-near 算近似题）："
                  f"拒掉 {fmt(refusal.get('refusedWithoutAnswer'))}（近似题 {fmt(refusal.get('refusedNearMisses'))}），"
                  f"有答案被错拒 {fmt(refusal.get('wronglyRefused'))}。", "",
                  "² 带类型、时间的题：run_search 用 `search --kind --since --until` 逐题搜、自己算（eval 不传这些）；"
                  "列了多个文件的，任何一个排进前 k 都算。", ""]
    if any(r["note"] for r in records):
        lines += ["¹ 图片、录音、视频：只在开了图片和声音向量的档（32、128）有意义；别的档只按字词。"
                  "公开集是 xm3600-zh；own 是 same-topic、media（filter 里也有少量照片、录音、视频题）。", ""]
    lines += [f"拒答：`eval --refusal` 里规则「{REFUSAL_RULE}」那一行；全部规则在 `<块>.refusal.json`。", ""]
    with open(os.path.join(out, "summary.md"), "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines))
    say("\n".join(lines))


def main():
    parser = argparse.ArgumentParser(description="Run the public luoke-search benchmark.",
                                     formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    parser.add_argument("--block", action="append", choices=list(BLOCKS), help="only this block (repeatable)")
    parser.add_argument("--check", action="store_true", help="check questions and files only: no index, no model")
    parser.add_argument("--label", help="a name for this run: results/<label>/ and the data directories")
    parser.add_argument("--tier", help="the luoke-core tier this run used (16, 32, 128 …), written into the results")
    parser.add_argument("--reuse-index", action="store_true",
                        help="use an index this label already built instead of refusing a non-empty data directory")
    parser.add_argument("--allow-installed-hub", action="store_true",
                        help="let LUOKE_HUB_SOCKET be the installed luoke-core's own socket (the Mac's everyday one)")
    parser.add_argument("--allow-battery", action="store_true", help="passed to luoke-search index")
    parser.add_argument("--no-rank-lists", action="store_true",
                        help="skip the per-question searches (no nDCG@10 / Recall@10)")
    args = parser.parse_args()
    blocks = args.block or list(BLOCKS)
    corpus = corpus_root()
    root = checkout()
    tool = binary(root)
    if args.check:
        say(f"corpus: {corpus}")
        say(f"luoke-search: {root} ({tool or 'not built: swift build there'})")
        sys.exit(0 if check(blocks, corpus) else 1)
    if not args.label:
        parser.error("--label is required for a run")
    if not tool or not os.access(tool, os.X_OK):
        sys.exit(f"no luoke-search command line at {root}/.build (swift build there, or set LUOKE_SEARCH_BIN)")
    socket = os.environ.get("LUOKE_HUB_SOCKET", "")
    if socket and real(socket) == real(INSTALLED_HUB) and not args.allow_installed_hub:
        sys.exit("LUOKE_HUB_SOCKET is the installed luoke-core's socket (the one this Mac uses every day). "
                 "Point it at a lab hub, or pass --allow-installed-hub if that is really meant.")
    if not check(blocks, corpus):
        sys.exit("fix the problems above first (python3 search/get_corpus.py)")
    out = os.path.join(HERE, "results", args.label)
    os.makedirs(out, exist_ok=True)
    commit = subprocess.run(["git", "-C", root, "rev-parse", "--short", "HEAD"], stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL, text=True).stdout.strip() or "?"
    meta = {"label": args.label, "tier": args.tier, "luoke_search_commit": commit, "binary": tool,
            "hub": ("LUOKE_HUB_SOCKET=" + socket) if socket else "none: words only (no LUOKE_HUB_SOCKET)",
            "started": datetime.datetime.now().astimezone().isoformat(timespec="seconds"), "blocks": blocks}
    if not socket:
        say("LUOKE_HUB_SOCKET is not set: luoke-search searches by words only, without vectors.")
    records = []
    for block in blocks:
        data_directory = os.path.join(data_root(), args.label, block)
        reason = unsafe_data_directory(data_directory, corpus)
        if reason:
            sys.exit(f"{block}: refusing data directory: {reason}")
        if os.path.exists(data_directory) and os.listdir(data_directory) and not args.reuse_index:
            sys.exit(f"{block}: {data_directory} is not empty (another run with this label?). "
                     "Use a new --label, remove it, or pass --reuse-index.")
        os.makedirs(data_directory, mode=0o700, exist_ok=True)
        records.append(run_block(block, tool, corpus, data_directory, out, args, child_environment(data_directory)))
    meta["finished"] = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
    with open(os.path.join(out, "meta.json"), "w", encoding="utf-8") as handle:
        json.dump(meta, handle, ensure_ascii=False, indent=1)
    summary(records, meta, out)


if __name__ == "__main__":
    main()
