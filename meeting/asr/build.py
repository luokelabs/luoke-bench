"""Builds the meeting ASR set from AliMeeting (OpenSLR 119, CC BY-SA 4.0): the far-field audio's first channel, and
the manual transcript cut into pieces of about 30 seconds.

    python3 -I meeting/asr/build.py                 # sets/*.jsonl + <cache>/meeting/audio/<id>.flac
    python3 -I meeting/asr/build.py --sets-only     # only the jsonl (no ffmpeg needed)
    python3 -I meeting/asr/build.py --pack DIR      # also the release archives meeting-audio-{test,eval}.tar + their sha256

Needs Test_Ali.tar.gz / Eval_Ali.tar.gz unpacked under <cache>/meeting/raw (far-field folders: audio_dir and
textgrid_dir); <cache> is $LUOKE_BENCH_CACHE, else ~/.cache/luoke-bench. Audio needs ffmpeg.

Pieces. The hub's transcribe task takes at most 120 s per session, and a long piece makes one wrong turn cost more,
so each meeting is cut into pieces that follow each other with no gap and no overlap (the first starts 0.5 s before
the first word, the last ends 0.5 s after the last). A cut goes, in this order of preference, into a silence (the
middle of a gap no speaker talks in), else at the start of a turn where the least speech runs across the cut; each
piece is 10–30 s when it can be. A turn belongs to the piece its start is in, so the few turns that run across a cut
cost a little in both pieces; build prints how many seconds of speech run across cuts.
The reference of a piece is its turns' text in order of start, joined. Standard library only, Python 3.9+.
"""
import argparse
import glob
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.abspath(os.path.expanduser(os.environ.get("LUOKE_BENCH_CACHE") or "~/.cache/luoke-bench"))
RAW = os.path.join(CACHE, "meeting", "raw")
AUDIO = os.path.join(CACHE, "meeting", "audio")
PARTS = {"test": "Test", "eval": "Eval"}
SR = 16000
MIN_PIECE, MAX_PIECE, PAD = 10.0, 30.0, 0.5


def turns(path):
    """[(start, end, speaker, text)] of a TextGrid, by start."""
    text = open(path, encoding="utf-8").read()
    out = []
    for tier in re.split(r"\titem \[\d+\]:", text)[1:]:
        name = re.search(r'name = "(.*?)"', tier).group(1)
        for s, e, words in re.findall(r'xmin = ([\d.]+)\s+xmax = ([\d.]+)\s+text = "(.*?)"', tier, re.S):
            words = words.replace("\n", "").strip()
            if words:
                out.append((float(s), float(e), name, words))
    out.sort()
    return out


def across(segs, t):
    """Seconds of speech that run across time t."""
    return sum(min(e, t + 30) - t for s, e, _, _ in segs if s < t < e)


def cuts(segs):
    """Piece boundaries [b0, b1, …, bn]."""
    first, last = segs[0][0] - PAD, max(e for _, e, _, _ in segs) + PAD
    first = max(first, 0.0)
    cand = []                                       # (time, seconds across)
    reach = segs[0][1]
    for i, (s, e, _, _) in enumerate(segs):
        if i and s >= reach:
            cand.append(((reach + s) / 2, 0.0))     # middle of a silence
        elif i:
            cand.append((s, across(segs, s)))
        reach = max(reach, e)
    bounds, cur = [first], first
    while last - cur > MAX_PIECE:
        window = [c for c in cand if cur + MIN_PIECE < c[0] <= cur + MAX_PIECE]
        if window:
            best = min(window, key=lambda c: (c[1], -c[0]))
        else:
            later = [c for c in cand if c[0] > cur + MAX_PIECE]
            if not later:
                break
            best = later[0]
        bounds.append(best[0])
        cur = best[0]
    bounds.append(last)
    return [round(b, 2) for b in bounds]


def pieces(segs):
    bounds = cuts(segs)
    out = []
    for a, b in zip(bounds, bounds[1:]):
        ref = "".join(w for s, _, _, w in segs if a <= s < b)
        out.append([a, b, ref])
    lost = sum(across(segs, b) for b in bounds[1:-1])
    return out, lost


