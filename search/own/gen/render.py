"""Writers for every file type in the corpus. Each records what it made (kind, pages, seconds, time) in `Corpus.files`.

Only macOS's own fonts and voices are used (STHeiti, Songti, Hiragino Sans GB; `say`), and ffmpeg for sound and film.
Everything is drawn or written here from text in the gen/c*.py modules: no file of anyone's is read.
"""
import datetime as dt
import html
import io
import json
import math
import os
import random
import shutil
import subprocess
import tempfile
import zipfile

from PIL import Image, ImageDraw, ImageFilter, ImageFont

TZ = dt.timezone(dt.timedelta(hours=8))   # all times are Asia/Shanghai; the questions' since / until too
NOW = dt.datetime(2026, 11, 10, 10, 0, tzinfo=TZ)   # "today" for the questions ("上个月" is October 2026)

FONTS = {
    "hei": ("/System/Library/Fonts/STHeiti Light.ttc", 1),
    "heib": ("/System/Library/Fonts/STHeiti Medium.ttc", 1),
    "song": ("/System/Library/Fonts/Supplemental/Songti.ttc", 3),
    "songb": ("/System/Library/Fonts/Supplemental/Songti.ttc", 1),
    "ui": ("/System/Library/Fonts/Hiragino Sans GB.ttc", 0),
    "uib": ("/System/Library/Fonts/Hiragino Sans GB.ttc", 1),
    "mono": ("/System/Library/Fonts/Menlo.ttc", 0),
}
_font_cache = {}


def font(name, size):
    key = (name, size)
    if key not in _font_cache:
        path, index = FONTS[name]
        _font_cache[key] = ImageFont.truetype(path, size, index=index)
    return _font_cache[key]


def when(text):
    """'2026-10-08 15:12' (Asia/Shanghai) -> aware datetime."""
    return dt.datetime.strptime(text, "%Y-%m-%d %H:%M").replace(tzinfo=TZ)


def shot_name(t):
    """macOS's Chinese screenshot name: 截屏2026-10-08 下午3.12.45.png."""
    half = "上午" if t.hour < 12 else "下午"
    hour = t.hour % 12 or 12
    return f"截屏{t:%Y-%m-%d} {half}{hour}.{t:%M}.{t:%S}.png"


def wrap(text, fnt, width, draw=None):
    """Lines of `text` that fit `width` pixels (CJK breaks anywhere, Latin words kept whole where possible)."""
    lines = []
    for para in text.split("\n"):
        line = ""
        for ch in para:
            trial = line + ch
            if fnt.getlength(trial) <= width:
                line = trial
                continue
            # keep a Latin word whole
            cut = len(line)
            if ch.isascii() and ch != " " and " " in line:
                cut = line.rfind(" ") + 1
            lines.append(line[:cut].rstrip())
            line = line[cut:] + ch
        lines.append(line)
    return lines


