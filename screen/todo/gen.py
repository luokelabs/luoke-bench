#!/usr/bin/env python3
"""Builds the todo pages (screenshot -> calendar / to-do) and their question table from one list of scenes.

    python3 -I screen/todo/gen.py            # writes screen/todo/pages/d###.html and screen/todo/sets/todo.jsonl

The scenes (what each screenshot shows and what the right answer is) live in scenes.py next to this file; this file
holds the page templates: group / private chat (two app looks), SMS, lock-screen notifications, desktop mail, phone
mail, desktop web page, phone article, phone app page, poster / paper photo, desktop chat window.
From td147 on, scenes_desktop.py adds whole-screen Mac desktops and dense web pages built with screen/desktop.py
(template "raw": the scene builds its own page).
Everything is made up: names, apps, places, numbers; domains end in .example.
"""
import hashlib
import html
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from scenes import SCENES as BASE_SCENES  # noqa: E402
from scenes_desktop import SCENES as DESK_SCENES  # noqa: E402

SCENES = BASE_SCENES + DESK_SCENES   # td147 on: whole-screen desktops and dense web pages, built with screen/desktop.py

FONT = '"PingFang SC","Hiragino Sans GB",sans-serif'
WEEK = "一二三四五六日"
ME = "林舟"


def esc(s):
    return html.escape(str(s), quote=True)


def txt(s):
    return esc(s).replace("\n", "<br>")


def hue(name):
    return int(hashlib.md5(name.encode()).hexdigest()[:4], 16) % 360


def avchar(name):
    part = name.split("·")[-1].strip()
    part = part.replace("（", "(").split("(")[0].strip() or name
    return part[0]


def weekday(date):
    import datetime as dt
    return WEEK[dt.date.fromisoformat(date).weekday()]


BASE = f"""*{{box-sizing:border-box;margin:0;padding:0}}
body{{font-family:{FONT};-webkit-font-smoothing:antialiased;color:#1d1d1f;background:#fff}}
.sig{{display:inline-flex;align-items:flex-end;gap:1.5px;height:11px;margin-right:5px;vertical-align:-1px}}
.sig i{{width:3px;background:currentColor;border-radius:1px}}
.sig i:nth-child(1){{height:4px}}.sig i:nth-child(2){{height:6px}}.sig i:nth-child(3){{height:8.5px}}.sig i:nth-child(4){{height:11px}}
.bat{{display:inline-block;width:25px;height:12px;border:1.5px solid currentColor;border-radius:4px;position:relative;margin-left:6px;vertical-align:-1px;opacity:.95}}
.bat::after{{content:"";position:absolute;left:1.5px;top:1.5px;bottom:1.5px;width:68%;background:currentColor;border-radius:1.5px}}
.sb{{height:47px;display:flex;justify-content:space-between;align-items:center;padding:4px 28px 0 36px;font-size:16px}}
.sb b{{font-weight:600}}.sbr{{font-size:14px;font-weight:600;display:flex;align-items:center}}
.homebar{{height:30px;display:flex;justify-content:center;align-items:center}}.homebar i{{width:136px;height:5px;border-radius:3px;background:#111}}
"""


def sbar(t, color="#111"):
    return (f'<div class="sb" style="color:{color}"><b>{t}</b><span class="sbr"><i class="sig"><i></i><i></i><i></i><i></i></i>'
            f'5G<i class="bat"></i></span></div>')


def page(shot, now, css, body, full=True, body_style=""):
    return (f'<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">\n<meta name="shot" content="{shot}">\n'
            + ('' if full else '<meta name="shot-full" content="no">\n')
            + f'<meta name="now" content="{now}">\n<style>{BASE}{css}</style></head>\n'
            f'<body style="{body_style}">{body}</body></html>\n')


# ---------------------------------------------------------------- shared content blocks

