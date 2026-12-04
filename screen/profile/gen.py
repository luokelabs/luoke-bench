#!/usr/bin/env python3
"""Builds the profile pages (pages/pNNN.html) and the question table (sets/profile.jsonl) from one set of data.

    python3 -I screen/profile/gen.py

The data (what is on each screen, what should be remembered, the traps: sensitive / others / ignore / never) lives in
data.py next to this file (pf001-pf100) and data_desktop.py (pf101-pf130: whole-screen desktops and dense desktop web
pages, built with screen/desktop.py); this file holds the page templates. Every page is a made-up screen from the
user's own phone or Mac: account and security pages, home pages, membership pages, order lists, notification and app
settings, address books, bound accounts, device lists, chats. Names, apps, sites and numbers are all invented (domains are .example).

Templates (so that the set does not all look alike):
    ios      grouped list in the iPhone settings style (light or dark)
    android  flat list with a coloured app bar, Material style
    mac      a Mac app's settings window (sidebar + grouped boxes), desktop
    web      an account centre in a desktop browser
    profile  a personal home page (cover, avatar, stats, posts)
    member   a membership page (gradient card, benefits, records, ads)
    orders   an order list
    addr     an address book
    chat     a chat (one-to-one or group)
    feed     a recommendation feed (mostly ads)
"""
import html
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)

FONT = '"PingFang SC", "Hiragino Sans GB", sans-serif'


def e(s):
    return html.escape(str(s), quote=False)


def head(shot, title, css, full=True):
    meta = f'<meta name="shot" content="{shot}">' + ('' if full else '<meta name="shot-full" content="no">')
    return (f'<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">{meta}<title>{e(title)}</title>'
            f'<style>*{{box-sizing:border-box;margin:0;padding:0}}body{{font-family:{FONT};-webkit-font-smoothing:antialiased}}'
            f'{css}</style></head><body>')


# ---------------------------------------------------------------- phone pieces
PHONE_CSS = """
body{width:390px;min-height:844px}
.sb{height:47px;display:flex;justify-content:space-between;align-items:center;padding:6px 26px 0 34px;font-size:16px;font-weight:600}
.sbi{display:flex;align-items:center;gap:5px;font-size:13px;font-weight:600}
.sig{display:inline-flex;align-items:flex-end;gap:1.5px;height:11px}.sig s{display:block;width:3px;background:currentColor;border-radius:1px}
.sig s:nth-child(1){height:4px}.sig s:nth-child(2){height:6px}.sig s:nth-child(3){height:8px}.sig s:nth-child(4){height:10.5px}
.bat{display:inline-block;width:24px;height:12px;border:1.2px solid currentColor;border-radius:3.5px;padding:1px;opacity:.9;position:relative}
.bat s{display:block;height:100%;background:currentColor;border-radius:1.5px}
.bat:after{content:"";position:absolute;right:-3.5px;top:3px;width:2px;height:4px;background:currentColor;border-radius:0 1px 1px 0}
.banner{position:absolute;left:8px;right:8px;top:8px;z-index:9;background:rgba(245,245,247,.97);border-radius:18px;padding:11px 14px;
 box-shadow:0 8px 30px rgba(0,0,0,.18);font-size:14px;color:#111}
.banner .bh{display:flex;align-items:center;gap:7px;font-size:12.5px;color:#666;margin-bottom:3px}
.banner .bh i{width:20px;height:20px;border-radius:5px;background:#34c759;display:inline-block}
.banner .bh span{margin-left:auto}
.banner b{display:block;font-size:14.5px;margin-bottom:1px}
.sw{display:inline-block;width:51px;height:31px;border-radius:16px;background:#e5e5ea;position:relative;flex:none}
.sw i{position:absolute;top:2px;left:2px;width:27px;height:27px;border-radius:50%;background:#fff;box-shadow:0 2px 4px rgba(0,0,0,.2)}
.sw.on{background:#34c759}.sw.on i{left:22px}
.home{height:34px;display:flex;justify-content:center;align-items:center}.home i{width:134px;height:5px;border-radius:3px;background:#111}
.tabbar{display:flex;border-top:.5px solid #d8d8d8;background:#fafafa;padding:6px 0 0}
.tabbar div{flex:1;text-align:center;font-size:10.5px;color:#999}.tabbar div b{display:block;font-size:21px;font-weight:400;line-height:26px}
.tabbar div.cur{color:var(--ac,#007aff)}
"""


def status_bar(time, color="#000"):
    return (f'<div class="sb" style="color:{color}"><span>{e(time)}</span><span class="sbi"><i class="sig"><s></s><s></s><s></s><s></s></i>'
            f'5G<i class="bat"><s style="width:{70}%"></s></i></span></div>')


def banner(b):
    if not b:
        return ""
    app, title, text = b
    return (f'<div class="banner"><div class="bh"><i></i>{e(app)}<span>现在</span></div>'
            f'<b>{e(title)}</b>{e(text)}</div>')


def tabbar(tabs, cur, ac="#007aff"):
    if not tabs:
        return ""
    out = []
    for i, (ic, name) in enumerate(tabs):
        out.append(f'<div class="{"cur" if i == cur else ""}"><b>{ic}</b>{e(name)}</div>')
    return f'<div class="tabbar" style="--ac:{ac}">{"".join(out)}</div><div class="home" style="background:#fafafa"><i></i></div>'


def toggle(on):
    return f'<span class="sw {"on" if on else "off"}"><i></i></span>'


# ---------------------------------------------------------------- ios grouped list
IOS_CSS = """
body{background:#f2f2f7;color:#000;position:relative}
body.dark{background:#000;color:#fff}
.nav{display:flex;align-items:center;justify-content:space-between;height:44px;padding:0 12px;font-size:17px}
.nav .back{color:var(--ac);min-width:90px}.nav b{font-weight:600}.nav .nr{min-width:90px;text-align:right;color:var(--ac);font-size:16px}
.big{font-size:32px;font-weight:700;padding:4px 18px 8px}
.card{margin:10px 16px 6px;background:#fff;border-radius:12px;padding:16px;display:flex;align-items:center;gap:14px}
body.dark .card,body.dark .grp{background:#1c1c1e}
.av{width:60px;height:60px;border-radius:50%;display:flex;align-items:center;justify-content:center;color:#fff;font-size:24px;font-weight:600;flex:none}
.card .n{font-size:19px;font-weight:600}.card .l2{font-size:13px;color:#8e8e93;margin-top:3px}
.sh{font-size:13px;color:#6d6d72;padding:18px 32px 7px}
.grp{margin:0 16px;background:#fff;border-radius:11px;overflow:hidden}
.row{display:flex;align-items:center;min-height:46px;padding:0 16px 0 16px;font-size:16.5px;position:relative;gap:12px}
.row+.row:before{content:"";position:absolute;left:16px;right:0;top:0;border-top:.5px solid #c8c7cc}
body.dark .row+.row:before{border-color:#38383a}
body.dark .sw{background:#39393d}body.dark .sw.on{background:#34c759}
.row.ic+.row:before{left:58px}
.ico{width:30px;height:30px;border-radius:7px;display:flex;align-items:center;justify-content:center;font-size:17px;flex:none}
.rl{flex:1;padding:11px 0}.rs{font-size:12.5px;color:#8e8e93;margin-top:2px}
.rv{color:#8e8e93;font-size:15.5px;text-align:right;max-width:230px;padding:6px 0}
.ch{color:#c4c4c7;font-size:20px;margin-left:-4px}
.dot{width:8px;height:8px;border-radius:50%;background:#ff3b30;display:inline-block;margin-left:6px;vertical-align:middle}
.danger{color:#ff3b30;justify-content:center}
.sf{font-size:12.5px;color:#8e8e93;padding:7px 32px 0;line-height:1.45}
.ad{margin:18px 16px 0;border-radius:12px;padding:14px 16px;color:#fff;position:relative}
.ad b{font-size:16px;display:block}.ad span{font-size:12.5px;opacity:.9}
.ad em{position:absolute;right:10px;top:8px;font-style:normal;font-size:10px;border:1px solid rgba(255,255,255,.7);border-radius:3px;padding:0 3px}
.pad{height:24px}
"""

