"""Screens and pictures drawn with Pillow: macOS-like windows (chat, settings, dialogs, web pages, terminal), slides
for films, and simple drawn photos (no camera, no one's pictures)."""
import math
import random

from PIL import Image, ImageDraw, ImageFilter

from .render import font, wrap

BG = (246, 246, 246)
INK = (30, 30, 30)
GREY = (120, 120, 120)
LINE = (220, 220, 220)
BLUE = (10, 110, 230)
GREEN = (149, 236, 105)
RED = (215, 55, 45)


def window(title, size=(1600, 1000), bg=(255, 255, 255)):
    W, H = size
    img = Image.new("RGB", size, (236, 236, 236))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, W - 1, H - 1), 18, fill=bg, outline=(200, 200, 200))
    d.rectangle((0, 0, W, 64), fill=(232, 232, 232))
    for i, c in enumerate([(255, 95, 87), (254, 188, 46), (40, 200, 64)]):
        d.ellipse((24 + i * 34, 22, 46 + i * 34, 44), fill=c)
    f = font("uib", 26)
    d.text(((W - f.getlength(title)) / 2, 16), title, font=f, fill=(60, 60, 60))
    return img, d


def text_block(d, xy, text, fnt, width, fill=INK, gap=1.45):
    x, y = xy
    for line in wrap(text, fnt, width):
        d.text((x, y), line, font=fnt, fill=fill)
        y += int(fnt.size * gap)
    return y


def chat(app, contact, msgs, side=None, size=(1600, 1100)):
    """`msgs`: [(who, text)], who '我' is the right side; ('time', '10:32') is a centred time label."""
    img, d = window(app, size)
    W, H = size
    left = 0
    if side:
        left = 380
        d.rectangle((0, 64, left, H), fill=(240, 240, 240))
        f = font("ui", 26)
        y = 90
        for name, last in side:
            if name == contact:
                d.rectangle((0, y - 14, left, y + 78), fill=(210, 210, 210))
            d.rounded_rectangle((20, y, 80, y + 60), 8, fill=(150, 170, 200))
            d.text((96, y), name, font=font("uib", 25), fill=INK)
            d.text((96, y + 34), last[:13], font=font("ui", 21), fill=GREY)
            y += 100
    d.rectangle((left, 64, W, 140), fill=(245, 245, 245))
    d.text((left + 30, 84), contact, font=font("uib", 30), fill=INK)
    d.line((left, 140, W, 140), fill=LINE, width=2)
    y = 170
    f = font("ui", 27)
    maxw = int((W - left) * 0.55)
    for who, text in msgs:
        if who == "time":
            fw = font("ui", 22)
            d.text((left + (W - left - fw.getlength(text)) / 2, y), text, font=fw, fill=GREY)
            y += 50
            continue
        lines = wrap(text, f, maxw)
        bw = max(f.getlength(l) for l in lines) + 40
        bh = len(lines) * 40 + 26
        mine = who == "我"
        if not mine:
            d.text((left + 110, y - 2), who, font=font("ui", 21), fill=GREY)
            y += 28
        x = W - 120 - bw if mine else left + 110
        ax = W - 100 if mine else left + 30
        d.rounded_rectangle((ax, y, ax + 64, y + 64) if not mine else (W - 90, y, W - 26, y + 64), 8,
                            fill=(120, 160, 120) if mine else (190, 160, 130))
        d.rounded_rectangle((x, y, x + bw, y + bh), 12, fill=GREEN if mine else (255, 255, 255),
                            outline=None if mine else (225, 225, 225))
        yy = y + 13
        for l in lines:
            d.text((x + 20, yy), l, font=f, fill=INK)
            yy += 40
        y += bh + 26
        if y > H - 60:
            raise ValueError(f"chat too long: {contact}")
    return img


