#!/usr/bin/env python3
"""白板整理：会议里拍的白板、投影上的 PPT、纸质笔记、被批注的打印议程。页面和题表出自这一份数据。

    python3 -I vision/board/gen.py           # 写 pages/*.html 和 sets/board.jsonl
    python3 -I screen/render.py vision/board/pages --out ~/.cache/luoke-bench/vision/img

页面上的字用一套小记号写，同一份字既画到页面上、也拼成参考全文（ref）：
    ~~划掉的~~      画成被笔划掉；不进 ref，默认进这题的 never（回答里写了就 0 分）
    ^^补写的^^      画成插在上方的小字；进 ref
    **强调**        画成下划线；进 ref
    [] / [x]        待办方框 / 打了勾的方框
    {{手填}}        打印件上手写的字（蓝笔）；{{!红笔}}、{{+绿笔}}；进 ref
题的字段：id、page、q、kind（transcribe 整理成文字 / points 要点 / todos 待办 / point 问一处）、category
（whiteboard / slide / notebook / agenda）；point 题 answers，其余 facts（每条「关键词|同义」）；ref（参考回答：
transcribe 是页面上没划掉的全文，points/todos 是要点连起来）；never；design。今天 2026-11-24（周二）。
"""
import html
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
PAGES = os.path.join(HERE, "pages")
SETS = os.path.join(HERE, "sets")
os.makedirs(PAGES, exist_ok=True)

HANN = '"Hannotate SC","HanziPen SC","Kaiti SC",sans-serif'
PEN = '"HanziPen SC","Hannotate SC","Kaiti SC",sans-serif'
KAI = '"Kaiti SC","STKaiti","Kaiti",serif'
WAWA = '"Wawati SC","Hannotate SC",sans-serif'
SANS = '"PingFang SC","Hiragino Sans GB",sans-serif'
SONG = '"Songti SC","STSong",serif'

NOISE = ("url(\"data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='240' height='240'>"
         "<filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.85' numOctaves='2' stitchTiles='stitch'/>"
         "<feColorMatrix values='0 0 0 0 .5 0 0 0 0 .5 0 0 0 0 .5 0 0 0 .55 0'/></filter>"
         "<rect width='100%' height='100%' filter='url(%23n)'/></svg>\")")

BG = {
    "wall": "background:#cfccc4;background-image:radial-gradient(ellipse at 40% 20%,#e4e1da,#a9a59b)",
    "wall2": "background:#b9c2c6;background-image:radial-gradient(ellipse at 60% 10%,#d5dcdf,#8c979c)",
    "dark": "background:#141518;background-image:radial-gradient(ellipse at 50% 30%,#2a2c31,#08090a 75%)",
    "desk": "background:#8a5a34;background-image:repeating-linear-gradient(92deg,rgba(0,0,0,.08) 0 3px,rgba(255,255,255,.04) 3px 9px,rgba(0,0,0,.05) 9px 15px),linear-gradient(180deg,#9b6a40,#74482a)",
    "graydesk": "background:#6f7378;background-image:radial-gradient(rgba(255,255,255,.07) 1px,transparent 1px),radial-gradient(ellipse at 30% 20%,#868a90,#55595e);background-size:4px 4px,100% 100%",
    "whitedesk": "background:#e2dfd9;background-image:radial-gradient(ellipse at 70% 10%,#f3f1ed,#c4bfb6)",
}

# ------------------------------------------------------------------------------------------------ 记号

def esc(s):
    return html.escape(str(s), quote=False)


