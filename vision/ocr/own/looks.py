#!/usr/bin/env python3
"""Makes the rendered pages look really taken: what a phone camera, a scanner or a photo of a screen does to a picture.
The pages already carry the layout part in CSS (a sheet lying turned on a desk, a sign seen at an angle); this adds what
a browser does not draw.

    python3 -I screen/render.py vision/ocr/own/pages --out ~/.cache/luoke-bench/vision/own_raw
    python3 -I vision/ocr/own/looks.py                  # own_raw/<page>.png -> img/<page>.jpg, writes looks.json
    python3 -I vision/ocr/own/looks.py --only ot001,od003

Which look a page gets is in the page itself (<meta name="look">, set by common.photo / common.scan / common.write),
except the few flat pages in SCREEN, which become photos of a screen.

- photo: paper curl (a mesh warp), a little extra perspective, uneven light and a soft shadow (a hand, the phone),
  focus blur or motion blur, sensor noise, JPEG.
- scan: grey paper, ink spreading, faint show-through of the other side, a binding shadow on one edge, specks, a hair
  of skew, a lower resolution, JPEG; about half are greyscale.
- screen: moiré (a fine line grating aliased down), a glare patch, the screen's bezel, then the photo steps.
- flat: JPEG only (a picture made on a screen and passed on as is, like the product images in the public sets).

Every page draws its settings from random.Random(f"{SEED}-{page}"), so the same raw PNG gives the same JPEG; the
settings are written to looks.json next to this script. Strength comes in three levels (light, medium, strong: about
15 : 45 : 40), and every page stays readable: each was looked at, pages in LIGHTER are held to the light level and
pages in MEDIUM to at most medium.
Pillow only.
"""
import argparse
import json
import math
import os
import random
import re

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.abspath(os.path.expanduser(os.environ.get("LUOKE_BENCH_CACHE") or "~/.cache/luoke-bench"))
RAW = os.path.join(CACHE, "vision", "own_raw")
OUT = os.path.join(CACHE, "vision", "img")
SEED = 20261203
SCREEN = {"oq009", "oq054", "oq056"}        # flat pages shown as a photo of a screen (a phone, a monitor, a projector)
LIGHTER = {"ot011", "ot044"}                # pages whose small print or handwriting lost too much at their level
MEDIUM = {"oq009", "oq056", "ok010", "ok011"}  # held to medium: small screen text, small or cursive handwritten names
LEVELS = (("light", 0.15), ("medium", 0.45), ("strong", 0.4))


def look_of(page):
    if page in SCREEN:
        return "screen"
    html = open(os.path.join(HERE, "pages", page + ".html"), encoding="utf-8").read()
    m = re.search(r'<meta name="look" content="([a-z]+)">', html)
    return m.group(1) if m else "flat"


def level_of(rng, page):
    x, acc = rng.random(), 0.0
    for name, p in LEVELS:
        acc += p
        if x < acc:
            break
    if page in LIGHTER:
        return "light"
    return "medium" if page in MEDIUM and name == "strong" else name


K = {"light": 0.45, "medium": 0.75, "strong": 1.0}


# ------------------------------------------------------------------------------------------------ steps