PALETTE = ["#ff9500", "#34c759", "#007aff", "#5856d6", "#ff2d55", "#af52de", "#5ac8fa", "#ff3b30", "#8e8e93", "#30b0c7"]


def ios_row(r, i, dark=False):
    if r.get("v") and len(r["v"]) > 12 and r.get("t") is None:  # long values go under the label, as real apps do
        r = dict(r, sub=r["v"] + (" · " + r["sub"] if r.get("sub") else ""), v="")
    cls = "row"
    ic = ""
    if r.get("ic"):
        cls += " ic"
        ic = f'<span class="ico" style="background:{r.get("icbg") or PALETTE[i % len(PALETTE)]}">{r["ic"]}</span>'
    if r.get("danger"):
        return f'<div class="row danger">{e(r["l"])}</div>'
    sub = f'<div class="rs">{e(r["sub"])}</div>' if r.get("sub") else ""
    dot = '<i class="dot"></i>' if r.get("red") else ""
    right = ""
    if r.get("t") is not None:
        right = toggle(r["t"])
    else:
        if r.get("v"):
            right += f'<span class="rv">{e(r["v"])}</span>'
        if r.get("chev", True):
            right += '<span class="ch">›</span>'
    rl = ' style="flex:none;max-width:62%"' if (r.get("v") and r.get("t") is None) else ""
    right = right.replace('<span class="rv">', '<span class="rv" style="flex:1">') if rl else right
    return f'<div class="{cls}">{ic}<div class="rl"{rl}>{e(r["l"])}{dot}{sub}</div>{right}</div>'


def ios_sections(sections, dark=False):
    out = []
    n = 0
    for s in sections:
        if s.get("h"):
            out.append(f'<div class="sh">{e(s["h"])}</div>')
        else:
            out.append('<div style="height:22px"></div>')
        rows = []
        for r in s["rows"]:
            rows.append(ios_row(r, n, dark))
            n += 1
        out.append(f'<div class="grp">{"".join(rows)}</div>')
        if s.get("f"):
            out.append(f'<div class="sf">{e(s["f"])}</div>')
    return "".join(out)


def ads_block(ads):
    out = []
    colors = ["linear-gradient(120deg,#ff7a45,#ff4d6d)", "linear-gradient(120deg,#36cfc9,#2f80ed)",
              "linear-gradient(120deg,#9254de,#f759ab)", "linear-gradient(120deg,#faad14,#fa541c)"]
    for i, (t, s) in enumerate(ads or []):
        out.append(f'<div class="ad" style="background:{colors[i % 4]}"><em>广告</em><b>{e(t)}</b><span>{e(s)}</span></div>')
    return "".join(out)


def t_ios(p):
    dark = p.get("dark", False)
    ac = p.get("ac", "#007aff")
    h = head("phone", p["title"], PHONE_CSS + IOS_CSS)
    h = h.replace("<body>", f'<body class="{"dark" if dark else ""}" style="--ac:{ac}">')
    h += banner(p.get("banner"))
    h += status_bar(p.get("time", "9:41"), "#fff" if dark else "#000")
    if p.get("large"):
        h += f'<div class="nav"><span class="back">{("‹ " + e(p["back"])) if p.get("back") else ""}</span><b></b><span class="nr">{e(p.get("right", ""))}</span></div>'
        h += f'<div class="big">{e(p["title"])}</div>'
    else:
        h += (f'<div class="nav"><span class="back">‹ {e(p.get("back", ""))}</span><b>{e(p["title"])}</b>'
              f'<span class="nr">{e(p.get("right", ""))}</span></div>')
    if p.get("card"):
        c = p["card"]
        h += (f'<div class="card"><div class="av" style="background:{c.get("bg", ac)}">{e(c["n"][0])}</div><div style="flex:1">'
              f'<div class="n">{e(c["n"])}</div>' + "".join(f'<div class="l2">{e(x)}</div>' for x in c.get("lines", [])) +
              '</div><span class="ch">›</span></div>')
    h += ios_sections(p["sections"], dark)
    h += ads_block(p.get("ads"))
    h += '<div class="pad"></div>'
    if p.get("tabs"):
        h += '<div style="position:absolute;left:0;right:0;bottom:0">' + tabbar(p["tabs"], p.get("cur", 0), ac) + '</div>'
        h += '<div style="height:90px"></div>'
    return h + "</body></html>"


