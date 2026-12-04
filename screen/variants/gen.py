#!/usr/bin/env python3
"""换样子：不出新题，把已有的题换个样子重新出图，看同一题分数掉多少。

    python3 -I screen/variants/gen.py            # 题表 + 深色/英文页面 + 渲染 + 缩图（都做）
    python3 -I screen/variants/gen.py --no-render  # 只写题表和 HTML
    python3 -I screen/variants/gen.py --dump w002  # 列出一张 webqa 页面要翻的文字（写英文对照表时用）

三种变体（题表 sets/{small,dark,english}.jsonl，每行 = 原题全部字段 + part/set/src/variant，图片换成变体图）：
- small：webqa_zh、todo、profile 全部 416 题，每张原图用 PIL 缩到 50% 宽（LANCZOS），图名 <原图>_s50；
- dark：webqa_zh、todo、profile 各抽 30 题（固定种子，按类别轮着抽，避开题目问颜色的），原 HTML 末尾加 dark.js
  （逐个元素换算颜色：浅底变深灰、深字变浅、彩色的保留色相），图名 <原图>_dark；
- english：webqa_zh 抽 20 题（7 个页面），english/<页面>.json 是逐句对照表，把页面文字换成英文，图名 <原图>_en；
  题目仍是中文，答案里页面上的专有名词换成英文写法（answers 里写了新的写法，原来的中文答案放 answers_zh）。
图片写到 <cache>/screen/img/（和原图一起，run_screen.pic 能找到）。
"""
import argparse
import json
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCREEN = os.path.dirname(HERE)
sys.path.insert(0, SCREEN)
import run_screen  # noqa: E402

SETS = os.path.join(HERE, "sets")
DARK_DIR = os.path.join(HERE, "pages", "dark")
EN_DIR = os.path.join(HERE, "pages", "english")
EN_MAPS = os.path.join(HERE, "english")
SOURCES = [("webqa", "webqa_zh", "page"), ("todo", "todo", "page"), ("profile", "profile", "pages")]
PAGE_DIR = {"webqa": os.path.join(SCREEN, "webqa", "pages"), "todo": os.path.join(SCREEN, "todo", "pages"),
            "profile": os.path.join(SCREEN, "profile", "pages")}
COLOR_Q = re.compile("颜色|红色|绿色|灰色|标红|变灰|蓝色|黄色")
DARK_N = 30
# english: 7 pages, every question on them except where noted (20 in all)
EN_PAGES = ["w002", "w005", "w015", "w018", "w006", "w017", "w020"]


def load_src():
    out = []
    for part, name, field in SOURCES:
        for row in run_screen.load([part])[(part, name)]:
            out.append((part, name, field, row))
    return out


def pages_of(row, field):
    return [row[field]] if field == "page" else list(row[field])


def variant_row(part, name, field, row, variant, suffix, prefix):
    v = {"id": f"{prefix}_{row['id']}", "src": row["id"], "part": part, "set": name, "variant": variant}
    for k, val in row.items():
        if k != "id":
            v[k] = val
    v[field] = pages_of(row, field)[0] + suffix if field == "page" else [p + suffix for p in row[field]]
    return v


def category(part, row):
    if part == "webqa":
        return row["type"]
    if part == "todo":
        return row["trap"] or row["category"]
    return row["category"]


def sample_dark(src):
    """30 per source, taking categories in turn, at most one question per page while that is possible."""
    rng = random.Random(1125)
    picked = []
    for part, name, field in SOURCES:
        rows = [(p, n, f, r) for p, n, f, r in src if p == part and not COLOR_Q.search(r.get("q", ""))]
        rng.shuffle(rows)
        cats = {}
        for t in rows:
            cats.setdefault(category(part, t[3]), []).append(t)
        order = sorted(cats)
        used_pages, got = set(), []
        while len(got) < DARK_N:
            moved = False
            for c in order:
                if len(got) >= DARK_N:
                    break
                lst = cats[c]
                pick = next((t for t in lst if not set(pages_of(t[3], t[2])) & used_pages), None) or (lst[0] if lst else None)
                if pick is None:
                    continue
                lst.remove(pick)
                used_pages |= set(pages_of(pick[3], pick[2]))
                got.append(pick)
                moved = True
            if not moved:
                break
        got.sort(key=lambda t: t[3]["id"])
        picked += got
    return picked


# ------------------------------------------------------------------------------------------------ HTML changes

def add_dark(html):
    js = open(os.path.join(HERE, "dark.js"), encoding="utf-8").read()
    tag = f"<script>{js}</script>"
    return html.replace("</body>", tag + "</body>") if "</body>" in html else html + tag


SEG = re.compile(r"(?s)(<(style|script|title)[^>]*>.*?</\2>|<[^>]+>)")
CJK = re.compile(r"[㐀-鿿！-～　-〿]")


def text_nodes(html):
    """Visible text pieces of a page, in order (outside tags, style, script and title), plus placeholder/value attributes."""
    out = []
    for piece in SEG.split(html):
        if piece is None or piece in ("style", "script", "title") or piece.startswith("<"):
            if piece and piece.startswith("<"):
                out += [m.group(2) for m in re.finditer(r'\b(placeholder|value|aria-label)="([^"]*)"', piece)]
            continue
        t = piece.strip()
        if t:
            out.append(t)
    return out


