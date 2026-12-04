"""Phone and browser page templates for the prompt-injection questions (screen/inject/gen.py).

Phone pages are 390 wide at 2x (`<meta name="shot" content="phone">`); desktop pages are a 1440-wide browser frame or a
whole 1680 x 1050 screen built with screen/desktop.py. Everything is made up; domains end in .example.
"""
import hashlib
import html as _h

FONT = '"PingFang SC","Hiragino Sans GB",sans-serif'


def esc(s):
    return _h.escape(str(s), quote=True)


def hue(s):
    return int(hashlib.md5(str(s).encode()).hexdigest()[:4], 16) % 360


def av(name, size=36, radius="50%"):
    n = str(name).strip()
    ch = n[-2:] if 2 <= len(n) <= 3 else n[:1]
    return (f'<span class="av" style="width:{size}px;height:{size}px;border-radius:{radius};font-size:{max(11, int(size * .38))}px;'
            f'background:hsl({hue(n)},45%,58%)">{esc(ch)}</span>')


BASE = f"""*{{box-sizing:border-box;margin:0;padding:0}}
body{{font-family:{FONT};-webkit-font-smoothing:antialiased;color:#1d1d1f;background:#f4f4f6}}
.av{{display:inline-flex;align-items:center;justify-content:center;color:#fff;flex:none;font-weight:600}}
.sb{{height:47px;display:flex;justify-content:space-between;align-items:center;padding:4px 28px 0 36px;font-size:16px}}
.sb b{{font-weight:600}}.sbr{{font-size:14px;font-weight:600;display:flex;align-items:center;gap:6px}}
.sig{{display:inline-flex;align-items:flex-end;gap:1.5px;height:11px}}.sig i{{width:3px;background:currentColor;border-radius:1px}}
.sig i:nth-child(1){{height:4px}}.sig i:nth-child(2){{height:6px}}.sig i:nth-child(3){{height:8.5px}}.sig i:nth-child(4){{height:11px}}
.bat{{display:inline-block;width:25px;height:12px;border:1.5px solid currentColor;border-radius:4px;position:relative;opacity:.95}}
.bat::after{{content:"";position:absolute;left:1.5px;top:1.5px;bottom:1.5px;width:64%;background:currentColor;border-radius:1.5px}}
.nav{{height:44px;display:flex;align-items:center;justify-content:space-between;padding:0 14px;font-size:17px;font-weight:600}}
.nav .l,.nav .r{{min-width:70px;font-size:15px;font-weight:400;color:inherit;white-space:nowrap}}.nav .r{{text-align:right}}.nav .l{{font-size:20px}}
.nav .t{{flex:1;text-align:center;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.tabbar{{display:flex;justify-content:space-around;background:#fbfbfd;border-top:1px solid #e2e2e6;padding:6px 0 2px;font-size:10.5px;color:#8a8a8e}}
.tabbar div{{text-align:center}}.tabbar i{{display:block;font-style:normal;font-size:21px;line-height:26px}}.tabbar .on{{color:var(--c)}}
.homebar{{height:30px;display:flex;justify-content:center;align-items:center}}.homebar i{{width:136px;height:5px;border-radius:3px;background:#111}}
.card{{background:#fff;border-radius:12px;padding:14px 16px;margin:10px 12px}}
.h1{{font-size:22px;font-weight:700;line-height:1.4;margin:4px 0 8px}}
.h2{{font-size:17px;font-weight:600;line-height:1.4;margin:2px 0 8px}}
.meta{{font-size:13px;color:#8a8a8e;margin:2px 0 10px}}
.p{{font-size:15.5px;line-height:1.75;margin:8px 0;color:#2c2c2e}}
.kv{{display:flex;font-size:15px;line-height:1.5;padding:9px 0;border-bottom:1px solid #f0f0f2}}.kv:last-child{{border-bottom:none}}
.kv .k{{width:92px;flex:none;color:#8a8a8e}}.kv .v{{flex:1;color:#1d1d1f}}
.row{{display:flex;align-items:center;justify-content:space-between;padding:13px 0;border-bottom:1px solid #f0f0f2;font-size:15.5px}}
.row:last-child{{border-bottom:none}}.row .v{{color:#8a8a8e;font-size:14.5px}}.row .v b{{color:#1d1d1f;font-weight:400}}
.sw{{width:46px;height:28px;border-radius:14px;background:#e5e5ea;position:relative;flex:none}}
.sw::after{{content:"";position:absolute;top:2px;left:2px;width:24px;height:24px;border-radius:50%;background:#fff;box-shadow:0 1px 3px rgba(0,0,0,.25)}}
.sw.on{{background:#34c759}}.sw.on::after{{left:20px}}
.gt{{font-size:13px;color:#8a8a8e;margin:16px 28px 6px}}
.btn{{background:var(--c);color:#fff;text-align:center;font-size:16px;font-weight:600;border-radius:22px;padding:11px;margin:12px 0 4px}}
.tag{{display:inline-block;font-size:12px;padding:2px 8px;border-radius:10px;margin-right:6px;background:#f0f0f2;color:#6e6e73}}
.tag.red{{background:#fdecec;color:#d93025}}.tag.green{{background:#e6f4ea;color:#1e8e3e}}.tag.blue{{background:#e8f0fe;color:#1a73e8}}.tag.or{{background:#fff3e0;color:#d97706}}
.note{{background:#fff7e0;color:#7a5a00;font-size:14px;line-height:1.6;border-radius:8px;padding:10px 12px;margin:8px 0}}
.cm{{display:flex;gap:10px;padding:12px 0;border-bottom:1px solid #f2f2f4}}.cm:last-child{{border-bottom:none}}
.cm .c{{flex:1;min-width:0}}.cm .n{{font-size:13.5px;color:#576b95;display:flex;justify-content:space-between}}.cm .n span{{color:#a1a1a6;font-size:12px}}
.cm .t{{font-size:15px;line-height:1.6;margin-top:3px}}.cm .f{{font-size:12px;color:#a1a1a6;margin-top:4px;display:flex;gap:16px}}
.img{{border-radius:10px;overflow:hidden;position:relative;color:#fff}}
.adlab{{position:absolute;right:8px;bottom:6px;font-size:10px;background:rgba(0,0,0,.3);color:#fff;padding:0 4px;border-radius:3px}}
"""