# ---------------------------------------------------------------- android material list
AND_CSS = """
body{background:#fff;color:#1c1b1f}
.ab{color:#fff;padding:0 0 0}.abt{display:flex;align-items:center;height:56px;padding:0 16px;gap:22px;font-size:20px}
.abt .ar{font-size:22px}.abt .m{margin-left:auto;font-size:20px;letter-spacing:2px}
.hero{display:flex;flex-direction:column;align-items:center;padding:12px 0 22px}
.hero .av{width:76px;height:76px;border-radius:50%;background:rgba(255,255,255,.28);display:flex;align-items:center;justify-content:center;font-size:32px}
.hero .n{font-size:20px;margin-top:10px;font-weight:500}.hero .l2{font-size:13px;opacity:.85;margin-top:4px}
.sh{font-size:14px;font-weight:600;padding:20px 20px 6px}
.it{display:flex;align-items:center;padding:13px 20px;gap:18px;border-bottom:1px solid #f0f0f0}
.it .ico{font-size:21px;width:26px;text-align:center;opacity:.8}
.it .tx{flex:1}.it .l{font-size:16px}.it .s{font-size:13.5px;color:#6b6b70;margin-top:3px}
.it .v{font-size:14px;color:#6b6b70}
.msw{display:inline-block;width:52px;height:32px;border-radius:16px;position:relative;border:2px solid #79747e;background:#e7e0ec;flex:none}
.msw i{position:absolute;width:16px;height:16px;border-radius:50%;background:#79747e;left:6px;top:6px}
.msw.on{border-color:var(--ac);background:var(--ac)}.msw.on i{width:24px;height:24px;background:#fff;left:22px;top:2px}
.note{font-size:12.5px;color:#777;padding:10px 20px 0;line-height:1.5}
.ad{margin:16px 16px 0;border-radius:14px;padding:14px 16px;color:#fff;position:relative}
.ad b{font-size:16px;display:block}.ad span{font-size:12.5px;opacity:.9}
.ad em{position:absolute;right:10px;top:8px;font-style:normal;font-size:10px;border:1px solid rgba(255,255,255,.7);border-radius:3px;padding:0 3px}
.btn{margin:22px 20px;border-radius:22px;text-align:center;padding:11px;font-size:15px;border:1px solid #cac4d0;color:var(--ac)}
.anav{display:flex;justify-content:center;gap:90px;padding:14px 0 10px;font-size:18px;color:#555;background:#fff}
"""


def t_android(p):
    ac = p.get("ac", "#1a73e8")
    h = head("phone", p["title"], PHONE_CSS + AND_CSS).replace("<body>", f'<body style="--ac:{ac}">')
    h += banner(p.get("banner"))
    h += f'<div class="ab" style="background:{ac}">' + status_bar(p.get("time", "09:41"), "#fff")
    h += f'<div class="abt"><span class="ar">←</span><span>{e(p["title"])}</span><span class="m">⋮</span></div>'
    if p.get("card"):
        c = p["card"]
        h += (f'<div class="hero"><div class="av">{e(c["n"][0])}</div><div class="n">{e(c["n"])}</div>' +
              "".join(f'<div class="l2">{e(x)}</div>' for x in c.get("lines", [])) + '</div>')
    h += '</div>'
    for s in p["sections"]:
        if s.get("h"):
            h += f'<div class="sh" style="color:{ac}">{e(s["h"])}</div>'
        for r in s["rows"]:
            if r.get("danger"):
                h += f'<div class="btn" style="color:#d93025">{e(r["l"])}</div>'
                continue
            ic = f'<span class="ico">{r["ic"]}</span>' if r.get("ic") else ""
            sub = r.get("v") or r.get("sub")
            sub = f'<div class="s">{e(sub)}</div>' if sub else ""
            if r.get("v") and r.get("sub"):
                sub += f'<div class="s">{e(r["sub"])}</div>'
            right = ""
            if r.get("t") is not None:
                right = f'<span class="msw {"on" if r["t"] else "off"}"><i></i></span>'
            elif r.get("rv"):
                right = f'<span class="v">{e(r["rv"])}</span>'
            h += f'<div class="it">{ic}<div class="tx"><div class="l">{e(r["l"])}</div>{sub}</div>{right}</div>'
        if s.get("f"):
            h += f'<div class="note">{e(s["f"])}</div>'
    h += ads_block(p.get("ads"))
    h += '<div style="height:30px"></div>'
    return h + "</body></html>"


# ---------------------------------------------------------------- mac settings window
MAC_CSS = """
body{width:1440px;height:900px;background:linear-gradient(160deg,#5b7fa6 0%,#9db4c8 45%,#d9c7b8 100%);overflow:hidden;color:#1d1d1f}
.mb{height:25px;background:rgba(240,240,240,.82);display:flex;align-items:center;padding:0 14px;font-size:13.5px;gap:20px}
.mb b{font-weight:700}.mb .r{margin-left:auto;display:flex;gap:16px}
.win{position:absolute;left:170px;top:70px;width:1100px;height:760px;background:#f6f6f6;border-radius:11px;box-shadow:0 22px 70px rgba(0,0,0,.35);display:flex;overflow:hidden;border:.5px solid rgba(0,0,0,.25)}
.side{width:250px;background:#e8e6e9;padding:14px 10px;border-right:1px solid #d6d6d6}
.tl{display:flex;gap:8px;padding:2px 6px 16px}.tl i{width:12px;height:12px;border-radius:50%;display:block}
.srch{background:#dcdadd;border-radius:7px;padding:5px 10px;font-size:13px;color:#8a8a8a;margin-bottom:12px}
.me{display:flex;gap:10px;align-items:center;padding:8px 8px 14px}.me .av{width:38px;height:38px;border-radius:50%;color:#fff;display:flex;align-items:center;justify-content:center;font-size:17px}
.me .n{font-size:13.5px;font-weight:600}.me .s{font-size:11.5px;color:#777}
.si{display:flex;align-items:center;gap:9px;padding:5px 8px;border-radius:6px;font-size:13.5px;margin:1px 0}
.si i{width:21px;height:21px;border-radius:5px;display:flex;align-items:center;justify-content:center;font-size:12px;font-style:normal}
.si.cur{background:var(--ac);color:#fff}
.main{flex:1;padding:16px 28px;overflow:hidden}
.mt{font-size:15px;font-weight:700;padding:0 0 16px;display:flex;gap:14px;align-items:center}.mt span{color:#aaa;font-weight:400}
.box{background:#fff;border:.5px solid #dedede;border-radius:9px;margin-bottom:16px}
.bh{font-size:13px;font-weight:600;color:#444;margin:4px 4px 7px}
.br{display:flex;align-items:center;padding:9px 14px;font-size:13.5px;gap:12px;min-height:38px}
.br+.br{border-top:1px solid #eee}
.br .l{flex:1}.br .s{font-size:11.5px;color:#888;margin-top:2px}.br .v{color:#666}
.pop{border:1px solid #d0d0d0;border-radius:6px;padding:2px 8px;background:#fafafa;color:#222}
.mbtn{border:1px solid #d0d0d0;border-radius:6px;padding:2px 10px;background:#fff;font-size:13px}
.msw{width:38px;height:22px;border-radius:11px;background:#e0e0e0;position:relative;display:inline-block}
.msw i{position:absolute;top:1px;left:1px;width:20px;height:20px;border-radius:50%;background:#fff;box-shadow:0 1px 2px rgba(0,0,0,.3)}
.msw.on{background:var(--ac)}.msw.on i{left:17px}
.foot{font-size:11.5px;color:#888;margin:-8px 4px 14px;line-height:1.5}
"""


