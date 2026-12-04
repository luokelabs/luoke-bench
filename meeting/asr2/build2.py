"""Builds the second meeting-ASR sets: sound-quality variants of 6 AliMeeting test meetings, ASCEND code-switching
short utterances, and the reference RTTM (who spoke when) of the 20 AliMeeting test meetings.

    python3 -I meeting/asr2/build2.py --parts variants,rttm                     # stdlib + ffmpeg
    ~/.cache/luoke-bench/venv/bin/python -I meeting/asr2/build2.py --parts ascend   # needs pyarrow
    python3 -I meeting/asr2/build2.py --parts variants --sets-only             # only the jsonl, keeps secs / sha
    python3 -I meeting/asr2/build2.py --pack DIR                              # release archives meeting-audio2-*.tar

<cache> is $LUOKE_BENCH_CACHE, else ~/.cache/luoke-bench. Audio goes to <cache>/meeting/audio2/.

variants: input is <cache>/meeting/audio/<id>.flac (meeting/get_audio.py or asr/build.py). Every variant keeps the
length and timing of the original (checked by cross-correlation; for table, with a click through the same filter), so the pieces and references of asr/sets are reused
as they are. All parameters are below and fixed; the random parts use fixed seeds. The PCM sha256 of each output is
written into the set; another ffmpeg / libopus version may give slightly different samples, so the release archive,
not a rebuild, is the reference copy.

  online  "online meeting": light echo (aecho 0.9:0.9:120:0.2), Opus 16 kbps (libopus, application voip, 20 ms frames,
          16 kHz), decoded back; then 2% of the 20 ms frames are zeroed (independent, seed per meeting) as a stand-in
          for packet loss without concealment.
  phone   "phone call": band 300-3400 Hz, 8 kHz, G.711 mu-law (ffmpeg has no AMR-NB encoder here), decoded and
          resampled back to 16 kHz.
  table   "phone lying on the table": convolved with a synthetic room impulse response (direct path + 4 early
          reflections + exponential tail, RT60 0.45 s, seed fixed), 10 dB quieter, plus pink noise (anoisesrc, seed
          fixed) at 15 dB below the speech level (speech = RMS inside the reference turns of that meeting).

ascend: CAiRE/ASCEND (CC BY-SA 4.0) test split at the commit pinned in ime/voice/fetch.py. Its utterances come
without timestamps and are stored grouped by speaker (all of one speaker's turns, then the other's), so the
conversation cannot be put back together; we take 40 longer code-switched utterances instead (see ascend()).

rttm: one file per AliMeeting test meeting from the TextGrid speaker tiers (overlapping turns of one speaker merged).
"""
import argparse
import array
import glob
import hashlib
import json
import math
import os
import random
import shutil
import subprocess
import sys
import tarfile
import tempfile
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
MEETING = os.path.dirname(HERE)
BENCH = os.path.dirname(MEETING)
sys.path.insert(0, os.path.join(MEETING, "asr"))
import build as asr_build  # noqa: E402  meeting/asr/build.py: turns(), the TextGrid reader

CACHE = os.path.abspath(os.path.expanduser(os.environ.get("LUOKE_BENCH_CACHE") or "~/.cache/luoke-bench"))
AUDIO = os.path.join(CACHE, "meeting", "audio")
AUDIO2 = os.path.join(CACHE, "meeting", "audio2")
RAW = os.path.join(CACHE, "meeting", "raw")
SETS = os.path.join(HERE, "sets")
RTTM = os.path.join(HERE, "rttm")
SR = 16000
SEED = 20261125

# 6 test meetings: 2 per speaker count, from different rooms where the test set has them (all 3-person meetings
# are in room R8008), lowest meeting number first.
MEETINGS = ["R8002_M8002", "R8004_M8005", "R8008_M8014", "R8008_M8015", "R8009_M8021", "R8009_M8022"]
VARIANTS = ["online", "phone", "table"]
ONLINE_ECHO = "aecho=0.9:0.9:120:0.2"
ONLINE_KBPS, LOSS, FRAME_MS = 16, 0.02, 20
PHONE_BAND = "highpass=f=300,lowpass=f=3400"
TABLE_RT60, TABLE_GAIN_DB, TABLE_SNR_DB = 0.45, -10.0, 15.0