def settings(app, title, rows, side=None, note=None, size=(1600, 1000)):
    """`rows`: [(label, value)]; value may be '' ; a row ('##', text) is a section heading."""
    img, d = window(app, size, bg=(250, 250, 250))
    W, H = size
    left = 0
    if side:
        left = 380
        d.rectangle((0, 64, left, H), fill=(236, 236, 238))
        y = 100
        for s in side:
            if s == title:
                d.rounded_rectangle((16, y - 10, left - 16, y + 44), 10, fill=BLUE)
                d.text((40, y), s, font=font("ui", 26), fill=(255, 255, 255))
            else:
                d.text((40, y), s, font=font("ui", 26), fill=INK)
            y += 62
    d.text((left + 40, 96), title, font=font("uib", 36), fill=INK)
    y = 170
    box_top = y
    f, fv = font("ui", 27), font("ui", 27)
    for label, value in rows:
        if label == "##":
            y += 16
            d.text((left + 46, y), value, font=font("uib", 24), fill=GREY)
            y += 50
            continue
        d.rounded_rectangle((left + 40, y, W - 40, y + 70), 10, fill=(255, 255, 255), outline=(228, 228, 228))
        d.text((left + 66, y + 18), label, font=f, fill=INK)
        if value:
            vw = fv.getlength(value)
            d.text((W - 70 - vw, y + 18), value, font=fv, fill=GREY)
        y += 80
    if note:
        y = text_block(d, (left + 46, y + 20), note, font("ui", 23), W - left - 100, fill=GREY)
    if y > H - 20:
        raise ValueError(f"settings too long: {title}")
    return img.crop((0, 0, W, max(min(H, y + 80), 600)))


def dialog(app, title, body, buttons=("好",), behind=None, size=(1600, 1000), icon="!"):
    img, d = window(app, size)
    W, H = size
    if behind:
        y = 110
        for line in behind:
            d.text((60, y), line, font=font("ui", 25), fill=(170, 170, 170))
            y += 46
    shade = Image.new("RGBA", size, (0, 0, 0, 60))
    img = Image.alpha_composite(img.convert("RGBA"), shade).convert("RGB")
    d = ImageDraw.Draw(img)
    bw = 760
    lines_h = len(wrap(body, font("ui", 25), bw - 80)) * 36
    bh = 250 + lines_h
    x0, y0 = (W - bw) / 2, (H - bh) / 2
    d.rounded_rectangle((x0, y0, x0 + bw, y0 + bh), 22, fill=(248, 248, 248), outline=(200, 200, 200))
    d.ellipse((x0 + bw / 2 - 36, y0 + 30, x0 + bw / 2 + 36, y0 + 102), fill=(255, 200, 0) if icon == "!" else RED)
    d.text((x0 + bw / 2 - 8, y0 + 40), icon, font=font("uib", 44), fill=(255, 255, 255))
    ft = font("uib", 29)
    d.text((x0 + (bw - ft.getlength(title)) / 2, y0 + 118), title, font=ft, fill=INK)
    y = y0 + 168
    for line in wrap(body, font("ui", 25), bw - 80):
        d.text((x0 + (bw - font("ui", 25).getlength(line)) / 2, y), line, font=font("ui", 25), fill=(70, 70, 70))
        y += 36
    n = len(buttons)
    bwid = (bw - 60 - (n - 1) * 20) / n
    for i, b in enumerate(buttons):
        bx = x0 + 30 + i * (bwid + 20)
        primary = i == n - 1
        d.rounded_rectangle((bx, y0 + bh - 70, bx + bwid, y0 + bh - 22), 10, fill=BLUE if primary else (225, 225, 225))
        fb = font("ui", 25)
        d.text((bx + (bwid - fb.getlength(b)) / 2, y0 + bh - 62), b, font=fb,
               fill=(255, 255, 255) if primary else INK)
    return img