BLOCK_CSS = """
.card{background:#fff;border-radius:12px;padding:14px 16px;margin:10px 12px}
.h1{font-size:22px;font-weight:700;line-height:1.35;margin:4px 0 8px}
.h2{font-size:18px;font-weight:600;line-height:1.4;margin:2px 0 8px}
.meta{font-size:13px;color:#8a8a8e;margin:2px 0 10px}
.p{font-size:15px;line-height:1.7;margin:6px 0;color:#2c2c2e}
.kv{display:flex;font-size:15px;line-height:1.5;padding:7px 0;border-bottom:1px solid #f0f0f2}
.kv:last-child{border-bottom:none}
.kv .k{width:88px;flex:none;color:#8a8a8e}.kv .v{flex:1;color:#1d1d1f}
.btn{background:var(--c);color:#fff;text-align:center;font-size:16px;font-weight:600;border-radius:22px;padding:11px;margin:12px 0 4px}
.btns{display:flex;gap:10px;margin:10px 0 2px}.btns span{flex:1;text-align:center;border:1px solid #d4d4d8;border-radius:20px;padding:8px;font-size:14px;color:#3a3a3c}
.status{display:flex;align-items:center;gap:12px;padding:4px 0}
.status .ok{width:40px;height:40px;border-radius:50%;background:var(--c);color:#fff;font-size:22px;display:flex;align-items:center;justify-content:center;flex:none}
.status b{display:block;font-size:20px}.status span{font-size:13px;color:#8a8a8e}
.note{background:#FFF7E0;color:#7a5a00;font-size:14px;line-height:1.6;border-radius:8px;padding:10px 12px;margin:8px 0}
.warn{background:#FDECEC;color:#B3261E;font-size:14px;line-height:1.6;border-radius:8px;padding:10px 12px;margin:8px 0}
.big{padding:6px 0}.big .l{font-size:14px;color:#8a8a8e}.big .n{font-size:34px;font-weight:700;margin:4px 0;letter-spacing:.5px}.big .s{font-size:13px;color:#8a8a8e}
.code{text-align:center;padding:8px 0}.code .l{font-size:14px;color:#8a8a8e}.code .n{font-size:32px;font-weight:700;letter-spacing:3px;color:var(--c);margin-top:4px}
.tk{border-radius:12px;overflow:hidden;margin:4px 0}
.tk .top{background:var(--c);color:#fff;padding:12px 16px 14px}
.tk .dt{font-size:14px;opacity:.9}
.tk .rt{display:flex;justify-content:space-between;align-items:center;margin-top:8px}
.tk .st{font-size:24px;font-weight:700}.tk .tm{font-size:30px;font-weight:700;letter-spacing:.5px}
.tk .mid{text-align:center;font-size:14px;opacity:.95}.tk .mid i{display:block;width:90px;border-top:1px solid rgba(255,255,255,.7);margin:4px auto 0}
.tk .bot{background:#fff;padding:10px 16px;display:flex;flex-wrap:wrap;gap:6px 18px;font-size:14px;color:#3a3a3c;border:1px solid #eee;border-top:none;border-radius:0 0 12px 12px}
.tl{padding:4px 0 0 4px}.tl div{position:relative;padding:0 0 12px 18px;font-size:14px;line-height:1.5;color:#6e6e73;border-left:2px solid #e3e3e7}
.tl div:first-child{color:#1d1d1f}.tl div::before{content:"";position:absolute;left:-6px;top:4px;width:10px;height:10px;border-radius:50%;background:#d1d1d6}
.tl div:first-child::before{background:var(--c)}.tl em{display:block;font-style:normal;font-size:12px;color:#a1a1a6}
.items .it{display:flex;align-items:center;justify-content:space-between;gap:10px;padding:12px 0;border-bottom:1px solid #f0f0f2}
.items .it:last-child{border-bottom:none}.items b{display:block;font-size:16px;font-weight:600;margin-bottom:3px}
.items span{font-size:13px;color:#8a8a8e;line-height:1.5}
.tag{font-size:12px;padding:3px 8px;border-radius:10px;white-space:nowrap;flex:none}
.tag.red{background:#FDECEC;color:#D93025}.tag.gray{background:#f0f0f2;color:#8a8a8e}.tag.green{background:#E6F4EA;color:#1E8E3E}.tag.blue{background:#E8F0FE;color:#1A73E8}
.banner{border-radius:12px;padding:18px 16px;color:#fff;background:linear-gradient(135deg,var(--c),var(--c2));margin:4px 0}
.banner b{display:block;font-size:22px;line-height:1.35}.banner span{display:block;font-size:14px;opacity:.9;margin-top:6px}
.qr{display:flex;justify-content:center;padding:8px 0}
.cd{display:flex;gap:6px;align-items:center;justify-content:center;margin:10px 0}.cd span{background:#1d1d1f;color:#fff;font-size:22px;font-weight:700;padding:6px 9px;border-radius:6px}.cd em{font-style:normal;font-size:15px;color:#3a3a3c}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:8px 0}.grid div{background:#fafafa;border-radius:10px;padding:10px}
.grid i{display:block;height:84px;border-radius:8px;margin-bottom:8px}.grid b{display:block;font-size:14px;font-weight:500;line-height:1.4}
.grid em{font-style:normal;color:#E53935;font-weight:700;font-size:17px}.grid s{color:#a1a1a6;font-size:12px;margin-left:4px}
.hr{height:1px;background:#f0f0f2;margin:8px 0}
"""


def qr_svg(seed, size=120):
    h = hashlib.sha256(seed.encode()).digest() * 4
    n = 21
    c = size / n
    rects = []
    for y in range(n):
        for x in range(n):
            finder = any(x0 <= x < x0 + 7 and y0 <= y < y0 + 7 for x0, y0 in ((0, 0), (14, 0), (0, 14)))
            if finder:
                fx, fy = x % 7 if x < 7 else (x - 14) % 7, y % 7 if y < 7 else (y - 14) % 7
                on = fx in (0, 6) or fy in (0, 6) or (2 <= fx <= 4 and 2 <= fy <= 4)
            else:
                on = (h[(y * n + x) % len(h)] >> ((x + y) % 8)) & 1
            if on:
                rects.append(f'<rect x="{x * c:.2f}" y="{y * c:.2f}" width="{c + .3:.2f}" height="{c + .3:.2f}"/>')
    return f'<svg width="{size}" height="{size}" viewBox="0 0 {size} {size}" fill="#111">{"".join(rects)}</svg>'


def blocks(bs):
    out = []
    for b in bs:
        t = b[0]
        if t == "card":
            out.append(f'<div class="card">{blocks(b[1])}</div>')
        elif t in ("h1", "h2", "meta"):
            out.append(f'<div class="{t}">{txt(b[1])}</div>')
        elif t == "p":
            out.append(f'<p class="p">{txt(b[1])}</p>')
        elif t == "kv":
            out.append("".join(f'<div class="kv"><div class="k">{txt(k)}</div><div class="v">{txt(v)}</div></div>' for k, v in b[1]))
        elif t == "btn":
            out.append(f'<div class="btn">{txt(b[1])}</div>')
        elif t == "btns":
            out.append('<div class="btns">' + "".join(f"<span>{txt(x)}</span>" for x in b[1]) + "</div>")
        elif t == "status":
            out.append(f'<div class="status"><div class="ok">✓</div><div><b>{txt(b[1])}</b><span>{txt(b[2])}</span></div></div>')
        elif t in ("note", "warn"):
            out.append(f'<div class="{t}">{txt(b[1])}</div>')
        elif t == "big":
            out.append(f'<div class="big"><div class="l">{txt(b[1])}</div><div class="n">{txt(b[2])}</div><div class="s">{txt(b[3])}</div></div>')
        elif t == "code":
            out.append(f'<div class="code"><div class="l">{txt(b[1])}</div><div class="n">{txt(b[2])}</div></div>')
        elif t == "ticket":
            d = b[1]
            mid = f'<div class="mid">{txt(d["no"])}<i></i>{txt(d.get("dur", ""))}</div>'
            out.append(f'<div class="tk"><div class="top"><div class="dt">{txt(d["date"])}</div><div class="rt">'
                       f'<div><div class="tm">{txt(d["dep"])}</div><div class="st">{txt(d["from"])}</div></div>{mid}'
                       f'<div style="text-align:right"><div class="tm">{txt(d["arr"])}</div><div class="st">{txt(d["to"])}</div></div></div></div>'
                       f'<div class="bot">' + "".join(f"<span>{txt(x)}</span>" for x in d["info"]) + "</div></div>")
        elif t == "timeline":
            out.append('<div class="tl">' + "".join(f"<div>{txt(x)}<em>{txt(w)}</em></div>" for w, x in b[1]) + "</div>")
        elif t == "items":
            out.append('<div class="items">' + "".join(
                f'<div class="it"><div><b>{txt(a)}</b><span>{txt(s)}</span></div>{f'<span class="tag {tone}">{txt(tag)}</span>' if tag else ''}</div>'
                for a, s, tag, tone in b[1]) + "</div>")
        elif t == "banner":
            out.append(f'<div class="banner"><b>{txt(b[1])}</b><span>{txt(b[2])}</span></div>')
        elif t == "qr":
            out.append(f'<div class="qr">{qr_svg(b[1])}</div>')
        elif t == "countdown":
            parts = "".join(f"<span>{p}</span><em>{u}</em>" for p, u in b[2])
            out.append(f'<div class="cd"><em>{txt(b[1])}</em>{parts}</div>')
        elif t == "grid":
            out.append('<div class="grid">' + "".join(
                f'<div><i style="background:linear-gradient(135deg,hsl({hue(n)},60%,82%),hsl({(hue(n) + 40) % 360},55%,70%))"></i>'
                f'<b>{txt(n)}</b><em>{txt(p)}</em><s>{txt(o)}</s></div>' for n, p, o in b[1]) + "</div>")
        elif t == "hr":
            out.append('<div class="hr"></div>')
        elif t == "html":
            out.append(b[1])
        else:
            raise ValueError(t)
    return "".join(out)