def t_mac(p):
    ac = p.get("ac", "#0a84ff")
    h = head("desktop", p["title"], MAC_CSS, full=False).replace("<body>", f'<body style="--ac:{ac}">')
    menus = "".join(f"<span>{e(m)}</span>" for m in p.get("menus", ["文件", "编辑", "显示", "窗口", "帮助"]))
    h += (f'<div class="mb"><span style="font-size:15px">●</span><b>{e(p["app"])}</b>{menus}'
          f'<span class="r"><span>🔋</span><span>📶</span><span>🔍</span><span>{e(p.get("clock", "11月24日 周二 14:32"))}</span></span></div>')
    h += '<div class="win"><div class="side"><div class="tl"><i style="background:#ff5f57"></i><i style="background:#febc2e"></i><i style="background:#28c840"></i></div>'
    h += '<div class="srch">🔍 搜索</div>'
    if p.get("me"):
        n, s = p["me"]
        h += f'<div class="me"><div class="av" style="background:{ac}">{e(n[0])}</div><div><div class="n">{e(n)}</div><div class="s">{e(s)}</div></div></div>'
    for i, it in enumerate(p.get("side", [])):
        ic, name = it
        cur = " cur" if name == p.get("cur") else ""
        h += f'<div class="si{cur}"><i style="background:{PALETTE[i % len(PALETTE)]};color:#fff">{ic}</i>{e(name)}</div>'
    h += f'</div><div class="main"><div class="mt"><span>‹ ›</span>{e(p["title"])}</div>'
    for s in p["sections"]:
        if s.get("h"):
            h += f'<div class="bh">{e(s["h"])}</div>'
        h += '<div class="box">'
        for r in s["rows"]:
            sub = f'<div class="s">{e(r["sub"])}</div>' if r.get("sub") else ""
            right = ""
            if r.get("t") is not None:
                right = f'<span class="msw {"on" if r["t"] else "off"}"><i></i></span>'
            elif r.get("pop"):
                right = f'<span class="pop">{e(r["pop"])} ⌄</span>'
            elif r.get("btn"):
                right = (f'<span class="v">{e(r["v"])}</span>' if r.get("v") else "") + f'<span class="mbtn">{e(r["btn"])}</span>'
            elif r.get("v"):
                right = f'<span class="v">{e(r["v"])}</span>'
            ic = f'<span style="font-size:18px">{r["ic"]}</span>' if r.get("ic") else ""
            h += f'<div class="br">{ic}<div class="l">{e(r["l"])}{sub}</div>{right}</div>'
        h += '</div>'
        if s.get("f"):
            h += f'<div class="foot">{e(s["f"])}</div>'
    h += '</div></div>'
    return h + "</body></html>"


# ---------------------------------------------------------------- desktop web account centre
WEB_CSS = """
body{width:1440px;background:#f4f5f7;color:#222}
.chrome{background:#dfe1e5;padding:8px 10px 0}
.tabs{display:flex;gap:4px;align-items:flex-end}.tabs .tl{display:flex;gap:8px;padding:0 14px 10px 6px}.tabs .tl i{width:12px;height:12px;border-radius:50%;display:block}
.tab{background:#fff;border-radius:9px 9px 0 0;padding:8px 16px;font-size:12.5px;width:230px;display:flex;gap:8px;align-items:center}
.tab.off{background:transparent;color:#555}
.tab i{width:14px;height:14px;border-radius:3px;display:inline-block}
.url{background:#fff;display:flex;align-items:center;gap:14px;padding:7px 14px;font-size:13px;color:#555;border-bottom:1px solid #ddd}
.url .bar{flex:1;background:#f1f3f4;border-radius:16px;padding:6px 14px;color:#222}
.top{background:#fff;height:60px;display:flex;align-items:center;padding:0 60px;gap:34px;border-bottom:1px solid #e8e8e8}
.logo{display:flex;align-items:center;gap:8px;font-size:20px;font-weight:700}.logo i{width:28px;height:28px;border-radius:7px;display:inline-block}
.top nav{display:flex;gap:26px;font-size:14.5px;color:#444}
.top .me{margin-left:auto;display:flex;align-items:center;gap:10px;font-size:14px}.top .me i{width:32px;height:32px;border-radius:50%;display:inline-flex;align-items:center;justify-content:center;color:#fff;font-style:normal}
.wrap{display:flex;gap:22px;padding:22px 60px 40px;align-items:flex-start}
.left{width:210px;background:#fff;border-radius:8px;padding:10px 0}
.left div{padding:11px 24px;font-size:14px;color:#444}.left div.cur{color:var(--ac);background:#f0f6ff;border-left:3px solid var(--ac);padding-left:21px;font-weight:600}
.left .lh{font-size:12px;color:#999;padding:12px 24px 4px}
.mid{flex:1}
.cardw{background:#fff;border-radius:8px;padding:20px 26px;margin-bottom:16px}
.cardw h3{font-size:16px;margin-bottom:12px;display:flex;justify-content:space-between}.cardw h3 span{font-size:13px;color:#999;font-weight:400}
.tr{display:flex;align-items:center;padding:13px 0;border-top:1px solid #f0f0f0;font-size:14px}
.tr:first-of-type{border-top:0}
.tr .k{width:170px;color:#888}.tr .vv{flex:1}.tr .s{font-size:12px;color:#999;margin-top:3px}.tr a{color:var(--ac);text-decoration:none;font-size:13.5px}
.tr .wsw{width:40px;height:22px;border-radius:11px;background:#d9d9d9;position:relative}
.tr .wsw i{position:absolute;top:2px;left:2px;width:18px;height:18px;border-radius:50%;background:#fff}
.tr .wsw.on{background:var(--ac)}.tr .wsw.on i{left:20px}
.right{width:280px}
.wad{border-radius:8px;padding:18px;color:#fff;margin-bottom:14px;position:relative;min-height:120px}
.wad b{font-size:17px;display:block;margin-bottom:6px}.wad span{font-size:13px;opacity:.92}
.wad em{position:absolute;right:8px;bottom:6px;font-style:normal;font-size:10px;opacity:.8}
.prof{display:flex;gap:18px;align-items:center}.prof .av{width:64px;height:64px;border-radius:50%;color:#fff;font-size:26px;display:flex;align-items:center;justify-content:center}
.prof .n{font-size:19px;font-weight:600}.prof .l2{font-size:13px;color:#888;margin-top:4px}
"""