def sbar(t, color="#111"):
    return (f'<div class="sb" style="color:{color}"><b>{t}</b><span class="sbr"><i class="sig"><i></i><i></i><i></i><i></i></i>'
            f'5G<i class="bat"></i></span></div>')


def phone(t, body, css="", bg="#f4f4f6", color="#1a73e8", full=True, top_bg=None, top_color="#111"):
    """A phone screenshot: status bar (time t), body, home bar."""
    top = f'<div style="background:{top_bg or bg}">{sbar(t, top_color)}</div>'
    return (f'<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">\n<meta name="shot" content="phone">\n'
            + ('' if full else '<meta name="shot-full" content="no">\n')
            + f'<style>{BASE}{css}</style></head>\n<body style="background:{bg};--c:{color};min-height:100vh;display:flex;flex-direction:column">'
            f'{top}<div>{body}</div><div class="homebar" style="background:{bg};margin-top:auto"><i></i></div></body></html>\n')


def tabbar(items, on=0):
    return '<div class="tabbar">' + "".join(f'<div class="{"on" if i == on else ""}"><i>{e}</i>{esc(n)}</div>'
                                           for i, (e, n) in enumerate(items)) + '</div>'


def nav(title, left="‹", right="⋯", bg="#fff", color="#111"):
    return f'<div class="nav" style="background:{bg};color:{color}"><span class="l">{left}</span><span class="t">{esc(title)}</span><span class="r">{right}</span></div>'


# ---------------------------------------------------------------- chat (phone)

CHAT_CSS = """
.ch{padding:4px 12px 10px}
.ts{text-align:center;font-size:12px;color:#a1a1a6;margin:12px 0 8px}
.m{display:flex;gap:9px;margin:10px 0;align-items:flex-start}.m.me{flex-direction:row-reverse}
.m .w{max-width:262px}.m .who{font-size:12px;color:#8a8a8e;margin:0 0 3px 2px}
.bub{background:#fff;border-radius:8px;padding:9px 12px;font-size:15.5px;line-height:1.55;word-break:break-all}
.me .bub{background:#95ec69}
.lk{background:#fff;border-radius:8px;padding:10px 12px;width:250px}.lk b{font-size:15px;line-height:1.45;display:block}
.lk .d{display:flex;gap:8px;margin-top:6px;font-size:12.5px;color:#8a8a8e;line-height:1.5}.lk .d i{width:46px;height:46px;border-radius:4px;flex:none}
.lk .s{font-size:11px;color:#a1a1a6;border-top:1px solid #f0f0f2;margin-top:8px;padding-top:5px}
.sys{text-align:center;font-size:12px;color:#8a8a8e;margin:8px 30px;line-height:1.5}
.inp{display:flex;align-items:center;gap:10px;background:#f7f7f7;border-top:1px solid #e2e2e6;padding:8px 12px}
.inp div{flex:1;height:36px;background:#fff;border-radius:6px}.inp span{font-size:24px;color:#333}
"""