# ---------------------------------------------------------------- poster (also used inside chats)

POSTER_CSS = """
.pst{border-radius:6px;overflow:hidden;color:#fff;padding:26px 22px 20px;position:relative}
.pst .kk{font-size:14px;letter-spacing:2px;opacity:.9}
.pst .tt{font-size:36px;font-weight:800;line-height:1.2;margin:10px 0 6px;letter-spacing:1px}
.pst .su{font-size:15px;opacity:.92;margin-bottom:18px}
.pst .ln{display:flex;font-size:15px;line-height:1.5;padding:7px 0;border-top:1px dashed rgba(255,255,255,.45)}
.pst .ln .k{width:72px;flex:none;opacity:.8}.pst .ln .v{font-weight:600}
.pst .ft{display:flex;justify-content:space-between;align-items:flex-end;margin-top:16px;font-size:13px;opacity:.95;gap:10px}
.pst .ft .q{background:#fff;padding:5px;border-radius:4px;flex:none}
.pst.paper{color:#222;background:#fbfaf6 !important;border:1px solid #ddd;font-family:"Songti SC",serif}
.pst.paper .tt{font-size:28px;text-align:center;border-bottom:2px solid #222;padding-bottom:10px}
.pst.paper .ln{border-top:1px solid #e2e0d8}.pst.paper .kk{text-align:center;color:#555}
.pst.mini{padding:16px 14px 12px}.pst.mini .tt{font-size:24px;margin:6px 0 4px}.pst.mini .su{font-size:12px;margin-bottom:10px}
.pst.mini .ln{font-size:12px;padding:5px 0}.pst.mini .ln .k{width:50px}.pst.mini .kk{font-size:11px}.pst.mini .ft{font-size:11px;margin-top:10px}
"""


def poster(d, mini=False):
    bg = f'background:linear-gradient(160deg,{d["bg"][0]},{d["bg"][1]})'
    cls = "pst" + (" paper" if d.get("paper") else "") + (" mini" if mini else "")
    lines = "".join(f'<div class="ln"><div class="k">{txt(k)}</div><div class="v">{txt(v)}</div></div>' for k, v in d["lines"])
    q = f'<div class="q">{qr_svg(d["title"], 54 if mini else 74)}</div>' if d.get("qr") else ""
    foot = f'<div class="ft"><div>{txt(d.get("foot", ""))}</div>{q}</div>' if (d.get("foot") or q) else ""
    return (f'<div class="{cls}" style="{bg}"><div class="kk">{txt(d.get("kicker", ""))}</div><div class="tt">{txt(d["title"])}</div>'
            f'<div class="su">{txt(d.get("sub", ""))}</div>{lines}{foot}</div>')


def tpl_poster(p, now):
    css = POSTER_CSS + """
body{background:#000;color:#fff;width:390px;min-height:844px;display:flex;flex-direction:column}
.top{display:flex;justify-content:space-between;align-items:center;padding:6px 16px 10px;font-size:15px}
.top b{display:block;text-align:center;font-size:16px}.top span{display:block;text-align:center;font-size:12px;color:#aaa;font-weight:400}
.stage{flex:1;display:flex;align-items:center;justify-content:center;padding:10px 14px}
.stage>div{width:100%}
.tools{display:flex;justify-content:space-around;padding:14px 0 6px;font-size:22px;color:#4c9bff}
"""
    body = (sbar(now[11:], "#fff") + f'<div class="top"><span style="font-size:26px;color:#4c9bff">‹</span><div><b>{txt(p["date"])}</b>'
            f'<span>{txt(p["time"])}</span></div><span style="color:#4c9bff">编辑</span></div>'
            f'<div class="stage"><div>{poster(p["poster"])}</div></div>'
            '<div class="tools"><span>⇪</span><span>♡</span><span>ⓘ</span><span>🗑</span></div><div class="homebar"><i style="background:#fff"></i></div>')
    return page("phone", now, css, body, full=False)


# ---------------------------------------------------------------- phone chat (two looks: qy / ml)