class Corpus:
    def __init__(self, root, seed=20261110):
        self.root = root
        self.files = {}      # relative path -> {kind, time, pages, seconds, segments}
        self.segments = {}   # name -> (start, end) seconds in a recording or film
        self.rng = random.Random(seed)
        self.tmp = tempfile.mkdtemp(prefix="luoke-own-")
        self.voices = available_voices()

    def path(self, rel):
        full = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        return full

    def add(self, rel, kind, t, **info):
        assert rel not in self.files, f"twice: {rel}"
        self.files[rel] = {"kind": kind, "time": t.isoformat(), **info}

    # ---------------------------------------------------------------- text-like

    def text(self, rel, body, t):
        with open(self.path(rel), "w", encoding="utf-8") as f:
            f.write(body.strip() + "\n")
        self.add(rel, "doc", t)

    def html(self, rel, title, body, t):
        paras = "".join(f"<p>{html.escape(p)}</p>\n" for p in body.strip().split("\n") if p.strip())
        doc = (f'<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><title>{html.escape(title)}</title>'
               f"</head><body><h1>{html.escape(title)}</h1>\n{paras}</body></html>\n")
        with open(self.path(rel), "w", encoding="utf-8") as f:
            f.write(doc)
        self.add(rel, "doc", t)

    def rtf(self, rel, body, t):
        def esc(s):
            out = []
            for ch in s:
                if ch in "\\{}":
                    out.append("\\" + ch)
                elif ord(ch) < 128:
                    out.append(ch)
                else:
                    code = ord(ch)
                    out.append(f"\\u{code if code < 32768 else code - 65536}?")
            return "".join(out)
        paras = "".join(esc(p) + "\\par\n" for p in body.strip().split("\n"))
        doc = "{\\rtf1\\ansi\\ansicpg936\\deff0{\\fonttbl{\\f0\\fnil STHeiti;}}\\f0\\fs24\n" + paras + "}\n"
        with open(self.path(rel), "w", encoding="ascii") as f:
            f.write(doc)
        self.add(rel, "doc", t)

    def odt(self, rel, body, t):
        paras = "".join(f"<text:p>{html.escape(p)}</text:p>" for p in body.strip().split("\n"))
        content = ('<?xml version="1.0" encoding="UTF-8"?><office:document-content '
                   'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
                   'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" office:version="1.2">'
                   f"<office:body><office:text>{paras}</office:text></office:body></office:document-content>")
        manifest = ('<?xml version="1.0" encoding="UTF-8"?><manifest:manifest '
                    'xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0" manifest:version="1.2">'
                    '<manifest:file-entry manifest:full-path="/" manifest:media-type="application/vnd.oasis.opendocument.text"/>'
                    '<manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/>'
                    "</manifest:manifest>")
        with zipfile.ZipFile(self.path(rel), "w") as z:
            z.writestr(zipfile.ZipInfo("mimetype", (2026, 1, 1, 0, 0, 0)), "application/vnd.oasis.opendocument.text",
                       compress_type=zipfile.ZIP_STORED)
            z.writestr(zipfile.ZipInfo("content.xml", (2026, 1, 1, 0, 0, 0)), content, compress_type=zipfile.ZIP_DEFLATED)
            z.writestr(zipfile.ZipInfo("META-INF/manifest.xml", (2026, 1, 1, 0, 0, 0)), manifest,
                       compress_type=zipfile.ZIP_DEFLATED)
        self.add(rel, "doc", t)

    def csv(self, rel, rows, t, sep=","):
        import csv as csvmod
        with open(self.path(rel), "w", encoding="utf-8-sig", newline="") as f:
            w = csvmod.writer(f, delimiter=sep)
            w.writerows(rows)
        self.add(rel, "doc", t)

    # ---------------------------------------------------------------- office

    def docx(self, rel, body, t, title=None):
        """`body`: paragraphs; a line starting with '# ' is a heading, '| a | b |' lines make a table."""
        from docx import Document
        doc = Document()
        cp = doc.core_properties
        cp.author, cp.last_modified_by, cp.title, cp.subject, cp.keywords, cp.comments = "chen", "chen", "", "", "", ""
        cp.created = cp.modified = t.astimezone(dt.timezone.utc).replace(tzinfo=None)
        cp.revision = 1
        if title:
            doc.add_heading(title, level=1)
        table_rows = []

        def flush():
            if table_rows:
                tbl = doc.add_table(rows=len(table_rows), cols=len(table_rows[0]))
                tbl.style = "Table Grid"
                for i, r in enumerate(table_rows):
                    for j, c in enumerate(r):
                        tbl.cell(i, j).text = c
                table_rows.clear()
        for line in body.strip().split("\n"):
            line = line.strip()
            if line.startswith("|"):
                table_rows.append([c.strip() for c in line.strip("|").split("|")])
                continue
            flush()
            if not line:
                continue
            if line.startswith("# "):
                doc.add_heading(line[2:], level=2)
            else:
                doc.add_paragraph(line)
        flush()
        doc.save(self.path(rel))
        self.add(rel, "doc", t)

    def xlsx(self, rel, sheets, t):
        """`sheets`: {name: rows}."""
        from openpyxl import Workbook
        wb = Workbook()
        wb.properties.creator = "chen"
        wb.properties.lastModifiedBy = "chen"
        wb.properties.title = None
        wb.properties.created = wb.properties.modified = t.astimezone(dt.timezone.utc).replace(tzinfo=None)
        first = True
        for name, rows in sheets.items():
            ws = wb.active if first else wb.create_sheet()
            ws.title = name
            first = False
            for r in rows:
                ws.append(list(r))
        wb.save(self.path(rel))
        self.add(rel, "doc", t, sheets=list(sheets))

    def pptx(self, rel, slides, t):
        """`slides`: [(title, [bullets], notes or None)]; slide numbers are 1-based in `pages`."""
        from pptx import Presentation
        from pptx.util import Pt
        prs = Presentation()
        prs.core_properties.author = "chen"
        prs.core_properties.last_modified_by = "chen"
        prs.core_properties.title = ""
        prs.core_properties.created = prs.core_properties.modified = t.astimezone(dt.timezone.utc).replace(tzinfo=None)
        for title, bullets, notes in slides:
            s = prs.slides.add_slide(prs.slide_layouts[1] if bullets else prs.slide_layouts[0])
            s.shapes.title.text = title
            if bullets:
                tf = s.placeholders[1].text_frame
                tf.text = bullets[0]
                for b in bullets[1:]:
                    p = tf.add_paragraph()
                    p.text = b
                for p in tf.paragraphs:
                    for r in p.runs:
                        r.font.size = Pt(20)
            elif len(s.placeholders) > 1:
                s.placeholders[1].text = ""
            if notes:
                s.notes_slide.notes_text_frame.text = notes
        prs.save(self.path(rel))
        self.add(rel, "doc", t, pages=len(slides))

    # ---------------------------------------------------------------- PDF

    def pdf_text(self, rel, pages, t, font_name="song"):
        """A PDF with a text layer. `pages`: [[paragraph, ...], ...]; a paragraph starting with '# ' is a heading."""
        from reportlab.lib.pagesizes import A4
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
        from reportlab.pdfgen import canvas
        for key in ("song", "songb", "hei", "heib"):
            if key not in pdfmetrics.getRegisteredFontNames():
                path, index = FONTS[key]
                pdfmetrics.registerFont(TTFont(key, path, subfontIndex=index))
        c = canvas.Canvas(self.path(rel), pagesize=A4, invariant=1)
        c.setTitle("")
        c.setAuthor("")
        c.setCreator("")
        c.setProducer("")
        width, height = A4
        bold = font_name + "b" if font_name in ("song", "hei") else font_name
        for n, paras in enumerate(pages, 1):
            y = height - 72
            for para in paras:
                if para.startswith("# "):
                    size, fname, text = 16, bold, para[2:]
                elif para.startswith("## "):
                    size, fname, text = 12.5, bold, para[3:]
                else:
                    size, fname, text = 10.5, font_name, para
                for line in self._pdf_wrap(text, fname, size, width - 144):
                    if y < 72:
                        raise ValueError(f"{rel} page {n} overflows")
                    c.setFont(fname, size)
                    c.drawString(72, y, line)
                    y -= size * 1.7
                y -= size * 0.6
            c.setFont(font_name, 8.5)
            c.drawCentredString(width / 2, 36, f"第 {n} 页 共 {len(pages)} 页")
            c.showPage()
        c.save()
        self.add(rel, "pdf", t, pages=len(pages))

    @staticmethod
    def _pdf_wrap(text, fname, size, width):
        from reportlab.pdfbase.pdfmetrics import stringWidth
        lines, line = [], ""
        for ch in text:
            if stringWidth(line + ch, fname, size) > width:
                lines.append(line)
                line = ch
            else:
                line += ch
        lines.append(line)
        return lines

    def pdf_scan(self, rel, pages, t, stamp=None):
        """A scanned PDF: each page drawn on paper, tilted, with noise; no text layer. `pages` like pdf_text;
        `stamp`: (text, page index) for a red round seal."""
        images = []
        for n, paras in enumerate(pages):
            img = self._paper(paras, stamp[0] if stamp and stamp[1] == n else None)
            images.append(img)
        images[0].save(self.path(rel), "PDF", resolution=150.0, save_all=True, append_images=images[1:], title=None,
                       producer=None, creator=None)
        self.add(rel, "pdf", t, pages=len(pages), scanned=True)

    def _paper(self, paras, stamp):
        rng = self.rng
        W, H = 1240, 1754
        img = Image.new("L", (W, H), 246)
        d = ImageDraw.Draw(img)
        y = 140
        for para in paras:
            if para.startswith("# "):
                f, text, gap = font("songb", 44), para[2:], 30
                for line in wrap(text, f, W - 240):
                    d.text(((W - f.getlength(line)) / 2, y), line, font=f, fill=25)
                    y += 66
                y += gap
                continue
            if para.startswith("## "):
                f, text = font("heib", 32), para[3:]
            else:
                f, text = font("song", 30), para
            for line in wrap(text, f, W - 240):
                d.text((120, y), line, font=f, fill=30)
                y += 48
            y += 16
        if y > H - 100:
            raise ValueError("scan page overflows")
        if stamp:
            cx, cy, r = W - 330, y + 40 if y + 200 < H else H - 260, 110
            red = Image.new("L", (W, H), 0)
            rd = ImageDraw.Draw(red)
            rd.ellipse((cx - r, cy - r, cx + r, cy + r), outline=255, width=8)
            f = font("songb", 30)
            rd.text((cx - f.getlength(stamp) / 2, cy - 18), stamp, font=f, fill=255)
            rgb = Image.merge("RGB", (img, img, img))
            rgb.paste((200, 40, 40), mask=red.point(lambda v: int(v * 0.8)))
            img = rgb.convert("L")
        img = img.rotate(rng.uniform(-1.6, 1.6), resample=Image.BICUBIC, fillcolor=235, expand=False)
        px = img.load()
        for _ in range(9000):   # dust
            x, yy = rng.randrange(W), rng.randrange(H)
            px[x, yy] = max(0, px[x, yy] - rng.randrange(40, 120))
        shade = Image.linear_gradient("L").rotate(90).resize((W, H)).point(lambda v: int(v * 0.10))
        img = Image.composite(Image.new("L", (W, H), 0), img, shade)   # a scanner's uneven light
        img = img.filter(ImageFilter.GaussianBlur(0.6))
        buf = io.BytesIO()
        img.save(buf, "JPEG", quality=62)
        return Image.open(io.BytesIO(buf.getvalue())).convert("L")

    # ---------------------------------------------------------------- pictures

    def png(self, rel, img, t, kind):
        img.save(self.path(rel), "PNG", optimize=True)
        self.add(rel, kind, t, size=list(img.size))

    def jpg(self, rel, img, t, kind="image", exif_time=True):
        exif = Image.Exif()
        if exif_time:
            exif[0x8769] = {0x9003: t.strftime("%Y:%m:%d %H:%M:%S"), 0x9011: "+08:00"}   # DateTimeOriginal
        img.convert("RGB").save(self.path(rel), "JPEG", quality=85, exif=exif)
        self.add(rel, kind, t, size=list(img.size))

    # ---------------------------------------------------------------- sound and film

    def _say(self, text, voice, out):
        v = self.voices.get(voice) or (voice if voice in ("Samantha", "Daniel", "Fred") else self.voices["_zh"])
        subprocess.run(["say", "-v", v, "-o", out, text], check=True)

    @staticmethod
    def seconds(path):
        out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                             check=True, capture_output=True, text=True).stdout
        return float(out.strip())

    def audio(self, rel, parts, t, name=None, gap=0.35, fmt="m4a"):
        """`parts`: [(segment name or None, voice, text)], spoken one after another; each named part's start / end
        go to `segments[name]` (rounded out to whole seconds when written into a question)."""
        pieces, list_file, at = [], os.path.join(self.tmp, "list.txt"), 0.0
        silence = os.path.join(self.tmp, "gap.aiff")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i",
                        f"anullsrc=r=22050:cl=mono", "-t", str(gap), silence], check=True)
        segs = {}
        for i, (seg, voice, text) in enumerate(parts):
            p = os.path.join(self.tmp, f"p{i}.aiff")
            self._say(text, voice, p)
            # resample to one format so concat is exact
            q = os.path.join(self.tmp, f"q{i}.aiff")
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", p, "-ar", "22050", "-ac", "1", q], check=True)
            length = self.seconds(q)
            if seg:
                segs[seg] = (round(at, 2), round(at + length, 2))
            pieces += [q, silence]
            at += length + gap
        with open(list_file, "w") as f:
            f.writelines(f"file '{p}'\n" for p in pieces)
        out = self.path(rel)
        codec = ["-c:a", "aac", "-b:a", "64k"] if fmt in ("m4a", "mp4") else ["-c:a", "libmp3lame", "-b:a", "64k"]
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", list_file, *codec,
                        "-map_metadata", "-1", out], check=True)
        total = self.seconds(out)
        for k, v in segs.items():
            self.segments[k] = v
        self.add(rel, "audio", t, seconds=round(total, 2), segments=segs)
        return segs

    def video(self, rel, scenes, t, size=(1280, 720)):
        """`scenes`: [(segment name or None, PIL image, narration or None, voice, min seconds)]. Each scene shows its
        picture for as long as its narration (or `min seconds`)."""
        clips, at, segs = [], 0.0, {}
        for i, (seg, img, said, voice, least) in enumerate(scenes):
            frame = os.path.join(self.tmp, f"f{i}.png")
            img.convert("RGB").resize(size).save(frame)
            sound = os.path.join(self.tmp, f"s{i}.wav")
            if said:
                raw = os.path.join(self.tmp, f"s{i}.aiff")
                self._say(said, voice, raw)
                length = max(self.seconds(raw) + 0.6, least)
                subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", raw, "-af", f"apad=whole_dur={length}",
                                "-ar", "44100", "-ac", "1", sound], check=True)
            else:
                length = least
                subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono",
                                "-t", str(length), sound], check=True)
            clip = os.path.join(self.tmp, f"c{i}.mp4")
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-loop", "1", "-framerate", "10", "-i", frame,
                            "-i", sound, "-t", f"{length:.3f}", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "10",
                            "-g", "20", "-c:a", "aac", "-b:a", "64k", "-shortest", clip], check=True)
            if seg:
                segs[seg] = (round(at, 2), round(at + length, 2))
            clips.append(clip)
            at += length
        list_file = os.path.join(self.tmp, "vlist.txt")
        with open(list_file, "w") as f:
            f.writelines(f"file '{c}'\n" for c in clips)
        out = self.path(rel)
        container = "mov" if out.lower().endswith(".mov") else "mp4"
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", list_file, "-c", "copy",
                        "-map_metadata", "-1", "-movflags", "+faststart", "-f", container, out], check=True)
        for k, v in segs.items():
            self.segments[k] = v
        self.add(rel, "video", t, seconds=round(self.seconds(out), 2), segments=segs)
        return segs

    # ---------------------------------------------------------------- finish

    def set_times(self):
        for rel, info in self.files.items():
            ts = dt.datetime.fromisoformat(info["time"]).timestamp()
            os.utime(os.path.join(self.root, rel), (ts, ts))

    def close(self):
        shutil.rmtree(self.tmp, ignore_errors=True)


def available_voices():
    out = subprocess.run(["say", "-v", "?"], capture_output=True, text=True).stdout
    voices = {}
    for line in out.splitlines():
        if "zh_CN" not in line:
            continue
        name = line.split("  ")[0].strip()
        short = name.split(" (")[0]
        voices.setdefault(short, name)
        voices[name] = name
    # say -v wants the full name for the localized variants ("Eddy (中文（中国大陆）)")
    mapped = {k: v for k, v in voices.items()}
    mapped["_zh"] = voices.get("Tingting") or next(iter(voices.values()))
    return mapped


def say_voice(voices, short):
    return voices.get(short, voices["_zh"])
