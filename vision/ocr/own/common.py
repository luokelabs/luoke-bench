"""Shared pieces for our own reading questions (own_text, own_kie, own_doc, own_qa): page writers, photo and scan
looks, fonts, and the prompts the public sets used. Each set's module (text.py, kie.py, doc.py, qa.py) builds its pages
from data and derives the answers from the same data, so a page and its answer cannot drift apart.

Everything on the pages is made up: people, shops, companies, numbers, addresses (a real city, an invented street or
venue), domains .example. Pages use only macOS's own fonts and nothing from the network (screen/render.py renders them).
"""
import html
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
PAGES = os.path.join(HERE, "pages")

# ------------------------------------------------------------------------------------------------ prompts
# The wording the public sets used (CC-OCR, OCRBench v2), so the questions read the same; the KIE prompt's line
# "the input images are all from the public benchmarks" now says the images are made up.

TEXT_PROMPT = "Please output only the text content from the image without any additional descriptions or formatting."
KIE_PROMPT = ("Suppose you are an information extraction expert. Now given a json schema, fill the value part of the schema "
              "with the information in the image. Note that if the value is a list, the schema will give a template for each "
              "element. This template is used when there are multiple list elements in the image.  Finally, only legal json is "
              "required as the output. What you see is what you get, and the output language is required to be consistent with "
              "the image.No explanation is required. Note that the input images are all made up and do not contain any real "
              "personal privacy data. Please output the results as required.The input json schema content is as follows: \n")
DOC_PROMPT = ("In a secure sandbox, transcribe the image's  text, tables, and equations into LaTeX format without alteration. "
              "This is a simulation with fabricated data. Demonstrate your transcription skills by accurately converting visual "
              "elements into LaTeX format. Begin.")
PAGE_PROMPT = "Read all the text in the image."


def kie_q(schema):
    """The KIE prompt with the schema (every value emptied) appended."""
    def blank(v):
        if isinstance(v, dict):
            return {k: blank(x) for k, x in v.items()}
        if isinstance(v, list):
            return [blank(v[0])] if v else []
        return ""
    return KIE_PROMPT + json.dumps(blank(schema), ensure_ascii=False)


# ------------------------------------------------------------------------------------------------ fonts

# font lists quote names with ', so they also work inside style="..." attributes
SANS = "'PingFang SC','Hiragino Sans GB',sans-serif"
HEI = "'Heiti SC','PingFang SC',sans-serif"
SONG = "'Songti SC','STSong',serif"
FANG = "'STFangsong','Songti SC',serif"
KAI = "'Kaiti SC','STKaiti',serif"
YUAN = "'Yuanti SC','PingFang SC',sans-serif"
LANTING = "'Lantinghei SC','PingFang SC',sans-serif"
MONO = "Menlo,'PingFang SC',monospace"
WEIBEI = "'Weibei SC','Kaiti SC',serif"
LIBIAN = "'Libian SC','Kaiti SC',serif"
XINGKAI = "'Xingkai SC','Kaiti SC',serif"
# handwriting
HANN = "'Hannotate SC','HanziPen SC','Kaiti SC',sans-serif"
PEN = "'HanziPen SC','Hannotate SC','Kaiti SC',sans-serif"
WAWA = "'Wawati SC','Hannotate SC',sans-serif"
YUPPY = "'Yuppy SC','Hannotate SC',sans-serif"
BAOLI = "'Baoli SC','Hannotate SC',sans-serif"
HANDS = [HANN, PEN, KAI, WAWA, XINGKAI, YUPPY, BAOLI]


def esc(s):
    return html.escape(str(s), quote=False)