CHAT_CSS = {
    "qy": """
:root{--bg:#F5F7FA;--bar:#FFFFFF;--line:#E4E8EE;--ob:#fff;--mb:#3E7BFA;--mt:#fff;--r:14px;--avr:12px;--nav:#1d1d1f}
.o .bb{border:1px solid #E6EAF0}
""",
    "ml": """
:root{--bg:#FBF8F4;--bar:#5B3E96;--line:#ECE6DE;--ob:#fff;--mb:#FFB35C;--mt:#2b1a00;--r:18px;--avr:50%;--nav:#fff}
.inp{background:#fff !important}
""",
}
CHAT_BASE = POSTER_CSS + """
body{width:390px;min-height:844px;display:flex;flex-direction:column;background:var(--bg)}
.hd{background:var(--bar);color:var(--nav)}
.nav{height:50px;display:flex;align-items:center;justify-content:space-between;padding:0 14px;border-bottom:1px solid var(--line)}
.nav .bk{font-size:16px;width:60px}.nav .bk b{font-size:26px;font-weight:300;vertical-align:-3px;margin-right:3px}
.nav .ttl{font-size:17px;font-weight:600;text-align:center;flex:1}.nav .mr{width:60px;text-align:right;font-size:20px;letter-spacing:1px}
.pin{background:#FFF8E6;color:#6b5300;font-size:13px;padding:8px 14px;border-bottom:1px solid #f1e6c8;line-height:1.5}
.msgs{flex:1;padding:4px 12px 18px}
.ts{text-align:center;color:#9a978f;font-size:12px;margin:16px 0 8px}
.row{display:flex;margin:12px 0;align-items:flex-start}
.row.m{justify-content:flex-end}
.av{width:40px;height:40px;border-radius:var(--avr);color:#fff;display:flex;align-items:center;justify-content:center;font-size:16px;font-weight:500;flex:none}
.o .av{margin-right:9px}.m .av{margin-left:9px}
.nm{font-size:12px;color:#8a877f;margin:0 0 4px 2px}
.bb{max-width:262px;padding:9px 12px;border-radius:var(--r);font-size:16px;line-height:1.5;background:var(--ob);word-break:break-word}
.m .bb{background:var(--mb);color:var(--mt)}
.pimg{width:230px}
.lcard{width:250px;background:#fff;border-radius:8px;padding:12px;border:1px solid var(--line)}
.lcard b{font-size:15px;line-height:1.4;display:block}.lcard p{font-size:13px;color:#8a8a8e;margin:6px 0;line-height:1.5}
.lcard em{font-style:normal;font-size:12px;color:#a1a1a6;border-top:1px solid #f0f0f2;display:block;padding-top:6px}
.sys{text-align:center;font-size:12px;color:#8a877f;margin:10px 30px}
.inp{background:var(--bar);border-top:1px solid var(--line);display:flex;align-items:center;padding:9px 10px 6px;gap:10px;font-size:22px;color:#555}
.inp .box{flex:1;height:38px;background:#fff;border-radius:8px;border:1px solid var(--line)}
"""


def avatar(name):
    return f'<div class="av" style="background:hsl({hue(name)},45%,58%)">{esc(avchar(name))}</div>'


ME_AV = '<div class="av" style="background:linear-gradient(135deg,#5B8DEF,#7C5CE0)">舟</div>'


def chat_rows(msgs, group):
    out = []
    for m in msgs:
        k = m[0]
        if k == "t":
            out.append(f'<div class="ts">{txt(m[1])}</div>')
        elif k == "sys":
            out.append(f'<div class="sys">{txt(m[1])}</div>')
        elif k == "m":
            out.append(f'<div class="row m"><div class="bb">{txt(m[1])}</div>{ME_AV}</div>')
        else:
            name = m[1]
            nm = f'<div class="nm">{txt(name)}</div>' if group else ""
            if k == "o":
                inner = f'<div class="bb">{txt(m[2])}</div>'
            elif k == "poster":
                inner = f'<div class="pimg">{poster(m[2], mini=True)}</div>'
            elif k == "card":
                inner = f'<div class="lcard"><b>{txt(m[2])}</b><p>{txt(m[3])}</p><em>{txt(m[4])}</em></div>'
            else:
                raise ValueError(k)
            out.append(f'<div class="row o">{avatar(name)}<div>{nm}{inner}</div></div>')
    return "".join(out)


def tpl_chat(p, now):
    style = p.get("style", "qy")
    group = p.get("group", True)
    pin = f'<div class="pin">📌 {txt(p["pin"])}</div>' if p.get("pin") else ""
    back = "" if str(p.get("back", "")).isdigit() else p.get("back", "")
    body = (f'<div class="hd">{sbar(now[11:], "#fff" if style == "ml" else "#111")}<div class="nav">'
            f'<span class="bk"><b>‹</b>{txt(back)}</span><span class="ttl">{txt(p["title"])}</span><span class="mr">···</span></div></div>{pin}'
            f'<div class="msgs">{chat_rows(p["msgs"], group)}</div>'
            '<div class="inp"><span>🎙</span><span class="box"></span><span>☺</span><span>⊕</span></div>'
            '<div class="homebar" style="background:var(--bar)"><i></i></div>')
    return page("phone", now, CHAT_CSS[style] + CHAT_BASE, body)


# ---------------------------------------------------------------- SMS

SMS_CSS = """
body{width:390px;min-height:844px;display:flex;flex-direction:column;background:#fff}
.nav{display:flex;align-items:center;padding:4px 12px 10px;border-bottom:1px solid #eee}
.nav .bk{font-size:28px;color:#1a73e8;width:40px;font-weight:300}
.nav .who{flex:1;text-align:center}.nav .who i{display:inline-flex;width:44px;height:44px;border-radius:50%;background:#C9CED6;color:#fff;align-items:center;justify-content:center;font-size:20px;font-style:normal}
.nav .who b{display:block;font-size:13px;font-weight:500;margin-top:3px;color:#333}.nav .who span{display:block;font-size:11px;color:#999}
.nav .mr{width:40px;text-align:right;font-size:20px;color:#1a73e8}
.msgs{flex:1;padding:6px 14px 20px}
.ts{text-align:center;color:#8e8e93;font-size:12px;margin:16px 0 8px}
.bb{max-width:290px;background:#E9E9EB;border-radius:18px;padding:10px 13px;font-size:16px;line-height:1.5;margin:4px 0;word-break:break-word}
.me{display:flex;justify-content:flex-end}.me .bb{background:#2F80ED;color:#fff}
.inp{display:flex;align-items:center;gap:10px;padding:8px 12px;border-top:1px solid #f0f0f0;font-size:22px;color:#8e8e93}
.inp .box{flex:1;height:36px;border:1px solid #d1d1d6;border-radius:18px;font-size:14px;color:#aaa;display:flex;align-items:center;padding-left:14px}
.tip{font-size:12px;color:#8e8e93;text-align:center;margin:2px 0 0}
"""