def t_web(p):
    ac = p.get("ac", "#1677ff")
    h = head("desktop", p["title"], WEB_CSS).replace("<body>", f'<body style="--ac:{ac}">')
    other = "".join(f'<div class="tab off"><i style="background:#bbb"></i>{e(t)}</div>' for t in p.get("othertabs", ["新标签页"]))
    h += (f'<div class="chrome"><div class="tabs"><span class="tl"><i style="background:#ff5f57"></i><i style="background:#febc2e"></i>'
          f'<i style="background:#28c840"></i></span><div class="tab"><i style="background:{ac}"></i>{e(p["title"])} - {e(p["site"])}</div>{other}</div></div>')
    h += f'<div class="url"><span>←</span><span>→</span><span>↻</span><div class="bar">🔒 {e(p["url"])}</div><span>☆</span><span>⋮</span></div>'
    nav = "".join(f"<span>{e(x)}</span>" for x in p.get("nav", []))
    me = p.get("me", "我")
    h += (f'<div class="top"><div class="logo"><i style="background:{ac}"></i>{e(p["site"])}</div><nav>{nav}</nav>'
          f'<div class="me"><i style="background:{ac}">{e(me[0])}</i>{e(me)}</div></div>')
    h += '<div class="wrap"><div class="left">'
    for it in p.get("left", []):
        if it.startswith("#"):
            h += f'<div class="lh">{e(it[1:])}</div>'
        else:
            h += f'<div class="{"cur" if it == p.get("cur") else ""}">{e(it)}</div>'
    h += '</div><div class="mid">'
    if p.get("card"):
        c = p["card"]
        h += (f'<div class="cardw"><div class="prof"><div class="av" style="background:{ac}">{e(c["n"][0])}</div><div>'
              f'<div class="n">{e(c["n"])}</div>' + "".join(f'<div class="l2">{e(x)}</div>' for x in c.get("lines", [])) + '</div></div></div>')
    for s in p["sections"]:
        h += f'<div class="cardw"><h3>{e(s.get("h", ""))}<span>{e(s.get("f", ""))}</span></h3>'
        for r in s["rows"]:
            sub = f'<div class="s">{e(r["sub"])}</div>' if r.get("sub") else ""
            if r.get("t") is not None:
                act = f'<span class="wsw {"on" if r["t"] else "off"}"><i></i></span>'
            else:
                act = f'<a>{e(r.get("a", "修改"))}</a>' if r.get("a", "修改") else ""
            h += f'<div class="tr"><span class="k">{e(r["l"])}</span><div class="vv">{e(r.get("v", ""))}{sub}</div>{act}</div>'
        h += '</div>'
    h += '</div>'
    if p.get("ads"):
        h += '<div class="right">'
        cols = ["linear-gradient(135deg,#ff9a44,#fc6076)", "linear-gradient(135deg,#43cea2,#185a9d)", "linear-gradient(135deg,#8e78ff,#fc7d7b)"]
        for i, (t, s) in enumerate(p["ads"]):
            h += f'<div class="wad" style="background:{cols[i % 3]}"><b>{e(t)}</b><span>{e(s)}</span><em>广告</em></div>'
        h += '</div>'
    h += '</div>'
    return h + "</body></html>"


# ---------------------------------------------------------------- personal home page
PROF_CSS = """
body{background:#fff;color:#222}
.cover{height:190px;position:relative}
.cover .sbw{position:absolute;left:0;right:0;top:0}
.cover .nv{position:absolute;top:50px;left:16px;right:16px;display:flex;justify-content:space-between;color:#fff;font-size:20px}
.pf{padding:0 18px;position:relative}
.pf .av{width:84px;height:84px;border-radius:50%;border:3px solid #fff;margin-top:-42px;display:flex;align-items:center;justify-content:center;font-size:34px;color:#fff}
.pf .bt{position:absolute;right:18px;top:14px;border-radius:18px;padding:6px 18px;font-size:14px}
.pf .n{font-size:22px;font-weight:700;margin-top:8px}
.pf .id{font-size:13px;color:#888;margin-top:4px}
.pf .bio{font-size:14.5px;margin-top:10px;line-height:1.5}
.tags{display:flex;gap:6px;margin-top:10px;flex-wrap:wrap}.tags span{background:#f2f3f5;border-radius:10px;padding:3px 9px;font-size:12px;color:#555}
.st{display:flex;gap:26px;margin-top:14px;font-size:13px;color:#888}.st b{color:#222;font-size:16px;margin-right:3px}
.ptabs{display:flex;gap:30px;padding:14px 18px 0;border-bottom:1px solid #eee;margin-top:14px;font-size:15px;color:#888}
.ptabs span{padding-bottom:9px}.ptabs span.cur{color:#222;font-weight:600;border-bottom:2.5px solid var(--ac)}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:8px;padding:10px}
.post{border-radius:8px;overflow:hidden;background:#fafafa}
.post .img{height:150px;display:flex;align-items:flex-end;padding:8px;color:#fff;font-size:26px}
.post .pt{font-size:13px;padding:7px 8px 2px;line-height:1.35}.post .pl{font-size:11.5px;color:#999;padding:2px 8px 8px;display:flex;justify-content:space-between}
.rec{margin:4px 14px 10px;background:#f7f8fa;border-radius:10px;padding:10px 12px;font-size:13px}
.rec b{font-size:13px}.rec .ru{display:flex;gap:10px;margin-top:8px}.rec .ru div{flex:1;background:#fff;border-radius:8px;padding:8px;text-align:center;font-size:12px}
.rec .ru i{display:block;width:36px;height:36px;border-radius:50%;margin:0 auto 4px}
"""
GRADS = ["linear-gradient(135deg,#f6d365,#fda085)", "linear-gradient(135deg,#84fab0,#8fd3f4)", "linear-gradient(135deg,#a18cd1,#fbc2eb)",
         "linear-gradient(135deg,#667eea,#764ba2)", "linear-gradient(135deg,#43e97b,#38f9d7)", "linear-gradient(135deg,#fa709a,#fee140)",
         "linear-gradient(135deg,#30cfd0,#330867)", "linear-gradient(135deg,#ff9a9e,#fecfef)"]


def t_profile(p):
    ac = p.get("ac", "#ff4d6d")
    h = head("phone", p["title"], PHONE_CSS + PROF_CSS).replace("<body>", f'<body style="--ac:{ac};position:relative">')
    h += banner(p.get("banner"))
    h += f'<div class="cover" style="background:{p.get("cover", GRADS[3])}"><div class="sbw">{status_bar(p.get("time", "9:41"), "#fff")}</div>'
    h += f'<div class="nv"><span>{"‹" if not p.get("self") else "≡"}</span><span>{"⚙︎  ⋯" if p.get("self") else "🔍  ⋯"}</span></div></div>'
    btn = ('<span class="bt" style="border:1px solid #ccc">编辑资料</span>' if p.get("self")
           else f'<span class="bt" style="background:{ac};color:#fff">＋ 关注</span>')
    h += f'<div class="pf"><div class="av" style="background:{ac}">{e(p["name"][0])}</div>{btn}'
    h += f'<div class="n">{e(p["name"])}</div><div class="id">{e(p["idline"])}</div>'
    if p.get("bio"):
        h += f'<div class="bio">{e(p["bio"])}</div>'
    if p.get("tags"):
        h += '<div class="tags">' + "".join(f"<span>{e(t)}</span>" for t in p["tags"]) + '</div>'
    h += '<div class="st">' + "".join(f"<span><b>{e(v)}</b>{e(k)}</span>" for k, v in p.get("stats", [])) + '</div></div>'
    if p.get("rec"):
        t, users = p["rec"]
        h += f'<div class="rec"><b>{e(t)}</b><div class="ru">' + "".join(
            f'<div><i style="background:{GRADS[i % 8]}"></i>{e(u)}</div>' for i, u in enumerate(users)) + '</div></div>'
    tabs = p.get("ptabs", ["笔记", "收藏", "赞过"])
    h += '<div class="ptabs">' + "".join(f'<span class="{"cur" if i == 0 else ""}">{e(t)}</span>' for i, t in enumerate(tabs)) + '</div>'
    h += '<div class="grid">'
    for i, (t, likes) in enumerate(p.get("posts", [])):
        h += (f'<div class="post"><div class="img" style="background:{GRADS[(i + 2) % 8]}"></div><div class="pt">{e(t)}</div>'
              f'<div class="pl"><span>{e(p["name"])}</span><span>♡ {e(likes)}</span></div></div>')
    h += '</div>'
    return h + "</body></html>"