def web(url, heading, blocks, size=(1600, 1100), brand=None, accent=(230, 80, 40)):
    """A browser window. `blocks`: str (paragraph), ('kv', [(k, v)]), ('table', [row, ...]), ('note', text),
    ('button', text), ('big', text)."""
    img, d = window("", size)
    W, H = size
    d.rounded_rectangle((200, 14, W - 200, 50), 10, fill=(255, 255, 255))
    d.text((220, 18), url, font=font("ui", 22), fill=(90, 90, 90))
    y = 64
    if brand:
        d.rectangle((0, y, W, y + 80), fill=accent)
        d.text((40, y + 20), brand, font=font("uib", 32), fill=(255, 255, 255))
        y += 80
    y += 30
    d.text((60, y), heading, font=font("uib", 38), fill=INK)
    y += 76
    for b in blocks:
        if isinstance(b, str):
            y = text_block(d, (60, y), b, font("ui", 27), W - 120) + 14
        elif b[0] == "kv":
            for k, v in b[1]:
                d.text((60, y), k, font=font("ui", 27), fill=GREY)
                y = text_block(d, (340, y), v, font("ui", 27), W - 420) + 10
            y += 10
        elif b[0] == "table":
            cols = len(b[1][0])
            cw = (W - 120) / cols
            for i, row in enumerate(b[1]):
                if i == 0:
                    d.rectangle((60, y - 6, W - 60, y + 44), fill=(242, 242, 242))
                for j, c in enumerate(row):
                    d.text((76 + j * cw, y), str(c), font=font("uib" if i == 0 else "ui", 25), fill=INK)
                y += 56
                d.line((60, y - 8, W - 60, y - 8), fill=LINE, width=1)
            y += 14
        elif b[0] == "note":
            y = text_block(d, (60, y), b[1], font("ui", 23), W - 120, fill=GREY) + 10
        elif b[0] == "big":
            d.text((60, y), b[1], font=font("uib", 44), fill=accent)
            y += 74
        elif b[0] == "button":
            fb = font("uib", 27)
            w = fb.getlength(b[1]) + 80
            d.rounded_rectangle((60, y, 60 + w, y + 62), 31, fill=accent)
            d.text((100, y + 14), b[1], font=fb, fill=(255, 255, 255))
            y += 84
        if y > H - 30:
            raise ValueError(f"web page too long: {heading}")
    return img.crop((0, 0, W, max(min(H, y + 80), 560)))   # a screenshot of the window's part that has something


def terminal(title, lines, size=(1600, 1000)):
    img, d = window(title, size, bg=(30, 30, 32))
    y = 90
    f = font("mono", 24)
    for line in lines:
        color = (255, 110, 100) if "Error" in line or "error" in line or "错误" in line else (220, 220, 220)
        for part in wrap(line, f, size[0] - 80):
            d.text((36, y), part, font=f, fill=color)
            y += 34
    if y > size[1]:
        raise ValueError("terminal too long")
    return img


def slide(title, bullets, size=(1280, 720), bg=(250, 247, 240), accent=(40, 90, 160)):
    img = Image.new("RGB", size, bg)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, size[0], 12), fill=accent)
    d.text((70, 60), title, font=font("uib", 52), fill=accent)
    y = 170
    for b in bullets:
        d.ellipse((76, y + 14, 90, y + 28), fill=accent)
        y = text_block(d, (112, y), b, font("ui", 36), size[0] - 190) + 16
    return img


# ---------------------------------------------------------------- drawn photos (no text, or text not meant for OCR)

def _photo_base(rng, size, top, bottom):
    W, H = size
    img = Image.new("RGB", size)
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        d.line((0, y, W, y), fill=tuple(int(top[i] * (1 - t) + bottom[i] * t) for i in range(3)))
    return img, d


def _finish(img, rng):
    img = img.filter(ImageFilter.GaussianBlur(1.2))
    noise = Image.effect_noise(img.size, 10).convert("RGB")
    return Image.blend(img, noise, 0.06)