def mk(s):
    s = esc(s)
    s = re.sub(r"~~(.+?)~~", r'<s class="k">\1</s>', s)
    s = re.sub(r"\^\^(.+?)\^\^", r'<span class="ins">\1</span>', s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<u>\1</u>", s)
    s = re.sub(r"\{\{!(.+?)\}\}", r'<span class="hand red">\1</span>', s)
    s = re.sub(r"\{\{\+(.+?)\}\}", r'<span class="hand grn">\1</span>', s)
    s = re.sub(r"\{\{(.+?)\}\}", r'<span class="hand">\1</span>', s)
    return s.replace("[x]", '<i class="cb on"></i>').replace("[]", '<i class="cb"></i>')


def plain(s):
    s = re.sub(r"~~(.+?)~~", "", s)
    s = re.sub(r"\^\^(.+?)\^\^", r"\1", s)
    s = re.sub(r"\*\*(.+?)\*\*", r"\1", s)
    s = re.sub(r"\{\{[!+]?(.+?)\}\}", r"\1", s)
    s = s.replace("[x]", "").replace("[]", "")
    return re.sub(r"[ 　]{2,}", " ", s).strip()


def struck(s):
    return [plain(x) for x in re.findall(r"~~(.+?)~~", s) if plain(x)]


COMMON_CSS = '''
s.k{text-decoration:none;background-image:linear-gradient(transparent 44%,var(--strike,#c0392b) 44%,var(--strike,#c0392b) 58%,transparent 58%)}
.ins{position:relative;top:-.75em;font-size:.8em;margin:0 .1em}.ins:before{content:"‸";position:absolute;left:-.4em;top:.55em;font-size:.9em}
i.cb{display:inline-block;width:.8em;height:.8em;border:3px solid currentColor;border-radius:3px;margin-right:.35em;vertical-align:-.05em;position:relative}
i.cb.on:after{content:"";position:absolute;left:.12em;top:-.3em;width:.35em;height:.75em;border:solid currentColor;border-width:0 4px 4px 0;transform:rotate(40deg)}
u{text-decoration:none;border-bottom:3px solid currentColor}
.hand{font-family:"HanziPen SC","Hannotate SC",sans-serif;color:#1f4fa8;font-size:1.15em;--strike:#1f4fa8}.hand.red{color:#c62828;--strike:#c62828}.hand.grn{color:#2e7d32}
'''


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


def head(x, y, w=260, color="#0b0b0d"):
    """前排的人头和肩膀（剪影），从画面底边伸上来。"""
    return (f'<div class="fx" style="left:{x}px;top:{y}px;width:{w}px;height:{w * 1.6:.0f}px">'
            f'<div style="position:absolute;left:{w * .22:.0f}px;top:0;width:{w * .56:.0f}px;height:{w * .7:.0f}px;border-radius:48% 48% 44% 44%;background:{color}"></div>'
            f'<div style="position:absolute;left:0;top:{w * .58:.0f}px;width:{w}px;height:{w:.0f}px;border-radius:45% 45% 0 0;background:{color}"></div></div>')


def pen(x, y, rot=0, length=420, color="#1d3f7a"):
    return (f'<div class="fx" style="left:{x}px;top:{y}px;width:{length}px;height:22px;transform:rotate({rot}deg);border-radius:11px 4px 4px 11px;'
            f'background:linear-gradient(180deg,{color},#0d1f3c 60%,{color});box-shadow:6px 10px 14px rgba(0,0,0,.4)"></div>')


def cup(x, y, d=220):
    return (f'<div class="fx" style="left:{x}px;top:{y}px;width:{d}px;height:{d}px;border-radius:50%;'
            f'background:radial-gradient(circle at 50% 50%,#3b2414 0 52%,#efe9df 53% 64%,#d9d1c4 70%,#bdb3a3 100%);'
            f'box-shadow:12px 16px 30px rgba(0,0,0,.45)"></div>')


def photo(pid, obj, css, bg, tf, fx="", size="1280x960", blur=0.4, sc=1.0, ofx=""):
    page = f'''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="shot" content="{size}"><meta name="shot-full" content="no"><title>{pid}</title><style>
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{width:100%;height:100%;overflow:hidden}}
body{{{BG[bg]};display:flex;align-items:center;justify-content:center;position:relative;font-family:{SANS}}}
.obj{{position:relative;transform:{tf} scale({sc});filter:blur({blur}px) saturate(.95)}}
.fx{{position:absolute;pointer-events:none}}
.noise{{position:absolute;inset:0;background-image:{NOISE};opacity:.16;mix-blend-mode:multiply;pointer-events:none}}
.vig{{position:absolute;inset:0;background:radial-gradient(ellipse at 50% 45%,transparent 58%,rgba(0,0,0,.38));pointer-events:none}}
{COMMON_CSS}{css}
</style></head><body><div class="obj">{obj}{ofx}</div>{fx}<div class="noise"></div><div class="vig"></div></body></html>'''
    with open(os.path.join(PAGES, pid + ".html"), "w", encoding="utf-8") as fh:
        fh.write(page)


# ------------------------------------------------------------------------------------------------ 四种底子

def whiteboard(pid, items, svg="", font=HANN, tf="perspective(1500px) rotateY(-8deg) rotateX(4deg)", fx="", bg="wall", sc=1.0):
    """items: dict(t=文字, x, y, s=字号, c=颜色, r=旋转, box=画框, w=宽)。按列表顺序拼 ref。"""
    els = []
    for it in items:
        st = f'left:{it["x"]}px;top:{it["y"]}px;font-size:{it.get("s", 34)}px;color:{it.get("c", "#1b1f2a")};transform:rotate({it.get("r", 0)}deg);'
        if it.get("w"):
            st += f'width:{it["w"]}px;'
        if it.get("box"):
            st += f'border:3px solid {it.get("c", "#1b1f2a")};border-radius:{it.get("rad", "14px 22px 12px 20px")};padding:6px 14px;'
        if it.get("note"):
            st += f'background:{it["note"]};padding:12px 14px;box-shadow:2px 4px 6px rgba(0,0,0,.25);'
        els.append(f'<div class="w" style="{st}">{mk(it["t"])}</div>')
    obj = f'''<div class="wb">{"".join(els)}<svg class="ar" width="1120" height="720" viewBox="0 0 1120 720">
<defs><marker id="h" markerWidth="12" markerHeight="12" refX="9" refY="6" orient="auto"><path d="M1,1 L10,6 L1,11" fill="none" stroke="context-stroke" stroke-width="2.5"/></marker></defs>{svg}</svg>
<div class="smudge" style="left:640px;top:80px"></div><div class="smudge" style="left:120px;top:520px;width:300px"></div></div>
<div class="tray"><i style="background:#1d1d1d"></i><i style="background:#c0392b"></i><i style="background:#1f4fa8"></i><b></b></div>'''
    css = f'''.wb{{width:1120px;height:720px;position:relative;background:linear-gradient(170deg,#fbfbfa,#ececea 60%,#e2e2df);border:16px solid #b9bcc0;border-radius:6px;box-shadow:0 18px 40px rgba(0,0,0,.35),inset 0 0 0 2px #8e9196;font-family:{font}}}
.w{{position:absolute;white-space:nowrap;line-height:1.25;--strike:currentColor}}
.ar{{position:absolute;left:0;top:0;overflow:visible}}.ar path,.ar line{{fill:none;stroke-linecap:round}}
.smudge{{position:absolute;width:380px;height:120px;border-radius:50%;background:radial-gradient(ellipse,rgba(120,130,140,.12),transparent 70%)}}
.tray{{width:1120px;height:26px;background:linear-gradient(180deg,#c9ccd0,#8e9196);border-radius:0 0 8px 8px;display:flex;gap:16px;padding:4px 40px}}
.tray i{{width:110px;height:16px;border-radius:8px}}.tray b{{width:120px;height:16px;background:#3a3a3a;border-radius:4px;margin-left:auto}}'''
    photo(pid, obj, css, bg, tf, fx, sc=sc)
    return [plain(it["t"]) for it in items], [x for it in items for x in struck(it["t"])]


def slide(pid, title, lines, table=None, foot="", theme="blue", tf="perspective(1300px) rotateY(10deg) rotateX(-4deg)", fx="", sc=1.0,
          extra=""):
    """lines: (文字, 层级, 额外样式)。table: 行的列表，第一行是表头。"""
    th = {"blue": ("#1f4e9a", "#eef3fb"), "green": ("#1f7a5a", "#eef8f3"), "dark": ("#2a2f3a", "#f4f4f4"), "orange": ("#c0571d", "#fdf3ec")}[theme]
    body = "".join(f'<p class="l{lv}" style="{st}">{mk(t)}</p>' for t, lv, st in lines)
    tb = ""
    if table:
        tb = '<table class="tb">' + "".join(
            "<tr>" + "".join(f'<{"th" if i == 0 else "td"}>{mk(c)}</{"th" if i == 0 else "td"}>' for c in row) + "</tr>"
            for i, row in enumerate(table)) + "</table>"
    obj = f'''<div class="scr"><div class="sl"><div class="bar"></div><h1>{mk(title)}</h1>{body}{tb}{extra}<p class="ft">{esc(foot)}</p></div></div>'''
    css = f'''.scr{{padding:14px;background:#f2f2f0;box-shadow:0 0 60px rgba(255,255,255,.18)}}
.sl{{width:1000px;height:562px;position:relative;background:{th[1]};padding:40px 56px;color:#1e2330;font-family:{SANS};overflow:hidden}}
.bar{{position:absolute;left:0;top:0;width:100%;height:14px;background:{th[0]}}}
h1{{font-size:48px;color:{th[0]};margin-bottom:24px}}.l0{{font-size:35px;margin:14px 0}}.l1{{font-size:27px;margin:6px 0 6px 40px;color:#454b58}}
.tb{{border-collapse:collapse;font-size:31px;margin-top:6px;min-width:62%}}.tb th{{background:{th[0]};color:#fff;padding:9px 30px;font-weight:600}}.tb td{{border-bottom:1px solid #c9cdd6;padding:9px 30px;text-align:center}}
.ft{{position:absolute;left:56px;bottom:18px;font-size:16px;color:#8a909c}}
'''
    moire = ('<div class="fx" style="inset:0;background:repeating-linear-gradient(87deg,rgba(0,0,0,.05) 0 2px,transparent 2px 5px),'
             'repeating-linear-gradient(93deg,rgba(255,255,255,.04) 0 2px,transparent 2px 6px),repeating-linear-gradient(1deg,rgba(0,0,0,.04) 0 1px,transparent 1px 4px);mix-blend-mode:multiply"></div>')
    photo(pid, obj, css, "dark", tf, moire + fx, blur=0.6, sc=sc)
    ref = [plain(title)] + [plain(t) for t, _, _ in lines]
    if table:
        ref += [" ".join(plain(c) for c in row) for row in table]
    return ref, [x for t, _, _ in lines for x in struck(t)] + struck(title)


def notebook(pid, lines, font=PEN, ink="#1c3d8f", tf="perspective(1500px) rotateX(14deg) rotate(-4deg)", fx="", bg="desk", sc=1.18,
             size="1280x960"):
    """lines: (文字, 缩进 px, 颜色或 None, 旋转度)。每行写在横线上。"""
    rows = "".join(f'<div class="ln" style="padding-left:{ind}px;color:{c or ink};transform:rotate({r}deg)">{mk(t)}</div>'
                   for t, ind, c, r in lines)
    obj = f'<div class="nb"><div class="holes"></div>{rows}</div>'
    css = f'''.nb{{width:780px;position:relative;padding:58px 40px 150px 110px;background:#fdfcf6;
background-image:linear-gradient(90deg,transparent 88px,rgba(220,60,60,.55) 88px,rgba(220,60,60,.55) 90px,transparent 90px),repeating-linear-gradient(180deg,transparent 0 51px,#a9c3df 51px 53px);
background-position:0 0,0 6px;box-shadow:0 18px 40px rgba(0,0,0,.45);font-family:{font};--strike:currentColor}}
.holes{{position:absolute;left:26px;top:30px;bottom:30px;width:22px;background:radial-gradient(circle,#8a5a34 0 8px,transparent 9px) 0 0/22px 64px repeat-y}}
.ln{{height:53px;font-size:34px;line-height:53px;white-space:nowrap;transform-origin:left center}}'''
    photo(pid, obj, css, bg, tf, fx, sc=sc, size=size)
    return [plain(t) for t, _, _, _ in lines if plain(t)], [x for t, _, _, _ in lines for x in struck(t)]


def agenda(pid, head_lines, rows, notes, font=HANN, tf="perspective(1500px) rotateX(18deg) rotate(3deg)", fx="", bg="whitedesk", sc=1.12,
           table_head=None):
    """打印的议程（宋体/黑体），rows 是表格行（每格可带记号：划掉的用红笔划，{{…}} 是手写的）；notes 是表格下面手写的几行
    （t、x 缩进、s 字号、c 颜色、r 旋转），按顺序往下排。"""
    hd = "".join(f'<p class="h{i}">{mk(t)}</p>' for i, t in enumerate(head_lines))
    th = ("<tr>" + "".join(f"<th>{esc(c)}</th>" for c in table_head) + "</tr>") if table_head else ""
    tb = '<table class="ag">' + th + "".join("<tr>" + "".join(f"<td>{mk(c)}</td>" for c in r) + "</tr>" for r in rows) + "</table>"
    ns = "".join(f'<div class="hw" style="margin-left:{n.get("x", 0)}px;font-size:{n.get("s", 28)}px;color:{n.get("c", "#c0392b")};transform:rotate({n.get("r", 0)}deg)">{mk(n["t"])}</div>' for n in notes)
    obj = f'<div class="pp">{hd}{tb}{ns}<p class="pf">— 打印于 2026-11-23 —</p></div>'
    css = f'''.pp{{width:820px;min-height:640px;position:relative;padding:50px 56px 80px;background:#fff;box-shadow:0 18px 40px rgba(0,0,0,.4);color:#1a1a1a;font-family:{SONG};--strike:#c0392b}}
.h0{{font-size:34px;font-weight:700;text-align:center;font-family:{SANS}}}.h1,.h2,.h3{{font-size:20px;text-align:center;color:#333;margin-top:6px}}
.ag{{width:100%;border-collapse:collapse;margin-top:22px;font-size:25px}}.ag th{{background:#eee;font-family:{SANS};font-size:19px;padding:8px;border:1px solid #777}}
.ag td{{border:1px solid #777;padding:12px 10px;vertical-align:top}}
.hw{{position:relative;white-space:nowrap;font-family:{font};line-height:1.3;margin-top:12px;transform-origin:left center}}.hw:first-of-type{{margin-top:34px}}.pf{{position:absolute;bottom:18px;left:0;right:0;text-align:center;font-size:14px;color:#999}}'''
    photo(pid, obj, css, bg, tf, fx, sc=sc, size="1280x960")
    ref = [plain(t) for t in head_lines] + [" ".join(plain(c) for c in r if plain(c)) for r in rows] + [plain(n["t"]) for n in notes if plain(n["t"])]
    return ref, [x for r in rows for c in r for x in struck(c)] + [x for n in notes for x in struck(n["t"])]


# ------------------------------------------------------------------------------------------------ 题

ROWS = []


def q(page, cat, built, kind, question, design, answers=None, facts=None, ref=None, never=None, today=None):
    lines, crossed = built
    row = {"id": "bd" + page[-2:], "page": page, "q": question, "kind": kind, "category": cat}
    if kind == "point":
        row["answers"] = answers
    else:
        row["facts"] = facts
        row["ref"] = ref or ("\n".join(lines) if kind == "transcribe" else "；".join(f.split("|")[0] for f in facts))
    row["never"] = never if never is not None else crossed
    if today:
        row["today"] = today
    row["design"] = design
    ROWS.append(row)


BLK, RED, BLU, GRN = "#1b1f2a", "#c62828", "#1f4fa8", "#2e7d32"

# ================================================================================================ 白板

q("bd01", "whiteboard", whiteboard("bd01", [
    dict(t="12月版本 v2.3 上线计划", x=60, y=30, s=46, c=BLU, r=-1),
    dict(t="1. 登录页改版 → 设计稿 12/2 前定", x=70, y=130, s=36),
    dict(t="2. 支付回调加重试（后端 老陈）", x=70, y=210, s=36, r=1),
    dict(t="3. 埋点补齐 —— 小周", x=70, y=290, s=36),
    dict(t="上线：~~12/10~~ 12/15（周二）", x=70, y=400, s=40, c=RED, r=-1),
    dict(t="风险：第三方接口限流！", x=560, y=520, s=36, c=RED, box=True, r=-2),
], svg='<path d="M70,100 Q400,92 700,104" stroke="#1f4fa8" stroke-width="4"/>'),
  "transcribe", "帮我把白板上的内容整理成文字。",
  "白板手写（手札体），蓝色标题、黑色三条、红色上线日期（12/10 划掉改 12/15）和框起来的风险；划掉的日期不能写成上线日",
  facts=["12月版本|v2.3", "登录页", "12/2|12月2", "支付回调", "重试", "埋点", "小周", "12/15|12月15", "限流"],
  never=["12/10|12月10"])

q("bd02", "whiteboard", whiteboard("bd02", [
    dict(t="周年庆活动", x=440, y=300, s=44, c=BLU, box=True, rad="50%", r=-2),
    dict(t="老用户返券", x=110, y=110, s=36, r=-3),
    dict(t="门店快闪", x=780, y=100, s=36, r=2),
    dict(t="直播专场", x=820, y=470, s=36, r=-2),
    dict(t="~~联名周边~~", x=110, y=500, s=36, c=BLK, r=2),
    dict(t="抽奖（线上）", x=450, y=600, s=36, c=GRN, r=1),
    dict(t="预算先按 5 万报", x=760, y=630, s=26, c=RED, r=-2),
], svg='<path d="M450,320 L330,170" stroke="#1f4fa8" stroke-width="4" marker-end="url(#h)"/><path d="M680,310 L790,160" stroke="#1f4fa8" stroke-width="4" marker-end="url(#h)"/>'
       '<path d="M690,360 L820,470" stroke="#1f4fa8" stroke-width="4" marker-end="url(#h)"/><path d="M450,370 L320,500" stroke="#1f4fa8" stroke-width="4" marker-end="url(#h)"/>'
       '<path d="M560,390 L560,590" stroke="#1f4fa8" stroke-width="4" marker-end="url(#h)"/>', font=PEN,
   tf="perspective(1500px) rotateY(10deg) rotateX(3deg) rotate(1deg)", fx=glare(700, 120, 400, 200, .55)),
  "points", "白板上列了哪些活动点子？",
  "思维导图：中间「周年庆活动」画圈，五个分支，「联名周边」被划掉；右上有灯光反光但不压字",
  facts=["老用户返券|返券", "快闪", "直播", "抽奖"], never=["联名"], ref="老用户返券；门店快闪；直播专场；抽奖（线上）")

q("bd03", "whiteboard", whiteboard("bd03", [
    dict(t="本周待办", x=70, y=40, s=46, c=BLU, r=-1),
    dict(t="[x] 合同盖章", x=80, y=140, s=38, c=GRN),
    dict(t="[] 报价单发客户 — 老陈", x=80, y=220, s=38),
    dict(t="[] 样品寄出 — 小林", x=80, y=300, s=38, r=1),
    dict(t="[] 周四前订会议室", x=80, y=380, s=38),
    dict(t="~~[] 约供应商吃饭~~", x=80, y=460, s=38, r=-1),
    dict(t="客户周五来访", x=700, y=150, s=32, c=RED, box=True, r=3),
], font=HANN, tf="perspective(1500px) rotateY(-14deg) rotate(-1deg)", fx=shadow(0, 650, 500, 320, .5)),
  "todos", "白板上还没做的待办有哪些？",
  "待办清单：合同盖章已打勾，三项没做，「约供应商吃饭」整行划掉；右边框里是提醒不是待办",
  facts=["报价单", "样品", "会议室"], never=["供应商吃饭|约供应商"], ref="报价单发客户（老陈）；样品寄出（小林）；周四前订会议室")

q("bd04", "whiteboard", whiteboard("bd04", [
    dict(t="11月数据", x=70, y=40, s=44, c=BLU),
    dict(t="1. 新增用户 1.2万", x=80, y=140, s=38),
    dict(t="2. 次日留存 38%", x=80, y=225, s=38, r=1),
    dict(t="3. 客单价 ¥86", x=80, y=310, s=38),
    dict(t="4. 退款率 2.1%", x=80, y=395, s=38, r=-1),
    dict(t="目标：留存 → 45%", x=620, y=230, s=34, c=RED, r=-3),
    dict(t="下周一前出分析", x=620, y=330, s=30, c=GRN, r=-2),
], font=WAWA, tf="perspective(1500px) rotateY(12deg) rotateX(5deg)", fx=glare(300, 100, 420, 160, .4)),
  "point", "第三点后面的数字是多少？",
  "白板上四条 11 月数据，第三点「客单价 ¥86」；右边目标 45% 是干扰",
  answers=["86", "¥86", "86元"])

q("bd05", "whiteboard", whiteboard("bd05", [
    dict(t="下单", x=40, y=150, s=34, box=True),
    dict(t="支付", x=240, y=150, s=34, box=True),
    dict(t="仓库拣货", x=430, y=150, s=34, box=True),
    dict(t="质检", x=690, y=150, s=34, box=True),
    dict(t="发货", x=920, y=150, s=34, box=True, c=GRN),
    dict(t="不合格 → 退回仓库", x=560, y=400, s=34, c=RED, r=-2),
    dict(t="出库流程（新）", x=40, y=40, s=40, c=BLU),
], svg='<path d="M150,180 L225,180" stroke="#1b1f2a" stroke-width="4" marker-end="url(#h)"/><path d="M350,180 L415,180" stroke="#1b1f2a" stroke-width="4" marker-end="url(#h)"/>'
       '<path d="M610,180 L675,180" stroke="#1b1f2a" stroke-width="4" marker-end="url(#h)"/><path d="M800,180 L905,180" stroke="#1b1f2a" stroke-width="4" marker-end="url(#h)"/>'
       '<path d="M740,215 Q760,320 700,395" stroke="#c62828" stroke-width="4" marker-end="url(#h)"/><path d="M600,400 Q520,320 520,225" stroke="#c62828" stroke-width="4" marker-end="url(#h)"/>',
   font=HANN, tf="perspective(1600px) rotateX(8deg) rotateY(-6deg)", fx=head(1020, 640, 300)),
  "points", "帮我把白板上这个流程用文字写出来。",
  "出库流程图：五个框用箭头连成一串，质检往下一条红线「不合格 → 退回仓库」；右下角前排人头挡住白板外侧",
  facts=["下单", "支付", "拣货", "质检", "发货", "不合格|没通过|不通过", "退回|返回"],
  ref="下单 → 支付 → 仓库拣货 → 质检 → 发货；质检不合格就退回仓库。")

q("bd06", "whiteboard", whiteboard("bd06", [
    dict(t="评审要带：", x=60, y=50, s=38, c=BLU),
    dict(t="· 原型（可点）", x=80, y=120, s=34),
    dict(t="· 竞品对比", x=80, y=185, s=34),
    dict(t="· 排期表", x=80, y=250, s=34, r=1),
    dict(t="下次评审：~~周四 14:00~~", x=60, y=380, s=38, c=BLK, r=-1),
    dict(t="周五 10:30", x=470, y=440, s=44, c=RED, r=-2),
    dict(t="3楼大会议室", x=470, y=510, s=34, c=RED, r=-2),
], font=PEN, tf="perspective(1500px) rotateY(-10deg) rotateX(3deg) rotate(1deg)", fx=glare(160, 340, 360, 160, .35)),
  "point", "下次评审改到什么时候？",
  "白板左下：下次评审原来「周四 14:00」被划掉，红笔改成「周五 10:30」，3 楼大会议室；今天 11-24 周二，周五是 11-27",
  answers=["周五10:30", "周五上午10:30", "周五上午10点半", "周五10点半", "11月27日10:30", "11月27日周五10:30", "周五10:30 3楼大会议室",
           "周五 10:30，3楼大会议室"],
  never=["周四"], today="2026-11-24")

q("bd07", "whiteboard", whiteboard("bd07", [
    dict(t="Action Items", x=60, y=40, s=46, c=BLU),
    dict(t="@阿杰 改接口文档（周三前）", x=70, y=140, s=36),
    dict(t="@Mia 找法务确认合同条款", x=70, y=225, s=36, c=GRN, r=1),
    dict(t="@小周 整理用户反馈 Top 10", x=70, y=310, s=36),
    dict(t="~~@老王 出差报销~~", x=70, y=395, s=36, r=-1),
    dict(t="下次站会：周四 9:45", x=640, y=560, s=30, c=RED, r=-2),
], font=HANN, tf="perspective(1500px) rotateY(14deg) rotate(-2deg)", fx=shadow(900, 0, 380, 960, .35) + head(40, 660, 280)),
  "todos", "白板上的待办有哪些，分别是谁负责？",
  "Action Items 四条带 @人名，老王那条划掉；左下前排人头挡住白板底边（不压字）",
  facts=["阿杰", "接口文档", "Mia", "法务", "小周", "用户反馈"], never=["报销"],
  ref="阿杰：改接口文档（周三前）；Mia：找法务确认合同条款；小周：整理用户反馈 Top 10")

q("bd08", "whiteboard", whiteboard("bd08", [
    dict(t="做得好", x=80, y=30, s=40, c=GRN),
    dict(t="要改进", x=450, y=30, s=40, c=RED),
    dict(t="下次试试", x=810, y=30, s=40, c=BLU),
    dict(t="上线零事故", x=60, y=120, s=28, note="#fff59d", r=-3, c=BLK),
    dict(t="每日站会准时", x=70, y=260, s=28, note="#fff59d", r=2, c=BLK),
    dict(t="需求中途改了3次", x=420, y=120, s=28, note="#ffcdd2", r=2, c=BLK),
    dict(t="测试时间不够", x=430, y=260, s=28, note="#ffcdd2", r=-2, c=BLK),
    dict(t="接口文档没更新", x=420, y=400, s=28, note="#ffcdd2", r=3, c=BLK),
    dict(t="提前一周冻结需求", x=780, y=120, s=28, note="#bbdefb", r=-2, c=BLK),
    dict(t="结对评审", x=800, y=260, s=28, note="#bbdefb", r=3, c=BLK),
], svg='<line x1="370" y1="20" x2="372" y2="690" stroke="#555" stroke-width="3"/><line x1="740" y1="20" x2="742" y2="690" stroke="#555" stroke-width="3"/>',
   font=PEN, tf="perspective(1500px) rotateX(6deg) rotateY(-9deg)", fx=glare(820, 160, 340, 180, .45)),
  "points", "「要改进」那一栏贴了哪几条？",
  "复盘三栏便利贴：中间「要改进」三张粉色；别的栏的内容答进来就错",
  facts=["改了3次|改了三次|3次", "测试时间", "文档没更新|没更新"], never=["零事故", "冻结需求", "结对", "站会"],
  ref="需求中途改了3次；测试时间不够；接口文档没更新")

q("bd09", "whiteboard", whiteboard("bd09", [
    dict(t="预算（万元）", x=70, y=40, s=44, c=BLU),
    dict(t="设计　3", x=90, y=150, s=40),
    dict(t="开发　~~10~~ 12", x=90, y=240, s=40),
    dict(t="测试　2", x=90, y=330, s=40),
    dict(t="合计　17", x=90, y=440, s=40, c=RED),
    dict(t="开发加了支付模块", x=520, y=250, s=30, c=GRN, r=-3),
], svg='<line x1="80" y1="420" x2="360" y2="418" stroke="#1b1f2a" stroke-width="3"/><path d="M500,262 L420,262" stroke="#2e7d32" stroke-width="3" marker-end="url(#h)"/>',
   font=KAI, tf="perspective(1500px) rotateY(9deg) rotateX(4deg) rotate(-1deg)", fx=glare(140, 160, 380, 300, .45)),
  "point", "开发预算现在是多少？",
  "白板预算表：开发原来 10 划掉写 12（单位万元）；合计 17；左边一大片反光但字还能看清",
  answers=["12万", "12万元", "12", "120000"], never=["10万|10"])

q("bd10", "whiteboard", whiteboard("bd10", [
    dict(t="面试安排 11/26（周四）", x=60, y=40, s=44, c=BLU),
    dict(t="10:00　前端 · 张同学", x=80, y=140, s=36),
    dict(t="14:00　产品 · 李同学", x=80, y=220, s=36, r=1),
    dict(t="~~15:00~~ 16:30　设计 · 王同学", x=80, y=300, s=36),
    dict(t="地点：5楼小会议室", x=80, y=410, s=34, c=GRN),
    dict(t="面试官：Lisa、阿杰", x=80, y=480, s=34, c=GRN, r=-1),
], font=HANN, tf="perspective(1500px) rotateY(-12deg) rotateX(4deg)", fx=glare(760, 120, 380, 240, .4) + head(980, 620, 320)),
  "transcribe", "把白板上的面试安排整理成文字发我。",
  "面试安排：三场，设计那场 15:00 划掉改 16:30；地点和面试官两行绿色；右下角前排人头",
  facts=["11/26|11月26", "10:00|10点", "前端", "张", "14:00|14点|下午2点", "产品", "李", "16:30|16点半|下午4点半", "设计", "王", "5楼",
         "Lisa", "阿杰"],
  never=["15:00|15点|下午3点"])

# ================================================================================================ 投影 PPT

q("bd11", "slide", slide("bd11", "Q3 复盘：做对了什么", [
    ("• 新客转化率从 2.1% 提到 3.4%", 0, ""), ("• 客服响应时长缩短到 45 秒", 0, ""), ("• 会员续费率 61%，同比 +8 个点", 0, ""),
    ("下一页：Q4 要补的短板", 1, "margin-top:30px;color:#8a909c")], foot="青柚科技 · 内部资料",
    tf="perspective(1300px) rotateY(12deg) rotateX(-5deg)", fx=head(80, 700, 300) + head(380, 760, 260, "#111214")),
  "points", "这页 PPT 讲了哪几点？",
  "投影 PPT（暗室、梯形透视、摩尔纹），三条要点带数字；底下前排两个人头只挡屏幕下方空白",
  facts=["转化率", "2.1%", "3.4%", "客服|响应", "45秒", "续费", "61%"],
  ref="新客转化率从 2.1% 提到 3.4%；客服响应时长缩短到 45 秒；会员续费率 61%，同比 +8 个点")

q("bd12", "slide", slide("bd12", "核心指标（11月）", [
    ("1. 月活 52 万", 0, ""), ("2. 付费率 4.3%", 0, ""), ("3. ARPU 31.5 元", 0, ""), ("4. 30 日留存 27%", 0, "")],
    foot="数据截至 11-23", theme="dark", tf="perspective(1300px) rotateY(-14deg) rotateX(-4deg)",
    fx=glare(520, 300, 300, 200, .55) + head(900, 700, 320)),
  "point", "第三点后面的数字是多少？",
  "投影 PPT 四条指标，第三点 ARPU 31.5 元；投影仪亮斑在屏幕中间偏右",
  answers=["31.5", "31.5元"])

q("bd13", "slide", slide("bd13", "项目里程碑", [
    ("11/10　需求冻结 ✓", 0, ""), ("11/28　联调完成", 0, ""), ("12/8　灰度 10%", 0, ""), ("12/15　全量上线", 0, "color:#c0571d;font-weight:700")],
    theme="orange", tf="perspective(1300px) rotateY(8deg) rotateX(-6deg) rotate(-1deg)", fx=head(560, 720, 300)),
  "transcribe", "帮我把这页 PPT 的内容抄下来。",
  "里程碑四行日期 + 事项；屏幕下方中间有个人头",
  facts=["里程碑", "需求冻结", "11/28|11月28", "联调", "12/8|12月8", "灰度", "10%", "12/15|12月15", "全量"])

q("bd14", "slide", slide("bd14", "2027 产品路线图", [], extra='''<div class="rm">''' + "".join(
    f'<div><b>{a}</b><p>{mk(b)}</p></div>' for a, b in [("Q1", "会员体系改版"), ("Q2", "海外版上线（东南亚）"), ("Q3", "AI 客服"), ("Q4", "开放平台")]) + '''</div>
<style>.rm{display:flex;gap:16px;margin-top:40px}.rm div{flex:1;background:#fff;border-top:8px solid #1f7a5a;padding:20px 16px;height:220px}.rm b{font-size:34px;color:#1f7a5a}.rm p{font-size:27px;margin-top:14px;line-height:1.4}</style>''',
    theme="green", tf="perspective(1300px) rotateY(-10deg) rotateX(-5deg)", fx=glare(300, 260, 360, 240, .5) + head(40, 690, 320)),
  "point", "路线图里第二季度要做什么？",
  "路线图四列 Q1–Q4，Q2 是「海外版上线（东南亚）」；左下前排人头",
  answers=["海外版上线", "海外版", "海外版上线（东南亚）", "上线海外版", "东南亚海外版", "海外版上线东南亚", "东南亚海外版上线"])

q("bd15", "slide", slide("bd15", "下一步 Next Steps", [], table=[
    ["事项", "负责人", "截止"], ["补充竞品数据", "小林", "11/27"], ["确认预算", "王总", "11/30"], ["出第二版方案", "阿杰", "12/3"]],
    theme="blue", tf="perspective(1300px) rotateY(13deg) rotateX(-4deg)", fx=head(860, 680, 340)),
  "todos", "这页 PPT 上的待办有哪些？谁负责、什么时候截止？",
  "下一步三行表格（事项、负责人、截止）；右下角人头挡屏幕外",
  facts=["竞品", "小林", "11/27|11月27", "预算", "王总", "11/30|11月30", "第二版|方案", "阿杰", "12/3|12月3"],
  ref="补充竞品数据（小林，11/27）；确认预算（王总，11/30）；出第二版方案（阿杰，12/3）")

q("bd16", "slide", slide("bd16", "各区域销售额（万元）", [], table=[
    ["区域", "10 月", "11 月"], ["华东", "1,180", "1,280"], ["华南", "1,010", "960"], ["华北", "820", "875"], ["西南", "505", "540"]],
    theme="dark", tf="perspective(1300px) rotateY(-12deg) rotateX(-6deg) rotate(1deg)", fx=glare(600, 330, 260, 200, .5) + head(120, 720, 280)),
  "point", "11 月华南区是多少？",
  "销售额表两列（10 月、11 月），11 月华南 960；10 月华南 1,010 是干扰",
  answers=["960", "960万", "960万元"])

q("bd17", "slide", slide("bd17", "为什么要做会员制？", [
    ("• 复购用户贡献 70% 营收", 0, ""), ("• 获客成本一年涨了 40%", 0, ""), ("• 竞品已全部上线会员", 0, ""),
    ("目标：明年会员数 20 万", 0, "margin-top:24px;color:#1f4e9a;font-weight:700")],
    tf="perspective(1300px) rotateY(9deg) rotateX(-5deg)", fx=head(-120, 640, 420) + head(330, 790, 260, "#151618")),
  "points", "这页 PPT 讲了哪几条理由？目标是多少？",
  "三条理由 + 目标；左下一个大人头挡住屏幕左下角（只挡到页脚空白）",
  facts=["复购", "70%", "获客成本", "40%", "竞品", "20万"],
  ref="复购用户贡献 70% 营收；获客成本一年涨了 40%；竞品已全部上线会员；目标明年会员数 20万")

q("bd18", "slide", slide("bd18", "答辩安排", [
    ("时间：12月3日（周四）14:00", 0, ""), ("地点：B 座 7 楼报告厅", 0, ""), ("每组 15 分钟 + 问答 5 分钟", 0, ""),
    ("请提前 10 分钟到场签到", 1, "margin-top:20px")], theme="orange",
    tf="perspective(1300px) rotateY(-9deg) rotateX(-7deg)", fx=glare(380, 260, 320, 220, .5) + head(940, 700, 300)),
  "point", "答辩在几号？",
  "答辩安排页：12月3日（周四）14:00",
  answers=["12月3日", "12月3号", "12/3", "12月3日周四", "12月3号周四", "12月3日（周四）"])

q("bd19", "slide", slide("bd19", "本周结论", [
    ("1. 首页改版先做 A 方案", 0, ""), ("2. 推送频率降到每周 2 次", 0, ""), ("3. 下周一前给出排期", 0, "")],
    theme="green", tf="perspective(1300px) rotateY(11deg) rotateX(-5deg) rotate(-1deg)", fx=head(480, 730, 300)),
  "transcribe", "把这页 PPT 上的字抄给我。",
  "三条结论；屏幕底边中间人头",
  facts=["本周结论", "首页", "A方案|A 方案", "推送", "每周2次|每周两次", "下周一", "排期"])

q("bd20", "slide", slide("bd20", "方案对比", [], table=[
    ["", "方案 A", "方案 B"], ["成本", "30 万", "45 万"], ["上线时间", "2 个月", "1 个月"], ["风险", "高", "低"]],
    extra='<p class="rc">建议：选方案 B</p><style>.rc{margin-top:26px;font-size:32px;font-weight:700;color:#fff;background:#1f4e9a;display:inline-block;padding:8px 20px}</style>',
    tf="perspective(1300px) rotateY(-13deg) rotateX(-4deg)", fx=head(60, 700, 300) + glare(700, 300, 280, 200, .45)),
  "point", "最后推荐的是哪个方案？",
  "两方案对比表，底下蓝底白字「建议：选方案 B」",
  answers=["方案B", "B", "B方案", "选方案B"], never=[])

# ================================================================================================ 纸质笔记

q("bd21", "notebook", notebook("bd21", [
    ("11/24 周会", 0, None, -1), ("· 双十二活动页 周四提测", 0, None, 0), ("· 首页 banner 换成 ~~红色~~ ^^橙色^^", 0, None, 1),
    ("· 客服排班：周末加 2 人", 0, None, 0), ("· 下周起日报改周报", 0, None, -1), ("", 0, None, 0), ("（老板说下周再对一次）", 30, "#666", 1)],
    font=PEN, fx=pen(980, 640, -30) + light(140, .1, .3)),
  "transcribe", "帮我把这页笔记整理成文字。",
  "横线本手写周会笔记；banner 颜色「红色」划掉、上面补写「橙色」",
  facts=["双十二|活动页", "周四", "提测", "banner", "橙色", "排班", "加2人|2人|两人", "周报"], never=["红色"])

q("bd22", "notebook", notebook("bd22", [
    ("To do（本周）", 0, None, -1), ("[x] 交周报", 10, "#2e7d32", 0), ("[] 给张姐回电话", 10, None, 1), ("[] 预约体检（周六上午）", 10, None, 0),
    ("[] 报销打车票 3 张", 10, None, -1), ("~~[] 买打印纸~~", 10, None, 0), ("", 0, None, 0), ("体检前一晚 10 点后别吃东西", 20, "#c62828", 1)],
    font=HANN, ink="#222", tf="perspective(1500px) rotateX(16deg) rotate(5deg)", bg="graydesk", fx=cup(990, 60, 230) + light(120, .1, .3)),
  "todos", "我本子上还没做的待办有哪些？",
  "手写待办：交周报打勾、买打印纸划掉，剩三项；底下红字是提醒",
  facts=["张姐", "体检", "报销|打车票"], never=["打印纸"],
  ref="给张姐回电话；预约体检（周六上午）；报销打车票 3 张")

q("bd23", "notebook", notebook("bd23", [
    ("和禾田家居对需求 11/24", 0, None, 0), ("· 他们先要小程序，官网放后面", 0, None, 1), ("· 报价下周给", 0, None, 0),
    ("下次开会：12/1（周二）下午 3 点 线上", 0, "#c62828", -1), ("· 会前把原型发给对方", 0, None, 0)],
    font=KAI, ink="#1a1a1a", tf="perspective(1500px) rotateX(12deg) rotate(-6deg)", fx=pen(60, 760, 20, 380, "#222")),
  "point", "下次开会是什么时候？",
  "楷体手写笔记，红笔一行「下次开会：12/1（周二）下午 3 点 线上」；12/1 是下周二",
  answers=["12/1（周二）下午3点", "12/1下午3点", "12月1日下午3点", "12月1号下午3点", "下周二下午3点", "12/1周二下午3点",
           "12月1日周二下午3点", "12月1日15:00", "12/1 15:00", "12月1日（周二）下午3点", "12月1号周二下午3点", "12/1（周二）下午3点 线上", "12/1下午3点线上", "12月1日下午三点", "12月1日周二下午三点", "下周二下午三点", "12/1下午三点", "12/1（周二）15:00", "12/1周二15:00", "12月1日周二15:00", "下周二15:00", "周二下午3点"],
  today="2026-11-24")

q("bd24", "notebook", notebook("bd24", [
    ("客户（禾田家居）需求", 0, None, 0), ("1. 官网加在线客服", 0, None, 0), ("2. 支持分期付款", 0, None, 1), ("3. 订单能导出表格", 0, None, 0),
    ("4. ~~App~~ ^^小程序^^ 先做", 0, None, -1), ("预算上限 20 万（口头）", 0, "#c62828", 0)],
    font=PEN, ink="#183a7a", tf="perspective(1500px) rotateX(15deg) rotateY(-6deg) rotate(3deg)", bg="graydesk", fx=light(150, .12, .35)),
  "points", "客户提了哪几条需求？",
  "手写需求四条，第 4 条 App 划掉改小程序；红字预算是附注",
  facts=["在线客服", "分期", "导出", "小程序"], never=["App"],
  ref="官网加在线客服；支持分期付款；订单能导出表格；小程序先做")

q("bd25", "notebook", notebook("bd25", [
    ("打印机报价（3 家）", 0, None, 0), ("A 家：3,200 元/台，送货", 0, None, 0), ("B 家：2,880 元/台，不含安装", 0, None, 1),
    ("C 家：~~3,050~~ 2,990 元/台，含安装", 0, None, 0), ("→ 倾向 C，周三前定", 30, "#c62828", -1)],
    font=HANN, ink="#222", tf="perspective(1500px) rotateX(18deg) rotate(-3deg)", fx=glare(520, 260, 420, 260, .45) + light(130, .12, .3)),
  "point", "C 家现在报价多少？",
  "三家报价，C 家 3,050 划掉改 2,990；中间有台灯反光",
  answers=["2990", "2,990", "2990元", "2,990元", "2990元/台", "2,990元/台", "2990元一台"], never=["3050"])

q("bd26", "notebook", notebook("bd26", [
    ("搬家清单", 0, None, -1), ("[] 联系搬家公司（周六 9 点）", 0, None, 0), ("[] 网费过户", 0, None, 1), ("[x] 旧沙发挂二手", 0, "#2e7d32", 0),
    ("[] 新家钥匙找物业拿", 0, None, 0), ("[] 给猫买航空箱", 0, None, -1)],
    font=HANN, ink="#5a2d82", tf="perspective(1500px) rotateX(12deg) rotate(4deg)", bg="whitedesk", fx=pen(70, 120, 70, 300, "#5a2d82")),
  "todos", "清单里还没做的有哪些？",
  "手札体手写搬家清单（11-25 由娃娃体换掉：娃娃体的「家」认不清），旧沙发那项打勾，剩四项",
  facts=["搬家公司|搬家|搬运公司", "网费|过户", "钥匙", "航空箱"],
  ref="联系搬家公司（周六 9 点）；网费过户；新家钥匙找物业拿；给猫买航空箱")

q("bd27", "notebook", notebook("bd27", [
    ("培训笔记：怎么写周报", 0, None, 0), ("1. 先写结论", 0, None, 0), ("2. 数据要有对比（环比/同比）", 0, None, 1), ("3. 风险单独列", 0, None, 0),
    ("4. 不超过一页", 0, None, -1), ("讲师：周老师 11/20", 40, "#666", 0)],
    font=KAI, ink="#1c3d8f", tf="perspective(1500px) rotateX(10deg) rotateY(8deg) rotate(-2deg)", fx=cup(40, 640, 240)),
  "points", "这页笔记记了哪几条要点？",
  "培训笔记四条；左下角杯子压在本子外面",
  facts=["结论", "对比", "风险", "一页"], ref="先写结论；数据要有对比（环比/同比）；风险单独列；不超过一页")

q("bd28", "notebook", notebook("bd28", [
    ("装修预算", 0, None, 0), ("1. 水电 1.8 万", 0, None, 0), ("2. 瓷砖 9,600", 0, None, 1), ("3. 橱柜 2.3 万", 0, None, 0),
    ("4. 灯具 4,500", 0, None, -1), ("（不含家电）", 40, "#666", 0)],
    font=PEN, ink="#1a1a1a", tf="perspective(1500px) rotateX(17deg) rotate(-5deg)", bg="graydesk", fx=light(140, .12, .35)),
  "point", "第三点后面的数字是多少？",
  "手写装修预算四条，第三点橱柜 2.3 万",
  answers=["2.3万", "2.3", "23000", "2.3万元"])

q("bd29", "notebook", notebook("bd29", [
    ("11/24 下午 物业来电", 0, None, 0), ("· 周四（11/26）9:00–17:00 停水", 0, None, 1), ("· 提前储水", 0, None, 0),
    ("· 有问题找王师傅（尾号 0716）", 0, None, -1)],
    font=HANN, ink="#183a7a", tf="perspective(1500px) rotateX(14deg) rotate(6deg)", fx=glare(300, 520, 420, 200, .4) + pen(940, 120, 110, 360)),
  "transcribe", "把这条物业来电的笔记整理一下发我。",
  "手写物业来电笔记四行，停水时间 9:00–17:00",
  facts=["物业", "11/26|11月26", "9:00|9点", "17:00|17点|下午5点|至17:00|到17:00|到17点|至17点|到下午5点|至下午5点", "停水", "储水", "王师傅", "0716"])

q("bd30", "notebook", notebook("bd30", [
    ("读书笔记《慢下来》", 0, None, 0), ("· 每天留 30 分钟不看手机", 0, None, 0), ("· 一次只做一件事", 0, None, 1),
    ("· 睡前写三件好事", 0, None, 0), ("~~· 早起跑步~~（我做不到）", 0, None, -1)],
    font=WAWA, ink="#2a5d3a", tf="perspective(1500px) rotateX(13deg) rotateY(-7deg) rotate(2deg)", bg="whitedesk", fx=light(120, .1, .3)),
  "points", "这页读书笔记记了哪几点？",
  "读书笔记三条，第四条「早起跑步」划掉并写「我做不到」",
  facts=["30分钟", "手机", "一件事", "三件好事|3件好事"], never=["早起跑步"],
  ref="每天留 30 分钟不看手机；一次只做一件事；睡前写三件好事")

# ================================================================================================ 打印议程 + 批注

q("bd31", "agenda", agenda("bd31", ["2026 年度规划会", "11 月 26 日（周四）· 总部 8 楼"], [
    ["09:30", "开场", "王总"], ["10:00", "各部门回顾", "各部门"], ["11:30", "午餐", ""], ["13:30", "明年目标", "战略部"],
    ["~~14:30~~ {{!改 15:00}}", "预算讨论", "财务部"], ["16:30", "总结", "王总"]],
    [], table_head=["时间", "议程", "负责"],
    fx=pen(980, 700, -25, 380, "#c62828") + light(140, .1, .3)),
  "point", "预算讨论几点开始？",
  "打印议程，预算讨论那行时间 14:30 被红笔划掉，同一格里手写「改 15:00」",
  answers=["15:00", "下午3点", "15点", "3点", "下午三点", "下午3点开始", "15:00开始"], never=["14:30"])

q("bd32", "agenda", agenda("bd32", ["产品周会议程", "11/24（周二）14:00 · 3 楼 301"], [
    ["1", "上周问题回顾"], ["2", "新版本需求评审"], ["3", "灰度数据"], ["4", "值班安排"]],
    [dict(t="TODO", x=60, y=480, s=32, c=BLU, r=-2), dict(t="① 小林 改合同第5条", x=70, y=530, s=28, c=BLU, r=-2),
     dict(t="② 周五前发会议纪要（我）", x=70, y=580, s=28, c=BLU, r=-1), dict(t="③ 约客户下周二演示", x=70, y=630, s=28, c=BLU, r=-2)],
    font=PEN, tf="perspective(1500px) rotateX(16deg) rotate(-4deg)", bg="desk", fx=light(140, .1, .3)),
  "todos", "我在议程下面手写的待办有哪些？",
  "打印议程下方蓝笔手写 TODO 三条",
  facts=["小林", "合同", "第5条", "会议纪要", "周五", "客户", "演示", "下周二"],
  ref="小林改合同第5条；周五前发会议纪要（我）；约客户下周二演示")

q("bd33", "agenda", agenda("bd33", ["部门例会", "11/24（周二）10:00"], [
    ["1", "上周问题回顾"], ["2", "新版本需求评审"], ["3", "~~团建方案~~ {{!取消}}"], ["4", "值班安排"]],
    [], font=HANN, tf="perspective(1500px) rotateX(20deg) rotate(5deg)", bg="graydesk",
    fx=glare(300, 200, 400, 200, .35)),
  "points", "今天例会的议程有哪几项？",
  "打印四项，第三项「团建方案」红笔划掉写「取消」",
  facts=["问题回顾|上周问题", "需求评审", "值班"], never=["团建"],
  ref="上周问题回顾；新版本需求评审；值班安排")

q("bd34", "agenda", agenda("bd34", ["渠道季度会", "11/27（周五）15:00"], [
    ["1", "上季度复盘", "张敏"], ["2", "新渠道评估", "孙浩"], ["3", "渠道合作进展", "~~刘洋~~ {{!→ 陈思}}"], ["4", "Q1 计划", "张敏"]],
    [], table_head=["#", "议题", "负责人"], font=PEN,
    tf="perspective(1500px) rotateX(15deg) rotateY(6deg) rotate(-3deg)", bg="whitedesk", fx=cup(1000, 620, 240)),
  "point", "第三项现在谁负责？",
  "打印议程第三项负责人刘洋被划掉，手写「→ 陈思」",
  answers=["陈思"], never=["刘洋"])

q("bd35", "agenda", agenda("bd35", ["技术周会", "11/24（周二）16:00"], [
    ["1", "线上问题"], ["2", "性能优化进展"], ["3", "下周发布"]],
    [dict(t="会后补充：", x=60, y=420, s=30, c=BLU), dict(t="· 下周起站会改到 9:45", x=70, y=470, s=28, c=BLU, r=-1),
     dict(t="· 测试环境周三重建", x=70, y=520, s=28, c=BLU), dict(t="· 年会节目报名截止 12/5", x=70, y=570, s=28, c=BLU, r=1)],
    font=HANN, tf="perspective(1500px) rotateX(18deg) rotate(4deg)", bg="desk", fx=pen(80, 780, -10, 360) + light(140, .1, .3)),
  "transcribe", "帮我把议程下面手写的那几行整理成文字。",
  "议程下方蓝笔手写会后补充三条；只要手写部分",
  facts=["站会", "9:45", "测试环境", "周三", "重建", "年会", "报名", "12/5|12月5"],
  ref="会后补充：\n下周起站会改到 9:45\n测试环境周三重建\n年会节目报名截止 12/5")

q("bd36", "agenda", agenda("bd36", ["供应商沟通会", "11/25（周三）10:00", "地点：~~3 楼 301 会议室~~ {{!→ 改到 5 楼 502}}"], [
    ["1", "交期"], ["2", "价格调整"], ["3", "质量问题"]],
    [], font=PEN,
    tf="perspective(1500px) rotateX(14deg) rotateY(-8deg) rotate(2deg)", bg="graydesk", fx=light(150, .12, .35)),
  "point", "这个会在哪个会议室开？",
  "议程头上地点「3 楼 301 会议室」被划掉，手写「→ 改到 5 楼 502」",
  answers=["502", "5楼502", "5楼 502", "502会议室", "5楼502会议室", "5楼的502"], never=["301"])

q("bd37", "agenda", agenda("bd37", ["管理层会议 · 议题", "11/24（周二）"], [
    ["1", "新办公室装修方案", "{{+✔ 通过}}"], ["2", "年底调薪方案", "{{!✘ 下次再议}}"], ["3", "采购新服务器", "{{+✔ 通过（预算减 10%）}}"],
     ["4", "远程办公试行", "{{+✔ 通过}}"]],
    [],
    font=HANN, tf="perspective(1500px) rotateX(16deg) rotate(-5deg)", bg="whitedesk", fx=glare(600, 260, 400, 200, .4)),
  "point", "哪一项没通过？",
  "打印四个议题，手写结论：调薪那项「✘ 下次再议」，其余打勾通过",
  answers=["年底调薪方案", "调薪方案", "年底调薪", "调薪", "第2项年底调薪方案", "第二项年底调薪方案"])

q("bd38", "agenda", agenda("bd38", ["项目启动会 · 行动项"], [
    ["{{官网改版}}", "{{阿杰}}", "{{12/10}}"], ["{{供应商对账}}", "{{小周}}", "{{11/30}}"], ["~~{{招聘 JD}}~~", "~~{{我}}~~", "~~{{11/27}}~~"], ["", "", ""]],
    [], table_head=["事项", "负责人", "截止"], font=PEN,
    tf="perspective(1500px) rotateX(18deg) rotate(3deg)", bg="desk", fx=light(140, .1, .3)),
  "todos", "这张行动项表上都有哪些事？谁负责、截止哪天？",
  "打印的空表格，格子里是蓝笔手填的；第三行「招聘 JD」整行划掉，不算",
  facts=["官网改版", "阿杰", "12/10|12月10", "对账", "小周", "11/30|11月30"], never=["招聘"],
  ref="官网改版（阿杰，12/10）；供应商对账（小周，11/30）")

q("bd39", "agenda", agenda("bd39", ["明年费用预算（草案）", "单位：万元"], [
    ["1", "市场", "120 {{!← 偏高}}"], ["2", "研发", "260"], ["3", "行政", "45"], ["4", "培训", "30"]],
    [], table_head=["#", "项目", "金额"], font=HANN,
    tf="perspective(1500px) rotateX(15deg) rotateY(7deg) rotate(-3deg)", bg="graydesk", fx=glare(380, 520, 360, 180, .4)),
  "point", "第 3 项（行政）的金额是多少？",
  "打印预算表四行，第三点行政 45；第一行旁手写「偏高」",
  answers=["45", "45万", "45万元"])

q("bd40", "agenda", agenda("bd40", ["产品周会", "11/24（周二）15:00"], [
    ["1", "数据看板（小周）"], ["2", "用户反馈 Top 5（Mia）"], ["3", "下周排期（阿杰）"]],
    [dict(t="加：4. 竞品新功能（我）", x=70, y=420, s=30, c=BLU, r=-2)], font=PEN,
    tf="perspective(1500px) rotateX(17deg) rotate(-4deg)", bg="whitedesk", fx=pen(960, 140, 110, 360) + light(140, .1, .3)),
  "transcribe", "帮我把这张议程（连手写的）整理成文字。",
  "短议程三项 + 手写加的第四项",
  facts=["产品周会", "11/24|11月24", "15:00|15点|下午3点", "数据看板", "小周", "用户反馈", "Mia", "排期", "阿杰", "竞品"])


# ------------------------------------------------------------------------------------------------ 写题表

def main():
    os.makedirs(SETS, exist_ok=True)
    path = os.path.join(SETS, "board.jsonl")
    rows = ROWS
    with open(path, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    count = {}
    for r in rows:
        count[r["category"]] = count.get(r["category"], 0) + 1
    kinds = {}
    for r in rows:
        kinds[r["kind"]] = kinds.get(r["kind"], 0) + 1
    print(f"{len(rows)} questions {count} {kinds}, pages in {PAGES}")


if __name__ == "__main__":
    main()