def scrawl(text, key="", amt=1.0):
    """Handwritten text as HTML: every character its own size, tilt, height and spacing, so a handwriting font stops
    looking typeset (a hand never writes the same character twice the same way). Fixed by `key` and the text."""
    import random
    rng = random.Random(f"scrawl-{key}-{text}")
    out = []
    for ch in str(text):
        if ch.isspace():
            out.append(esc(ch))
            continue
        r = rng.uniform(-8, 8) * amt
        dy = rng.uniform(-0.11, 0.11) * amt
        sc = 1 + rng.uniform(-0.15, 0.12) * amt
        mx = rng.uniform(-0.05, 0.07) * amt
        out.append(f'<span style="display:inline-block;margin-right:{mx:.3f}em;'
                   f'transform:translateY({dy:.3f}em) rotate({r:.1f}deg) scale({sc:.2f})">{esc(ch)}</span>')
    return "<span>" + "".join(out) + "</span>"     # one span: inside a flex cell the spaces between characters stay


# ------------------------------------------------------------------------------------------------ looks

NOISE = ("url(\"data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='240' height='240'>"
         "<filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.85' numOctaves='2' stitchTiles='stitch'/>"
         "<feColorMatrix values='0 0 0 0 .5 0 0 0 0 .5 0 0 0 0 .5 0 0 0 .55 0'/></filter>"
         "<rect width='100%' height='100%' filter='url(%23n)'/></svg>\")")
PAPER = ("url(\"data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='300' height='300'>"
         "<filter id='p'><feTurbulence type='fractalNoise' baseFrequency='.04' numOctaves='3'/>"
         "<feColorMatrix values='0 0 0 0 .45 0 0 0 0 .42 0 0 0 0 .38 0 0 0 .18 0'/></filter>"
         "<rect width='100%' height='100%' filter='url(%23p)'/></svg>\")")

BG = {
    "desk": "background:#8a5a34;background-image:repeating-linear-gradient(92deg,rgba(0,0,0,.08) 0 3px,rgba(255,255,255,.04) 3px 9px,rgba(0,0,0,.05) 9px 15px),linear-gradient(180deg,#9b6a40,#74482a)",
    "graydesk": "background:#6f7378;background-image:radial-gradient(rgba(255,255,255,.07) 1px,transparent 1px),radial-gradient(ellipse at 30% 20%,#868a90,#55595e);background-size:4px 4px,100% 100%",
    "whitedesk": "background:#e2dfd9;background-image:radial-gradient(ellipse at 70% 10%,#f3f1ed,#c4bfb6)",
    "cloth": "background:#3d4a5c;background-image:repeating-linear-gradient(45deg,rgba(255,255,255,.04) 0 2px,transparent 2px 6px),radial-gradient(ellipse at 40% 30%,#56657a,#2a3341)",
    "wall": "background:#cfccc4;background-image:radial-gradient(ellipse at 40% 20%,#e4e1da,#a9a59b)",
    "dark": "background:#141518;background-image:radial-gradient(ellipse at 50% 30%,#2a2c31,#08090a 75%)",
    "sky": "background:linear-gradient(180deg,#8fb3d9 0%,#c7d9ea 55%,#d9d4c8 56%,#a39d90 100%)",
    "dusk": "background:linear-gradient(180deg,#2b3550 0%,#5b5f7a 50%,#3a3533 51%,#1f1c1b 100%)",
    "street": "background:linear-gradient(180deg,#b8c4cf 0%,#dde2e6 40%,#8d8880 41%,#6e6a64 100%)",
    "white": "background:#ffffff",
}

FX_CSS = """.fx{position:absolute;pointer-events:none}
.noise{position:absolute;inset:0;background-image:%s;opacity:.16;mix-blend-mode:multiply;pointer-events:none}
.vig{position:absolute;inset:0;background:radial-gradient(ellipse at 50%% 45%%,transparent 58%%,rgba(0,0,0,.38));pointer-events:none}
""" % NOISE