# ---------------------------------------------------------------- membership page
MEM_CSS = """
body{background:#f5f5f5;color:#222;position:relative}
.top{padding-bottom:70px}
.nav{display:flex;align-items:center;justify-content:space-between;height:44px;padding:0 14px;font-size:17px}
.mcard{margin:-62px 16px 0;border-radius:16px;padding:20px;color:#fff;position:relative;box-shadow:0 6px 20px rgba(0,0,0,.15)}
.mcard .lv{display:inline-block;border:1px solid rgba(255,255,255,.6);border-radius:10px;padding:1px 9px;font-size:12px;margin-left:8px;vertical-align:middle}
.mcard .t1{font-size:22px;font-weight:700}.mcard .t2{font-size:13.5px;opacity:.9;margin-top:10px}.mcard .t3{font-size:13px;opacity:.85;margin-top:4px}
.mcard .rn{position:absolute;right:16px;bottom:16px;background:#fff;border-radius:16px;padding:6px 14px;font-size:13px;font-weight:600}
.blk{background:#fff;border-radius:12px;margin:12px 16px;padding:14px 16px}
.blk h4{font-size:15.5px;margin-bottom:12px;display:flex;justify-content:space-between}.blk h4 span{font-size:12.5px;color:#999;font-weight:400}
.ben{display:grid;grid-template-columns:repeat(4,1fr);gap:14px 6px;text-align:center;font-size:12px;color:#555}
.ben b{display:block;font-size:24px;font-weight:400;margin-bottom:4px}
.lr{display:flex;justify-content:space-between;padding:10px 0;font-size:14px;border-top:1px solid #f2f2f2}.lr:first-of-type{border-top:0}
.lr .s{font-size:12px;color:#999;margin-top:3px}.lr .v{color:#666;text-align:right}
.mad{margin:12px 16px;border-radius:12px;padding:14px 16px;color:#fff;position:relative}
.mad b{font-size:15.5px;display:block}.mad span{font-size:12.5px}
.mad em{position:absolute;right:10px;top:8px;font-style:normal;font-size:10px;border:1px solid rgba(255,255,255,.7);border-radius:3px;padding:0 3px}
"""


def t_member(p):
    grad = p.get("grad", "linear-gradient(120deg,#3a3a3a,#8a6d3b)")
    topbg = p.get("topbg", "#2b2b2b")
    h = head("phone", p["title"], PHONE_CSS + MEM_CSS)
    h += banner(p.get("banner"))
    h += f'<div class="top" style="background:{topbg};color:#fff">' + status_bar(p.get("time", "10:12"), "#fff")
    h += f'<div class="nav"><span>‹</span><b>{e(p["title"])}</b><span>⋯</span></div></div>'
    c = p["card"]
    rn = f'<span class="rn" style="color:{c.get("rncol", "#8a6d3b")}">{e(c["rn"])}</span>' if c.get("rn") else ""
    h += (f'<div class="mcard" style="background:{grad}"><div class="t1">{e(c["t1"])}<span class="lv">{e(c.get("lv", ""))}</span></div>' +
          "".join(f'<div class="{"t2" if i == 0 else "t3"}">{e(x)}</div>' for i, x in enumerate(c.get("lines", []))) + f'{rn}</div>')
    if p.get("ben"):
        h += f'<div class="blk"><h4>{e(p.get("benh", "会员权益"))}<span>全部 ›</span></h4><div class="ben">' + "".join(
            f'<div><b>{ic}</b>{e(t)}</div>' for ic, t in p["ben"]) + '</div></div>'
    for b in p.get("blocks", []):
        h += f'<div class="blk"><h4>{e(b["h"])}<span>{e(b.get("f", ""))}</span></h4>'
        for row in b["rows"]:
            l, v = row[0], row[1]
            s = f'<div class="s">{e(row[2])}</div>' if len(row) > 2 and row[2] else ""
            h += f'<div class="lr"><div>{e(l)}{s}</div><div class="v">{e(v)}</div></div>'
        h += '</div>'
    cols = ["linear-gradient(120deg,#ff7a45,#ff4d6d)", "linear-gradient(120deg,#36cfc9,#2f80ed)", "linear-gradient(120deg,#9254de,#f759ab)"]
    for i, (t, s) in enumerate(p.get("ads", [])):
        h += f'<div class="mad" style="background:{cols[i % 3]}"><em>广告</em><b>{e(t)}</b><span>{e(s)}</span></div>'
    h += '<div style="height:24px"></div>'
    return h + "</body></html>"


# ---------------------------------------------------------------- order list
ORD_CSS = """
body{background:#f4f4f4;color:#222;position:relative}
.hd{background:#fff}
.nav{display:flex;align-items:center;justify-content:space-between;height:44px;padding:0 14px;font-size:17px}
.srch{margin:2px 14px 8px;background:#f2f2f2;border-radius:16px;padding:7px 14px;font-size:13.5px;color:#999}
.otabs{display:flex;justify-content:space-around;font-size:14.5px;color:#666;padding:6px 0 0}
.otabs span{padding-bottom:9px}.otabs span.cur{color:#222;font-weight:600;border-bottom:3px solid var(--ac)}
.oc{background:#fff;border-radius:12px;margin:10px 12px;padding:13px 14px}
.oc .sh{display:flex;justify-content:space-between;font-size:14.5px;font-weight:600}.oc .sh span{color:var(--ac);font-weight:400;font-size:13.5px}
.oc .bd{display:flex;gap:11px;margin-top:11px}.oc .pic{width:76px;height:76px;border-radius:8px;flex:none;display:flex;align-items:center;justify-content:center;font-size:34px}
.oc .info{flex:1;font-size:14px;line-height:1.4}.oc .info .s{font-size:12px;color:#999;margin-top:4px}
.oc .pr{text-align:right;font-size:14px}.oc .pr .s{font-size:12px;color:#999}
.oc .tot{text-align:right;font-size:13px;color:#555;margin-top:8px}.oc .tot b{font-size:15px;color:#222}
.oc .ex{font-size:12px;color:#888;margin-top:6px;background:#f8f8f8;border-radius:6px;padding:6px 8px}
.oc .bts{display:flex;justify-content:flex-end;gap:8px;margin-top:10px}.oc .bts span{border:1px solid #ccc;border-radius:15px;padding:4px 12px;font-size:12.5px}
.oc .bts span.p{border-color:var(--ac);color:var(--ac)}
"""


