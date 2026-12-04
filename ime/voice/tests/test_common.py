"""python3 -m unittest discover -s ime/voice/tests"""
import io
import os
import struct
import sys
import unittest
import wave

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import common  # noqa: E402

PCM = struct.pack("<8h", 0, 1, -1, 32767, -32768, 100, -100, 7)


def plain(rate=16000, channels=1):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(channels)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(PCM)
    return buf.getvalue()


def extensible(pad_chunk=True):
    """afconvert 在新的 macOS 上写的那种头：格式号 65534，后面带子格式；data 前面还有一个补位的块。"""
    sub = struct.pack("<H", 1) + bytes.fromhex("000000001000800000aa00389b71")
    fmt = struct.pack("<HHIIHH", 0xFFFE, 1, 16000, 32000, 2, 16) + struct.pack("<HHI", 22, 16, 4) + sub
    chunks = b"fmt " + struct.pack("<I", len(fmt)) + fmt
    if pad_chunk:
        chunks += b"FLLR" + struct.pack("<I", 5) + b"\0" * 5 + b"\0"        # 奇数长的块后面补一个字节
    chunks += b"data" + struct.pack("<I", len(PCM)) + PCM
    return b"RIFF" + struct.pack("<I", 4 + len(chunks)) + b"WAVE" + chunks


class WavTest(unittest.TestCase):
    def test_plain_header(self):
        self.assertEqual(common.wav_pcm(plain()), PCM)

    def test_extensible_header_with_other_chunks(self):
        self.assertEqual(common.wav_pcm(extensible()), PCM)
        self.assertEqual(common.wav_pcm(extensible(pad_chunk=False)), PCM)

    def test_wrong_format_is_refused(self):
        for raw in (plain(rate=8000), plain(channels=2), b"RIFF\0\0\0\0AVI ", b"", extensible()[:60]):
            with self.assertRaises(ValueError):
                common.wav_pcm(raw)


if __name__ == "__main__":
    unittest.main()