def fill_of(im):
    """The average colour of the border, to fill what a warp uncovers."""
    w, h = im.size
    edge = [im.getpixel((x, y)) for x in (0, w // 2, w - 1) for y in (0, h // 2, h - 1) if (x, y) != (w // 2, h // 2)]
    if isinstance(edge[0], int):
        return sum(edge) // len(edge)
    return tuple(sum(c[i] for c in edge) // len(edge) for i in range(3))


def curl(im, amp, phase):
    """Paper that does not lie flat: columns pushed up and down along a sine, strongest in the middle."""
    w, h = im.size
    n = 32
    mesh = []
    for i in range(n):
        x0, x1 = w * i // n, w * (i + 1) // n
        d0 = amp * math.sin(math.pi * x0 / w + phase)
        d1 = amp * math.sin(math.pi * x1 / w + phase)
        mesh.append(((x0, 0, x1, h), (x0, -d0, x0, h - d0 * 0.6, x1, h - d1 * 0.6, x1, -d1)))
    return im.transform(im.size, Image.MESH, mesh, Image.BICUBIC, fillcolor=fill_of(im))


def tilt(im, rng, k):
    """A little more perspective: each corner moved up to k·2.5% of the size."""
    w, h = im.size
    j = lambda s: rng.uniform(-1, 1) * 0.025 * k * s  # noqa: E731
    quad = (j(w), j(h), j(w), h + j(h), w + j(w), h + j(h), w + j(w), j(h))
    return im.transform(im.size, Image.QUAD, quad, Image.BICUBIC, fillcolor=fill_of(im))


def gradient(size, angle, lo, hi):
    """An L image going from lo to hi across the frame at `angle` degrees."""
    g = Image.linear_gradient("L").rotate(angle, resample=Image.BILINEAR, expand=False, fillcolor=128)
    g = g.crop((48, 48, 208, 208)).resize(size, Image.BILINEAR)
    return g.point(lambda v: int(lo + (hi - lo) * v / 255))


def uneven_light(im, rng, k):
    """Light falling off across the sheet, and one soft shadow from an edge."""
    w, h = im.size
    mask = gradient(im.size, rng.uniform(0, 360), int(255 * (1 - 0.32 * k)), 255)
    sh = Image.new("L", im.size, 255)
    d = ImageDraw.Draw(sh)
    side = rng.choice("lrtb")
    r = rng.uniform(0.25, 0.45) * min(w, h)
    cx = {"l": 0, "r": w}.get(side, rng.uniform(0.2, 0.8) * w)
    cy = {"t": 0, "b": h}.get(side, rng.uniform(0.2, 0.8) * h)
    d.ellipse((cx - r * 1.6, cy - r, cx + r * 1.6, cy + r), fill=int(255 * (1 - 0.3 * k)))
    sh = sh.filter(ImageFilter.GaussianBlur(r * 0.5))
    mask = ImageChops.multiply(mask, sh)
    return ImageChops.multiply(im, Image.merge("RGB", (mask, mask, mask)))


def glare(im, rng, k):
    """A bright patch (a lamp or a window on glossy paper or glass)."""
    w, h = im.size
    g = Image.new("L", im.size, 0)
    r = rng.uniform(0.12, 0.22) * min(w, h)
    cx, cy = rng.uniform(0.25, 0.75) * w, rng.uniform(0.2, 0.6) * h
    ImageDraw.Draw(g).ellipse((cx - r * 1.5, cy - r, cx + r * 1.5, cy + r), fill=int(150 * k))
    g = g.filter(ImageFilter.GaussianBlur(r * 0.45))
    return ImageChops.screen(im, Image.merge("RGB", (g, g, g)))


def motion(im, length, angle):
    """Hand shake: the mean of copies shifted along a line."""
    n = max(2, int(round(length)))
    dx, dy = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    out = im
    for i in range(1, n):
        t = i - (n - 1) / 2
        moved = ImageChops.offset(im, int(round(t * dx)), int(round(t * dy)))
        out = Image.blend(out, moved, 1 / (i + 1))
    return out


def noise(im, sigma):
    n = Image.effect_noise(im.size, sigma)
    if im.mode == "L":
        return ImageChops.add(im, n, 1, -128)
    return ImageChops.add(im, Image.merge("RGB", (n, n, n)), 1, -128)


def moire(im, rng, k):
    """A fine grating drawn at twice the size, turned a little and shrunk without smoothing: it aliases into bands."""
    w, h = im.size
    big = Image.new("L", (w * 2, h * 2), 255)
    d = ImageDraw.Draw(big)
    period = rng.uniform(5.2, 6.8)
    y = 0.0
    while y < h * 2:
        d.line((0, int(y), w * 2, int(y)), fill=0, width=2)
        y += period
    big = big.rotate(rng.uniform(1.5, 7), resample=Image.NEAREST, fillcolor=255)
    pat = big.resize((w, h), Image.NEAREST).filter(ImageFilter.GaussianBlur(0.9))
    pat = ImageOps.autocontrast(pat).point(lambda v: int(255 - (255 - v) * 0.3 * k))
    tint = Image.merge("RGB", (pat, pat.point(lambda v: min(255, v + 4)), pat))
    return ImageChops.multiply(im, tint)


def jpeg(im, quality):
    import io
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=quality)
    buf.seek(0)
    return Image.open(buf).convert(im.mode)


# ------------------------------------------------------------------------------------------------ looks

def photo(im, rng, k, s, flat=False):
    s["curl_px"] = 0 if flat else round(rng.uniform(2, 9) * k, 1)     # a screen does not curl
    im = curl(im, s["curl_px"], rng.uniform(-0.6, 0.6))
    im = tilt(im, rng, k)
    im = uneven_light(im, rng, k)
    if rng.random() < 0.35:
        s["motion_px"], s["motion_deg"] = round(rng.uniform(2, 4.5) * k + 1, 1), round(rng.uniform(0, 180))
        im = motion(im, s["motion_px"], s["motion_deg"])
    else:
        s["blur_px"] = round(rng.uniform(0.3, 1.0) * k + 0.2, 2)
        im = im.filter(ImageFilter.GaussianBlur(s["blur_px"]))
    s["noise"] = round(rng.uniform(4, 9) * k + 2, 1)
    im = noise(im, s["noise"])
    s["jpeg"] = int(rng.uniform(88, 65) if k < 0.8 else rng.uniform(75, 60))
    return im, s["jpeg"]


def scan(im, rng, k, s):
    w, h = im.size
    s["gray"] = rng.random() < 0.5
    if s["gray"]:
        im = ImageOps.grayscale(im)
    hi, lo = int(rng.uniform(242, 224) if k < 0.8 else rng.uniform(232, 218)), int(rng.uniform(8, 30))
    s["paper"] = hi
    im = im.point(lambda v: int(lo + v * (hi - lo) / 255))
    s["ink"] = round(rng.uniform(0.15, 0.35) * k, 2)
    im = Image.blend(im, im.filter(ImageFilter.MinFilter(3)), s["ink"]).filter(ImageFilter.GaussianBlur(0.4))
    s["show_through"] = round(rng.uniform(0.04, 0.09) * k, 3)
    back = ImageOps.mirror(im).filter(ImageFilter.GaussianBlur(2.5))
    im = Image.blend(im, ImageChops.multiply(im, back), s["show_through"] * 2)
    side = rng.choice("lrt")
    width = rng.uniform(0.04, 0.09)
    s["binding"] = side
    shade = Image.new("L", im.size, 255)
    d = ImageDraw.Draw(shade)
    depth = rng.uniform(0.35, 0.6) * k
    span = int((w if side in "lr" else h) * width)
    for i in range(span):
        v = int(255 * (1 - depth * (1 - i / span) ** 2))
        if side == "l":
            d.line((i, 0, i, h), fill=v)
        elif side == "r":
            d.line((w - 1 - i, 0, w - 1 - i, h), fill=v)
        else:
            d.line((0, i, w, i), fill=v)
    im = ImageChops.multiply(im, shade if im.mode == "L" else Image.merge("RGB", (shade, shade, shade)))
    d = ImageDraw.Draw(im)
    for _ in range(int(rng.uniform(60, 300) * k)):
        x, y, r = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(0.4, 1.2)
        d.ellipse((x - r, y - r, x + r, y + r), fill=int(rng.uniform(40, 120)) if im.mode == "L" else (70, 70, 70))
    s["skew_deg"] = round(rng.uniform(-1.4, 1.4) * k, 2)
    im = im.rotate(s["skew_deg"], resample=Image.BICUBIC, fillcolor=fill_of(im))
    s["scale"] = round(rng.uniform(0.88, 0.72) if k < 0.8 else rng.uniform(0.8, 0.68), 2)
    s["scale"] = round(min(1.0, max(s["scale"], 1100 / max(w, h))), 2)     # a small page keeps at least 1100 px
    im = im.resize((int(w * s["scale"]), int(h * s["scale"])), Image.BILINEAR)
    s["noise"] = round(rng.uniform(3, 7) * k, 1)
    im = noise(im, s["noise"])
    s["jpeg"] = int(rng.uniform(85, 62))
    return im, s["jpeg"]


def screen(im, rng, k, s):
    w, h = im.size
    im = moire(im, rng, k)
    im = glare(im, rng, k)
    pad = int(0.06 * max(w, h))
    frame = Image.new("RGB", (w + 2 * pad, h + 2 * pad), (18, 18, 20))
    frame.paste(im, (pad, pad))
    desk = Image.new("RGB", (int(frame.width * 1.12), int(frame.height * 1.12)), (92, 86, 80))
    desk.paste(frame, ((desk.width - frame.width) // 2, (desk.height - frame.height) // 2))
    im = desk.resize((w, desk.height * w // desk.width), Image.LANCZOS)
    return photo(im, rng, k, s, flat=True)


def make(page):
    rng = random.Random(f"{SEED}-{page}")
    look = look_of(page)
    level = level_of(rng, page)
    s = {"look": look, "level": level}
    im = Image.open(os.path.join(RAW, page + ".png")).convert("RGB")
    k = K[level]
    if look == "photo":
        im, q = photo(im, rng, k, s)
    elif look == "scan":
        im, q = scan(im, rng, k, s)
    elif look == "screen":
        im, q = screen(im, rng, k, s)
    else:
        q = s["jpeg"] = int(rng.uniform(90, 78))
    os.makedirs(OUT, exist_ok=True)
    im.convert("RGB" if im.mode != "L" else "L").save(os.path.join(OUT, page + ".jpg"), "JPEG", quality=q)
    return s


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", help="pages, comma separated")
    a = ap.parse_args()
    pages = sorted(f[:-5] for f in os.listdir(os.path.join(HERE, "pages")) if f.endswith(".html"))
    if a.only:
        pages = [p for p in pages if p in a.only.split(",")]
    path = os.path.join(HERE, "looks.json")
    done = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    for p in pages:
        done[p] = make(p)
    done = {p: done[p] for p in sorted(done) if os.path.exists(os.path.join(HERE, "pages", p + ".html"))}
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(done, fh, ensure_ascii=False, indent=0, sort_keys=True)
        fh.write("\n")
    count = {}
    for s in done.values():
        count[(s["look"], s["level"])] = count.get((s["look"], s["level"]), 0) + 1
    print(f"{len(pages)} pages -> {OUT}", dict(sorted(count.items())))


if __name__ == "__main__":
    main()