def photo(subject, seed, size=(1600, 1200)):
    """A drawn photo of `subject`; the same seed gives the same picture."""
    rng = random.Random(seed)
    W, H = size
    if subject == "boxes":      # cardboard boxes piled in an empty room
        img, d = _photo_base(rng, size, (225, 222, 215), (200, 190, 175))
        d.rectangle((0, H * 0.68, W, H), fill=(170, 135, 95))
        for i in range(9):
            w, h = rng.randint(260, 380), rng.randint(200, 280)
            x = 120 + (i % 4) * 340 + rng.randint(-30, 30)
            y = H * 0.68 - h - (i // 4) * 230 + rng.randint(-10, 10)
            d.rectangle((x, y, x + w, y + h), fill=(196, 152, 98), outline=(140, 100, 60), width=4)
            d.rectangle((x + w / 2 - 30, y, x + w / 2 + 30, y + h), fill=(215, 190, 140))
    elif subject == "cake":     # a birthday cake with candles
        img, d = _photo_base(rng, size, (80, 60, 70), (40, 30, 35))
        d.ellipse((300, 820, 1300, 1060), fill=(240, 240, 245))
        d.rectangle((420, 520, 1180, 900), fill=(250, 220, 230))
        d.ellipse((420, 860, 1180, 940), fill=(250, 220, 230))
        d.ellipse((420, 470, 1180, 570), fill=(255, 235, 240))
        for i in range(6):
            x = 520 + i * 110
            d.rectangle((x, 380, x + 20, 510), fill=(120, 180, 240))
            d.ellipse((x - 10, 330, x + 30, 390), fill=(255, 200, 60))
        for i in range(14):
            x = 450 + i * 52
            d.ellipse((x, 600, x + 30, 630), fill=(220, 60, 90))
    elif subject == "car_scratch":   # side of a white car with a long scratch
        img, d = _photo_base(rng, size, (170, 180, 190), (90, 90, 95))
        d.rounded_rectangle((120, 380, 1480, 900), 120, fill=(235, 235, 238))
        d.rectangle((300, 420, 1250, 600), fill=(90, 110, 130))
        for x in (380, 1150):
            d.ellipse((x - 140, 760, x + 140, 1040), fill=(30, 30, 30))
            d.ellipse((x - 70, 830, x + 70, 970), fill=(160, 160, 165))
        pts = [(520 + i * 40, 700 + rng.randint(-6, 6)) for i in range(18)]
        d.line(pts, fill=(80, 70, 70), width=7)
    elif subject == "cat":
        img, d = _photo_base(rng, size, (230, 225, 210), (190, 180, 160))
        d.ellipse((500, 600, 1150, 1050), fill=(235, 160, 70))
        d.ellipse((620, 330, 1000, 680), fill=(240, 170, 80))
        d.polygon([(640, 420), (690, 250), (770, 380)], fill=(240, 170, 80))
        d.polygon([(860, 380), (930, 250), (980, 420)], fill=(240, 170, 80))
        for x in (730, 890):
            d.ellipse((x - 25, 480, x + 25, 530), fill=(40, 120, 60))
        d.polygon([(800, 560), (780, 540), (820, 540)], fill=(230, 120, 130))
        d.ellipse((1100, 900, 1300, 980), fill=(235, 160, 70))
    elif subject == "tent":     # a tent by a lake at dusk
        img, d = _photo_base(rng, size, (250, 160, 110), (60, 70, 110))
        d.polygon([(0, 700), (400, 450), (800, 680), (1200, 420), (1600, 700)], fill=(60, 70, 80))
        d.rectangle((0, 700, W, H), fill=(60, 110, 70))
        d.ellipse((900, 820, 1550, 980), fill=(90, 130, 170))
        d.polygon([(250, 980), (520, 620), (790, 980)], fill=(240, 140, 40))
        d.polygon([(470, 980), (520, 760), (570, 980)], fill=(60, 40, 30))
        for _ in range(30):
            x, y = rng.randint(0, W), rng.randint(0, 300)
            d.ellipse((x, y, x + 4, y + 4), fill=(255, 255, 230))
    elif subject == "medal":    # a finisher's medal on a running shirt
        img, d = _photo_base(rng, size, (40, 90, 160), (30, 60, 120))
        d.polygon([(700, 0), (760, 0), (820, 520), (760, 520)], fill=(220, 40, 40))
        d.polygon([(900, 0), (840, 0), (780, 520), (840, 520)], fill=(240, 240, 240))
        d.ellipse((600, 480, 1000, 880), fill=(225, 185, 60), outline=(170, 130, 30), width=12)
        d.ellipse((690, 570, 910, 790), outline=(170, 130, 30), width=8)
    elif subject == "dumbbell":
        img, d = _photo_base(rng, size, (200, 200, 205), (120, 120, 125))
        d.rectangle((0, 760, W, H), fill=(70, 70, 75))
        for y0 in (620, 860):
            d.rectangle((420, y0, 1180, y0 + 40), fill=(170, 170, 175))
            for x in (360, 1120):
                d.rounded_rectangle((x, y0 - 90, x + 120, y0 + 130), 20, fill=(30, 30, 30))
    elif subject == "leak":     # water stain on a ceiling corner, a bucket below
        img, d = _photo_base(rng, size, (238, 236, 230), (215, 212, 205))
        d.polygon([(0, 0), (W, 0), (W, 300), (0, 360)], fill=(245, 244, 240))
        for i in range(5):
            r = 260 - i * 40
            d.ellipse((900 - r, 120 - r / 2, 900 + r, 120 + r / 2), outline=(170, 150, 110), width=10)
        d.polygon([(700, 900), (1000, 900), (960, 1150), (740, 1150)], fill=(40, 120, 200))
        d.ellipse((700, 870, 1000, 930), fill=(30, 90, 160))
    elif subject == "dinner":   # a round table with dishes
        img, d = _photo_base(rng, size, (120, 60, 40), (80, 40, 30))
        d.ellipse((150, 250, 1450, 1100), fill=(200, 60, 50))
        for i in range(8):
            a = i / 8 * 2 * math.pi
            x, y = 800 + 420 * math.cos(a), 675 + 270 * math.sin(a)
            d.ellipse((x - 110, y - 70, x + 110, y + 70), fill=(250, 250, 250))
            d.ellipse((x - 70, y - 40, x + 70, y + 40), fill=rng.choice([(180, 90, 40), (90, 150, 60), (230, 180, 60)]))
        d.ellipse((650, 580, 950, 770), fill=(250, 250, 250))
        d.ellipse((690, 610, 910, 740), fill=(200, 120, 60))
    elif subject == "phone":    # a new phone in its box
        img, d = _photo_base(rng, size, (245, 245, 245), (220, 220, 222))
        d.rectangle((420, 200, 1180, 1050), fill=(255, 255, 255), outline=(210, 210, 210), width=6)
        d.rounded_rectangle((560, 260, 1040, 1000), 60, fill=(25, 25, 30))
        d.rounded_rectangle((585, 290, 1015, 970), 44, fill=(40, 80, 140))
    elif subject == "plants":   # balcony pots
        img, d = _photo_base(rng, size, (200, 225, 245), (230, 230, 220))
        d.rectangle((0, 900, W, H), fill=(180, 170, 160))
        for i in range(5):
            x = 150 + i * 280
            d.polygon([(x, 900), (x + 200, 900), (x + 170, 1080), (x + 30, 1080)], fill=(190, 100, 60))
            for _ in range(10):
                a = rng.uniform(-1.2, 1.2)
                d.line((x + 100, 900, x + 100 + 220 * math.sin(a), 900 - 260 * math.cos(a)), fill=(60, 140, 60), width=10)
    elif subject == "lake":       # a lake under mountains, a summer day
        img, d = _photo_base(rng, size, (120, 180, 240), (200, 225, 250))
        d.polygon([(0, 620), (260, 330), (520, 560), (820, 260), (1150, 540), (1600, 380), (1600, 700), (0, 700)], fill=(70, 100, 90))
        d.rectangle((0, 690, W, H), fill=(60, 130, 190))
        for _ in range(40):
            x, y = rng.randint(0, W), rng.randint(720, H)
            d.line((x, y, x + rng.randint(40, 120), y), fill=(200, 230, 250), width=3)
        for x0 in (300, 900):
            d.ellipse((x0, 120, x0 + 260, 200), fill=(250, 250, 250))
    elif subject == "portrait":   # an ID photo: head and shoulders on white
        img, d = _photo_base(rng, size, (252, 252, 252), (246, 246, 246))
        d.ellipse((380, 900, 1220, 1500), fill=(40, 50, 70))
        d.rectangle((720, 760, 880, 960), fill=(225, 190, 160))
        d.ellipse((600, 300, 1000, 820), fill=(230, 196, 166))
        d.chord((590, 260, 1010, 640), 180, 360, fill=(30, 25, 25))
        for x in (720, 880):
            d.ellipse((x - 18, 540, x + 18, 566), fill=(40, 30, 30))
        d.arc((740, 640, 860, 720), 20, 160, fill=(150, 80, 80), width=6)
    else:
        raise ValueError(subject)
    return _finish(img, rng)


def paper_photo(lines, seed, size=(1600, 1200), title=None, handwriting=False):
    """A sheet of paper or a whiteboard, photographed at an angle (a camera photo: luoke-search doesn't OCR these)."""
    rng = random.Random(seed)
    W, H = size
    img, d = _photo_base(rng, size, (120, 100, 80), (90, 70, 55))
    sheet = Image.new("RGB", (1000, 1300), (250, 250, 245) if not handwriting else (255, 255, 255))
    sd = ImageDraw.Draw(sheet)
    y = 70
    if title:
        f = font("heib", 50)
        sd.text((70, y), title, font=f, fill=(20, 20, 20))
        y += 100
    f = font("song" if not handwriting else "hei", 38)
    for line in lines:
        for part in wrap(line, f, 860):
            sd.text((70, y), part, font=f, fill=(30, 30, 90) if handwriting else (25, 25, 25))
            y += 60
    w, h = sheet.size
    coeffs = _perspective(rng, w, h)
    sheet = sheet.transform((w, h), Image.PERSPECTIVE, coeffs, Image.BICUBIC, fillcolor=(100, 80, 62))
    sheet = sheet.resize((int(w * 0.85), int(h * 0.85)))
    img.paste(sheet, ((W - sheet.size[0]) // 2, (H - sheet.size[1]) // 2))
    return _finish(img, rng)


def _perspective(rng, w, h):
    import numpy as np
    src = [(0, 0), (w, 0), (w, h), (0, h)]
    dst = [(rng.uniform(0, 60), rng.uniform(0, 40)), (w - rng.uniform(0, 60), rng.uniform(0, 60)),
           (w - rng.uniform(0, 30), h - rng.uniform(0, 30)), (rng.uniform(0, 30), h - rng.uniform(0, 50))]
    A, B = [], []
    for (x, y), (u, v) in zip(dst, src):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y])
        A.append([0, 0, 0, x, y, 1, -v * x, -v * y])
        B += [u, v]
    return list(np.linalg.solve(np.array(A, float), np.array(B, float)))


def chart(title, labels, values, size=(1400, 900), color=(70, 130, 200)):
    """A bar chart picture, as exported from a spreadsheet."""
    img = Image.new("RGB", size, (255, 255, 255))
    d = ImageDraw.Draw(img)
    W, H = size
    d.text((60, 30), title, font=font("uib", 40), fill=INK)
    top = max(values)
    n = len(values)
    bw = (W - 200) / n
    for i, (lab, v) in enumerate(zip(labels, values)):
        x = 120 + i * bw
        h = (H - 260) * v / top
        d.rectangle((x + 10, H - 120 - h, x + bw - 10, H - 120), fill=color)
        f = font("ui", 26)
        d.text((x + (bw - f.getlength(lab)) / 2, H - 100), lab, font=f, fill=INK)
        s = f"{v:g}"
        d.text((x + (bw - f.getlength(s)) / 2, H - 160 - h), s, font=f, fill=GREY)
    d.line((110, H - 120, W - 60, H - 120), fill=INK, width=2)
    return img


def floor_plan(rooms, size=(1400, 1000)):
    """A floor plan drawing: `rooms` [(name, x0, y0, x1, y1)] in a 0..100 grid."""
    img = Image.new("RGB", size, (255, 255, 255))
    d = ImageDraw.Draw(img)
    W, H = size
    sx, sy = (W - 120) / 100, (H - 120) / 100
    for name, x0, y0, x1, y1 in rooms:
        box = (60 + x0 * sx, 60 + y0 * sy, 60 + x1 * sx, 60 + y1 * sy)
        d.rectangle(box, outline=(40, 40, 40), width=8)
        f = font("ui", 30)
        d.text(((box[0] + box[2] - f.getlength(name)) / 2, (box[1] + box[3]) / 2 - 16), name, font=f, fill=(60, 60, 60))
    return img