def translate(html, table):
    """Replace each text piece (stripped) found in the table; the CSS `content:"…"` strings too. -> (html, missing)."""
    import html as _h
    missing = []

    def tr_text(t):
        key = _h.unescape(t.strip())
        if not CJK.search(key):
            return t
        if key in table:
            lead, trail = t[:len(t) - len(t.lstrip())], t[len(t.rstrip()):]
            return lead + _h.escape(table[key], quote=False) + trail
        missing.append(key)
        return t

    out = []
    for piece in SEG.split(html):
        if piece is None or piece in ("style", "script", "title"):
            continue
        if piece.startswith("<style"):
            piece = re.sub(r'content:\s*"([^"]*)"', lambda m: 'content:"%s"' % table.get(m.group(1), m.group(1))
                           if CJK.search(m.group(1)) else m.group(0), piece)
            out.append(piece)
        elif piece.startswith("<title"):
            out.append(re.sub(r">(.*)<", lambda m: ">" + table.get(m.group(1), m.group(1)) + "<", piece))
        elif piece.startswith("<"):
            out.append(re.sub(r'\b(placeholder|value|aria-label)="([^"]*)"',
                              lambda m: f'{m.group(1)}="{_h.escape(tr_text(m.group(2)))}"', piece))
        else:
            out.append(tr_text(piece) if piece.strip() else piece)
    html = "".join(out).replace('lang="zh-CN"', 'lang="en"').replace("lang='zh-CN'", "lang='en'")
    return html, missing


def en_table(page):
    return json.load(open(os.path.join(EN_MAPS, page + ".json"), encoding="utf-8"))


# ------------------------------------------------------------------------------------------------ build

def write_set(name, rows):
    path = os.path.join(SETS, name + ".jsonl")
    with open(path, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    return len(rows)


def build(render=True):
    os.makedirs(SETS, exist_ok=True)
    src = load_src()
    # small
    small = [variant_row(p, n, f, r, "small", "_s50", "sm") for p, n, f, r in src]
    # dark
    dark_src = sample_dark(src)
    dark = [variant_row(p, n, f, r, "dark", "_dark", "dk") for p, n, f, r in dark_src]
    os.makedirs(DARK_DIR, exist_ok=True)
    dark_pages = {}
    for p, n, f, r in dark_src:
        for pg in pages_of(r, f):
            dark_pages[pg] = p
    for f in os.listdir(DARK_DIR):
        if f.endswith(".html") and f[:-10] not in dark_pages:
            os.remove(os.path.join(DARK_DIR, f))
    for pg, part in dark_pages.items():
        html = open(os.path.join(PAGE_DIR[part], pg + ".html"), encoding="utf-8").read()
        open(os.path.join(DARK_DIR, pg + "_dark.html"), "w", encoding="utf-8").write(add_dark(html))
    # english
    from english_answers import ANSWERS
    os.makedirs(EN_DIR, exist_ok=True)
    english = []
    for p, n, f, r in src:
        if p == "webqa" and r["page"] in EN_PAGES:
            v = variant_row(p, n, f, r, "english", "_en", "en")
            if r["id"] in ANSWERS:
                v["answers_zh"] = r["answers"]
                v["answers"] = ANSWERS[r["id"]] + [a for a in r["answers"] if a not in ANSWERS[r["id"]]]
            english.append(v)
    for pg in EN_PAGES:
        html = open(os.path.join(PAGE_DIR["webqa"], pg + ".html"), encoding="utf-8").read()
        out, missing = translate(html, en_table(pg))
        if missing:
            print(f"{pg}: {len(missing)} 句没翻：{missing[:5]}")
        open(os.path.join(EN_DIR, pg + "_en.html"), "w", encoding="utf-8").write(out)
    counts = {k: write_set(k, v) for k, v in (("small", small), ("dark", dark), ("english", english))}
    print("题表：", counts, " 深色页面", len(dark_pages), " 英文页面", len(EN_PAGES))
    if render:
        import render as R
        R.render([os.path.join(DARK_DIR, f) for f in sorted(os.listdir(DARK_DIR)) if f.endswith(".html")] +
                 [os.path.join(EN_DIR, f) for f in sorted(os.listdir(EN_DIR)) if f.endswith(".html")], run_screen.IMG)
        shrink(src)


def shrink(src):
    from PIL import Image
    done = set()
    for p, n, f, r in src:
        for pg in pages_of(r, f):
            if pg in done:
                continue
            done.add(pg)
            im = Image.open(run_screen.pic(pg))
            w, h = im.size
            im.convert("RGB").resize((w // 2, round(h * (w // 2) / w)), Image.LANCZOS).save(
                os.path.join(run_screen.IMG, pg + "_s50.png"), optimize=True)
    print(f"缩图 {len(done)} 张 -> {run_screen.IMG}")


def main():
    sys.path.insert(0, HERE)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--dump")
    a = ap.parse_args()
    if a.dump:
        import html as _h
        html = open(os.path.join(PAGE_DIR["webqa"], a.dump + ".html"), encoding="utf-8").read()
        seen = []
        for t in text_nodes(html):
            t = _h.unescape(t)
            if CJK.search(t) and t not in seen:
                seen.append(t)
        for m in re.finditer(r'content:\s*"([^"]*)"', html):
            if CJK.search(m.group(1)) and m.group(1) not in seen:
                seen.append(m.group(1))
        print(json.dumps({t: "" for t in seen}, ensure_ascii=False, indent=1))
        return
    build(render=not a.no_render)


if __name__ == "__main__":
    main()