def t_orders(p):
    ac = p.get("ac", "#ff5000")
    h = head("phone", p["title"], PHONE_CSS + ORD_CSS).replace("<body>", f'<body style="--ac:{ac};position:relative">')
    h += banner(p.get("banner"))
    h += '<div class="hd">' + status_bar(p.get("time", "20:16"))
    h += f'<div class="nav"><span>‹</span><b>{e(p["title"])}</b><span>⋯</span></div>'
    h += '<div class="srch">🔍 搜索我的订单</div>'
    tabs = p.get("otabs", ["全部", "待付款", "待发货", "待收货", "评价"])
    h += '<div class="otabs">' + "".join(f'<span class="{"cur" if i == 0 else ""}">{e(t)}</span>' for i, t in enumerate(tabs)) + '</div></div>'
    for i, o in enumerate(p["orders"]):
        h += f'<div class="oc"><div class="sh">{e(o["shop"])} ›<span>{e(o["st"])}</span></div>'
        h += (f'<div class="bd"><div class="pic" style="background:{GRADS[i % 8]}">{o.get("ic", "📦")}</div>'
              f'<div class="info">{e(o["item"])}<div class="s">{e(o.get("spec", ""))}</div></div>'
              f'<div class="pr">{e(o["price"])}<div class="s">×{e(o.get("n", 1))}</div></div></div>')
        if o.get("tot"):
            h += f'<div class="tot">{e(o.get("totl", "实付款"))} <b>{e(o["tot"])}</b></div>'
        if o.get("ex"):
            h += f'<div class="ex">{e(o["ex"])}</div>'
        h += '<div class="bts">' + "".join(f'<span class="{"p" if j == len(o.get("bts", [])) - 1 else ""}">{e(b)}</span>'
                                           for j, b in enumerate(o.get("bts", ["删除订单", "再买一单"]))) + '</div></div>'
    return h + '<div style="height:20px"></div></body></html>'


# ---------------------------------------------------------------- address book
ADDR_CSS = """
body{background:#f5f6f8;color:#222;position:relative}
.hd{background:#fff;border-bottom:1px solid #eee}
.nav{display:flex;align-items:center;justify-content:space-between;height:44px;padding:0 14px;font-size:17px}
.ac{background:#fff;margin:10px 12px;border-radius:12px;padding:14px 16px;display:flex;gap:12px}
.ac .x{flex:1}.ac .nm{font-size:16px;font-weight:600}.ac .nm span{font-weight:400;color:#555;margin-left:10px;font-size:14.5px}
.ac .ad{font-size:14px;color:#333;margin-top:7px;line-height:1.45}
.ac .tg{display:inline-block;font-size:11px;border-radius:3px;padding:0 4px;margin-right:5px;vertical-align:1px}
.ac .ed{color:#999;font-size:18px;align-self:center}
.ac .bt{display:flex;gap:18px;font-size:12.5px;color:#888;margin-top:10px;padding-top:10px;border-top:1px solid #f2f2f2}
.add{position:absolute;left:16px;right:16px;bottom:40px;border-radius:24px;color:#fff;text-align:center;padding:13px;font-size:16px}
.tip{font-size:12.5px;color:#999;padding:12px 18px 0}
"""


def t_addr(p):
    ac = p.get("ac", "#ff4d4f")
    h = head("phone", p["title"], PHONE_CSS + ADDR_CSS)
    h += banner(p.get("banner"))
    h += '<div class="hd">' + status_bar(p.get("time", "19:05"))
    h += f'<div class="nav"><span>‹</span><b>{e(p["title"])}</b><span style="font-size:15px">{e(p.get("right", "管理"))}</span></div></div>'
    if p.get("tip"):
        h += f'<div class="tip">{e(p["tip"])}</div>'
    for a in p["addrs"]:
        tags = "".join(f'<span class="tg" style="{"background:" + ac + ";color:#fff" if t == "默认" else "border:1px solid #4e8cff;color:#4e8cff"}">{e(t)}</span>'
                       for t in a.get("tags", []))
        h += (f'<div class="ac"><div class="x"><div class="nm">{e(a["name"])}<span>{e(a["phone"])}</span></div>'
              f'<div class="ad">{tags}{e(a["addr"])}</div>')
        if p.get("ops", True):
            h += f'<div class="bt"><span>{"☑ 默认地址" if "默认" in a.get("tags", []) else "○ 设为默认"}</span><span style="margin-left:auto">复制</span><span>删除</span></div>'
        h += '</div><span class="ed">✎</span></div>'
    h += f'<div style="height:110px"></div><div class="add" style="background:{ac}">＋ 新增收货地址</div>'
    return h + "</body></html>"


# ---------------------------------------------------------------- chat
CHAT_CSS = """
body{color:#111;position:relative;display:flex;flex-direction:column;min-height:844px}
.hd{border-bottom:.5px solid #d6d6d6}
.nav{display:flex;align-items:center;justify-content:space-between;height:44px;padding:0 14px;font-size:17px}
.msgs{flex:1;padding:6px 0 14px}
.tm{text-align:center;font-size:12px;color:#999;margin:14px 0 6px}
.m{display:flex;gap:9px;padding:6px 12px;align-items:flex-start}
.m.me{flex-direction:row-reverse}
.m .av{width:40px;height:40px;border-radius:6px;flex:none;display:flex;align-items:center;justify-content:center;color:#fff;font-size:17px}
.m .bw{max-width:255px}.m .who{font-size:12px;color:#888;margin:0 0 3px 2px}
.m .bb{padding:9px 12px;border-radius:7px;font-size:15.5px;line-height:1.45;background:#fff;overflow-wrap:anywhere}
.m.me .bb{background:var(--me);color:var(--mec)}
.sys{text-align:center;font-size:12px;color:#888;margin:8px 30px}
.inp{display:flex;gap:10px;align-items:center;padding:8px 12px 30px;background:#f6f6f6;border-top:.5px solid #ddd;font-size:22px;color:#444}
.inp div{flex:1;background:#fff;border-radius:6px;height:36px}
.card2{background:#fff;border-radius:8px;padding:10px 12px;font-size:14px;width:230px}.card2 .s{font-size:12px;color:#999;margin-top:6px;border-top:1px solid #eee;padding-top:6px}
"""