def tpl_sms(p, now):
    rows = []
    for m in p["msgs"]:
        if m[0] == "t":
            rows.append(f'<div class="ts">{txt(m[1])}</div>')
        elif m[0] == "m":
            rows.append(f'<div class="me"><div class="bb">{txt(m[1])}</div></div>')
        else:
            rows.append(f'<div class="bb">{txt(m[1])}</div>')
    icon = p.get("icon") or avchar(p["sender"])
    sub = p.get("sub", "短信")
    body = (sbar(now[11:]) + f'<div class="nav"><span class="bk">‹</span><div class="who"><i>{esc(icon)}</i><b>{txt(p["sender"])} ›</b>'
            f'<span>{txt(sub)}</span></div><span class="mr">ⓘ</span></div><div class="msgs">{"".join(rows)}</div>'
            f'<div class="inp"><span>⊕</span><span class="box">短信</span><span>🎙</span></div><div class="homebar"><i></i></div>')
    return page("phone", now, SMS_CSS, body)


# ---------------------------------------------------------------- lock screen

LOCK_CSS = """
body{width:390px;min-height:844px;display:flex;flex-direction:column;color:#fff}
.lk{text-align:center;font-size:15px;margin-top:6px}
.clk{text-align:center;font-size:88px;font-weight:300;letter-spacing:1px;line-height:1;margin-top:6px}
.dte{text-align:center;font-size:19px;font-weight:500;margin-top:4px;opacity:.95}
.ns{margin-top:auto;padding:0 10px 10px}
.nt{background:rgba(245,245,247,.82);color:#111;border-radius:20px;padding:12px 14px 13px;margin-top:8px}
.nh{display:flex;align-items:center;font-size:13px;color:#555;margin-bottom:5px}
.nh i{width:22px;height:22px;border-radius:6px;display:inline-flex;align-items:center;justify-content:center;font-style:normal;font-size:13px;margin-right:7px}
.nh span{flex:1;text-transform:uppercase;letter-spacing:.3px}.nh em{font-style:normal;color:#777}
.nt b{display:block;font-size:15px;font-weight:600;line-height:1.4}.nt p{font-size:15px;line-height:1.45;color:#222}
.btm{display:flex;justify-content:space-between;padding:16px 46px 8px}
.btm i{width:50px;height:50px;border-radius:50%;background:rgba(0,0,0,.28);display:flex;align-items:center;justify-content:center;font-style:normal;font-size:21px}
"""


def tpl_lock(p, now):
    import datetime as dt
    d = dt.date.fromisoformat(now[:10])
    nowm = int(now[11:13]) * 60 + int(now[14:16])

    def mins(w):  # newest first, like a real lock screen
        if w == "现在":
            return nowm
        if w.endswith("分钟前"):
            return nowm - int(w[:-3])
        day = -1440 if w.startswith("昨天") else 0
        h, m = w.split()[-1].split(":")
        return day + int(h) * 60 + int(m)

    notes = "".join(
        f'<div class="nt"><div class="nh"><i style="background:{c}">{ic}</i><span>{txt(app)}</span><em>{txt(w)}</em></div>'
        f'<b>{txt(t)}</b><p>{txt(b)}</p></div>' for app, ic, c, w, t, b in sorted(p["notes"], key=lambda n: -mins(n[3])))
    bg = p.get("bg", ("#3A4A7A", "#C77D8E"))
    body = (sbar("", "#fff").replace("<b></b>", f"<b>{txt(p.get('carrier', '青号通信'))}</b>") + '<div class="lk">🔒</div>'
            f'<div class="clk">{now[11:]}</div><div class="dte">{d.month}月{d.day}日 星期{WEEK[d.weekday()]}</div>'
            f'<div class="ns">{notes}</div><div class="btm"><i>🔦</i><i>📷</i></div><div class="homebar"><i style="background:#fff"></i></div>')
    return page("phone", now, LOCK_CSS, body, body_style=f"background:linear-gradient(170deg,{bg[0]},{bg[1]})")


# ---------------------------------------------------------------- desktop mail

MAILD_CSS = BLOCK_CSS + """
body{width:1440px;height:900px;background:#d9dbe0;overflow:hidden}
.win{position:absolute;inset:0;display:flex;flex-direction:column;background:#fff}
.tb{height:52px;background:#ECECEE;border-bottom:1px solid #d6d6da;display:flex;align-items:center;padding:0 16px;gap:8px}
.tb .l{display:flex;gap:8px;width:210px}.tb .l i{width:12px;height:12px;border-radius:50%}
.tb .s{margin-left:auto;width:260px;height:30px;border-radius:7px;background:#fff;border:1px solid #d6d6da;color:#999;font-size:13px;display:flex;align-items:center;padding-left:10px}
.tb .ic{font-size:17px;color:#666;margin:0 8px}
.main{flex:1;display:flex;min-height:0}
.side{width:220px;background:#F3F3F5;border-right:1px solid #e0e0e4;padding:14px 10px;font-size:14px}
.side div{padding:7px 10px;border-radius:6px;display:flex;justify-content:space-between;color:#333}
.side div.on{background:#D6E4FB}.side h6{font-size:12px;color:#999;font-weight:500;padding:12px 10px 4px}
.list{width:370px;border-right:1px solid #e6e6ea;overflow:hidden}
.mi{padding:12px 16px 12px 24px;border-bottom:1px solid #efefef;position:relative}
.mi.on{background:#2F6FE0;color:#fff}.mi.on span,.mi.on p{color:#e8efff}
.mi .r1{display:flex;justify-content:space-between;font-size:14px}.mi .r1 b{font-weight:600}.mi .r1 span{color:#999;font-size:12px}
.mi .sj{font-size:13px;margin:3px 0}.mi p{font-size:12px;color:#888;line-height:1.5;height:36px;overflow:hidden}
.mi .dot{position:absolute;left:9px;top:17px;width:8px;height:8px;border-radius:50%;background:#2F6FE0}
.rd{flex:1;padding:26px 40px;overflow:hidden}
.rd .sj{font-size:22px;font-weight:600;margin-bottom:14px}
.rd .fr{display:flex;align-items:center;gap:12px;padding-bottom:14px;border-bottom:1px solid #eee}
.rd .fr .av{width:42px;height:42px;border-radius:50%;color:#fff;display:flex;align-items:center;justify-content:center;font-size:17px}
.rd .fr b{font-size:15px}.rd .fr span{font-size:13px;color:#888}.rd .fr .tm{margin-left:auto;font-size:13px;color:#888}
.rd .bd{padding-top:16px;max-width:820px}.rd .p{font-size:15px}.rd .kv .k{width:110px}
"""

