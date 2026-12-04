"""Fetches the search benchmark's corpora (one .tar.gz per block) and unpacks them into a local cache.

    python3 search/get_corpus.py                      # every block
    python3 search/get_corpus.py --block t2-zh        # one block
    python3 search/get_corpus.py --from <folder>      # .tar.gz files you already have, instead of downloading

The archives are attachments of the luoke-bench GitHub release `search-corpus-v1` (luokelabs/luoke-bench; `gh` must
be logged in with access to it). Each one is checked against corpus.sha256 (next to this file) before it is opened, and
unpacked only if every entry is a plain file or folder under its block's own folder. Every file keeps the
modification time the archive gives it (own/'s filter questions go by those times), folders too.

Where: $LUOKE_BENCH_CACHE, else ~/.cache/luoke-bench/search; each block in <cache>/<block>/. run_search.py reads the
same place. Standard library only (Python 3.9+).
"""
import argparse
import hashlib
import os
import shutil
import subprocess
import sys
import tarfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.environ.get("LUOKE_BENCH_REPO", "luokelabs/luoke-bench")
TAG = "search-corpus-v1"
BLOCKS = ["xm3600-zh", "mvision-zh", "vidore-en", "t2-zh", "miracl-zh", "miracl-en", "own"]


def cache_root():
    return os.path.abspath(os.path.expanduser(os.environ.get("LUOKE_BENCH_CACHE") or "~/.cache/luoke-bench/search"))


def expected_digests():
    digests = {}
    with open(os.path.join(HERE, "corpus.sha256"), encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                digest, name = line.split()
                digests[name] = digest
    return digests


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def safe_members(archive, block):
    """Every entry, if all are plain files or folders inside `block/`; exits otherwise."""
    members = archive.getmembers()
    for member in members:
        name = member.name
        parts = name.split("/")
        if (name.startswith("/") or ".." in parts or parts[0] != block
                or not (member.isfile() or member.isdir())):
            sys.exit(f"{block}: refusing to unpack, unexpected entry {name!r}")
    return members


def unpack(path, block, cache):
    target = os.path.join(cache, block)
    staging = os.path.join(cache, f".unpacking-{block}")
    if os.path.exists(staging):
        shutil.rmtree(staging)
    os.makedirs(staging)
    with tarfile.open(path, "r:gz") as archive:
        members = safe_members(archive, block)
        for member in members:
            out = os.path.join(staging, member.name)
            if member.isdir():
                os.makedirs(out, exist_ok=True)
                continue
            os.makedirs(os.path.dirname(out), exist_ok=True)
            with archive.extractfile(member) as source, open(out, "wb") as handle:
                shutil.copyfileobj(source, handle)
            os.chmod(out, 0o644)
            os.utime(out, (member.mtime, member.mtime))
    # Folders last: writing their files changed their times.
    for member in members:
        if member.isdir():
            os.utime(os.path.join(staging, member.name), (member.mtime, member.mtime))
    if os.path.exists(target):
        shutil.rmtree(target)
    os.replace(os.path.join(staging, block), target)
    shutil.rmtree(staging)


def main():
    parser = argparse.ArgumentParser(description="Fetch and unpack the search benchmark's corpora.")
    parser.add_argument("--block", action="append", choices=BLOCKS, help="only this block (repeatable)")
    parser.add_argument("--from", dest="source", help="a folder with the .tar.gz files, instead of downloading")
    parser.add_argument("--keep", action="store_true", help="keep the downloaded .tar.gz files in <cache>/_archives")
    parser.add_argument("--force", action="store_true", help="unpack again even if the block is already there")
    args = parser.parse_args()
    cache = cache_root()
    os.makedirs(cache, exist_ok=True)
    digests = expected_digests()
    archives = os.path.join(cache, "_archives")
    for block in args.block or BLOCKS:
        name = f"{block}.tar.gz"
        if name not in digests:
            print(f"{block}: not in corpus.sha256, skipped")
            continue
        marker = os.path.join(cache, f".{block}.sha256")
        if not args.force and os.path.isdir(os.path.join(cache, block)) and os.path.exists(marker) \
                and open(marker).read().strip() == digests[name]:
            print(f"{block}: already there ({os.path.join(cache, block)})")
            continue
        if args.source:
            path = os.path.join(os.path.abspath(args.source), name)
        else:
            os.makedirs(archives, exist_ok=True)
            path = os.path.join(archives, name)
            if not (os.path.exists(path) and sha256(path) == digests[name]):
                print(f"{block}: downloading {name} from {REPO} release {TAG}")
                subprocess.run(["gh", "release", "download", TAG, "-R", REPO, "-p", name, "-D", archives, "--clobber"],
                               check=True)
        actual = sha256(path)
        if actual != digests[name]:
            sys.exit(f"{block}: sha256 mismatch for {path} ({actual}, expected {digests[name]})")
        print(f"{block}: unpacking into {os.path.join(cache, block)}")
        unpack(path, block, cache)
        with open(marker, "w") as handle:
            handle.write(digests[name] + "\n")
        if not args.source and not args.keep:
            os.remove(path)
    print(f"corpora in {cache}")


if __name__ == "__main__":
    main()
