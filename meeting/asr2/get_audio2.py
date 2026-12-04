"""Fetches the second meeting-ASR audio (sound-quality variants, ASCEND code-switching utterances) into the local cache.

    python3 -I meeting/asr2/get_audio2.py                         # variants and ascend
    python3 -I meeting/asr2/get_audio2.py --part ascend
    python3 -I meeting/asr2/get_audio2.py --from <folder>         # meeting-audio2-*.tar you already have

The archives are attachments of the luoke-bench GitHub release `meeting-audio2-v1` (luokelabs/luoke-bench; `gh` must
be logged in with access). Each archive is checked against asr2/audio2.sha256 before it is opened and unpacked only
if every entry is a plain file under audio2/; each FLAC is then checked against the pcm_sha256 in asr2/sets/. Without
the release, asr2/build2.py makes the files (another ffmpeg / libopus version may give slightly different samples,
so the PCM check can fail on a rebuild; the release copy is the reference).

Where: $LUOKE_BENCH_CACHE, else ~/.cache/luoke-bench; files in <cache>/meeting/audio2/. Standard library only
(Python 3.9+), plus ffmpeg for the PCM check.
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.environ.get("LUOKE_BENCH_REPO", "luokelabs/luoke-bench")
TAG = "meeting-audio2-v1"
CACHE = os.path.abspath(os.path.expanduser(os.environ.get("LUOKE_BENCH_CACHE") or "~/.cache/luoke-bench"))
AUDIO2 = os.path.join(CACHE, "meeting", "audio2")
SETS = {"variants": "variants.jsonl", "ascend": "ascend_mixed.jsonl"}


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def pcm_sha(flac):
    pcm = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", flac, "-f", "s16le", "-c:a", "pcm_s16le", "-"],
                         check=True, capture_output=True).stdout
    return hashlib.sha256(pcm).hexdigest()


def filename(part, row):
    return f"{row['id']}__{row['variant']}.flac" if part == "variants" else f"{row['id']}.flac"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", choices=sorted(SETS), action="append")
    ap.add_argument("--from", dest="src", metavar="DIR")
    args = ap.parse_args()
    parts = args.part or ["variants", "ascend"]
    digests = dict(reversed(line.split()) for line in open(os.path.join(HERE, "audio2.sha256"), encoding="utf-8")
                   if line.strip())
    os.makedirs(AUDIO2, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="luoke-meeting2-") as tmp:
        for part in parts:
            name = f"meeting-audio2-{part}.tar"
            if args.src:
                path = os.path.join(args.src, name)
            else:
                subprocess.run(["gh", "release", "download", TAG, "--repo", REPO, "--pattern", name, "--dir", tmp],
                               check=True)
                path = os.path.join(tmp, name)
            if sha256_file(path) != digests.get(name):
                sys.exit(f"{name}: sha256 does not match asr2/audio2.sha256")
            with tarfile.open(path) as tar:
                members = tar.getmembers()
                for m in members:
                    bits = m.name.split("/")
                    if not m.isfile() or len(bits) != 2 or bits[0] != "audio2" or not bits[1].endswith(".flac"):
                        sys.exit(f"{name}: refusing to unpack, unexpected entry {m.name!r}")
                for m in members:
                    with tar.extractfile(m) as src, open(os.path.join(AUDIO2, os.path.basename(m.name)), "wb") as dst:
                        shutil.copyfileobj(src, dst)
            print(f"{name}: {len(members)} files -> {AUDIO2}")
    if shutil.which("ffmpeg"):
        bad = []
        for part in parts:
            for row in map(json.loads, open(os.path.join(HERE, "sets", SETS[part]), encoding="utf-8")):
                if pcm_sha(os.path.join(AUDIO2, filename(part, row))) != row["pcm_sha256"]:
                    bad.append(filename(part, row))
        if bad:
            sys.exit(f"audio does not match the set: {bad}")
        print("audio checked against asr2/sets")
    else:
        print("ffmpeg not found: archives checked, PCM not checked")


if __name__ == "__main__":
    main()
