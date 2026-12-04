"""语音 benchmark 的共用部分：目录、题表的读写、音频转换（只用标准库，Python 3.9+）。

音频一律是 16 kHz 单声道 PCM16。仓库里存 FLAC（无损，体积约 wav 的一半），送主控前在临时目录转回 PCM16。
转换用 ffmpeg，没有就用 macOS 自带的 afconvert；两个都没有就报错说明。
"""
import hashlib
import os
import shutil
import struct
import subprocess
import tempfile
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
SETS = os.path.join(HERE, "sets")
AUDIO = os.path.join(HERE, "audio")
RESULTS = os.path.join(HERE, "results")
SR = 16000
# 下载的原始数据放仓库外；LUOKE_BENCH_CACHE 可改
CACHE = os.path.expanduser(os.environ.get("LUOKE_BENCH_CACHE", "~/.cache/luoke-bench/voice"))


def tool():
    """返回 'ffmpeg' 或 'afconvert'；都没有就报错。"""
    if shutil.which("ffmpeg"):
        return "ffmpeg"
    if shutil.which("afconvert") or os.path.exists("/usr/bin/afconvert"):
        return "afconvert"
    raise SystemExit("找不到 ffmpeg，也找不到 afconvert（macOS 自带）：装一个 ffmpeg（brew install ffmpeg）再跑")


def to_pcm(src):
    """任意音频文件（flac、wav、mp3……）→ 16 kHz 单声道 PCM16 的字节。在新建的临时目录里转，不改原文件。"""
    with tempfile.TemporaryDirectory(prefix="luoke-voice-") as tmp:
        out = os.path.join(tmp, "a.wav")
        if tool() == "ffmpeg":
            subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", src, "-ac", "1", "-ar", str(SR),
                            "-c:a", "pcm_s16le", "-f", "wav", out], check=True)
        else:
            afc = shutil.which("afconvert") or "/usr/bin/afconvert"
            subprocess.run([afc, src, "-f", "WAVE", "-d", "LEI16@%d" % SR, "-c", "1", out], check=True,
                           stdout=subprocess.DEVNULL)
        with open(out, "rb") as f:
            return wav_pcm(f.read(), src)


def wav_pcm(raw, name="wav"):
    """WAV 文件的字节 → 里面的 PCM16 采样（要是 16 kHz 单声道）。自己读 RIFF 的块，不用 wave 模块：
    新的 macOS 上 afconvert 写的是扩展格式的头（格式号 65534），Python 3.12 以前的 wave 模块不认。"""
    if raw[:4] != b"RIFF" or raw[8:12] != b"WAVE":
        raise ValueError("不是 WAV：" + name)
    i, fmt = 12, None
    while i + 8 <= len(raw):
        tag, n = raw[i:i + 4], struct.unpack("<I", raw[i + 4:i + 8])[0]
        body = raw[i + 8:i + 8 + n]
        if tag == b"fmt " and n >= 16:
            code, channels, rate, _, _, bits = struct.unpack("<HHIIHH", body[:16])
            if code == 0xFFFE and n >= 26:          # 扩展格式：真正的格式号在后面的子格式里
                code = struct.unpack("<H", body[24:26])[0]
            fmt = (code, channels, rate, bits)
        elif tag == b"data":
            if fmt != (1, 1, SR, 16):
                raise ValueError("转换后的格式不对：%s（%r）" % (name, fmt))
            return body
        i += 8 + n + (n & 1)
    raise ValueError("WAV 里没有声音数据：" + name)


def write_flac(pcm, dst):
    """16 kHz 单声道 PCM16 → FLAC（无损）。ffmpeg 用 bitexact，不写编码器信息。"""
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="luoke-voice-") as tmp:
        wav = os.path.join(tmp, "a.wav")
        with wave.open(wav, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes(pcm)
        part = dst + ".part"
        if tool() == "ffmpeg":
            subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", wav, "-map_metadata", "-1",
                            "-fflags", "+bitexact", "-flags:a", "+bitexact", "-c:a", "flac", "-f", "flac", part], check=True)
        else:
            afc = shutil.which("afconvert") or "/usr/bin/afconvert"
            subprocess.run([afc, wav, "-f", "flac", "-d", "flac", part], check=True, stdout=subprocess.DEVNULL)
        os.replace(part, dst)


def sha(pcm):
    return hashlib.sha256(pcm).hexdigest()[:16]


def audio_path(part, item_id):
    return os.path.join(AUDIO, part, item_id + ".flac")


def read_set(name):
    """题表：UTF-8 TSV，第一行（不以 # 开头的第一行）是列名，# 开头的是说明。字段里的 \\n 是换行。"""
    path = os.path.join(SETS, name + ".tsv")
    rows, header = [], None
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if not line.strip() or line.startswith("#"):
                continue
            cells = [c.replace("\\n", "\n") for c in line.split("\t")]
            if header is None:
                header = cells
                continue
            cells += [""] * (len(header) - len(cells))
            rows.append(dict(zip(header, cells)))
    return rows


def write_set(name, header, rows, comment):
    path = os.path.join(SETS, name + ".tsv")
    with open(path, "w", encoding="utf-8") as f:
        for c in comment.strip().splitlines():
            f.write("# " + c + "\n")
        f.write("\t".join(header) + "\n")
        for r in rows:
            f.write("\t".join(str(r.get(h, "")).replace("\t", " ").replace("\n", "\\n") for h in header) + "\n")
    return path


def file_sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()[:16]