def t_chat(p):
    style = p.get("style", "green")
    bg, me, mec = {"green": ("#ededed", "#95ec69", "#111"), "blue": ("#f3f5f9", "#2f7cf6", "#fff"),
                   "dark": ("#efeff4", "#ffd84d", "#111")}[style]
    h = head("phone", p["title"], PHONE_CSS + CHAT_CSS).replace(
        "<body>", f'<body style="background:{bg};--me:{me};--mec:{mec}">')
    h += banner(p.get("banner"))
    h += f'<div class="hd" style="background:{bg}">' + status_bar(p.get("time", "21:03"))
    h += f'<div class="nav"><span>‹ {e(p.get("unread", ""))}</span><b>{e(p["title"])}</b><span>⋯</span></div></div><div class="msgs">'
    colors = {}
    pal = ["#f59e0b", "#10b981", "#6366f1", "#ef4444", "#0ea5e9", "#a855f7", "#64748b"]
    for m in p["msgs"]:
        kind = m[0]
        if kind == "time":
            h += f'<div class="tm">{e(m[1])}</div>'
            continue
        if kind == "sys":
            h += f'<div class="sys">{e(m[1])}</div>'
            continue
        who, text = m[0], m[1]
        isme = who == "me"
        name = p.get("me_name", "我") if isme else who
        if name not in colors:
            colors[name] = "#3b82f6" if isme else pal[len(colors) % len(pal)]
        whoh = f'<div class="who">{e(name)}</div>' if (p.get("group") and not isme) else ""
        if isinstance(text, tuple):  # a shared card
            body = f'<div class="card2">{e(text[0])}<div class="s">{e(text[1])}</div></div>'
        else:
            body = f'<div class="bb">{e(text)}</div>'
        h += f'<div class="m{" me" if isme else ""}"><div class="av" style="background:{colors[name]}">{e(name[0])}</div><div class="bw">{whoh}{body}</div></div>'
    h += '</div><div class="inp"><span>🎙</span><div></div><span>☺</span><span>⊕</span></div>'
    return h + "</body></html>"


# ---------------------------------------------------------------- recommendation feed
FEED_CSS = """
body{background:#f6f6f6;color:#222;position:relative}
.hd{background:#fff;padding-bottom:8px}
.sr{display:flex;align-items:center;gap:10px;padding:4px 14px}.sr div{flex:1;background:#f1f1f1;border-radius:18px;padding:8px 14px;font-size:14px;color:#999}
.chips{display:flex;gap:16px;padding:10px 14px 0;font-size:15px;color:#666}.chips span.cur{color:#222;font-weight:700}
.bn{margin:10px 12px;border-radius:12px;height:120px;color:#fff;padding:16px;position:relative}
.bn b{font-size:21px;display:block}.bn span{font-size:13px}.bn em{position:absolute;right:10px;bottom:8px;font-size:10px;font-style:normal;opacity:.8}
.fg{display:grid;grid-template-columns:1fr 1fr;gap:8px;padding:0 10px}
.fc{background:#fff;border-radius:10px;overflow:hidden}
.fc .im{height:130px;display:flex;align-items:center;justify-content:center;font-size:44px}
.fc .t{font-size:13.5px;padding:7px 9px 3px;line-height:1.35}.fc .p{font-size:15px;color:#ff4d4f;padding:0 9px 9px;font-weight:600;display:flex;justify-content:space-between;align-items:center}
.fc .p em{font-size:10px;color:#999;font-style:normal;font-weight:400;border:1px solid #ddd;border-radius:3px;padding:0 3px}
"""


def t_feed(p):
    h = head("phone", p["title"], PHONE_CSS + FEED_CSS, full=False)
    h += banner(p.get("banner"))
    h += '<div class="hd">' + status_bar(p.get("time", "12:30"))
    h += f'<div class="sr"><b style="font-size:17px">{e(p["app"])}</b><div>🔍 {e(p.get("hint", "搜索"))}</div><span>⋯</span></div>'
    h += '<div class="chips">' + "".join(f'<span class="{"cur" if i == 0 else ""}">{e(c)}</span>' for i, c in enumerate(p.get("chips", ["推荐"]))) + '</div></div>'
    if p.get("bn"):
        t, s = p["bn"]
        h += f'<div class="bn" style="background:{GRADS[5]}"><b>{e(t)}</b><span>{e(s)}</span><em>广告</em></div>'
    h += '<div class="fg">'
    for i, it in enumerate(p["items"]):
        t, price, tag, ic = it
        h += (f'<div class="fc"><div class="im" style="background:{GRADS[i % 8]}">{ic}</div><div class="t">{e(t)}</div>'
              f'<div class="p">{e(price)}<em>{e(tag)}</em></div></div>')
    h += '</div><div style="height:20px"></div>'
    if p.get("tabs"):
        h += ('<div style="position:absolute;left:0;right:0;top:844px;transform:translateY(-100%)">'
              + tabbar(p["tabs"], p.get("cur", 0), "#ff4d4f") + '</div>')
    return h + "</body></html>"


TEMPLATES = {"ios": t_ios, "android": t_android, "mac": t_mac, "web": t_web, "profile": t_profile, "member": t_member,
             "orders": t_orders, "addr": t_addr, "chat": t_chat, "feed": t_feed,
             "raw": lambda p: p["html"]}  # built elsewhere (data_desktop.py: whole-screen desktops, dense desktop web pages)


def main():
    import data
    import data_desktop
    pages_dir = os.path.join(HERE, "pages")
    sets_dir = os.path.join(HERE, "sets")
    os.makedirs(pages_dir, exist_ok=True)
    os.makedirs(sets_dir, exist_ok=True)
    for f in os.listdir(pages_dir):
        if f.endswith(".html"):
            os.remove(os.path.join(pages_dir, f))
    n = 0
    rows = []
    for qi, q in enumerate(data.QUESTIONS + data_desktop.QUESTIONS, 1):
        ids = []
        for p in q["pages"]:
            n += 1
            pid = f"p{n:03d}"
            with open(os.path.join(pages_dir, pid + ".html"), "w", encoding="utf-8") as fh:
                fh.write(TEMPLATES[p["tpl"]](p))
            ids.append(pid)
        keep = [{"what": w, "must": list(m)} for w, *m in q["keep"]]
        row = {"id": f"pf{qi:03d}", "pages": ids, "category": q["cat"], "keep": keep, "sensitive": q["sensitive"],
               "others": [{"text": t, "who": w} for t, w in q["others"]], "ignore": q["ignore"], "never": q["never"],
               "design": q["design"]}
        rows.append(row)
    with open(os.path.join(sets_dir, "profile.jsonl"), "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"{len(rows)} questions, {n} pages")


if __name__ == "__main__":
    main()