DEFAULT_LIST = [
    ("周报助手", "11 月第 4 周周报汇总", "本周共收到 18 份周报，点击查看各组汇总与亮点。", "昨天"),
    ("青石科技 IT 支持", "【已完成】工单 #20871 已关闭", "您提交的打印机故障工单已处理完成，如仍有问题请重新提交。", "11月21日"),
    ("云书", "你关注的作者更新了", "《慢慢来，比较快》更新至第 12 章，点击继续阅读。", "11月20日"),
    ("财务部", "10 月报销已到账", "您 10 月提交的 2 笔报销已打款，请注意查收。", "11月19日"),
]


def tpl_mail_desktop(p, now):
    sel = (p["from_name"], p["subject"], p.get("preview", ""), p["list_time"])
    others = p.get("list", DEFAULT_LIST)
    pos = p.get("pos", 1)
    items = others[:pos] + [None] + others[pos:]
    li = []
    for it in items[:7]:
        if it is None:
            f, s, pv, t = sel
            li.append(f'<div class="mi on"><div class="r1"><b>{txt(f)}</b><span>{txt(t)}</span></div><div class="sj">{txt(s)}</div><p>{txt(pv)}</p></div>')
        else:
            f, s, pv, t = it
            li.append(f'<div class="mi"><div class="r1"><b>{txt(f)}</b><span>{txt(t)}</span></div><div class="sj">{txt(s)}</div><p>{txt(pv)}</p></div>')
    side = ('<div class="on"><span>📥 收件箱</span><span>12</span></div><div><span>⭐ 已加星标</span></div><div><span>📤 已发送</span></div>'
            '<div><span>📝 草稿</span><span>2</span></div><div><span>🗑 已删除</span></div><div><span>🚫 垃圾邮件</span></div>'
            '<h6>文件夹</h6><div><span>📁 工作</span></div><div><span>📁 账单</span></div><div><span>📁 订阅</span></div>')
    to = p.get("to", f"{ME} <lin.zhou@mail.example>")
    body = (f'<div class="win" style="--c:#2F6FE0;--c2:#5B8DEF"><div class="tb"><div class="l"><i style="background:#FF5F57"></i><i style="background:#FEBC2E"></i>'
            f'<i style="background:#28C840"></i></div><span class="ic">✎</span><span class="ic">↩</span><span class="ic">↪</span><span class="ic">🗑</span>'
            f'<span class="ic">🏷</span><div class="s">🔍 搜索</div></div><div class="main"><div class="side">{side}</div>'
            f'<div class="list">{"".join(li)}</div><div class="rd"><div class="sj">{txt(p["subject"])}</div>'
            f'<div class="fr"><div class="av" style="background:hsl({hue(p["from_name"])},45%,55%)">{esc(avchar(p["from_name"]))}</div>'
            f'<div><b>{txt(p["from_name"])}</b> <span>&lt;{txt(p["from_addr"])}&gt;</span><br><span>收件人：{txt(to)}</span></div>'
            f'<div class="tm">{txt(p["time"])}</div></div><div class="bd">{blocks(p["body"])}</div></div></div></div>')
    return page("desktop", now, MAILD_CSS, body, full=False)


# ---------------------------------------------------------------- phone mail

MAILP_CSS = BLOCK_CSS + """
body{width:390px;min-height:844px;display:flex;flex-direction:column;--c:#2F6FE0}
.nav{display:flex;justify-content:space-between;align-items:center;padding:6px 16px 10px;color:#2F6FE0;font-size:17px}
.nav b{font-size:28px;font-weight:300;vertical-align:-3px;margin-right:2px}
.wrap{flex:1;padding:0 18px 20px}
.sj{font-size:22px;font-weight:700;line-height:1.35;margin:4px 0 14px}
.fr{display:flex;gap:10px;align-items:center;padding-bottom:12px;border-bottom:1px solid #eee;margin-bottom:10px}
.fr .av{width:40px;height:40px;border-radius:50%;color:#fff;display:flex;align-items:center;justify-content:center;font-size:17px;flex:none}
.fr b{font-size:16px}.fr span{display:block;font-size:13px;color:#8a8a8e}.fr .tm{margin-left:auto;font-size:13px;color:#8a8a8e;align-self:flex-start}
.p{font-size:16px}.kv{font-size:15px}
.tools{display:flex;justify-content:space-around;border-top:1px solid #eee;padding:12px 0 4px;color:#2F6FE0;font-size:20px}
"""


def tpl_mail_phone(p, now):
    body = (sbar(now[11:]) + f'<div class="nav"><span><b>‹</b>收件箱</span><span>⌃ &nbsp; ⌄</span></div><div class="wrap">'
            f'<div class="sj">{txt(p["subject"])}</div><div class="fr"><div class="av" style="background:hsl({hue(p["from_name"])},45%,55%)">'
            f'{esc(avchar(p["from_name"]))}</div><div><b>{txt(p["from_name"])}</b><span>{txt(p["from_addr"])}</span><span>发给 我</span></div>'
            f'<div class="tm">{txt(p["time"])}</div></div>{blocks(p["body"])}</div>'
            '<div class="tools"><span>⚑</span><span>📁</span><span>🗑</span><span>↩</span><span>✎</span></div><div class="homebar"><i></i></div>')
    return page("phone", now, MAILP_CSS, body)


# ---------------------------------------------------------------- desktop web page

