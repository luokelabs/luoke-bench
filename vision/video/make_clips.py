"""Cuts the clips of our own video questions out of their source videos, reproducibly.

    python3 -I vision/video/make_clips.py                  # every clip the sets name -> <cache>/vision/video/<id>.mp4
    python3 -I vision/video/make_clips.py --only vzh001,mvp003
    python3 -I vision/get_data.py vision --pack <dir>         # then the tar for the release

A question names its clips in `source.clips`, start / end in seconds (null for the whole video):

- `source.set` "Perception Test" (CC BY 4.0): [{"video": "video_3901", "start": 0.0, "end": 6.5}, ...]. The source
  videos are read one by one out of Perception Test's published validation zip with HTTP range requests
  (vision/rzip.py), so the 75 GB zip is never downloaded whole.
- `source.set` "Wikimedia Commons" (each file CC0, CC BY or CC BY-SA, see `source.license`):
  [{"file": "File:...", "url": "https://upload.wikimedia.org/...", "start": ..., "end": ...}, ...]. `url` is the
  file itself, or Wikimedia's 480p transcode of it for files taller than 480 px.

One clip is cut as it is; two or more (the scene-change questions) are each scaled into 854x480 and joined in order.
Like vision/fetch.py, the result is at most 480 px high, H.264, without sound. Standard library only, and ffmpeg.
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
VISION = os.path.dirname(HERE)
sys.path.insert(0, VISION)
import rzip  # noqa: E402

CACHE = os.path.abspath(os.path.expanduser(os.environ.get("LUOKE_BENCH_CACHE") or "~/.cache/luoke-bench"))
OUT = os.path.join(CACHE, "vision", "video")
# Perception Test, validation split (github.com/google-deepmind/perception_test); videos and annotations CC BY 4.0
PT_ZIP = "https://storage.googleapis.com/dm-perception-test/zip_data/valid_videos.zip"
SETS = ("Perception Test", "Wikimedia Commons")
UA = {"User-Agent": "make_clips/1.0 (video benchmark clip cutter; low volume)"}
ENCODE = ["-an", "-c:v", "libx264", "-crf", "26", "-preset", "slow", "-pix_fmt", "yuv420p", "-map_metadata", "-1",
          "-fflags", "+bitexact", "-flags:v", "+bitexact", "-movflags", "+faststart"]


def items():
    d = os.path.join(HERE, "sets")
    for f in sorted(os.listdir(d)):
        if f.endswith(".jsonl"):
            for line in open(os.path.join(d, f), encoding="utf-8"):
                if line.strip():
                    r = json.loads(line)
                    if r.get("source", {}).get("set") in SETS:
                        yield r


def cut(srcs, clips, dst):
    """srcs: the source files, one per clip."""
    inputs, chains = [], []
    for i, (src, c) in enumerate(zip(srcs, clips)):
        if c.get("start") is not None:
            inputs += ["-ss", f"{c['start']:.3f}"]
        if c.get("end") is not None:
            inputs += ["-to", f"{c['end']:.3f}"]
        inputs += ["-i", src]
        if len(clips) == 1:
            chains.append(f"[{i}:v]scale=-2:'min(480,ih)':flags=bicubic,format=yuv420p[v]")
        else:
            chains.append(f"[{i}:v]scale=854:480:force_original_aspect_ratio=decrease:flags=bicubic,"
                          f"pad=854:480:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30,format=yuv420p[c{i}]")
    if len(clips) > 1:
        chains.append("".join(f"[c{i}]" for i in range(len(clips))) + f"concat=n={len(clips)}:v=1:a=0[v]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(chains), "-map", "[v]",
                    *ENCODE, dst], check=True)


def fetch(url, dst):
    """Wikimedia asks scripts to go slowly; on 429 wait and try again."""
    for k in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=600) as r, open(dst, "wb") as f:
                while chunk := r.read(1 << 20):
                    f.write(chunk)
            time.sleep(2)
            return
        except urllib.error.HTTPError as e:
            if e.code != 429 or k == 5:
                raise
            time.sleep(60 * (k + 1))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", help="只做这几题（题号，逗号隔开）")
    ap.add_argument("--out", default=OUT)
    a = ap.parse_args()
    only = set(a.only.split(",")) if a.only else None
    todo = [r for r in items() if not only or r["id"] in only]
    os.makedirs(a.out, exist_ok=True)
    pt = None
    with tempfile.TemporaryDirectory(prefix="luoke-clips-") as tmp:
        for r in todo:
            clips = r["source"]["clips"]
            srcs = []
            for c in clips:
                if "url" in c:
                    p = os.path.join(tmp, hashlib.sha1(c["url"].encode()).hexdigest()[:16] + os.path.splitext(c["url"])[1])
                    if not os.path.exists(p):
                        fetch(c["url"], p)
                else:
                    p = os.path.join(tmp, c["video"] + ".mp4")
                    if not os.path.exists(p):
                        pt = pt or rzip.listing(PT_ZIP)
                        with open(p, "wb") as fh:
                            fh.write(rzip.extract(pt[0], pt[1][f"videos/{c['video']}.mp4"]))
                srcs.append(p)
            cut(srcs, clips, os.path.join(a.out, r["video"]))
            print(r["id"], "<-", " + ".join(c.get("video") or c["file"] for c in clips))
    print(f"{len(todo)} clips -> {a.out}")


if __name__ == "__main__":
    main()
