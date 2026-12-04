"""Fetches the meeting audio (AliMeeting far-field channel 1, 16 kHz mono FLAC) into the local cache.

    python3 -I meeting/get_audio.py                    # test and eval
    python3 -I meeting/get_audio.py --part test
    python3 -I meeting/get_audio.py --from <folder>    # meeting-audio-*.tar you already have, instead of downloading

The archives are attachments of the luoke-bench GitHub release `meeting-audio-v1` (luokelabs/luoke-bench; `gh` must be
logged in with access). Each archive is checked against asr/audio.sha256 before it is opened and unpacked only if every
entry is a plain file under audio/; each FLAC is then checked against the pcm_sha256 in asr/sets/. Without the release,
asr/build.py makes the same files from the original AliMeeting download.

Where: $LUOKE_BENCH_CACHE, else ~/.cache/luoke-bench; files in <cache>/meeting/audio/<id>.flac. Standard library only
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
TAG = "meeting-audio-v1"
CACHE = os.path.abspath(os.path.expanduser(os.environ.get("LUOKE_BENCH_CACHE") or "~/.cache/luoke-bench"))
AUDIO = os.path.join(CACHE, "meeting", "audio")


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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", choices=["test", "eval"], action="append")
    ap.add_argument("--from", dest="src", metavar="DIR")
    args = ap.parse_args()
    parts = args.part or ["test", "eval"]
    digests = dict(reversed(line.split()) for line in open(os.path.join(HERE, "asr", "audio.sha256"), encoding="utf-8")
                   if line.strip())
    os.makedirs(AUDIO, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="luoke-meeting-") as tmp:
        for part in parts:
            name = f"meeting-audio-{part}.tar"
            if args.src:
                path = os.path.join(args.src, name)
            else:
                subprocess.run(["gh", "release", "download", TAG, "--repo", REPO, "--pattern", name, "--dir", tmp],
                               check=True)
                path = os.path.join(tmp, name)
            if sha256_file(path) != digests.get(name):
                sys.exit(f"{name}: sha256 does not match asr/audio.sha256")
            with tarfile.open(path) as tar:
                members = tar.getmembers()
                for m in members:
                    bits = m.name.split("/")
                    if not m.isfile() or len(bits) != 2 or bits[0] != "audio" or not bits[1].endswith(".flac"):
                        sys.exit(f"{name}: refusing to unpack, unexpected entry {m.name!r}")
                for m in members:
                    with tar.extractfile(m) as src, open(os.path.join(AUDIO, os.path.basename(m.name)), "wb") as dst:
                        shutil.copyfileobj(src, dst)
            print(f"{name}: {len(members)} files -> {AUDIO}")
    if shutil.which("ffmpeg"):
        bad = []
        for part in parts:
            for row in map(json.loads, open(os.path.join(HERE, "asr", "sets", f"alimeeting_{part}.jsonl"), encoding="utf-8")):
                if pcm_sha(os.path.join(AUDIO, row["id"] + ".flac")) != row["pcm_sha256"]:
                    bad.append(row["id"])
        if bad:
            sys.exit(f"audio does not match the set: {bad}")
        print("audio checked against asr/sets")
    else:
        print("ffmpeg not found: archives checked, PCM not checked")


if __name__ == "__main__":
    main()