ASCEND_REPO = "CAiRE/ASCEND"
ASCEND_N, ASCEND_MIN, ASCEND_MAX = 40, 4.0, 20.0
MARKS = "[]<>{}()#*"


# ---------------- ffmpeg helpers ----------------

def ff(args, data=None):
    return subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-filter_threads", "1", *args], input=data,
                          check=True, capture_output=True).stdout


RAW_IN = ["-f", "s16le", "-ar", str(SR), "-ac", "1", "-i", "-"]
RAW_OUT = ["-ac", "1", "-ar", str(SR), "-c:a", "pcm_s16le", "-f", "s16le", "-"]
EXACT = ["-fflags", "+bitexact", "-flags:a", "+bitexact"]


def fit(pcm, n):
    return pcm[:n] if len(pcm) >= n else pcm + b"\0" * (n - len(pcm))


def samples(pcm):
    a = array.array("h")
    a.frombytes(pcm)
    if sys.byteorder != "little":
        a.byteswap()
    return a


def rms(a, spans=None):
    tot, n = 0, 0
    for s, e in spans or [(0, len(a))]:
        seg = a[s:e]
        tot += sum(x * x for x in seg)
        n += len(seg)
    return math.sqrt(tot / max(1, n))


def lag_ms(orig, new, around):
    """Best lag (ms, within +-10 ms) of new against orig on 1 s of speech starting at sample `around`."""
    a, b = samples(orig), samples(new)
    w, best = a[around:around + SR], None
    for d in range(-160, 161):
        seg = b[around + d:around + d + SR]
        if len(seg) < SR:
            continue
        c = sum(x * y for x, y in zip(w, seg))
        if best is None or c > best[0]:
            best = (c, d)
    return round(best[1] / SR * 1000, 2)


# ---------------- variants ----------------

def online(pcm, mid):
    enc = ff(RAW_IN + ["-af", ONLINE_ECHO, "-c:a", "libopus", "-b:a", f"{ONLINE_KBPS}k", "-application", "voip",
                       "-frame_duration", str(FRAME_MS), "-ar", str(SR)] + EXACT + ["-f", "ogg", "-"], pcm)
    out = bytearray(fit(ff(["-f", "ogg", "-i", "-"] + RAW_OUT, enc), len(pcm)))
    rng = random.Random(f"{SEED}:{mid}:loss")
    step = SR * FRAME_MS // 1000 * 2
    dropped = 0
    for i in range(0, len(out), step):
        if rng.random() < LOSS:
            out[i:i + step] = bytes(len(out[i:i + step]))
            dropped += 1
    return bytes(out), {"frames_dropped": dropped}


def phone(pcm, mid):
    nb = ff(RAW_IN + ["-af", PHONE_BAND, "-ar", "8000", "-c:a", "pcm_mulaw", "-f", "mulaw", "-"], pcm)
    return fit(ff(["-f", "mulaw", "-ar", "8000", "-ac", "1", "-i", "-"] + RAW_OUT, nb), len(pcm)), {}


def room_ir(path):
    """Synthetic small-room impulse response, 32-bit WAV. Same bytes every time (fixed seed)."""
    rng = random.Random(f"{SEED}:ir")
    n = int(0.5 * SR)
    h = [0.0] * n
    h[0] = 1.0
    for ms, amp in ((7, 0.5), (11, 0.4), (17, 0.3), (23, 0.25)):
        h[int(ms * SR / 1000)] += amp * (1 if rng.random() < 0.5 else -1)
    start = int(0.02 * SR)
    for i in range(start, n):
        t = i / SR
        h[i] += 0.08 * rng.gauss(0, 1) * math.exp(-6.9 * t / TABLE_RT60)
    peak = max(abs(x) for x in h)
    ints = array.array("i", (int(round(x / peak * 0.9 * 2147483647)) for x in h))
    if sys.byteorder != "little":
        ints.byteswap()
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(4)
        w.setframerate(SR)
        w.writeframes(ints.tobytes())