def pcm_channel1(wav):
    """First channel of the far-field array as 16 kHz mono PCM16 bytes."""
    return subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", wav, "-af", "pan=mono|c0=c0", "-ar", str(SR),
                           "-c:a", "pcm_s16le", "-f", "s16le", "-"], check=True, capture_output=True).stdout


def write_flac(pcm, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    part = dst + ".part"
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "s16le", "-ar", str(SR), "-ac", "1", "-i", "-",
                    "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:a", "+bitexact", "-c:a", "flac", "-f", "flac",
                    part], input=pcm, check=True)
    os.replace(part, dst)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def pack(ids_by_part, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    lines = []
    for part, ids in ids_by_part.items():
        name = f"meeting-audio-{part}.tar"
        path = os.path.join(out_dir, name)
        with tarfile.open(path + ".part", "w", format=tarfile.PAX_FORMAT) as tar:
            for mid in sorted(ids):
                info = tar.gettarinfo(os.path.join(AUDIO, mid + ".flac"), arcname=f"audio/{mid}.flac")
                info.mtime, info.uid, info.gid, info.uname, info.gname, info.mode = 0, 0, 0, "", "", 0o644
                with open(os.path.join(AUDIO, mid + ".flac"), "rb") as fh:
                    tar.addfile(info, fh)
        os.replace(path + ".part", path)
        lines.append(f"{sha256_file(path)}  {name}\n")
        print(f"{name}: {os.path.getsize(path) / 1e9:.2f} GB")
    with open(os.path.join(HERE, "audio.sha256"), "w", encoding="utf-8") as fh:
        fh.writelines(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sets-only", action="store_true")
    ap.add_argument("--pack", metavar="DIR")
    args = ap.parse_args()
    if not args.sets_only and not shutil.which("ffmpeg"):
        sys.exit("needs ffmpeg (brew install ffmpeg), or --sets-only")
    ids_by_part = {}
    for part, cap in PARTS.items():
        far = os.path.join(RAW, f"{cap}_Ali", f"{cap}_Ali_far")
        grids = sorted(glob.glob(os.path.join(far, "textgrid_dir", "*.TextGrid")))
        if not grids:
            sys.exit(f"no TextGrid under {far}: download and unpack {cap}_Ali.tar.gz first (meeting/README.md)")
        rows, lost_all = [], 0.0
        for grid in grids:
            mid = os.path.basename(grid)[:-len(".TextGrid")]
            segs = turns(grid)
            ps, lost = pieces(segs)
            lost_all += lost
            row = {"id": mid, "part": part, "speakers": len({s[2] for s in segs}),
                   "chars": sum(len(p[2]) for p in ps), "pieces": ps}
            if not args.sets_only:
                wav = glob.glob(os.path.join(far, "audio_dir", mid + "_*.wav"))
                if len(wav) != 1:
                    sys.exit(f"{mid}: expected one far-field wav, found {wav}")
                pcm = pcm_channel1(wav[0])
                row["secs"] = round(len(pcm) / 2 / SR, 2)
                row["pcm_sha256"] = hashlib.sha256(pcm).hexdigest()
                write_flac(pcm, os.path.join(AUDIO, mid + ".flac"))
                if ps[-1][1] > row["secs"] + 1:
                    sys.exit(f"{mid}: transcript runs past the audio")
            rows.append(row)
            print(f"{mid}: {len(ps)} pieces, longest {max(b - a for a, b, _ in ps):.1f} s", flush=True)
        ids_by_part[part] = [r["id"] for r in rows]
        out = os.path.join(HERE, "sets", f"alimeeting_{part}.jsonl")
        old = {}
        if args.sets_only and os.path.exists(out):    # keep secs / sha from an earlier full build
            old = {r["id"]: r for r in map(json.loads, open(out, encoding="utf-8"))}
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, "w", encoding="utf-8") as fh:
            for row in rows:
                for key in ("secs", "pcm_sha256"):
                    if key not in row and key in old.get(row["id"], {}):
                        row[key] = old[row["id"]][key]
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        n = sum(len(r["pieces"]) for r in rows)
        print(f"{part}: {len(rows)} meetings, {n} pieces, {lost_all:.0f} s of speech run across cuts -> {out}")
    if args.pack:
        pack(ids_by_part, args.pack)


if __name__ == "__main__":
    main()