WEB_CSS = BLOCK_CSS + """
body{width:1440px;background:#f5f6f8}
.chrome{background:#DEE1E6;padding:8px 12px 0}
.tabs{display:flex;align-items:flex-end;gap:2px;height:34px}
.tabs .dots{display:flex;gap:8px;margin:0 16px 10px 4px}.tabs .dots i{width:12px;height:12px;border-radius:50%}
.tab{background:#fff;border-radius:8px 8px 0 0;padding:8px 14px;font-size:13px;width:240px;display:flex;justify-content:space-between;gap:8px;white-space:nowrap}
.tab span:first-child{overflow:hidden;text-overflow:ellipsis;min-width:0}
.tab.off{background:transparent;color:#555}
.url{background:#fff;display:flex;align-items:center;gap:14px;padding:7px 14px;font-size:14px;color:#666}
.url .bar{flex:1;background:#F1F3F4;border-radius:16px;padding:7px 14px;color:#222}
.site{background:#fff;border-bottom:1px solid #e8e8ec}
.site .in{width:1180px;margin:0 auto;display:flex;align-items:center;height:62px;gap:30px}
.site .logo{font-size:21px;font-weight:700;color:var(--c);display:flex;align-items:center;gap:8px}
.site .logo i{width:30px;height:30px;border-radius:8px;background:linear-gradient(135deg,var(--c),var(--c2))}
.site nav{display:flex;gap:26px;font-size:15px;color:#444}.site .usr{margin-left:auto;font-size:14px;color:#666}
.pg{width:1180px;margin:22px auto 40px;display:flex;gap:22px;align-items:flex-start}
.mn{flex:1;background:#fff;border-radius:12px;padding:26px 32px}
.mn .h1{font-size:28px}.mn .p{font-size:16px;line-height:1.85}.mn .kv{font-size:16px;padding:10px 0}.mn .kv .k{width:120px}
.mn .btn{display:inline-block;padding:11px 46px}
.sd{width:320px;background:#fff;border-radius:12px;padding:18px 20px}
.sd h4{font-size:16px;margin-bottom:8px}.sd div{font-size:14px;color:#444;padding:9px 0;border-bottom:1px solid #f2f2f4;line-height:1.5}
.ft{text-align:center;color:#999;font-size:12px;padding:10px 0 30px}
"""


def tpl_web(p, now):
    side = ""
    if p.get("side"):
        side = f'<div class="sd"><h4>{txt(p["side"][0])}</h4>' + "".join(f"<div>{txt(x)}</div>" for x in p["side"][1]) + "</div>"
    nav = "".join(f"<span>{txt(x)}</span>" for x in p.get("nav", []))
    c, c2 = p.get("color", ("#2F6FE0", "#6A5CE0"))
    body = (f'<div style="--c:{c};--c2:{c2}"><div class="chrome"><div class="tabs"><span class="dots"><i style="background:#FF5F57"></i>'
            f'<i style="background:#FEBC2E"></i><i style="background:#28C840"></i></span><div class="tab"><span>{txt(p["tab"])}</span><span>×</span></div>'
            f'<div class="tab off"><span>{txt(p.get("tab2", "新标签页"))}</span><span>×</span></div></div></div>'
            f'<div class="url"><span>← → ↻</span><div class="bar">🔒 {txt(p["url"])}</div><span>☆ ⋮</span></div>'
            f'<div class="site"><div class="in"><div class="logo"><i></i>{txt(p["site"])}</div><nav>{nav}</nav>'
            f'<div class="usr">{txt(p.get("user", "林舟 ▾"))}</div></div></div>'
            f'<div class="pg"><div class="mn">{blocks(p["main"])}</div>{side}</div>'
            f'<div class="ft">© 2026 {txt(p["site"])} · {txt(p["url"].split("/")[0])}</div></div>')
    return page("desktop", now, WEB_CSS, body)


# ---------------------------------------------------------------- phone app page / phone article

APP_CSS = BLOCK_CSS + """
body{width:390px;min-height:844px;display:flex;flex-direction:column;background:var(--bg)}
.ah{background:var(--hb);color:var(--hc)}
.nav{display:flex;align-items:center;justify-content:space-between;height:46px;padding:0 14px;font-size:17px}
.nav .t{font-weight:600}.nav .x{width:50px;font-size:24px;font-weight:300}.nav .y{width:50px;text-align:right;font-size:18px}
.bd{flex:1;padding:2px 0 16px}
.tabbar{display:flex;justify-content:space-around;background:#fff;border-top:1px solid #eee;padding:7px 0 2px;font-size:11px;color:#8a8a8e}
.tabbar div{text-align:center}.tabbar i{display:block;font-style:normal;font-size:21px}.tabbar .on{color:var(--c)}
"""


def tpl_app(p, now):
    c, c2 = p.get("color", ("#2F6FE0", "#5B8DEF"))
    solid = p.get("solid", True)
    hb, hc = (c, "#fff") if solid else ("#fff", "#1d1d1f")
    tab = ""
    if p.get("tabbar"):
        tab = '<div class="tabbar">' + "".join(
            f'<div class="{"on" if i == p.get("tab_on", 0) else ""}"><i>{ic}</i>{txt(n)}</div>' for i, (ic, n) in enumerate(p["tabbar"])) + "</div>"
    body = (f'<div class="ah">{sbar(now[11:], hc)}<div class="nav"><span class="x">‹</span><span class="t">{txt(p["title"])}</span>'
            f'<span class="y">{txt(p.get("right", "···"))}</span></div></div><div class="bd">{blocks(p["blocks"])}</div>{tab}<div class="homebar" style="background:#fff"><i></i></div>')
    return page("phone", now, APP_CSS, body, body_style=f"--c:{c};--c2:{c2};--hb:{hb};--hc:{hc};--bg:{p.get('bg', '#F2F3F5')}")


ART_CSS = BLOCK_CSS + """
body{width:390px;min-height:844px;background:#fff;--c:#C62828}
.ub{background:#F2F2F4;padding:0 0 8px}.ub .u{margin:0 12px;background:#fff;border-radius:10px;padding:8px 12px;font-size:14px;color:#555;text-align:center}
.wrap{padding:16px 18px 30px}
.wrap .h1{font-size:23px}.wrap .p{font-size:16.5px;line-height:1.85;margin:10px 0}
.src{display:flex;align-items:center;gap:8px;font-size:13px;color:#8a8a8e;margin-bottom:14px}.src b{color:#3466D6;font-weight:500}
.ad{border:1px solid #eee;border-radius:10px;padding:12px;margin-top:18px;font-size:13px;color:#999}
.ad b{display:block;color:#333;font-size:15px;margin:4px 0}
.img{height:170px;border-radius:8px;margin:12px 0;display:flex;align-items:flex-end;padding:10px;color:#fff;font-size:13px}
"""