def noise_rms(tmp):
    pcm = ff(["-f", "lavfi", "-i", f"anoisesrc=color=pink:amplitude=0.5:seed={SEED}:sample_rate={SR}:duration=120"]
             + RAW_OUT)
    return rms(samples(pcm))


def table(pcm, mid, tmp, spans, nrms):
    ir = os.path.join(tmp, "ir.wav")
    if not os.path.exists(ir):
        room_ir(ir)
    src = os.path.join(tmp, "in.raw")
    with open(src, "wb") as fh:
        fh.write(pcm)
    reverb = ["-i", ir, "-filter_complex", f"[0:a][1:a]afir=gtype=none:irnorm=-1,volume={TABLE_GAIN_DB}dB[a]",
              "-map", "[a]"] + RAW_OUT
    wet = fit(ff(["-f", "s16le", "-ar", str(SR), "-ac", "1", "-i", src] + reverb), len(pcm))
    # The reflections shift the cross-correlation peak, so the timing check of this variant is a click through the
    # same filter: its direct path must come out at the same sample.
    click = array.array("h", [0] * SR)
    click[SR // 2] = 20000
    with open(src, "wb") as fh:
        fh.write(click.tobytes())
    y = samples(ff(["-f", "s16le", "-ar", str(SR), "-ac", "1", "-i", src] + reverb))
    lag = round((max(range(len(y)), key=lambda i: abs(y[i])) - SR // 2) / SR * 1000, 2)
    srms = rms(samples(wet), spans)
    gain = srms / nrms * 10 ** (-TABLE_SNR_DB / 20)
    with open(src, "wb") as fh:
        fh.write(wet)
    secs = len(pcm) / 2 / SR + 1
    out = ff(["-f", "s16le", "-ar", str(SR), "-ac", "1", "-i", src, "-f", "lavfi", "-i",
              f"anoisesrc=color=pink:amplitude=0.5:seed={SEED}:sample_rate={SR}:duration={secs:.2f}",
              "-filter_complex", f"[1:a]volume={gain:.8f}[n];[0:a][n]amix=inputs=2:normalize=0:duration=first[a]",
              "-map", "[a]"] + RAW_OUT)
    return fit(out, len(pcm)), {"speech_rms": round(srms, 1), "noise_gain": round(gain, 6), "lag_ms": lag}


def flac(pcm, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    asr_build.write_flac(pcm, dst)


def build_variants(sets_only):
    rows_in = {r["id"]: r for r in map(json.loads, open(os.path.join(MEETING, "asr", "sets", "alimeeting_test.jsonl"),
                                                         encoding="utf-8"))}
    out_path = os.path.join(SETS, "variants.jsonl")
    old = {}
    if os.path.exists(out_path):
        old = {(r["id"], r["variant"]): r for r in map(json.loads, open(out_path, encoding="utf-8"))}
    rows = []
    with tempfile.TemporaryDirectory(prefix="luoke-asr2-") as tmp:
        nrms = None if sets_only else noise_rms(tmp)
        for mid in MEETINGS:
            base = rows_in[mid]
            pcm = spans = None
            if not sets_only:
                pcm = asr_build.pcm_channel1(os.path.join(AUDIO, mid + ".flac"))
                if hashlib.sha256(pcm).hexdigest() != base["pcm_sha256"]:
                    sys.exit(f"{mid}: original audio does not match asr/sets (pcm_sha256)")
                grid = os.path.join(RAW, "Test_Ali", "Test_Ali_far", "textgrid_dir", mid + ".TextGrid")
                spans = [(int(s * SR), int(e * SR)) for s, e, _, _ in asr_build.turns(grid)]
                probe = spans[len(spans) // 2][0]
            for v in VARIANTS:
                row = {"id": mid, "variant": v, "part": base["part"], "speakers": base["speakers"],
                       "chars": base["chars"], "pieces": base["pieces"], "orig_pcm_sha256": base["pcm_sha256"]}
                if sets_only:
                    for k in ("secs", "pcm_sha256", "info"):
                        if k in old.get((mid, v), {}):
                            row[k] = old[(mid, v)][k]
                else:
                    if v == "online":
                        out, info = online(pcm, mid)
                    elif v == "phone":
                        out, info = phone(pcm, mid)
                    else:
                        out, info = table(pcm, mid, tmp, spans, nrms)
                    lag = info.pop("lag_ms") if "lag_ms" in info else lag_ms(pcm, out, probe)
                    if abs(lag) > 2:
                        sys.exit(f"{mid} {v}: output is {lag} ms off the original")
                    info["lag_ms"] = lag
                    flac(out, os.path.join(AUDIO2, f"{mid}__{v}.flac"))
                    row["secs"] = round(len(out) / 2 / SR, 2)
                    row["pcm_sha256"] = hashlib.sha256(out).hexdigest()
                    row["info"] = info
                    print(f"{mid} {v}: {info}", flush=True)
                rows.append(row)
    os.makedirs(SETS, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    n = sum(len(r["pieces"]) for r in rows)
    print(f"variants: {len(rows)} rows ({len(MEETINGS)} meetings x {len(VARIANTS)}), {n} pieces -> {out_path}")


# ---------------- ASCEND ----------------

def ascend():
    sys.path.insert(0, os.path.join(BENCH, "ime", "voice"))
    import fetch  # ime/voice/fetch.py: pinned revision, download, parquet, audio conversion
    pq = fetch.need_pyarrow()
    p = fetch.download(ASCEND_REPO, "main/test-00000-of-00001.parquet", os.path.join(CACHE, "voice", "raw", "ascend"))
    used = set()
    for line in open(os.path.join(BENCH, "ime", "voice", "sets", "ascend.tsv"), encoding="utf-8"):
        bits = line.rstrip("\n").split("\t")
        if not line.startswith("#") and len(bits) > 3 and bits[0] != "id":
            used.add(bits[3])
    t = pq.read_table(p, columns=["id", "transcription", "duration", "language", "original_speaker_id",
                                  "session_id", "topic"]).to_pylist()
    groups = {}
    for r in t:
        s = r["transcription"].strip()
        if (r["language"] != "mixed" or not ASCEND_MIN <= r["duration"] <= ASCEND_MAX or r["id"] in used
                or any(c in s for c in MARKS) or not any(fetch.is_cjk(c) for c in s)
                or not any("a" <= c.lower() <= "z" for c in s)):
            continue
        groups.setdefault((r["session_id"], r["original_speaker_id"]), []).append(r)
    rng = random.Random(SEED)
    keys = sorted(groups)
    for k in keys:
        groups[k].sort(key=lambda r: r["id"])
        rng.shuffle(groups[k])
    chosen, i = [], 0
    while len(chosen) < ASCEND_N:                      # take in turn from each session x speaker
        k = keys[i % len(keys)]
        if groups[k]:
            chosen.append(groups[k].pop())
        i += 1
        if i > 10000:
            sys.exit("not enough ASCEND utterances")
    chosen.sort(key=lambda r: r["id"])
    names = {r["id"]: "a%02d" % (n + 1) for n, r in enumerate(chosen)}
    want = {r["id"]: r for r in chosen}
    rows = []
    with tempfile.TemporaryDirectory(prefix="luoke-ascend-") as work:
        for r in pq.read_table(p, columns=["id", "audio"]).to_pylist():
            if r["id"] not in want:
                continue
            a = r["audio"]
            pcm = fetch.convert_bytes(a["bytes"], os.path.splitext(a.get("path") or "x.wav")[1] or ".wav", work)
            m = want[r["id"]]
            aid = names[r["id"]]
            flac(pcm, os.path.join(AUDIO2, f"ascend_{aid}.flac"))
            secs = round(len(pcm) / 2 / SR, 2)
            ref = m["transcription"].strip()
            rows.append({"id": f"ascend_{aid}", "variant": "mixed", "part": "ascend", "speakers": 1,
                         "chars": len(ref), "pieces": [[0.0, secs, ref]], "secs": secs,
                         "pcm_sha256": hashlib.sha256(pcm).hexdigest(),
                         "source": f"{ASCEND_REPO}@{fetch.REV[ASCEND_REPO][:7]}:test/{r['id']}",
                         "session": m["session_id"], "speaker": m["original_speaker_id"], "topic": m["topic"]})
    rows.sort(key=lambda r: r["id"])
    out = os.path.join(SETS, "ascend_mixed.jsonl")
    os.makedirs(SETS, exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"ascend: {len(rows)} utterances, {sum(r['secs'] for r in rows) / 60:.1f} min -> {out}")


# ---------------- RTTM ----------------

def merged(turns):
    by = {}
    for s, e, spk, _ in turns:
        by.setdefault(spk, []).append([s, e])
    out = []
    for spk, segs in by.items():
        segs.sort()
        cur = [segs[0]]
        for s, e in segs[1:]:
            if s <= cur[-1][1]:
                cur[-1][1] = max(cur[-1][1], e)
            else:
                cur.append([s, e])
        out += [(s, e, spk) for s, e in cur]
    return sorted(out)


def build_rttm():
    import der
    grids = sorted(glob.glob(os.path.join(RAW, "Test_Ali", "Test_Ali_far", "textgrid_dir", "*.TextGrid")))
    if not grids:
        sys.exit("no TextGrid: unpack Test_Ali.tar.gz under <cache>/meeting/raw (meeting/README.md)")
    os.makedirs(RTTM, exist_ok=True)
    for grid in grids:
        mid = os.path.basename(grid)[:-len(".TextGrid")]
        segs = merged(asr_build.turns(grid))
        with open(os.path.join(RTTM, mid + ".rttm"), "w", encoding="utf-8") as fh:
            der.write_rttm(fh, mid, segs)
        print(f"{mid}: {len(segs)} segments, {len({s[2] for s in segs})} speakers")


# ---------------- release ----------------

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def pack(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    lines = []
    for part, setname in (("variants", "variants.jsonl"), ("ascend", "ascend_mixed.jsonl")):
        rows = [json.loads(x) for x in open(os.path.join(SETS, setname), encoding="utf-8")]
        files = sorted(f"{r['id']}__{r['variant']}.flac" if part == "variants" else f"{r['id']}.flac" for r in rows)
        name = f"meeting-audio2-{part}.tar"
        path = os.path.join(out_dir, name)
        with tarfile.open(path + ".part", "w", format=tarfile.PAX_FORMAT) as tar:
            for f in files:
                src = os.path.join(AUDIO2, f)
                info = tar.gettarinfo(src, arcname=f"audio2/{f}")
                info.mtime, info.uid, info.gid, info.uname, info.gname, info.mode = 0, 0, 0, "", "", 0o644
                with open(src, "rb") as fh:
                    tar.addfile(info, fh)
        os.replace(path + ".part", path)
        lines.append(f"{sha256_file(path)}  {name}\n")
        print(f"{name}: {len(files)} files, {os.path.getsize(path) / 1e9:.2f} GB")
    with open(os.path.join(HERE, "audio2.sha256"), "w", encoding="utf-8") as fh:
        fh.writelines(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--parts", default="")
    ap.add_argument("--sets-only", action="store_true")
    ap.add_argument("--pack", metavar="DIR")
    a = ap.parse_args()
    parts = [p for p in a.parts.split(",") if p]
    if not a.sets_only and not shutil.which("ffmpeg") and set(parts) & {"variants", "ascend"}:
        sys.exit("needs ffmpeg (brew install ffmpeg)")
    sys.path.insert(0, HERE)
    if "variants" in parts:
        build_variants(a.sets_only)
    if "ascend" in parts:
        ascend()
    if "rttm" in parts:
        build_rttm()
    if a.pack:
        pack(a.pack)


if __name__ == "__main__":
    main()
