#!/usr/bin/env python3
"""Makes the corpus of luoke-bench search/own: a made-up person's Mac with Chinese files of every kind
luoke-search reads, and the eight question sets that go with it (sets/*.json).

    python3 make_corpus.py                 # corpus into $LUOKE_BENCH_OWN or ~/.cache/luoke-bench/search/own
    python3 make_corpus.py --out DIR       # somewhere else (DIR must not exist, or use --force)
    python3 make_corpus.py --sets          # also rewrite sets/*.json (seconds of recordings come from this build)
    python3 make_corpus.py --check         # check sets/*.json against a built corpus (no build)
    python3 make_corpus.py --touch         # only set the files' times again (after copying the corpus somewhere)
    python3 make_corpus.py --tar FILE      # after building, pack the corpus into FILE (.tar.gz)

Needs macOS (the fonts STHeiti / Songti / Hiragino Sans GB, `say` with a zh_CN voice such as Tingting), ffmpeg and
ffprobe, and Python packages pillow, reportlab, python-docx, openpyxl, python-pptx, numpy. Fixed seed: the same
machine makes the same text, pages and pictures; recordings may run a little faster or slower on another macOS,
which `--check` reports (questions about recordings carry their seconds).

Questions: `luoke-search eval sets/<set>.json --testbed <parent of the corpus folder> --index <index>`; the sets'
base is `~/DigUpTestbed/own`, so with the default output use `--testbed ~/.cache/luoke-bench/search`.
"""
import argparse
import datetime as dt
import importlib
import json
import math
import os
import shutil
import subprocess
import sys
import tarfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from gen import render  # noqa: E402

MODULES = [("names", "c1_names"), ("screenshots", "c2_screens"), ("pdf", "c3_pdf"), ("office", "c4_office"),
           ("same-topic", "c5_same"), ("filter", "c6_filter"), ("media", "c7_media"), ("short", "c8_short")]
BASE = "~/DigUpTestbed/own"
MANIFEST = ".manifest.json"   # hidden: luoke-search doesn't read it


def default_out():
    return os.path.expanduser(os.environ.get("LUOKE_BENCH_OWN", "~/.cache/luoke-bench/search/own"))


def build(out):
    c = render.Corpus(out)
    try:
        for _, mod in MODULES:
            importlib.import_module(f"gen.{mod}").build(c)
        c.set_times()
        with open(os.path.join(out, MANIFEST), "w", encoding="utf-8") as f:
            json.dump({"made": "luoke-bench search/own make_corpus.py", "now": render.NOW.isoformat(),
                       "files": c.files, "segments": c.segments}, f, ensure_ascii=False, indent=1, sort_keys=True)
    finally:
        c.close()
    return c


def resolve(expect, segments):
    out = []
    for e in expect:
        if "@seg:" in e:
            path, name = e.split("@seg:")
            a, b = segments[name]
            e = f"{path}@{math.floor(a)}-{math.ceil(b)}"
        out.append(e)
    return out


def write_sets(segments, files):
    os.makedirs(os.path.join(HERE, "sets"), exist_ok=True)
    for name, mod in MODULES:
        m = importlib.import_module(f"gen.{mod}")
        queries = []
        for item in m.Q:
            q, expect, tag = item[:3]
            extra = dict(item[3]) if len(item) > 3 else {}
            if callable(expect):   # filter questions: every file of the corpus that fits
                expect = sorted(expect(files))
            entry = {"q": q, "expect": resolve(expect, segments), "tag": tag}
            tags = [name] + (["refusal"] if not expect else []) + extra.pop("tags", [])
            tags = list(dict.fromkeys(tags))
            entry["tags"] = tags
            entry.update(extra)
            if any("@seg:" in e for e in expect):
                entry["seg"] = [e.split("@seg:")[1] for e in expect if "@seg:" in e]
            queries.append(entry)
        with open(os.path.join(HERE, "sets", f"{name}.json"), "w", encoding="utf-8") as f:
            f.write('{"base": "%s",\n "queries": [\n' % BASE)
            f.write(",\n".join("  " + json.dumps(q, ensure_ascii=False) for q in queries))
            f.write("\n ]}\n")


def touch(out):
    with open(os.path.join(out, MANIFEST), encoding="utf-8") as f:
        files = json.load(f)["files"]
    for rel, info in files.items():
        ts = dt.datetime.fromisoformat(info["time"]).timestamp()
        os.utime(os.path.join(out, rel), (ts, ts))


def pack(out, tar_path):
    os.makedirs(os.path.dirname(os.path.abspath(tar_path)), exist_ok=True)

    def clean(info):
        info.uid = info.gid = 0
        info.uname = info.gname = ""
        return info
    with tarfile.open(tar_path, "w:gz", format=tarfile.PAX_FORMAT) as tar:
        for root, dirs, files in os.walk(out):
            dirs.sort()
            for fn in sorted(files):
                if fn == ".DS_Store":
                    continue
                full = os.path.join(root, fn)
                tar.add(full, arcname=os.path.join("own", os.path.relpath(full, out)), filter=clean)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=default_out())
    ap.add_argument("--force", action="store_true", help="delete --out first if it exists")
    ap.add_argument("--sets", action="store_true", help="rewrite sets/*.json from this build")
    ap.add_argument("--check", action="store_true", help="only check sets/*.json against the corpus at --out")
    ap.add_argument("--touch", action="store_true", help="only set file times from the manifest")
    ap.add_argument("--tar", help="pack the corpus into this .tar.gz after building")
    a = ap.parse_args()
    out = os.path.abspath(os.path.expanduser(a.out))
    if a.touch:
        touch(out)
        return
    if a.check:
        import check
        sys.exit(check.main(out, os.path.join(HERE, "sets")))
    if os.path.exists(out):
        if not a.force:
            sys.exit(f"{out} exists; delete it or pass --force")
        shutil.rmtree(out)
    os.makedirs(out)
    c = build(out)
    print(f"{len(c.files)} files in {out}")
    if a.sets:
        write_sets(c.segments, c.files)
        print("sets written")
    import check
    status = check.main(out, os.path.join(HERE, "sets"))
    if a.tar:
        pack(out, a.tar)
        print("packed", a.tar)
    sys.exit(status)


if __name__ == "__main__":
    main()