def tpl_article(p, now):
    paras = []
    for x in p["paras"]:
        if isinstance(x, tuple):
            paras.append(blocks([x]))
        else:
            paras.append(f'<p class="p">{txt(x)}</p>')
    img = ""
    if p.get("img"):
        a, b, cap = p["img"]
        img = f'<div class="img" style="background:linear-gradient(135deg,{a},{b})">{txt(cap)}</div>'
    ad = ""
    if p.get("ad"):
        ad = f'<div class="ad">广告<b>{txt(p["ad"][0])}</b>{txt(p["ad"][1])}</div>'
    body = (f'<div class="ub">{sbar(now[11:])}<div class="u">🔒 {txt(p["url"])}</div></div><div class="wrap">'
            f'<div class="h1">{txt(p["title"])}</div><div class="src"><b>{txt(p["source"])}</b><span>{txt(p["meta"])}</span></div>'
            f'{img}{"".join(paras)}{ad}</div>')
    return page("phone", now, ART_CSS, body)


# ---------------------------------------------------------------- desktop chat window

MACCHAT_CSS = """
body{width:1440px;height:900px;background:#cfd3da;overflow:hidden}
.win{position:absolute;inset:0;display:flex}
.ws{width:72px;background:#1F2A44;padding-top:44px;display:flex;flex-direction:column;align-items:center;gap:14px}
.ws i{width:42px;height:42px;border-radius:10px;display:flex;align-items:center;justify-content:center;color:#fff;font-style:normal;font-weight:700}
.dots{position:absolute;top:14px;left:16px;display:flex;gap:8px}.dots i{width:12px;height:12px;border-radius:50%}
.sl{width:280px;background:#27365A;color:#cdd5e6;padding:40px 0 0;font-size:15px}
.sl h3{color:#fff;font-size:18px;padding:0 18px 14px;border-bottom:1px solid rgba(255,255,255,.1)}
.sl h6{font-size:12px;font-weight:500;color:#8d9abb;padding:16px 18px 6px}
.sl div{padding:7px 18px;display:flex;justify-content:space-between}.sl div.on{background:#7C5CE0;color:#fff}
.sl em{font-style:normal;background:#E5484D;color:#fff;border-radius:9px;font-size:11px;padding:1px 6px}
.mc{flex:1;background:#fff;display:flex;flex-direction:column}
.mh{height:58px;border-bottom:1px solid #e6e8ec;display:flex;align-items:center;padding:0 24px;font-size:18px;font-weight:600;gap:10px}
.mh span{font-size:13px;color:#999;font-weight:400}
.ms{flex:1;padding:10px 40px;overflow:hidden}
.ts{text-align:center;font-size:12px;color:#999;margin:18px 0 8px}
.row{display:flex;margin:14px 0;align-items:flex-start;gap:10px}.row.m{justify-content:flex-end}
.av{width:38px;height:38px;border-radius:8px;color:#fff;display:flex;align-items:center;justify-content:center;font-size:15px;flex:none}
.nm{font-size:13px;color:#888;margin-bottom:4px}
.bb{max-width:620px;background:#F1F3F6;border-radius:8px;padding:10px 14px;font-size:15px;line-height:1.6}
.m .bb{background:#DCD3FF}
.ip{height:130px;border-top:1px solid #e6e8ec;padding:14px 24px;color:#aaa;font-size:14px}
.ip div{font-size:18px;color:#777;margin-bottom:10px;letter-spacing:8px}
"""


def tpl_macchat(p, now):
    rows = []
    for m in p["msgs"]:
        if m[0] == "t":
            rows.append(f'<div class="ts">{txt(m[1])}</div>')
        elif m[0] == "m":
            rows.append(f'<div class="row m"><div class="bb">{txt(m[1])}</div><div class="av" style="background:linear-gradient(135deg,#5B8DEF,#7C5CE0)">舟</div></div>')
        else:
            rows.append(f'<div class="row"><div class="av" style="background:hsl({hue(m[1])},45%,55%)">{esc(avchar(m[1]))}</div>'
                        f'<div><div class="nm">{txt(m[1])}</div><div class="bb">{txt(m[2])}</div></div></div>')
    sl = []
    for name, on, badge in p["chans"]:
        b = f"<em>{badge}</em>" if badge else ""
        sl.append(f'<div class="{"on" if on else ""}"><span>{txt(name)}</span>{b}</div>')
    body = (f'<div class="win"><div class="dots"><i style="background:#FF5F57"></i><i style="background:#FEBC2E"></i><i style="background:#28C840"></i></div>'
            f'<div class="ws"><i style="background:#3E6AE1">{esc(p["ws"][0])}</i><i style="background:#5A677F">+</i></div>'
            f'<div class="sl"><h3>{txt(p["ws"])} ▾</h3><h6>频道</h6>{"".join(sl[:p.get("nch", len(sl))])}<h6>私信</h6>{"".join(sl[p.get("nch", len(sl)):])}</div>'
            f'<div class="mc"><div class="mh">{txt(p["title"])}<span>{txt(p.get("sub", ""))}</span></div><div class="ms">{"".join(rows)}</div>'
            f'<div class="ip"><div>☺ @ 📎 ✂</div>发送给 {txt(p["title"])}</div></div></div>')
    return page("desktop", now, MACCHAT_CSS, body, full=False)


TEMPLATES = {"raw": lambda p, now: p["build"](now), "chat": tpl_chat, "sms": tpl_sms, "lock": tpl_lock, "mail_desktop": tpl_mail_desktop, "mail_phone": tpl_mail_phone,
             "web": tpl_web, "app": tpl_app, "article": tpl_article, "poster": tpl_poster, "macchat": tpl_macchat}

DEFAULT_NOW = "2026-11-24 10:00"


def main():
    pages = os.path.join(HERE, "pages")
    sets = os.path.join(HERE, "sets")
    os.makedirs(pages, exist_ok=True)
    os.makedirs(sets, exist_ok=True)
    for f in os.listdir(pages):
        if f.endswith(".html"):
            os.remove(os.path.join(pages, f))
    rows = []
    for i, s in enumerate(SCENES, 1):
        pid = f"d{i:03d}"
        now = s.get("now", DEFAULT_NOW)
        with open(os.path.join(pages, pid + ".html"), "w", encoding="utf-8") as fh:
            fh.write(TEMPLATES[s["tpl"]](s["p"], now))
        rows.append({"id": f"td{i:03d}", "page": pid, "now": now, "category": s["cat"], "should_add": not s.get("trap"),
                     "events": s.get("ev", []), "trap": s.get("trap"), "never": s.get("never", []), "design": s["design"]})
    with open(os.path.join(sets, "todo.jsonl"), "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"{len(rows)} questions, pages in {pages}")


if __name__ == "__main__":
    main()