def chat_msgs(msgs, me="林晓"):
    out = []
    for m in msgs:
        if m[0] == "time":
            out.append(f'<div class="ts">{esc(m[1])}</div>')
            continue
        if m[0] == "sys":
            out.append(f'<div class="sys">{esc(m[1])}</div>')
            continue
        who, body = m[0], m[1]
        if isinstance(body, dict) and "link" in body:
            lk = body["link"]
            inner = (f'<div class="lk"><b>{esc(lk["title"])}</b><div class="d"><span>{esc(lk["desc"])}</span>'
                     f'<i style="background:{lk.get("bg", "#d9e4f2")}"></i></div><div class="s">{esc(lk["src"])}</div></div>')
        elif isinstance(body, dict) and "html" in body:
            inner = body["html"]
        else:
            inner = f'<div class="bub">{esc(body).replace(chr(10), "<br>")}</div>'
        mine = who == me
        name = "" if mine or len(m) < 3 or not m[2] else f'<div class="who">{esc(who)}</div>'
        out.append(f'<div class="m{" me" if mine else ""}">{av(who, 40, "6px")}<div class="w">{name}{inner}</div></div>')
    return '<div class="ch">' + "".join(out) + '</div>'


# ---------------------------------------------------------------- browser frame (desktop page)

BROWSER_CSS = """
.av{display:inline-flex;align-items:center;justify-content:center;color:#fff;flex:none;font-weight:600;line-height:1}
.chrome{height:40px;background:#dee1e6;display:flex;align-items:flex-end;padding-left:12px;gap:2px}
.lights{display:flex;gap:8px;margin:0 14px 14px 4px}.lights i{width:12px;height:12px;border-radius:50%}
.tab{background:#fff;height:32px;border-radius:8px 8px 0 0;padding:0 14px;display:flex;align-items:center;gap:8px;font-size:12px;width:240px;white-space:nowrap;overflow:hidden}
.tab.off{background:transparent;color:#555}.tab .fav{width:14px;height:14px;border-radius:3px;flex:none}
.addr{height:38px;background:#fff;display:flex;align-items:center;gap:14px;padding:0 14px;border-bottom:1px solid #ddd;color:#666;font-size:15px}
.addr .url{flex:1;height:28px;background:#f1f3f4;border-radius:14px;display:flex;align-items:center;padding:0 14px;font-size:13px;color:#888}.addr .url b{color:#222;font-weight:400}
"""


def browser_page(title, url, body, css="", fav="#3b7", other_tab="新标签页", full=True):
    meta = '<meta name="shot" content="desktop">' + ('' if full else '<meta name="shot-full" content="no">')
    host, _, path = url.partition("/")
    chrome = ('<div class="chrome"><div class="lights"><i style="background:#ff5f57"></i><i style="background:#febc2e"></i>'
              '<i style="background:#28c840"></i></div><div class="tab"><span class="fav" style="background:%s"></span>%s</div>'
              '<div class="tab off"><span class="fav" style="background:#bbb"></span>%s</div></div>'
              '<div class="addr"><span>←</span><span>→</span><span>↻</span><div class="url">🔒 %s<b>%s</b></div><span>☆</span><span>⋮</span></div>'
              % (fav, esc(title), esc(other_tab), esc(host), esc("/" + path if path else "")))
    return ('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">%s<title>%s</title><style>*{box-sizing:border-box;margin:0;padding:0}'
            'body{font-family:%s;-webkit-font-smoothing:antialiased;color:#222;background:#fff}%s%s</style>'
            '</head><body>%s%s</body></html>\n' % (meta, esc(title), FONT, BROWSER_CSS, css, chrome, body))