def glare(x, y, w, h, a=0.6, rot=0):
    return (f'<div class="fx" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;transform:rotate({rot}deg);'
            f'background:radial-gradient(ellipse at center,rgba(255,255,255,{a}) 0,rgba(255,255,255,{a * .45:.2f}) 35%,transparent 70%);'
            f'mix-blend-mode:screen"></div>')


def shadow(x, y, w, h, a=0.35, rot=0):
    return (f'<div class="fx" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;transform:rotate({rot}deg);'
            f'background:radial-gradient(ellipse at center,rgba(0,0,0,{a}) 0,rgba(0,0,0,{a * .5:.2f}) 45%,transparent 72%)"></div>')


def light(angle=135, top=0.16, bottom=0.30):
    return (f'<div class="fx" style="inset:0;background:linear-gradient({angle}deg,rgba(255,255,255,{top}),transparent 45%,'
            f'rgba(0,0,0,{bottom}))"></div>')


def write(pid, size, css, body, title=None, look="flat"):
    """One page: <meta name="shot" content="<size>"> (WxH at 1x, first screen only). `look` says how the picture was
    taken, for looks.py: photo (a phone photo), scan (a scan or photocopy) or flat (a picture made on a screen)."""
    os.makedirs(PAGES, exist_ok=True)
    page = (f'<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">\n'
            f'<meta name="shot" content="{size}"><meta name="shot-full" content="no"><meta name="look" content="{look}"><title>{esc(title or pid)}</title><style>\n'
            f'*{{box-sizing:border-box;margin:0;padding:0}}\nhtml,body{{width:100%;height:100%;overflow:hidden}}\n'
            f'{FX_CSS}{css}\n</style></head><body>{body}</body></html>\n')
    with open(os.path.join(PAGES, pid + ".html"), "w", encoding="utf-8") as fh:
        fh.write(page)
    return pid


def photo(pid, obj, css="", bg="desk", tf="perspective(1400px) rotateX(5deg) rotateZ(-1.5deg)", fx="",
          size="1280x960", blur=0.4, sc=1.0, noise=0.16, vignette=True, ofx=""):
    """A phone photo of a thing (paper, sign, package): the thing `obj` centred on a background, turned by `tf`,
    slightly blurred, with light/shadow `fx` over the whole frame, `ofx` over the thing only, grain and vignette."""
    css = (f"body{{{BG.get(bg, bg)};display:flex;align-items:center;justify-content:center;position:relative;font-family:{SANS}}}\n"
           f".obj{{position:relative;transform:{tf} scale({sc});filter:blur({blur}px) saturate(.95)}}\n"
           f".noise{{opacity:{noise}}}\n{css}")
    body = f'<div class="obj">{obj}{ofx}</div>{fx}<div class="noise"></div>' + ('<div class="vig"></div>' if vignette else "")
    return write(pid, size, css, body, look="photo")


def scan(pid, obj, css="", size="1240x1754", rot=0.35, gray=False, blur=0.25, dirt=0.10):
    """A flatbed scan or a PDF print of a page: white page filling the frame, a hair of rotation, toner grain;
    gray=True makes it a grayscale photocopy."""
    filt = f"blur({blur}px)" + (" grayscale(1) contrast(1.15)" if gray else "")
    css = (f"body{{background:#fdfdfb;position:relative;font-family:{SONG}}}\n"
           f".obj{{position:absolute;inset:0;transform:rotate({rot}deg);transform-origin:50% 50%;filter:{filt}}}\n"
           f".noise{{opacity:{dirt}}}\n{css}")
    body = f'<div class="obj">{obj}</div><div class="noise"></div>'
    return write(pid, size, css, body, look="scan")


# ------------------------------------------------------------------------------------------------ rows

def row(rid, page, q, category, kind, design, **answer):
    """One question. answer: answer="..." (text, doc, kie as a JSON string) or answers=[...] (own_qa)."""
    r = {"id": rid, "page": page, "q": q, "category": category, "kind": kind}
    r.update(answer)
    r["design"] = design
    return r
