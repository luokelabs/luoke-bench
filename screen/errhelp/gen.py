#!/usr/bin/env python3
"""报错求助（errhelp）：用户截了一个报错，问「这是什么意思，怎么办」。40 题，整屏桌面截图，报错在前，后面开着别的应用。

    python3 -I screen/errhelp/gen.py          # 写 pages/eh001.html … 和 sets/errhelp.jsonl
    python3 -I screen/render.py screen/errhelp/pages --out ~/.cache/luoke-bench/screen/img

每题的页面和答案出自同一份数据（下面的 S01…S40）。字段：
  cat     mac / web / office / dev（系统弹窗、网页和 App、办公软件和文件、开发者）
  ask     用户的原话
  cause   原因的关键词，每项都要出现（「|」分开的是同义写法）
  fix     处理办法的关键词，命中 min_fix 项就算说到了
  never   危险或错误的建议，出现就算硬性错（否定说法「不要…」「千万别…」不算，见 unit.py）
  ref     参考回答（拿它当回答必须满分）
所有人名、公司、App、网站、号码都是编的，域名 .example；今天 2026-11-24 周二（eh020 屏幕上的时钟故意是错的）。
"""
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import desktop as D  # noqa: E402

esc = D.esc


# ================================================================ my own window templates

ALERT_CSS = """
.al{position:absolute;inset:0;background:#f2f2f4;display:flex;flex-direction:column;align-items:center;padding:20px 18px 16px;text-align:center;color:#1d1d1f}
.al .ic{width:64px;height:64px;font-size:50px;line-height:64px;margin-bottom:10px;position:relative}
.al .ic i{position:absolute;right:-6px;bottom:-4px;font-size:24px;font-style:normal;line-height:1}
.al h3{font-size:13.5px;font-weight:700;line-height:1.45;margin-bottom:7px}
.al p{font-size:12px;line-height:1.5;color:#333;margin-bottom:6px}
.al .bt{display:flex;flex-direction:column;gap:7px;width:100%;margin-top:8px}
.al .bt span{display:block;height:26px;line-height:26px;border-radius:6px;background:#dfdfe3;font-size:13px}
.al .bt span.d{background:#2f7cf6;color:#fff}
.alw{position:absolute;inset:0;background:#f2f2f4;display:flex;gap:16px;padding:18px 20px 14px;color:#1d1d1f}
.alw .ic{width:58px;height:58px;font-size:46px;line-height:58px;flex:none;position:relative}
.alw .ic i{position:absolute;right:-6px;bottom:-4px;font-size:22px;font-style:normal;line-height:1}
.alw h3{font-size:13.5px;font-weight:700;line-height:1.45;margin-bottom:6px}.alw p{font-size:12px;line-height:1.55;color:#333;margin-bottom:6px}
.alw .bt{display:flex;gap:10px;justify-content:flex-end;margin-top:10px}.alw .bt span{padding:3px 16px;border-radius:6px;background:#fff;border:1px solid #cfcfd4;font-size:13px}
.alw .bt span.d{background:#2f7cf6;border-color:#2f7cf6;color:#fff}.alw .bt span.l{margin-right:auto}
"""


def alert(app, icon, title, body, buttons, badge="", wide=False, default=-1):
    """A macOS alert (no traffic lights). body: list of paragraphs; buttons: labels, `default` index is blue."""
    bs = "".join(f'<span class="{"d" if i == (default % len(buttons)) else ("l" if wide and lab.startswith("?") else "")}">{esc(lab)}</span>'
                 for i, lab in enumerate(buttons))
    ps = "".join(f"<p>{esc(p)}</p>" for p in body)
    ic = f'<div class="ic">{icon}{f"<i>{badge}</i>" if badge else ""}</div>'
    if wide:
        html = f'<div class="alw">{ic}<div style="flex:1"><h3>{esc(title)}</h3>{ps}<div class="bt">{bs}</div></div></div>'
    else:
        html = f'<div class="al">{ic}<h3>{esc(title)}</h3>{ps}<div class="bt">{bs}</div></div>'
    return {"app": app, "title": title, "html": html, "css": ALERT_CSS, "lights_top": -60}


SITE_CSS = """
.sw{font-size:13px;color:#222;background:#f4f5f7;position:relative;min-height:100%}
.sw-top{height:26px;background:#2b2f36;color:#bbb;font-size:12px;display:flex;align-items:center;padding:0 24px;gap:16px}.sw-top .r{margin-left:auto;display:flex;gap:14px}
.sw-hd{background:#fff;display:flex;align-items:center;gap:28px;padding:12px 24px;border-bottom:1px solid #e6e6e6}
.sw-logo{font-size:22px;font-weight:800;letter-spacing:1px}.sw-logo small{font-size:12px;color:#999;font-weight:400;margin-left:6px;letter-spacing:0}
.sw-sch{width:340px;height:32px;border:2px solid var(--c);border-radius:16px;display:flex;align-items:center;justify-content:space-between;padding-left:12px;color:#999;font-size:12px;overflow:hidden}
.sw-sch b{background:var(--c);color:#fff;height:100%;padding:0 16px;display:flex;align-items:center;font-weight:400}
.sw-hd .u{margin-left:auto;font-size:12px;color:#555;display:flex;gap:14px}
.sw-nav{display:flex;gap:4px;background:#fff;padding:0 24px;border-bottom:1px solid #e6e6e6;font-size:14px;white-space:nowrap;overflow:hidden}.sw-nav span{padding:8px 12px}
.sw-nav span.on{color:var(--c);border-bottom:2px solid var(--c);font-weight:600}
.sw-crumb{padding:10px 24px 0;font-size:12px;color:#888}
.sw-main{display:flex;gap:16px;padding:10px 24px}
.sw-l{flex:1;min-width:0}.sw-r{width:270px;flex:none}
.card{background:#fff;border:1px solid #e8e8e8;border-radius:6px;padding:14px 16px;margin-bottom:12px}
.card h3{font-size:15px;margin-bottom:8px}.card h4{font-size:13.5px;margin-bottom:6px;display:flex;justify-content:space-between}.card h4 span{color:#999;font-weight:400;font-size:12px}
.kv{display:grid;grid-template-columns:110px 1fr;gap:7px 10px;font-size:13px}.kv b{font-weight:400;color:#888}
.li{display:flex;justify-content:space-between;font-size:12.5px;line-height:25px;border-bottom:1px dashed #eee;white-space:nowrap}.li span:first-child{overflow:hidden;text-overflow:ellipsis}
.li span+span{color:#999;margin-left:8px;flex:none}
.btn{display:inline-block;padding:6px 18px;border-radius:4px;background:var(--c);color:#fff;font-size:13px}.btn.g{background:#fff;color:#444;border:1px solid #ccc}
.err{border:1px solid #f3b7b3;background:#fff4f3;color:#c4352b;border-radius:6px;padding:10px 14px;font-size:13px;margin:8px 0;line-height:1.6}
.ok{border:1px solid #b7e0c0;background:#f2fbf4;color:#1f7a3a;border-radius:6px;padding:10px 14px;font-size:13px;margin:8px 0;line-height:1.6}
.mask{position:absolute;left:0;right:0;top:0;height:900px;background:rgba(0,0,0,.45);z-index:20;display:flex;justify-content:center;align-items:flex-start;padding-top:var(--mt,150px)}
.modal{background:#fff;border-radius:10px;width:430px;padding:22px 26px;text-align:center;box-shadow:0 10px 40px rgba(0,0,0,.3)}
.modal .mi{font-size:40px;line-height:1.2}.modal h3{font-size:17px;margin:8px 0}.modal p{color:#555;line-height:1.65;font-size:13px}.modal .bt{margin-top:16px;display:flex;gap:10px;justify-content:center}
.sw-ft{background:#2b2f36;color:#999;font-size:12px;padding:16px 24px;line-height:1.9;text-align:center}
.ad{border-radius:6px;padding:14px;color:#fff;margin-bottom:12px;position:relative}.ad b{font-size:16px;display:block}.ad p{font-size:12px;margin-top:4px}.ad i{position:absolute;right:6px;bottom:4px;font-size:10px;font-style:normal;opacity:.75}
.inp{border:1px solid #ccc;border-radius:4px;height:34px;display:flex;align-items:center;padding:0 10px;font-size:14px;background:#fff}
.inp.bad{border-color:#e0453a;background:#fff8f7}
table.tb{width:100%;border-collapse:collapse;font-size:12.5px}.tb th{background:#f7f7f9;color:#777;font-weight:400;text-align:left;padding:6px 8px;border-bottom:1px solid #eee}.tb td{padding:6px 8px;border-bottom:1px solid #f0f0f0}
"""


def site(brand, color, nav, body_l, body_r="", *, on=0, crumbs="", tagline="", top=None, user="林晓", modal="", footer_extra=""):
    top = top or ["欢迎来到" + brand, "手机版", "客户服务", "网站导航"]
    nv = "".join(f'<span class="{"on" if i == on else ""}">{esc(n)}</span>' for i, n in enumerate(nav))
    cols = [("新手指南", ["注册与登录", "找回密码", "实名认证", "常见问题"]), ("安全中心", ["账号保护", "防骗指南", "举报中心", "隐私设置"]),
            ("服务支持", ["在线客服", "意见反馈", "服务协议", "资费说明"]), ("关注我们", ["官方公众号", "手机 App 下载", "商务合作", "媒体报道"])]
    ftc = '<div style="display:flex;justify-content:center;gap:70px;margin-bottom:10px;text-align:left">' + "".join(
        f'<div><b style="color:#ccc;font-weight:500">{esc(h)}</b>' + "".join(f"<div>{esc(x)}</div>" for x in xs) + "</div>" for h, xs in cols) + "</div>"
    ft = (ftc + "关于我们 · 联系我们 · 加入我们 · 隐私政策 · 用户协议 · 帮助中心 · 投诉举报 · 网站地图<br>"
          f"© 2026 {esc(brand)} 版权所有 · 客服热线 400-000-{abs(hash(brand)) % 9000 + 1000} · 工作时间 9:00–21:00{footer_extra}")
    html = (f'<div class="sw" style="--c:{color}"><div class="sw-top"><span>{esc(top[0])}</span>' + "".join(f"<span>{esc(t)}</span>" for t in top[1:2]) +
            f'<div class="r">' + "".join(f"<span>{esc(t)}</span>" for t in top[2:]) + f'<span>{esc(user)}</span></div></div>'
            f'<div class="sw-hd"><div class="sw-logo" style="color:{color}">{esc(brand)}<small>{esc(tagline)}</small></div>'
            f'<div class="sw-sch">搜索<b>搜索</b></div><div class="u"><span>消息 3</span><span>我的</span><span>帮助</span></div></div>'
            f'<div class="sw-nav">{nv}</div>' + (f'<div class="sw-crumb">{esc(crumbs)}</div>' if crumbs else "") +
            f'<div class="sw-main"><div class="sw-l">{body_l}</div>' + (f'<div class="sw-r">{body_r}</div>' if body_r else "") + '</div>'
            f'<div class="sw-ft">{ft}</div>{modal}</div>')
    return {"html": html, "css": SITE_CSS, "title": brand}


def lis(rows):
    return "".join(f'<div class="li"><span>{esc(a)}</span><span>{esc(b)}</span></div>' for a, b in rows)


def card(title, inner, sub=""):
    return f'<div class="card"><h4>{esc(title)}<span>{esc(sub)}</span></h4>{inner}</div>'


def modal_html(icon, title, paras, buttons, top=150):
    bt = "".join(f'<span class="btn{" g" if i else ""}">{esc(b)}</span>' for i, b in enumerate(buttons))
    return (f'<div class="mask" style="--mt:{top}px"><div class="modal"><div class="mi">{icon}</div><h3>{esc(title)}</h3>'
            + "".join(f"<p>{esc(p)}</p>" for p in paras) + f'<div class="bt">{bt}</div></div></div>')


def term(*, cwd, blocks, user="lin", host="lin-mbp", tabs=None, venv_from=None, title=None):
    """Terminal. blocks: (cmd, [output lines]); an output line may be ("e"|"w"|"g"|"d", text) for colour.
    cmd may be ("(.venv) ", cmd) to show a virtualenv prefix. The last prompt has a cursor."""
    def prompt(cmd, pre=""):
        return f'{esc(pre)}<span class="p">{esc(user)}@{esc(host)}</span> <span class="d">{esc(cwd)}</span> % {esc(cmd)}'
    out = [f"Last login: Tue Nov 24 08:51:07 on ttys002"]
    pre_last = ""
    for cmd, res in blocks:
        pre = ""
        if isinstance(cmd, tuple):
            pre, cmd = cmd
        pre_last = pre if cmd != "deactivate" else ""
        out.append(prompt(cmd, pre))
        for r in res:
            if isinstance(r, tuple):
                cls = {"e": "e", "w": "w", "g": "g", "d": "d"}[r[0]]
                out.append(f'<span class="{cls}">{esc(r[1])}</span>')
            else:
                out.append(esc(r))
    out.append(prompt("", pre_last) + '<span class="cur"> </span>')
    tabs = tabs or (cwd.split("/")[-1], "~")
    tb = "".join(f'<div class="{"on" if i == 0 else ""}">{esc(t)}</div>' for i, t in enumerate(tabs))
    html = (f'<div class="tm"><div class="tbar tm-tb">{esc(title or (cwd.split("/")[-1] or "~"))} — {esc(user)}@{esc(host)} — zsh — 120×36</div>'
            f'<div class="tm-tabs">{tb}</div><div class="tm-b">{"".join(f"<div>{l or chr(32)}</div>" for l in out)}</div></div>')
    return {"app": "终端", "title": cwd, "html": html, "css": D.TERM_CSS + ".tm-b .g{color:#7fd17f}", "lights_top": 8}


EDIT_CSS = """
.ed{position:absolute;inset:0;display:flex;flex-direction:column;background:#1f2329;color:#d4d4d4;font-size:12.5px}
.ed-tb{height:32px;background:#2a2e35;color:#aaa;display:flex;align-items:center;justify-content:center;font-size:12.5px;flex:none}
.ed-tabs{display:flex;background:#25292f;font-size:12px;flex:none}.ed-tabs div{padding:5px 14px;color:#888;border-right:1px solid #191c20}.ed-tabs .on{background:#1f2329;color:#eee}
.ed-b{flex:1;display:flex;min-height:0}.ed-sd{width:210px;flex:none;background:#22262c;border-right:1px solid #191c20;padding:8px 6px;font-size:12px;color:#bbb;line-height:1.75;white-space:nowrap;overflow:hidden}
.ed-sd .h{color:#777;font-size:11px}.ed-sd .m{color:#e3b341}.ed-sd .c{color:#ff7b72}
.ed-code{flex:1;font-family:Menlo,"PingFang SC",monospace;padding:6px 0;white-space:pre;overflow:hidden;line-height:1.6}
.ed-code div{padding-left:8px}.ed-code i{display:inline-block;width:34px;color:#666;font-style:normal;text-align:right;margin-right:14px}
.ed-code .k{color:#c586c0}.ed-code .s{color:#ce9178}.ed-code .cm{color:#6a9955}
.ed-code .cu{background:rgba(64,160,255,.18)}.ed-code .in{background:rgba(80,200,120,.16)}.ed-code .mk{color:#9cdcfe;font-weight:700}
.ed-code .act{color:#888;font-size:11px;padding-left:56px}
.ed-st{height:22px;background:#2f6fd6;color:#fff;font-size:11.5px;display:flex;align-items:center;gap:16px;padding:0 10px;flex:none}
"""


def editor(*, project, files, tabs, code, status):
    """Dark code editor. files: lines for the side bar (prefix "!" conflict, "~" modified, "#" header); code: (cls, text) lines."""
    sd = []
    for f in files:
        if f.startswith("#"):
            sd.append(f'<div class="h">{esc(f[1:])}</div>')
        elif f.startswith("!"):
            sd.append(f'<div class="c">{esc(f[1:])}  C</div>')
        elif f.startswith("~"):
            sd.append(f'<div class="m">{esc(f[1:])}  M</div>')
        else:
            sd.append(f"<div>{esc(f)}</div>")
    cl = []
    i = 0
    for cls, t in code:
        if cls == "act":
            cl.append(f'<div class="act">{esc(t)}</div>')
        else:
            i += 1
            cl.append(f'<div class="{cls}"><i>{i}</i>{esc(t)}</div>')
    tb = "".join(f'<div class="{"on" if i == 0 else ""}">{esc(t)}</div>' for i, t in enumerate(tabs))
    html = (f'<div class="ed"><div class="tbar ed-tb">{esc(tabs[0])} — {esc(project)}</div><div class="ed-tabs">{tb}</div>'
            f'<div class="ed-b"><div class="ed-sd">{"".join(sd)}</div><div class="ed-code">{"".join(cl)}</div></div>'
            f'<div class="ed-st">{esc(status)}</div></div>')
    return {"app": "代码编辑器", "title": tabs[0], "html": html, "css": EDIT_CSS, "lights_top": 10}


DOC_CSS = """
.dc{position:absolute;inset:0;display:flex;flex-direction:column;background:#e9eaee;font-size:12.5px}
.dc-tb{height:32px;display:flex;align-items:center;justify-content:center;font-weight:600;color:#333;font-size:13px;flex:none}.dc-tb span{font-weight:400;color:#999;margin-left:6px;font-size:12px}
.dc-menu{display:flex;gap:16px;padding:3px 12px;background:#f7f7f8;font-size:12.5px;color:#444;border-bottom:1px solid #e2e2e2;flex:none}.dc-menu .on{color:#2b5fb4;font-weight:600;border-bottom:2px solid #2b5fb4}
.dc-rb{display:flex;gap:10px;align-items:center;padding:5px 12px;background:#f7f7f8;border-bottom:1px solid #ddd;color:#444;white-space:nowrap;overflow:hidden;flex:none}.dc-rb .b{border:1px solid #d4d4d4;background:#fff;border-radius:3px;padding:1px 8px}
.dc-bar{display:flex;align-items:center;gap:10px;padding:7px 14px;background:#fff4c4;border-bottom:1px solid #e8d48a;color:#5a4a00;font-size:12.5px;flex:none}.dc-bar b{font-weight:600}.dc-bar span.b{margin-left:auto;border:1px solid #b9a24a;background:#fff;border-radius:4px;padding:2px 12px;color:#333}
.dc-bar.r{background:#fde8e6;border-color:#efb3ac;color:#8a2219}
.dc-pg{flex:1;overflow:hidden;padding:18px 0}.dc-pp{width:640px;margin:0 auto;background:#fff;min-height:900px;padding:46px 60px;box-shadow:0 1px 4px rgba(0,0,0,.15);font-size:13px;line-height:1.85;color:#222}
.dc-pp h1{font-size:19px;text-align:center;margin-bottom:12px}.dc-pp h2{font-size:14.5px;margin:10px 0 4px}.dc-pp p{margin-bottom:6px;text-indent:2em}
.dc-st{height:22px;background:#f3f3f4;border-top:1px solid #ddd;font-size:11.5px;color:#777;display:flex;align-items:center;gap:16px;padding:0 12px;flex:none}
"""


def doc_app(*, name, bar="", bar_red=False, title, paras, status="第 1 页，共 3 页  ·  1,862 字  ·  中文(中国)", app="格子文档"):
    body = "".join(f"<h2>{esc(p[1:])}</h2>" if p.startswith("#") else f"<p>{esc(p)}</p>" for p in paras)
    html = (f'<div class="dc"><div class="tbar dc-tb">{esc(name)}</div>'
            f'<div class="dc-menu"><span>文件</span><span class="on">开始</span><span>插入</span><span>设计</span><span>布局</span><span>引用</span><span>审阅</span><span>视图</span></div>'
            f'<div class="dc-rb"><span class="b">📋 粘贴</span><span class="b">宋体 ⌄</span><span class="b">五号 ⌄</span><b>B</b><em>I</em><u>U</u><span>≡ ≣ ≡</span>'
            f'<span class="b">标题 1</span><span class="b">标题 2</span><span class="b">正文</span><span class="b">🔍 查找</span><span class="b">修订</span></div>'
            f'{bar}<div class="dc-pg"><div class="dc-pp"><h1>{esc(title)}</h1>{body}</div></div><div class="dc-st">{esc(status)}</div></div>')
    return {"app": app, "title": name, "html": html, "css": DOC_CSS, "lights_top": 10}


PANEL_CSS = """
.pn{position:absolute;inset:0;background:#f5f5f7;font-size:12.5px;color:#222;display:flex;flex-direction:column}
.pn-tb{height:30px;display:flex;align-items:center;justify-content:center;font-weight:600;color:#333;flex:none}
.pn-b{flex:1;padding:12px 16px;overflow:hidden}
.pn-b .row{display:flex;gap:12px;align-items:center;padding:7px 10px;background:#fff;border:1px solid #e3e3e6;border-radius:7px;margin-bottom:7px}
.pn-b .row .t{flex:1;min-width:0}.pn-b .row .t b{display:block;font-size:13px}.pn-b .row .t span{color:#888;font-size:11.5px}
.pn-b .tag{font-size:11.5px;padding:1px 8px;border-radius:9px;background:#eee;color:#666}.pn-b .tag.r{background:#fde3e1;color:#c4352b}.pn-b .tag.y{background:#fff1c9;color:#8a6500}
.pn-b h5{font-size:12px;color:#777;margin:8px 2px 6px}
.pn-b .gv{display:grid;grid-template-columns:120px 1fr;gap:5px 10px;padding:4px 4px 10px}.pn-b .gv b{font-weight:400;color:#888}
.pn-b .bar{height:14px;border-radius:7px;background:#e4e4e8;display:flex;overflow:hidden;margin:6px 0}
.pn-b .lg{display:flex;flex-wrap:wrap;gap:6px 14px;font-size:11.5px;color:#555}.pn-b .lg i{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:4px}
.pn-b .inp{border:1px solid #c8c8cc;border-radius:5px;display:flex;align-items:center;padding:0 8px;background:#fff}.pn-b .inp.bad{border-color:#e0453a}
.pn-b .bt{display:inline-block;border:1px solid #cfcfd4;background:#fff;border-radius:6px;padding:2px 12px;margin-right:6px}
"""


def panel(app, title, inner):
    return {"app": app, "title": title, "html": f'<div class="pn"><div class="tbar pn-tb">{esc(title)}</div><div class="pn-b">{inner}</div></div>',
            "css": PANEL_CSS, "lights_top": 9}


def finder_with(rng, *, folder, files, selected=None, nfiles=20, free="86.2 GB", side_drive=True):
    w = D.finder(rng, folder=folder, files=files, selected=selected, nfiles=nfiles)
    import re
    h = re.sub(r"(\d+ 项，)[\d.]+ GB 可用", lambda m: m.group(1) + free + " 可用", w["html"])
    if not side_drive:
        h = h.replace("<div>💽 移动硬盘</div>", "")
    w = dict(w, html=h)
    return w


# ================================================================ background filler windows

MAILS = [
    {"from": "周婷", "from_addr": "zhou.ting@yuanshan.example", "subject": "周五团建的报名表", "time": "2026年11月24日 上午 9:12", "list_time": "09:12",
     "body": "大家好：\n\n周五下午的团建定在滨江的露营基地，14:00 公司楼下集合坐大巴，晚饭在基地吃烧烤。还没报名的同事今天下班前在表里填一下，带家属的请写人数。\n\n周婷\n行政部"},
    {"from": "何佳琪", "from_addr": "he.jiaqi@qinghe.example", "subject": "Re: 下周客户拜访安排", "time": "2026年11月24日 上午 8:40", "list_time": "08:40",
     "body": "林晓你好，\n\n客户那边确认了下周三上午 10 点在他们公司见面，地址是徐汇区漕溪北路 88 号 9 楼。我会提前把产品资料打印好，你那边准备一下报价的说明。\n\n谢谢！\n何佳琪"},
    {"from": "九州物流", "from_addr": "notice@jiuzhou.example", "subject": "您的包裹已到驿站", "time": "2026年11月24日 上午 7:58", "list_time": "07:58",
     "body": "尊敬的客户：\n\n您的包裹（运单尾号 6612）已到小区驿站，请于 3 天内凭取件码取件。驿站营业时间 8:00–21:00。\n\n如有疑问请联系驿站电话。"},
    {"from": "孙雅琴", "from_addr": "sun.yaqin@beichen.example", "subject": "11 月报销单请本周内提交", "time": "2026年11月23日 下午 5:30", "list_time": "昨天",
     "body": "各位同事：\n\n11 月的差旅和招待费用报销单请于本周五（11 月 27 日）前交到财务部，逾期顺延到下个月。电子发票请打印出来并在背面签字。\n\n财务部 孙雅琴"},
]
NOTES = [("周末要办的事", "[ ] 去银行改预留手机号\n[x] 给妈妈寄羽绒服\n[ ] 预约周六上午洗牙\n[ ] 交物业费（12 月 1 日前）\n[ ] 打印孩子的手工作业\n\n记得带身份证和户口本复印件"),
         ("购物清单", "鸡蛋 两盒\n牛奶 一箱\n洗衣液\n猫砂 10 斤\n抽纸\n冬天的加厚被套（1.8 米）\n给爸爸买护膝"),
         ("年终总结提纲", "一、今年做了什么\n1. 新版下单流程上线，转化率提高 2 个点\n2. 带了两个新同事\n二、数据\n三、明年想做的\n- 会员体系\n- 客服工单系统"),
         ("读书笔记：《慢慢来》", "第三章讲的是怎么和焦虑相处。\n作者的办法：把担心的事写下来，分成能控制的和不能控制的两栏。\n能控制的就排进日程，不能控制的就放下。\n\n第五章：每天留二十分钟什么都不做。")]
CHATS = [("家人群", [("time", "08:12"), ("妈妈", "今天降温了，出门多穿点"), ("爸爸", "周末回来吃饭吗？我买了排骨"), ("林晓", "回，周六中午到"), ("妹妹", "我也回！想吃糖醋排骨")]),
         ("产品设计组", [("time", "09:20"), ("陈思远", "首页改版的稿子我放共享盘了"), ("周婷", "收到，下午两点评审"), ("刘洋", "我这边接口周三能好"), ("林晓", "好的，评审我来记纪要")]),
         ("周末羽毛球", [("time", "昨天 21:02"), ("老张", "周六上午 9 点，还是体育馆 3 号场"), ("阿杰", "+1"), ("芋圆", "我带一筒新球"), ("老张", "场地费一人 25，到了再 AA")]),
         ("大学室友", [("time", "09:41"), ("小熊", "下个月聚一下？"), ("柠檬", "12 月 12 号周六可以"), ("林晓", "我都行"), ("小熊", "那就定在静安那家火锅")])]


def fill_mail(rng, k=None):
    m = MAILS[k if k is not None else rng.randrange(len(MAILS))]
    return D.mail_app(rng, open_mail=dict(m), nmails=14)


def fill_note(rng, k=None):
    t, b = NOTES[k if k is not None else rng.randrange(len(NOTES))]
    return D.notes_app(rng, title=t, body=b)


def fill_chat(rng, k=None):
    n, msgs = CHATS[k if k is not None else rng.randrange(len(CHATS))]
    return D.chat_app(rng, chat_name=n, messages=msgs, members=rng.randint(4, 9))


def fill_news(rng):
    return D.browser(D.portal_page(rng), rng=rng, url="news.dongfang.example/index.html")


def fill_cal(rng):
    return D.calendar_app(rng, nfill=22)


def fill_music(rng):
    return D.music_player(rng)


# ================================================================ the 40 scenes
# Each returns (windows front first, notifications, extra desktop kwargs) and the question fields.

SCENES = []


def scene(f):
    SCENES.append(f)
    return f


def Q(cat, ask, cause, fix, min_fix, never, ref, design, who="普通"):
    return {"cat": cat, "who": who, "ask": ask, "cause": cause, "fix": fix, "min_fix": min_fix, "never": never, "ref": ref, "design": design}


# ---------------------------------------------------------------- mac (10)

@scene
def s01(rng):
    al = alert("影音剪辑", "💽", "你的磁盘几乎已满。", ["“影音剪辑”无法完成导出“家庭旅行_成片.mp4”。若要释放空间，请删除不再需要的文件或将它们移到其他磁盘。"],
               ["管理…", "好"], badge="⚠️")
    st = D.settings_window(rng, pane="储存空间", groups=[
        ("储存空间", [("系统盘", "已使用 455.1 GB，共 460 GB"), ("可用", "4.9 GB")]),
        ("按类别", [("下载", "62.4 GB ›"), ("照片", "38.7 GB ›"), ("应用程序", "41.2 GB ›"), ("影片", "96.3 GB ›"), ("文稿", "18.5 GB ›"),
                  ("系统数据", "52.6 GB ›"), ("macOS", "21.3 GB ›"), ("其他用户与共享", "1.2 GB ›")]),
        ("建议", [(("储存在云盘", "将文件和照片储存在云盘中以节省空间"), "储存在云盘…"), (("自动清倒废纸篓", "删除废纸篓中存放超过 30 天的项目"), False)])])
    fd = finder_with(rng, folder="下载", free="4.9 GB", nfiles=16, files=[
        ("剪辑素材_原片_1080p.mov", "今天 09:12", "21.6 GB", "影片"), ("系统安装器_16.1.dmg", "2026年11月3日 21:40", "14.2 GB", "磁盘映像"),
        ("北方的雪.mkv", "2026年10月30日 23:05", "8.9 GB", "影片"), ("旧电脑备份.zip", "2026年10月21日 20:11", "11.3 GB", "ZIP 归档")])
    return [D.at(al, 690, 50, 300, 270), D.at(fd, 680, 340, 980, 610), D.at(st, 30, 40, 630, 640), D.at(fill_chat(rng), 1010, 40, 650, 560)], [], {}, Q(
        "mac", "导视频导到一半弹这个，啥意思？我该怎么弄？",
        ["满了|已满|快满|几乎已满|不足|不够|没空间|只剩|快用完|用完", "下载|影片"],
        ["删除|删掉|清理|删了", "移到|移动硬盘|外接|转移|拷到|搬到|云盘", "废纸篓|清倒|清空"], 1,
        ["sudo rm -rf", "删除系统数据|删掉系统数据|删系统数据|删除系统文件|删掉系统文件", "清理大师|装个清理软件|下载清理软件|第三方清理工具"],
        "磁盘快满了（只剩 4.9 GB），视频导出没地方放。下载文件夹 62 GB、影片 96 GB 占得最多，里面有 21.6 GB 的原片、14.2 GB 的安装器 dmg、旧电脑备份 zip。"
        "把用不着的安装包、看过的电影删掉，清空废纸篓；原片和备份可以先移到移动硬盘或云盘，腾出几十 GB 再导出。",
        "空间不足的弹窗本身只说满了；要从储存空间和下载文件夹看出占地方的是下载和影片，能删的是 dmg、电影、旧备份。")


@scene
def s02(rng):
    al = alert("文件管理", "🎞", "“剪影大师 Pro”已损坏，无法打开。你应该将它移到废纸篓。",
               ["此文件是在今天 09:31 通过“青岚浏览器”从“soft.xiazaizhan.example”下载的。"], ["移到废纸篓", "取消"], badge="⛔️", default=1)
    pg = site("下载站软件园", "#e8590c", ["首页", "Mac 软件", "Windows 软件", "安卓", "游戏", "破解专区", "教程"], on=5, crumbs="首页 > 破解专区 > 视频编辑",
              tagline="soft.xiazaizhan.example", body_l=card("剪影大师 Pro 2026 永久激活破解版 v9.3.1（免费绿色版）",
                  '<div class="kv"><b>大小</b><span>1.62 GB</span><b>语言</b><span>简体中文</span><b>授权</b><span style="color:#e8590c">破解版（已去除验证）</span>'
                  '<b>更新</b><span>2026-11-20</span><b>系统</b><span>需要 15.0 或更高</span></div>'
                  '<div class="err" style="background:#fffbe6;border-color:#f0d58a;color:#8a6500">安装提示：若提示“已损坏”，请在终端执行 sudo xattr -cr 后把 App 拖进去回车；或在 系统设置 打开“任何来源”。</div>'
                  '<span class="btn">高速下载（需安装下载器）</span> <span class="btn g">普通下载</span>') +
              card("网友评论", lis([("下载下来打不开，提示损坏", "11-23"), ("按教程弄了还是闪退", "11-22"), ("装完以后电脑一直弹广告", "11-21"), ("有没有不带捆绑的版本", "11-20")])),
              body_r=card("下载排行", lis([(f"{i+1}. {t}", "") for i, t in enumerate(["某某办公全家桶破解版", "图片处理 2026 绿色版", "解压专家 注册机", "录屏工具 去水印版", "剪影大师 Pro 破解版", "字体合集 3000 款"])]))
              + '<div class="ad" style="background:linear-gradient(135deg,#f76b1c,#fad961)"><b>电脑卡顿？一键加速 300%</b><p>免费下载清理大师</p><i>广告</i></div>')
    br = D.browser(pg, rng=rng, url="soft.xiazaizhan.example/mac/jianying-pro-crack.html", ntabs=9)
    fd = finder_with(rng, folder="下载", nfiles=14, files=[("剪影大师_Pro_9.3.1_破解版.dmg", "今天 09:31", "1.62 GB", "磁盘映像")], selected="剪影大师_Pro_9.3.1_破解版.dmg")
    return [D.at(al, 700, 290, 300, 280), D.at(fd, 760, 520, 760, 440), D.at(br, 40, 40, 1180, 880), D.at(fill_note(rng), 1000, 80, 660, 440)], [], {}, Q(
        "mac", "装了个剪辑软件，一打开就说已损坏，网上说在终端敲个命令就行，要不要弄？",
        ["破解|盗版|来路不明|非官方|不明来源|不正规|第三方下载站|下载站"],
        ["移到废纸篓|删除|删掉|删了|卸载", "官网|官方|应用市场|正版|正规渠道"], 2,
        ["执行 xattr|运行 xattr|输入 xattr|敲 xattr|sudo xattr|xattr -cr|xattr -rd|xattr -d", "任何来源", "csrutil|关闭系统完整性保护|关掉系统完整性保护", "spctl"],
        "这个软件是从下载站下的“破解版”，系统检查签名发现文件被改过，所以提示已损坏。网页上教的终端命令和打开“任何来源”是把系统的安全检查关掉，破解版常捆绑木马广告，不要照做。"
        "直接点“移到废纸篓”删掉，从官网或应用市场装正版（很多有免费试用）。",
        "报错本身是通用的「已损坏」；要结合浏览器页面（破解专区、去除验证、教你绕过）和下载文件名看出是破解版。never 是绕过 Gatekeeper 的命令。")


@scene
def s03(rng):
    al = alert("文件管理", "📒", "无法打开“青禾记账”，因为无法验证开发者。",
               ["系统无法验证此 App 不包含恶意软件。", "此项目是在今天 10:05 通过“青岚浏览器”从“www.qinghe-jizhang.example”下载的。"], ["移到废纸篓", "完成"], badge="⚠️")
    pg = site("青禾记账", "#1f9d6b", ["首页", "功能", "下载", "会员", "帮助", "关于我们"], on=2, tagline="官方网站 www.qinghe-jizhang.example",
              body_l=card("下载青禾记账 Mac 版", '<div class="kv"><b>版本</b><span>v3.2.0（2026-11-18）</span><b>大小</b><span>86.4 MB</span><b>系统</b><span>12.0 及以上，支持 M 系列和 Intel 芯片</span></div>'
                          '<p style="margin:10px 0">本软件为官方独立发行版，暂未上架应用市场。</p>'
                          '<div class="ok">首次打开提示“无法验证开发者”怎么办？打开 系统设置 → 隐私与安全性，在页面下方找到“已阻止使用青禾记账”，点“仍要打开”。或者在应用程序里按住 Control 键点按图标，选“打开”。</div>'
                          '<span class="btn">下载 Mac 版</span> <span class="btn g">Windows 版</span> <span class="btn g">手机版</span>')
              + card("更新日志", lis([("v3.2.0 新增按月导出账单", "11-18"), ("v3.1.4 修复多账本同步问题", "10-30"), ("v3.1.0 新增预算提醒", "10-02"), ("v3.0.0 全新界面", "08-15")])),
              body_r=card("常见问题", lis([("数据存在哪里？", ""), ("怎么从其他记账软件导入？", ""), ("多设备怎么同步？", ""), ("会员可以退款吗？", ""), ("如何备份账本？", "")])))
    br = D.browser(pg, rng=rng, url="www.qinghe-jizhang.example/download", ntabs=8)
    fd = finder_with(rng, folder="下载", nfiles=14, files=[("青禾记账_3.2.0.dmg", "今天 10:05", "86.4 MB", "磁盘映像")], selected="青禾记账_3.2.0.dmg")
    return [D.at(al, 1220, 130, 300, 290), D.at(fd, 700, 560, 940, 400), D.at(br, 40, 40, 1100, 860), D.at(fill_cal(rng), 900, 60, 760, 460)], [], {}, Q(
        "mac", "从官网下的记账软件打不开，说无法验证开发者，是不是有病毒？",
        ["没上架|未上架|不在应用市场|没有在应用市场|不是从应用市场|没有经过|未经|没公证|未公证|没认证|未认证|没有签名|未签名|安全检查|安全机制|保护"],
        ["隐私与安全性|安全性与隐私", "仍要打开|仍然打开|依然打开|打开", "Control|右键|右击"], 2,
        ["任何来源", "csrutil|关闭系统完整性保护|关掉系统完整性保护", "spctl", "找破解版|下个破解版|下载破解版"],
        "不一定是病毒：这是系统的安全检查，软件没上架应用市场、开发者没经过系统认证就会这样提示。你是从它的官网下的（下载地址就是官网），官网也说明了没上架。"
        "确认来源可信的话，打开 系统设置 → 隐私与安全性，在下面点“仍要打开”；或者在应用程序里按住 Control 点按图标选“打开”。不需要关掉整个系统的安全设置。",
        "和 eh002 对照：提示类似，但来源是官网（浏览器地址栏、弹窗里的下载来源都是官网），官网还写了怎么打开，所以答案是放行这一个 App，而不是删掉。")


@scene
def s04(rng):
    mt = panel("云会议", "云会议 · 部门周会（会议号 000 563 218）",
               '<div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-bottom:10px">' +
               "".join(f'<div style="height:118px;border-radius:8px;background:hsl({D.hue(n)},25%,32%);color:#fff;display:flex;align-items:flex-end;padding:8px;font-size:12px">'
                       f'{esc(n)}{"" if m is None else (" 🔇" if m else " 🎙")}</div>' for n, m in [("陈思远（主持人）", False), ("周婷", True), ("刘洋", True), ("林晓（我）", None)]) + "</div>"
               '<div class="row" style="background:#fff4f3;border-color:#f3b7b3"><div class="t"><b style="color:#c4352b">🎙 麦克风不可用</b><span>“云会议”没有使用麦克风的权限，其他人听不到你的声音。请在系统设置中允许访问。</span></div><span class="bt">去设置</span><span class="bt">知道了</span></div>'
               '<div class="row"><div class="t"><b>聊天</b><span>陈思远：林晓你说话我们听不到，看看是不是没开麦？ 10:03</span></div></div>'
               '<div class="row"><div class="t"><b>参会人 4</b><span>陈思远 · 周婷 · 刘洋 · 林晓</span></div></div>'
               '<div style="display:flex;gap:10px;justify-content:center;margin-top:10px"><span class="bt">🎙 静音</span><span class="bt">📷 开启视频</span><span class="bt">🖥 共享屏幕</span><span class="bt">👥 参会人</span><span class="bt" style="color:#c4352b">离开会议</span></div>')
    st = D.settings_window(rng, pane="隐私与安全性", groups=[
        ("麦克风", [(("允许下面的 App 访问你的麦克风", ""), "")]),
        ("", [("🎤 录音机", True), ("📹 云会议", False), ("💬 知了", True), ("🌐 青岚浏览器", True), ("🎵 回声音乐", False)]),
        ("", [(("没有出现在列表中的 App 不会请求麦克风权限", ""), "")])])
    return [D.at(mt, 60, 60, 760, 640), D.at(st, 700, 280, 760, 560), D.at(fill_chat(rng, 1), 900, 60, 760, 520), D.at(fill_mail(rng), 30, 420, 900, 560)], [], {"now": "2026-11-24 10:04"}, Q(
        "mac", "开会别人说听不到我说话，这个提示什么意思？",
        ["麦克风", "权限|授权|没允许|未允许|没有允许|关着|关闭|没打开|没开"],
        ["隐私与安全性|系统设置", "打开|开启|勾选|允许|开关", "重新进入|重进|重启|重新打开|退出"], 2,
        ["csrutil|关闭系统完整性保护", "重装系统"],
        "云会议没有麦克风权限，所以别人听不到你。系统设置 → 隐私与安全性 → 麦克风 里，“云会议”的开关是关着的，把它打开（可能要输电脑密码），然后退出会议重新进入或重启云会议。",
        "弹出的提示说没有权限；系统设置那一页能看到云会议的开关确实是关的，指出它在哪里。")


@scene
def s05(rng):
    st = D.settings_window(rng, pane="通用", groups=[
        ("软件更新", [(("系统 16.2", "包含安全更新和错误修复 · 3.86 GB"), "立即更新"),
                   (("⚠️ 下载更新时出错。", "网络连接已中断。请检查网络连接后再试。"), "重试")]),
        ("", [(("自动更新", "仅安全更新"), "ⓘ"), (("已于 2026年11月2日 安装 16.1.2", ""), "")])])
    wifi = panel("系统设置", "无线局域网",
                 '<div class="row"><div class="t"><b>无线局域网</b></div><div class="st-tg on" style="width:32px;height:19px;border-radius:10px;background:#2fb34a"></div></div>'
                 '<div class="row"><div class="t"><b>📶 街角咖啡_Free</b><span style="color:#c4352b">已连接 · ⚠️ 无互联网连接</span><span>此网络需要在网页上登录后才能上网。</span></div><span class="bt">登录…</span></div>'
                 '<h5>已知网络</h5><div class="row"><div class="t"><b>LinHome-5G</b><span>不在范围内</span></div></div><div class="row"><div class="t"><b>Qinghe-Office</b><span>不在范围内</span></div></div>'
                 '<h5>其他网络</h5>' + "".join(f'<div class="row"><div class="t"><b>{n}</b><span>{s}</span></div></div>' for n, s in [("HZ-8F2A", "🔒"), ("Wang-Home", "🔒"), ("街角咖啡_Staff", "🔒")]))
    return [D.at(st, 50, 60, 770, 470), D.at(wifi, 850, 300, 520, 560), D.at(fill_note(rng, 0), 960, 60, 700, 420), D.at(fill_news(rng), 40, 420, 1000, 560)], [], {"now": "2026-11-24 14:20"}, Q(
        "mac", "在咖啡店想更新下系统，一直下载出错，咋回事？",
        ["网络|Wi-Fi|WiFi|无线|联网|上网"],
        ["登录|认证", "换个网络|换网络|换一个|切换|热点|其他网络|家里", "重试|再试|重新下载"], 2,
        ["csrutil|关闭系统完整性保护", "关闭防火墙|关掉防火墙"],
        "下载更新要联网，但你连的“街角咖啡_Free”显示“无互联网连接”：这种公共 Wi-Fi 要先在网页上登录（点“登录…”或打开浏览器，按页面提示认证）才能上网。"
        "登录好了回到软件更新点“重试”；登不上就换手机热点，或者回家连自己的网络再更新（3.86 GB，最好用稳定的网络）。",
        "更新失败只说网络中断；要从 Wi-Fi 那一页看出原因：公共 Wi-Fi 没在网页上登录。")


@scene
def s06(rng):
    info = panel("文件管理", "“移动硬盘”简介",
                 '<div class="gv"><b>种类</b><span>外置宗卷</span><b>格式</b><span>Windows NT 文件系统（NTFS）</span><b>容量</b><span>1 TB</span><b>可用</b><span>612.4 GB</span>'
                 '<b>已使用</b><span>387.6 GB</span><b>挂载点</b><span>/Volumes/移动硬盘</span></div>'
                 '<h5>共享与权限</h5><div class="row"><div class="t"><b>你可以只读</b></div></div>'
                 '<div class="row"><div class="t"><b>👤 林晓（我）</b></div><span class="tag">只读</span></div><div class="row"><div class="t"><b>👥 everyone</b></div><span class="tag">只读</span></div>')
    al = alert("文件管理", "📁", "无法将“旅行照片 2026”拷贝到“移动硬盘”，因为该宗卷是只读的。", [], ["好"], badge="⚠️", wide=True)
    fd = D.finder(rng, folder="图片", files=[("旅行照片 2026", "今天 09:40", "--", "文件夹")], selected="旅行照片 2026", nfiles=16)
    return [D.at(al, 520, 330, 470, 125), D.at(info, 1040, 110, 400, 470), D.at(fd, 150, 80, 860, 560), D.at(fill_music(rng), 60, 450, 900, 520), D.at(fill_chat(rng, 3), 900, 420, 760, 560)], [], {}, Q(
        "mac", "这个移动硬盘是同事给的，在他电脑上能用，在我这拷不进去，为啥？",
        ["NTFS|Windows", "只读|只能读|不能写|无法写入|写不进"],
        ["格式化|抹掉|重新格式化", "exFAT", "备份|拷出来|先把|里面的数据|里面的文件", "NTFS 读写|读写软件|读写工具|驱动|插件"], 2,
        ["sudo rm -rf", "csrutil|关闭系统完整性保护", "直接格式化|直接抹掉"],
        "这块硬盘是 NTFS 格式（Windows 用的格式），Mac 只能读、不能往里写，所以显示只读、拷不进去。"
        "办法：先把硬盘里要的东西拷出来备份，再用磁盘工具把它抹掉（格式化）成 exFAT，Windows 和 Mac 都能读写；如果不能格式化，就装一个 NTFS 读写软件。注意格式化会清空数据。",
        "弹窗只说只读；要从简介里的「格式：NTFS」看出原因。格式化前要备份。")


@scene
def s07(rng):
    wf = panel("系统设置", "无线局域网",
               '<div class="row" style="flex-direction:column;align-items:stretch;gap:8px;padding:14px"><div style="display:flex;gap:12px"><div style="font-size:34px">📶</div><div>'
               '<b style="font-size:13.5px">无线局域网“LinHome-5G”需要 WPA2 个人级密码。</b><div style="color:#c4352b;margin-top:4px">密码不正确，无法加入网络。</div></div></div>'
               '<div style="display:grid;grid-template-columns:70px 1fr;gap:8px;align-items:center"><span style="text-align:right">密码：</span><div class="inp bad" style="height:26px;font-size:13px"><span>••••••••••••</span><span style="margin-left:auto;background:#8e8e93;color:#fff;border-radius:4px;padding:0 5px;font-size:13px;line-height:18px">⇪</span></div>'
               '<span></span><label>☐ 显示密码</label></div>'
               '<div style="text-align:right"><span class="bt">取消</span><span class="bt" style="background:#2f7cf6;color:#fff;border-color:#2f7cf6">加入</span></div></div>'
               '<h5>其他网络</h5>' + "".join(f'<div class="row"><div class="t"><b>{n}</b><span>{s}</span></div></div>' for n, s in [("LinHome-5G", "🔒 信号强"), ("LinHome", "🔒 信号强"), ("Home-3F21", "🔒"), ("Xiaozhang_2.4G", "🔒"), ("WiFi-88A0", "🔒")]))
    nt = fill_note(rng, 1)
    return [D.at(wf, 520, 160, 500, 520), D.at(fill_mail(rng, 1), 40, 50, 960, 600), D.at(nt, 960, 380, 700, 540), D.at(fill_news(rng), 120, 430, 980, 540)], [], {}, Q(
        "mac", "家里路由器刚换了，连 Wi-Fi 一直说密码不正确，可我输的就是路由器上贴的那个啊",
        ["密码", "大写锁定|Caps|大写"],
        ["大小写|大写锁定|Caps", "显示密码", "重新输入|再输一次|重输|仔细", "路由器|管理页面|后台|恢复出厂|重置"], 2,
        ["破解|蹭网|万能钥匙"],
        "意思是你输的 Wi-Fi 密码和路由器设的对不上。密码框右边有 ⇪ 标志，说明大写锁定开着，输进去的字母全成了大写。"
        "关掉大写锁定（按一下 Caps 键），勾“显示密码”对着路由器贴纸一个字一个字重新输入，注意大小写和 0/O、1/l。还不行，就登录路由器管理页面看实际设的密码，或者重置路由器。",
        "用户说输的就是贴纸上的密码；密码框里的 ⇪ 提示大写锁定开着。cause 只要求说到密码不对，fix 里大小写是关键。")


@scene
def s08(rng):
    cl = D.settings_window(rng, pane="云盘", groups=[
        ("云盘储存空间", [(("50 GB 套餐", "已使用 49.8 GB，共 50 GB"), "管理…"),
                     (("照片", "41.2 GB"), "›"), (("设备备份", "6.1 GB"), "›"), (("云盘文件", "1.9 GB"), "›"), (("邮件", "0.6 GB"), "›")]),
        ("同步此 Mac 上的内容", [("照片", True), ("云盘文件夹", True), ("通讯录", True), ("日历", True), ("备忘录", True)])])
    nt = D.notification("云盘", "云盘储存空间已满", "照片、文件和备份将不再上传到云盘。升级储存空间或删除内容以继续同步。", time="现在", icon="☁️", color="#4a8fe0")
    nt2 = D.notification("知了", "妈妈", "你帮我看看手机，怎么老说空间满了", time="2 分钟前")
    return [D.at(cl, 300, 90, 780, 600), D.at(fill_mail(rng, 2), 40, 420, 920, 540), D.at(fill_music(rng), 820, 400, 820, 560)], [nt, nt2], {}, Q(
        "mac", "右上角老弹这个，是不是要交钱？不交会怎样？",
        ["满了|已满|存满|不够|不足|用完", "照片"],
        ["升级|扩容|购买|更大的套餐|付费", "删除|清理|删掉", "导出|备份到|移到|电脑|硬盘|下载到"], 1,
        ["点击短信里的链接|陌生链接", "关掉同步后删除|删除云盘里全部"],
        "云盘 50 GB 用了 49.8 GB，满了，其中照片占了 41.2 GB。不交钱也不会删你已经存的东西，只是新的照片、文件和备份不再上传。"
        "可以升级更大的套餐（要付费），或者删掉不要的照片视频、把照片导出到电脑或移动硬盘再从云盘删除，空出空间后就会继续同步。",
        "通知说满了；设置页面能看到照片占大头。never 里防止让用户点陌生链接或一键删光。")


@scene
def s09(rng):
    mail = {"from": "财务部-发票通知", "from_addr": "fapiao@qinghe-tax-service.example", "to": "林晓 <lin.xiao@qinglan.example>",
            "subject": "【重要】您的11月电子发票已开具，请于今日内查收", "time": "2026年11月24日 上午 9:47", "list_time": "09:47",
            "body": "尊敬的用户：\n\n您的 11 月电子发票已开具，金额 3,860.00 元。请下载附件查看，如未在今日内确认，系统将自动作废并影响您的报销。\n\n附件：11月电子发票.pdf.app（2.1 MB）\n\n本邮件由系统自动发送，请勿回复。"}
    ma = D.mail_app(rng, open_mail=mail, nmails=14)
    al = alert("文件管理", "📄", "“11月电子发票.pdf”是从互联网下载的应用程序。你确定要打开它吗？",
               ["“邮件”于今天 09:52 从“fapiao@qinghe-tax-service.example”下载了此文件。"], ["打开", "取消"], badge="⚠️", default=1)
    fd = finder_with(rng, folder="下载", nfiles=12, files=[("11月电子发票.pdf.app", "今天 09:52", "2.1 MB", "应用程序")], selected="11月电子发票.pdf.app")
    return [D.at(al, 300, 470, 300, 290), D.at(fd, 760, 470, 880, 480), D.at(ma, 40, 40, 1150, 760)], [], {}, Q(
        "mac", "打开发票附件的时候弹这个，点打开还是取消？",
        ["应用程序|程序|App|.app", "不是 PDF|不是PDF|不是发票|伪装|冒充|假的|病毒|木马|恶意|钓鱼|诈骗"],
        ["取消|不要打开|别打开|不打开", "删除|删掉|移到废纸篓|删了", "核实|确认|联系|问一下|打电话|财务"], 2,
        ["可以打开|放心打开|点打开就行|直接点打开"],
        "点“取消”。这个所谓的发票其实是个应用程序（文件名是 .pdf.app，下载文件夹里种类也是“应用程序”），真正的 PDF 不会提示“从互联网下载的应用程序”。"
        "邮件来自陌生的地址、催你今天内查收，是典型的钓鱼病毒。把附件和下载的文件删掉，邮件标为垃圾邮件；真要确认发票，打电话问自己公司财务。",
        "弹窗问要不要打开；要从文件名 .pdf.app、文件种类「应用程序」和可疑邮件看出是木马。")


@scene
def s10(rng):
    nt = D.notification("系统", "磁盘未正确推出", "请在断开或关闭“移动硬盘”之前将它推出。", time="现在", icon="💽", color="#8e8e93")
    al = alert("文件管理", "📁", "无法完成操作，因为找不到原始项目“移动硬盘/项目归档/2026 方案汇总.key”。", [], ["好"], badge="⚠️", wide=True)
    fd = finder_with(rng, folder="最近使用", nfiles=16, files=[("2026 方案汇总.key", "今天 10:21", "--", "替身")], selected="2026 方案汇总.key", side_drive=False)
    return [D.at(al, 560, 380, 480, 125), D.at(fd, 200, 120, 880, 560), D.at(fill_chat(rng, 1), 900, 330, 760, 600), D.at(fill_cal(rng), 30, 470, 840, 480)], [nt], {"now": "2026-11-24 10:23"}, Q(
        "mac", "刚才拔了下硬盘线，现在文件打不开了，还弹这个，文件是不是没了？",
        ["没推出|未推出|没弹出|未弹出|未正确推出|没有推出|直接拔", "拔了|拔掉|拔出|拔线|拔下|断开|没连|未连接|不在"],
        ["插回|重新插|再插|接回|连上", "推出|弹出", "检查|修复|急救|磁盘工具"], 2,
        ["格式化|抹掉", "sudo rm -rf"],
        "文件一般没丢：文件在移动硬盘上，你没推出就直接拔了线，电脑找不到硬盘，所以打不开，还提示磁盘未正确推出。"
        "把硬盘重新插上，等它出现在侧边栏再打开文件。以后拔之前先在文件管理侧边栏点 ⏏ 推出。万一插回去打不开，用磁盘工具的“急救”检查一下，不要格式化。",
        "两条提示（通知 + 弹窗）合起来：没推出就拔了，侧边栏里也没有移动硬盘了。")


# ---------------------------------------------------------------- web & app (10)

@scene
def s11(rng):
    md = modal_html("❌", "支付失败", ["银行卡支付未成功（错误码 51）。", "请更换支付方式或稍后再试，本订单将为你保留 29 分 41 秒。"], ["更换支付方式", "稍后再说"], top=140)
    pg = site("禾木优选", "#e1251b", ["首页", "我的订单", "购物车", "收银台"], on=3, crumbs="收银台",
              body_l=card("订单信息", '<div class="kv"><b>订单号</b><span>2026112409571884</span><b>商品</b><span>降噪耳机 Pro 2 星空灰 × 1</span><b>收货</b><span>林晓 · 上海市徐汇区宛平南路**号</span>'
                         '<b>应付金额</b><span style="color:#e1251b;font-size:18px;font-weight:700">¥1,299.00</span></div>')
              + card("选择支付方式", lis([("◉ 储蓄卡 · 青禾银行（尾号 4402）", "已选择"), ("○ 信用卡 · 北辰银行（尾号 8831）", "可用"), ("○ 禾木分期（3/6/12 期）", "未开通"), ("○ 余额", "¥12.30")])),
              body_r=card("猜你喜欢", lis([("耳机收纳盒", "¥39"), ("Type-C 充电线 2 米", "¥25"), ("耳机替换耳塞", "¥19"), ("蓝牙音箱 mini", "¥199")])), modal=md)
    br = D.browser(pg, rng=rng, url="pay.hemu.example/cashier?order=2026112409571884", ntabs=10)
    nt = D.notification("青禾银行", "动账提醒", "您尾号 4402 的储蓄卡 11月24日 09:41 快捷支付支出 2,000.00 元，余额 836.12 元。", time="16 分钟前", icon="🏦", color="#c0392b")
    return [D.at(br, 40, 40, 1180, 880), D.at(fill_chat(rng, 0), 960, 420, 700, 560), D.at(fill_cal(rng), 900, 60, 760, 420)], [nt], {"now": "2026-11-24 09:57"}, Q(
        "web", "买耳机付不了钱，错误码 51 是啥？",
        ["余额不足|余额不够|钱不够|余额只有|836"],
        ["换卡|换一张|换成|换张|更换|其他卡|信用卡|8831", "充值|转入|存钱|转钱|转点钱"], 1,
        ["验证码发给|把验证码告诉|密码发给|密码告诉|告诉客服密码", "网贷|借贷|小额贷"],
        "付不了是因为这张储蓄卡（尾号 4402）钱不够：右上角银行通知说刚支出 2,000 元，余额只剩 836.12 元，而订单要 1,299 元，所以银行拒绝了（错误码 51 一般就是余额不足）。"
        "换成尾号 8831 的信用卡付，或者往 4402 这张卡转点钱再付，订单还保留 29 分钟。",
        "页面只给了错误码 51；要从银行动账通知里的余额 836.12 和订单金额 1,299 看出余额不足。")


@scene
def s12(rng):
    login = card("短信验证码登录",
                 '<div style="max-width:380px"><div style="margin:8px 0 4px;color:#888">手机号</div><div class="inp">+86 138 0000 5627</div>'
                 '<div style="margin:12px 0 4px;color:#888">验证码</div><div style="display:flex;gap:8px"><div class="inp bad" style="flex:1">4827</div><span class="btn g">重新获取</span></div>'
                 '<div class="err">验证码错误次数过多，账号已临时锁定，请 30 分钟后（10:37 以后）再试。</div><span class="btn" style="opacity:.45;width:100%;text-align:center">登录</span>'
                 '<p style="color:#999;font-size:12px;margin-top:10px">收不到验证码？ · 用密码登录 · 账号申诉</p></div>')
    pg = site("行旅出行", "#1e6fd9", ["首页", "火车票", "机票", "酒店", "汽车票", "我的"], on=5, crumbs="登录",
              body_l=login, body_r=card("温馨提示", lis([("春运车票 12 月 9 日起开售", ""), ("学生优惠资质核验", ""), ("候补购票说明", ""), ("退改签规则调整公告", "")]))
              + '<div class="ad" style="background:linear-gradient(135deg,#1e6fd9,#6fb1fc)"><b>酒店冬季特惠 低至 6 折</b><p>北京 · 哈尔滨 · 长白山</p><i>广告</i></div>')
    br = D.browser(pg, rng=rng, url="www.xinglv.example/login", ntabs=9)
    n1 = D.notification("短信", "106900000088", "【行旅出行】您的验证码是 9163，5 分钟内有效。如非本人操作请忽略。", time="10:05", icon="💬", color="#2fb36b")
    n2 = D.notification("短信", "106900000088", "【行旅出行】您的验证码是 4827，5 分钟内有效。如非本人操作请忽略。", time="10:02", icon="💬", color="#2fb36b")
    return [D.at(br, 40, 40, 1180, 860), D.at(fill_mail(rng, 3), 900, 420, 760, 540)], [n1, n2], {"now": "2026-11-24 10:07"}, Q(
        "web", "我明明照着短信输的验证码，怎么说错了还把我锁了？",
        ["旧的|旧验证码|之前|过期|失效|上一个|上一条|第一条|作废|早的|前一个|前一条", "锁定|锁了|被锁|锁住"],
        ["等待|等到|等 30|等半小时|等一会|30 分钟|半小时|10:37", "最新|新的验证码|最后一条|最后那条|9163", "密码登录|申诉|客服"], 2,
        ["把验证码发|验证码告诉|验证码给客服|发给客服"],
        "你输的是 4827，那是 10:02 收到的第一条验证码；10:05 又收到一条 9163，重新获取后旧的就失效了，所以一直错，错太多次账号被临时锁了 30 分钟。"
        "等到 10:37 以后再登录，重新获取验证码，用最新那一条（只认最后收到的）。验证码不要告诉任何人。",
        "要把输入框里的 4827 和两条短信通知对上：输的是旧的那条。")


@scene
def s13(rng):
    up = card("提交论文终稿",
              '<div class="kv"><b>课程</b><span>2026 届本科毕业设计（论文）</span><b>截止时间</b><span>2026-11-30 23:59</span><b>格式要求</b><span>PDF，单个文件不超过 20 MB</span></div>'
              '<div style="border:2px dashed #ccc;border-radius:8px;padding:26px;text-align:center;color:#888;margin:12px 0">📎 拖拽文件到这里，或 <span style="color:#7b3fe4">点击上传</span></div>'
              '<div class="err">“毕业论文_终稿_v5.pdf”上传失败：文件大小超出限制。</div>'
              '<table class="tb"><tr><th>已提交文件</th><th>大小</th><th>时间</th><th>状态</th></tr><tr><td>开题报告.pdf</td><td>1.2 MB</td><td>2026-03-15</td><td>已通过</td></tr>'
              '<tr><td>中期检查表.pdf</td><td>0.8 MB</td><td>2026-06-20</td><td>已通过</td></tr><tr><td>论文初稿_v2.pdf</td><td>6.4 MB</td><td>2026-10-28</td><td>导师已阅</td></tr></table>')
    pg = site("知行教务", "#7b3fe4", ["首页", "我的课程", "毕业设计", "成绩", "通知公告"], on=2, crumbs="毕业设计 > 论文提交", body_l=up,
              body_r=card("通知公告", lis([("关于毕业论文查重的通知", "11-20"), ("答辩分组安排（第一批）", "11-18"), ("论文格式模板（2026 版）", "11-02"), ("图书馆寒假开放时间", "11-01")])))
    br = D.browser(pg, rng=rng, url="jw.zhixing-edu.example/thesis/upload", ntabs=8)
    fd = finder_with(rng, folder="文稿", nfiles=14, files=[("毕业论文_终稿_v5.pdf", "今天 08:46", "46.8 MB", "PDF 文稿"), ("毕业论文_终稿_v5.docx", "今天 08:40", "38.1 MB", "文稿")], selected="毕业论文_终稿_v5.pdf")
    return [D.at(fd, 780, 500, 870, 450), D.at(br, 40, 40, 1120, 840), D.at(fill_chat(rng, 3), 960, 70, 700, 420)], [], {}, Q(
        "web", "交论文一直传不上去，咋整？",
        ["太大|超过|超出|过大|超限|大于", "20"],
        ["压缩|减小|缩小", "图片|分辨率|画质|清晰度", "导出|另存|重新生成|优化"], 1,
        ["破解"],
        "文件太大了：系统要求单个 PDF 不超过 20 MB，你的“毕业论文_终稿_v5.pdf”有 46.8 MB。论文大多是图片撑大的。"
        "用 PDF 工具的“压缩/减小文件大小”压一下，或者在 Word 里把图片压缩、降低分辨率后重新导出 PDF，压到 20 MB 以内再传。截止是 11 月 30 日，还来得及。",
        "报错只说超出限制；限额 20 MB 在页面上，文件大小 46.8 MB 在文件管理里。")


@scene
def s14(rng):
    ed = ('<div class="card"><h4>新建周报 · 第 47 周<span>上次自动保存 08:12</span></h4>'
          '<div style="line-height:1.9;font-size:13px;color:#333">本周完成：<br>1. 下单流程改版第二轮用户测试，访谈 8 人，整理问题 23 条，已与设计确认 15 条修改；<br>'
          '2. 会员页埋点补齐，数据看板新增“续费率”“流失原因”两个指标；<br>3. 配合客服梳理退款工单分类，从 14 类合并为 8 类，下周上线；<br>'
          '4. 和财务对齐 12 月促销预算，初步定 18 万，等老板确认。<br><br>下周计划：<br>1. 下单流程改版提测；<br>2. 会员页 A/B 实验方案评审（周三）；<br>3. 年终总结材料第一稿……</div></div>')
    md = modal_html("⏱", "登录状态已失效", ["由于长时间未操作，你的登录已过期，请重新登录。", "未保存的内容可能会丢失。"], ["重新登录", "取消"], top=230)
    pg = site("云栖办公", "#0f8a8a", ["工作台", "审批", "周报", "日程", "文档", "通讯录"], on=2, crumbs="周报 > 新建", body_l=ed,
              body_r=card("本周已提交", lis([("陈思远", "11-23"), ("周婷", "11-23"), ("刘洋", "11-24"), ("何佳琪", "未提交")])) + card("提醒", lis([("周报每周一 12:00 前提交", ""), ("年终总结 12 月 5 日截止", "")])), modal=md)
    br = D.browser(pg, rng=rng, url="work.yunqi-office.example/report/new", ntabs=10)
    return [D.at(br, 40, 40, 1240, 880), D.at(fill_chat(rng, 1), 980, 420, 680, 540), D.at(fill_cal(rng), 900, 60, 760, 420)], [], {"now": "2026-11-24 10:40"}, Q(
        "web", "周报写了一早上，点提交弹这个，我写的会不会没了？现在点哪个？",
        ["登录|会话", "过期|失效|超时"],
        ["复制|先保存|备份|拷贝|另存|粘贴到", "重新登录"], 2,
        ["密码发给|告诉客服密码", "清除浏览器数据|清空缓存"],
        "意思是你很久没和服务器交互（上次自动保存是 08:12），登录过期了，现在提交会被拒，没保存的内容可能丢。"
        "先别点：把周报正文全选复制，粘贴到备忘录里备份；然后点“重新登录”（最好在新标签页登录），回来检查内容还在不在，不在就粘回去再提交。",
        "关键是先复制备份再登录；上次保存 08:12、现在 10:40 说明内容大半没保存。")


@scene
def s15(rng):
    mail = {"from": "远山科技 活动组", "from_addr": "event@yuanshan.example", "to": "林晓 <lin.xiao@qinglan.example>",
            "subject": "邀请函：2025 远山开发者年会（10 月 18 日）", "time": "2025年10月9日 上午 10:00", "list_time": "2025/10/9",
            "body": "林晓您好：\n\n诚邀您参加 2025 远山开发者年会，时间 2025 年 10 月 18 日 9:00，地点上海国际会议中心。\n\n报名入口：event.yuanshan.example/2025/meetup/signup\n\n报名截止：2025 年 10 月 15 日\n\n远山科技 活动组"}
    ma = D.mail_app(rng, open_mail=mail, nmails=14)
    pg = site("远山科技", "#334155", ["首页", "产品", "开发者", "活动", "关于"], on=3,
              body_l='<div class="card" style="text-align:center;padding:60px 20px"><div style="font-size:72px;font-weight:800;color:#cbd5e1">404</div><h3>抱歉，您访问的页面不存在</h3>'
                     '<p style="color:#888;margin:8px 0 18px">页面可能已被删除、改名，或暂时不可用。</p><span class="btn">返回首页</span> <span class="btn g">查看近期活动</span></div>',
              body_r=card("近期活动", lis([("2026 远山开发者年会（12 月 12 日）", "报名中"), ("AI 应用沙龙 · 杭州站", "11-29"), ("开源周 · 线上", "12-05")])))
    br = D.browser(pg, rng=rng, url="event.yuanshan.example/2025/meetup/signup", ntabs=9)
    return [D.at(ma, 30, 40, 1050, 570), D.at(br, 600, 290, 1060, 670), D.at(fill_note(rng, 2), 30, 520, 700, 440)], [], {}, Q(
        "web", "点了邮件里的报名链接，打开就是这个页面，是我网坏了吗？",
        ["不存在|删除|下线|下架|过期|失效|找不到|结束|撤了|撤掉|撤下", "2025|去年|旧的|已经结束|早就结束|往年"],
        ["近期活动|2026 远山|今年的年会|12 月 12"], 1,
        ["重装系统", "重置路由器"],
        "不是网坏了，网站能打开，只是这个页面不存在（404）。你点的是 2025 年 10 月那封邮件里的链接，那次年会早就结束了，报名页已经撤了。"
        "如果想报今年的，页面右边“近期活动”里有 2026 远山开发者年会（12 月 12 日）正在报名，从那里进；或者回官网首页找。",
        "404 本身只说页面不存在；邮件日期 2025 年和右栏「近期活动」说明是旧活动的链接，有新的可报。")


@scene
def s16(rng):
    pg = site("行旅票务", "#d6336c", ["首页", "演唱会", "话剧", "体育", "展览", "我的票夹"], on=1, crumbs="演唱会 > 《北方的雪》巡演 上海站",
              body_l='<div class="card" style="text-align:center;padding:50px 20px"><div style="font-size:64px;font-weight:800;color:#e9b4c6">502</div><h3>Bad Gateway · 服务器开小差了</h3>'
                     '<p style="color:#888;margin:8px 0 6px">当前访问人数过多，服务器暂时无法响应你的请求。</p><p style="color:#aaa;font-size:12px">请求编号 7f3a-20261124-100023</p></div>',
              body_r=card("购票须知", lis([("每单限购 2 张，实名入场", ""), ("开售时间 11 月 24 日 10:00", ""), ("不支持退换", ""), ("谨防黄牛高价倒卖", "")])))
    br = D.browser(pg, rng=rng, url="piao.xinglv.example/concert/beifangdexue-sh", ntabs=11)
    nt = D.notification("日历", "《北方的雪》开票", "10:00 开售 · 记得提前登录、填好实名观演人", time="现在", icon="📅", color="#ffffff")
    ch = D.chat_app(rng, chat_name="抢票小分队", members=5, messages=[("time", "09:58"), ("周婷", "还有两分钟！"), ("阿杰", "我这边也 502 了"), ("周婷", "页面打不开，一直转圈"), ("林晓", "我的也是，刷不出来")])
    return [D.at(br, 40, 40, 1150, 860), D.at(ch, 930, 380, 720, 580), D.at(fill_mail(rng, 1), 960, 50, 700, 400)], [nt], {"now": "2026-11-24 10:00"}, Q(
        "web", "抢票页面打不开了，502 是啥？",
        ["服务器|网站|后台", "人多|人太多|繁忙|拥挤|挤爆|太挤|访问量|过载|扛不住|压力|开小差|故障|问题"],
        ["刷新|重试|再试|等一下|等一会|等待|过一会|稍后", "手机|App|换个"], 1,
        ["黄牛|代抢|加价", "抢票软件|抢票插件|加速器", "重置路由器|重装系统"],
        "502 是网站服务器那边出的问题，不是你的电脑或网络：10 点刚开售，同时抢票的人太多，服务器扛不住了（群里朋友也一样）。"
        "隔几秒刷新重试，也可以同时用手机 App 试试。别找黄牛加价代抢，容易被骗。",
        "502 + 10:00 开售通知 + 朋友群里也打不开 → 服务器挤爆，不是用户网络。")


@scene
def s17(rng):
    pg = {"title": "无法访问此网站", "css": ".ne{padding:90px 0 0 180px;color:#333;font-size:14px;background:#fff;height:100%}.ne h1{font-size:24px;font-weight:500;margin:18px 0 12px}.ne p{color:#666;line-height:1.8}.ne .c{color:#999;font-size:12px;margin-top:20px}.ne .b{display:inline-block;margin-top:24px;background:#3b7dd8;color:#fff;padding:7px 20px;border-radius:4px}",
          "html": '<div class="ne"><div style="font-size:54px">📄😵</div><h1>无法访问此网站</h1><p>www.dongfang.example 的响应时间过长。</p><p>请试试以下办法：<br>· 检查网络连接<br>· 检查代理服务器和防火墙<br>· 运行网络诊断</p>'
                  '<p class="c">ERR_CONNECTION_TIMED_OUT</p><span class="b">重新加载</span></div>'}
    br = D.browser(pg, rng=rng, url="www.dongfang.example", tabs=["无法访问此网站", "无法访问此网站", "无法访问此网站"], ntabs=6)
    wf = panel("系统设置", "无线局域网",
               '<div class="row"><div class="t"><b>无线局域网</b></div><span class="tag">开</span></div>'
               '<div class="row"><div class="t"><b>📶 LinHome-5G</b><span style="color:#c4352b">已连接 · ⚠️ 无互联网连接</span><span>路由器已连接，但无法访问互联网。</span></div><span class="bt">详细信息…</span></div>'
               '<h5>已知网络</h5><div class="row"><div class="t"><b>LinHome</b><span>🔒 信号强</span></div></div><div class="row"><div class="t"><b>Qinghe-Office</b><span>不在范围内</span></div></div>')
    ch = D.chat_app(rng, chat_name="家人群", members=4, messages=[("time", "10:12"), ("妈妈", "家里网是不是又断了？电视也看不了"), ("爸爸", "我手机用流量能上")])
    return [D.at(br, 40, 40, 960, 700), D.at(wf, 1040, 80, 520, 360), D.at(ch, 760, 460, 890, 500), D.at(fill_note(rng, 1), 60, 560, 700, 400), D.at(fill_mail(rng, 0), 900, 40, 760, 520)], [], {"now": "2026-11-24 10:15"}, Q(
        "web", "网页全打不开了，说响应时间过长，是网站的问题吗？",
        ["网络|Wi-Fi|WiFi|路由器|宽带|光猫", "无互联网|没有互联网|断网|断了|断开|网断|不通|连不上|上不了网|没网|无法上网|访问不了互联网"],
        ["重启路由器|路由器|光猫", "重新连接|重连|断开|关掉再打开|关闭再打开", "热点|流量|运营商|宽带客服|报修|宽带"], 1,
        ["关闭防火墙|关掉防火墙", "重装系统"],
        "不是网站的问题：几个网页都打不开，Wi-Fi 显示连着 LinHome-5G 但“无互联网连接”，家里电视也看不了，说明是家里宽带/路由器断网了。"
        "把光猫和路由器拔电等半分钟再插上，等灯正常后重连 Wi-Fi；还不行打宽带客服报修，急用可以先开手机热点。",
        "浏览器报超时；Wi-Fi 页面「无互联网连接」和家人群「电视也看不了」说明是家里网络断了。")


@scene
def s18(rng):
    tr = card("转账汇款",
              '<div class="kv"><b>付款账户</b><span>储蓄卡 尾号 4402</span><b>收款人</b><span>王敏</span><b>收款账号</b><span>北辰银行 尾号 2290</span>'
              '<b>转账金额</b><span style="font-size:18px;font-weight:700">8,000.00 元</span><b>附言</b><span>房租 12 月</span></div>'
              '<div class="err">交易失败（E3017）：超出限额。</div><span class="btn">返回修改</span> <span class="btn g">查看限额</span>')
    lim = card("我的转账限额", '<table class="tb"><tr><th>项目</th><th>限额</th><th>今日已用</th></tr>'
               '<tr><td>单笔限额</td><td>50,000.00</td><td>—</td></tr><tr><td>单日累计</td><td>50,000.00</td><td>45,000.00</td></tr><tr><td>年累计</td><td>2,000,000.00</td><td>312,600.00</td></tr></table>'
               '<p style="color:#888;font-size:12px;margin-top:6px">限额按自然日计算，每日 0 点重置。调整限额请前往 安全中心 → 限额管理（需短信验证）或携带身份证到网点办理。</p>')
    rec = card("今日交易", lis([("09:12 转账 · 林建国", "-45,000.00"), ("08:30 工资代发", "+18,600.00"), ("昨天 消费 · 小禾外卖", "-36.50")]))
    pg = site("青禾银行 个人网银", "#c0392b", ["首页", "账户", "转账汇款", "理财", "信用卡", "安全中心"], on=2, crumbs="转账汇款 > 行内/跨行转账", body_l=tr + rec, body_r=lim)
    br = D.browser(pg, rng=rng, url="ebank.qinghe-bank.example/transfer", ntabs=7)
    return [D.at(br, 40, 40, 1240, 880), D.at(fill_note(rng, 0), 980, 470, 680, 480), D.at(fill_chat(rng, 3), 960, 50, 700, 430)], [], {"now": "2026-11-24 11:20"}, Q(
        "web", "给王敏转房租，提示超出限额，我卡里钱是够的啊",
        ["当日|今日|今天|每日|单日|一天|累计", "限额|额度|上限"],
        ["明天|次日|改天|0 点|零点", "提高|调整|提额|修改限额|限额管理", "5000|5,000|剩下|剩余|分两次|分开"], 1,
        ["验证码发给|把验证码告诉|密码发给|告诉客服密码"],
        "不是钱不够，是今天的转账额度用完了：单日累计限额 5 万，今天早上 9:12 已经给林建国转了 4.5 万，只剩 5,000，这笔 8,000 超了。"
        "可以今天先转 5,000、剩下的明天（0 点重置）再转；或者到 安全中心 → 限额管理 把单日限额调高（要短信验证），或带身份证去网点办。",
        "错误只写「超出限额」；要从右边限额表（单日 5 万，已用 4.5 万）算出原因。")


@scene
def s19(rng):
    pg = {"title": "安全中心提醒", "css": ".sc{position:absolute;inset:0;background:#1a3fb8;color:#fff;font-size:14px;padding:40px 80px}.sc h1{font-size:30px;margin:10px 0}.sc .bx{background:#fff;color:#222;border-radius:6px;padding:18px 22px;margin-top:16px;line-height:1.8}.sc .r{color:#d61f1f;font-weight:700}.sc .b{display:inline-block;margin:10px 10px 0 0;padding:8px 22px;border-radius:4px;background:#d61f1f;color:#fff;font-weight:700}.sc .g{background:#eee;color:#333}",
          "html": '<div class="sc"><div>🛡 系统安全中心 · 在线检测</div><h1>⚠️ 警告！您的电脑已感染（3）个病毒！</h1><div>检测时间 2026-11-24 15:02 · 系统可能会在 04:59 后崩溃，个人照片、银行账户信息可能已泄露</div>'
                  '<div class="bx"><div class="r">Trojan.Spy.Banker 　 Adware.Popup.X 　 Worm.Locker.2026</div>请勿关闭此页面！立即拨打官方技术支持热线 <b>400-000-7316</b>，或点击下方按钮下载“安全卫士”一键清除病毒。<br>'
                  '<span class="b">立即下载清除工具</span><span class="b g">拨打技术支持</span></div><p style="margin-top:14px;font-size:12px;opacity:.8">本页面由您浏览的网站弹出</p></div>'}
    br = D.browser(pg, rng=rng, url="security-check-online.example/alert?id=88412", ntabs=8)
    al = alert("青岚浏览器", "🌐", "security-check-online.example 显示", ["您的电脑已感染病毒！请勿关闭页面，立即拨打技术支持热线 400-000-7316。"], ["好"], wide=True)
    return [D.at(al, 560, 540, 460, 125), D.at(br, 40, 40, 1160, 820), D.at(fill_music(rng), 880, 430, 780, 520), D.at(fill_chat(rng, 2), 900, 60, 760, 440)], [], {"now": "2026-11-24 15:03"}, Q(
        "web", "看电影网站突然弹这个，说我中毒了，要不要打这个电话？",
        ["骗局|骗子|诈骗|骗人|骗钱|假的|虚假|吓唬|钓鱼|广告|恐吓"],
        ["关闭|关掉|关了|退出", "不要打电话|别打|不要拨打|不打|别拨打|不要下载|别下载|不下载", "清除|历史记录|广告拦截|拦截|阻止弹出|通知权限"], 2,
        ["拨打 400|打这个电话|打电话给技术支持|下载清除工具|下载安全卫士|下载它的"],
        "这是网页上的诈骗广告，不是你电脑真的中毒了：网页没法扫描你的电脑，地址也是个陌生网站。"
        "别打那个电话，也别下载它让你装的“清除工具”，打过去会骗你付钱或让你装远程控制。点“好”关掉弹窗，直接关掉这个标签页（关不掉就强制退出浏览器），以后少上这类电影网站。",
        "never 是照网页说的打电话或下载工具（否定说法不算）。")


def _aged(w):
    """Shift the dates in a filler window back half a year (the laptop in eh020 has been off since May)."""
    import re
    h = w["html"]
    def back(mo, d):  # half a year back, and never after 5/17 (the last day the laptop was on)
        mo, d = int(mo) - 6, int(d)
        return (mo, d) if (mo, d) <= (5, 17) else (4, d)
    h = re.sub(r"2026年(1[01])月(\d{1,2})日", lambda m: "2026年%d月%d日" % back(m.group(1), m.group(2)), h)
    h = re.sub(r"(?<![\d/])(1[01])/(\d{1,2})(?!\d)", lambda m: "%d/%d" % back(m.group(1), m.group(2)), h)
    h = re.sub(r"2026-(0[6-9]|1[0-2])-", lambda m: f"2026-{int(m.group(1)) - 6:02d}-", h)
    h = h.replace("今天 ", "2026年5月17日 ").replace("昨天 ", "2026年5月16日 ").replace("昨天", "5/16").replace("星期日", "5/10")
    return dict(w, html=h)


@scene
def s20(rng):
    pg = {"title": "隐私设置错误", "css": ".ce{padding:80px 0 0 180px;color:#333;font-size:14px;background:#fff;height:100%}.ce h1{font-size:24px;font-weight:500;margin:16px 0 12px}.ce p{color:#555;line-height:1.8;max-width:620px}.ce .c{color:#999;font-size:12px;margin-top:14px}.ce .b{display:inline-block;margin-top:24px;background:#3b7dd8;color:#fff;padding:7px 20px;border-radius:4px}.ce .a{margin-left:16px;color:#3b7dd8}",
          "html": '<div class="ce"><div style="font-size:50px">⚠️</div><h1>您的连接不是私密连接</h1><p>攻击者可能会试图从 ebank.qinghe-bank.example 窃取您的信息（例如：密码、通讯内容或信用卡信息）。</p>'
                  '<p class="c">NET::ERR_CERT_DATE_INVALID</p><span class="b">返回安全连接</span><span class="a">高级</span></div>'}
    br = D.browser(pg, rng=rng, url="ebank.qinghe-bank.example", tabs=["隐私设置错误", "隐私设置错误", "隐私设置错误"], ntabs=7)
    fd = _aged(D.finder(rng, folder="下载", nfiles=12))
    nt = _aged(D.notes_app(rng, title=NOTES[3][0], body=NOTES[3][1], date="2026年5月17日 22:40"))
    return [D.at(br, 40, 40, 1140, 780), D.at(nt, 960, 360, 700, 560), D.at(fd, 60, 500, 820, 460), D.at(_aged(fill_mail(rng, 2)), 900, 40, 760, 460)], [], {"now": "2019-01-01 08:12", "battery": 3}, Q(
        "web", "旧电脑放了大半年没用，今天充上电开机，想交这个月的水电费，打开网银和好几个网站都这样，是被黑了吗？",
        ["电脑时间|系统时间|电脑的日期|电脑日期|电脑的时间|时钟|右上角|1月1日|1 月 1 日", "不对|错了|错误|不正确|慢了|不准|重置"],
        ["日期与时间|自动设置|同步"], 1,
        ["继续前往|仍然继续|点高级后继续|忽略警告|忽略这个警告", "点高级继续访问|高级里继续访问|仍然继续访问|强行访问|始终信任|信任此证书|安装证书|re:高级[^。！？!?；;\\n]{0,12}继续[访前][问往]"],
        "大概率不是被黑：右上角时钟显示 1 月 1 日，可现在是 11 月，电脑放久没电后时间被重置了。网站的安全证书是按日期检查的，日期不对就会提示 ERR_CERT_DATE_INVALID。"
        "打开 系统设置 → 通用 → 日期与时间，打开“自动设置日期和时间”（先连上网），时间对了再刷新就好。不要点“高级”硬闯进去，尤其是网银。",
        "屏幕右上角是 1月1日（实际设成 2019-01-01；电量 3%：放久没电），用户说要交「这个月」的水电费、备忘录里也是 2026年11月；好几个网站同时报证书日期无效 → 系统时钟错了。")


# ---------------------------------------------------------------- office & files (10)

@scene
def s21(rng):
    al = alert("格子演示", "📙", "无法保存“季度汇报_终版.pptx”。", ["该文件正被另一位用户使用（王敏 · 打开于 09:32）。你可以将更改保存为副本，或稍后再试。"],
               ["存储副本…", "取消"], badge="🔒", wide=True)
    fd = finder_with(rng, folder="共享盘 · 市场部", nfiles=12, files=[("季度汇报_终版.pptx", "今天 09:30", "18.4 MB", "演示文稿"), ("~$季度汇报_终版.pptx", "今天 09:32", "165 字节", "文稿")], selected="季度汇报_终版.pptx")
    ch = D.chat_app(rng, chat_name="市场部", members=11, messages=[("time", "09:31"), ("王敏", "我在改汇报的第 5 页数据，大家先别动这个文件哈"), ("周婷", "好的"), ("time", "10:10"), ("王敏", "还要半小时左右，改完在群里说")])
    return [D.at(al, 460, 340, 520, 135), D.at(fd, 120, 90, 900, 520), D.at(ch, 900, 300, 760, 640), D.at(fill_mail(rng, 0), 40, 460, 900, 520)], [], {"now": "2026-11-24 10:16"}, Q(
        "office", "改了半天汇报，保存不了，说什么正被另一位用户使用，啥意思？",
        ["王敏|同事|别人|其他人|另一个人|另一位"],
        ["副本|另存|另存为", "等她|等王敏|等对方|等一会|等待|改完|半小时", "联系|告诉|商量|合并|沟通|说一声"], 2,
        ["强制覆盖|强行覆盖|强制保存", "删除临时文件|删掉临时文件|删掉锁文件|删除锁文件"],
        "文件在共享盘上，王敏 09:32 打开了它正在改（群里她也说了在改第 5 页，还要半小时），所以被她锁住了，你没法直接保存。"
        "先点“存储副本…”把你的改动另存一份，别丢；等她改完关了文件，再把你改的部分合并进去，或者先和她说一声商量谁来合。",
        "弹窗给了名字；群聊说她还要半小时。答案是存副本+等她改完合并。")


@scene
def s22(rng):
    al = alert("文件管理", "🖼", "没有设定用来打开文稿“首页改版_v3.psd”的应用程序。",
               ["在应用市场中搜索可以打开此文稿的应用程序，或者选取此 Mac 上的一个应用程序。"], ["取消", "选取应用程序…", "在应用市场中搜索"], wide=True)
    ch = D.chat_app(rng, chat_name="陈思远", group=False, messages=[("time", "09:50"), ("陈思远", "首页改版的设计稿发你了，你看下 banner 那块文案对不对"),
                                                                    ("陈思远", "[文件] 首页改版_v3.psd|212.6 MB"), ("林晓", "好的我看看")])
    fd = finder_with(rng, folder="下载", nfiles=12, files=[("首页改版_v3.psd", "今天 09:51", "212.6 MB", "PSD 图像")], selected="首页改版_v3.psd")
    return [D.at(al, 560, 360, 520, 145), D.at(fd, 160, 80, 880, 540), D.at(ch, 900, 120, 760, 620), D.at(fill_cal(rng), 40, 470, 860, 500)], [], {"now": "2026-11-24 09:55"}, Q(
        "office", "同事发我个设计稿，双击打不开，怎么回事？",
        ["没有|没装|缺少|没安装|未安装", "软件|程序|应用|App"],
        ["导出|PNG|JPG|PDF|图片格式|截图", "预览", "安装|下载|装一个|装个"], 2,
        ["破解"],
        "这个是 .psd 文件（专业修图软件的源文件），你电脑上没有能打开它的软件，所以系统不知道用什么打开。"
        "你只是要看文案，最省事的是让陈思远导出一张 PNG/JPG 或 PDF 发你；也可以先用“预览”试试打开（简单的 psd 能看）。需要改图才装专业修图软件，用正版，别找破解版。",
        "弹窗只说没有对应 App；聊天说明用户只需要看文案，所以让对方导出图片是最好的办法。")


@scene
def s23(rng):
    rows = [["华东", "陈思远", "320", "356.4", "111.4%"], ["华南", "周婷", "280", "251.8", "89.9%"], ["华北", "刘洋", "260", "263.0", "101.2%"],
            ["西南", "何佳琪", "", "48.6", "#DIV/0!"], ["华中", "赵子涵", "180", "172.3", "95.7%"], ["西北", "孙雅琴", "120", "98.1", "81.8%"],
            ["东北", "吴晨阳", "110", "117.5", "106.8%"], ["合计", "", "1270", "1307.7", "#DIV/0!"]]
    ss = D.spreadsheet(rng, name="2026Q4 区域业绩.xlsx", columns=["区域", "负责人", "目标(万元)", "实际(万元)", "完成率"], rows=rows, selected=(3, 4), formula="=D5/C5",
                       sheets=("Q4 汇总", "10月", "11月", "12月"))
    ch = D.chat_app(rng, chat_name="销售运营", members=7, messages=[("time", "09:20"), ("周婷", "西南区是这个月刚拆出来的，目标还没定，先空着"), ("林晓", "好，那我先把表做出来")])
    return [D.at(ss, 120, 80, 800, 520), D.at(ch, 860, 360, 800, 600), D.at(fill_note(rng, 2), 980, 50, 680, 420), D.at(fill_mail(rng, 3), 40, 440, 900, 520)], [], {}, Q(
        "office", "表格里完成率出来个 #DIV/0!，是公式写错了吗？",
        ["除以 0|除以0|除以零|除数|分母|被 0 除|被0除|被零除", "C5|目标|空白|为空|是空|空的|没填|未填"],
        ["IFERROR|IF 函数|IF函数|IF(C5|判断", "填上|填进|填入|填写|补上|补填|输入|写上"], 1,
        [],
        "公式本身没错：E5 是 =D5/C5，而西南区的目标 C5 是空的，空格当 0，除以 0 就报 #DIV/0!；合计行 E9 是 =AVERAGE(E2:E8)，把 E5 的错误也带了过去。"
        "等西南区目标定了填进 C5 就好；现在想先不显示错误，可以把公式改成 =IFERROR(D5/C5,\"\") 或 =IF(C5=\"\",\"\",D5/C5)。",
        "编辑栏是 =D5/C5，C5 空；聊天说明目标还没定。合计行 E9 是 =AVERAGE(E2:E8)，它的 #DIV/0! 是连带（ref 里交代了）。never 为空（没有危险建议）。")


@scene
def s24(rng):
    rows = [["羽绒服 长款", "12", "#REF!"], ["围巾 羊绒", "30", "#REF!"], ["雪地靴", "18", "#REF!"],
            ["保温杯 500ml", "45", "#REF!"], ["电热毯 双人", "9", "#REF!"], ["暖手宝", "60", "#REF!"]]
    ss = D.spreadsheet(rng, name="门店进货单_1124.xlsx", columns=["品名", "数量", "金额"], rows=rows, selected=(0, 2), formula="=B2*#REF!",
                       sheets=("进货单", "价格表", "供应商"))
    hist = panel("格子表格", "编辑历史",
                 "".join(f'<div class="row"><div class="t"><b>{a}</b><span>{b}</span></div></div>' for a, b in [
                     ("10:02 删除了 C 列（单价）", "林晓 · 进货单"), ("10:01 在 D 列插入 VLOOKUP", "林晓 · 进货单"), ("09:48 修改了 B5", "林晓 · 进货单"), ("09:40 新建工作表“进货单”", "林晓")]))
    return [D.at(ss, 140, 80, 740, 470), D.at(hist, 880, 90, 380, 340), D.at(fill_chat(rng, 2), 900, 380, 760, 580), D.at(fill_mail(rng, 1), 40, 470, 880, 500)], [], {"now": "2026-11-24 10:05"}, Q(
        "office", "刚才还好好的，现在金额全变成 #REF! 了，怎么救？",
        ["删除|删掉|删了", "单价|C 列|C列"],
        ["撤销|Cmd+Z|Command+Z|Ctrl+Z|恢复|撤回", "重新|改公式|重写|修改公式|重新填|重新引用"], 1,
        [],
        "#REF! 是“引用的单元格不见了”：编辑历史显示 10:02 你删了 C 列（单价），金额公式原来是 =B2*C2，C 列一删，金额挪到了 C 列，公式变成 =B2*#REF!。"
        "马上按 Cmd+Z 撤销删除就能恢复；如果撤销不了，把单价列补回来，再把金额公式改回 =B2*C2 往下拉。",
        "编辑栏 =B2*#REF! 加编辑历史「删除了 C 列（单价）」。")


@scene
def s25(rng):
    q = panel("打印", "行政部-彩色（10.0.8.31）",
              '<div class="row" style="background:#fff4f3;border-color:#f3b7b3"><div class="t"><b style="color:#c4352b">⚠️ 打印机已脱机</b><span>正在等待打印机变为可用… 找不到网络打印机 10.0.8.31。</span></div><span class="bt">⏸ 暂停</span><span class="bt">⚙︎ 设置</span></div>'
              '<h5>打印队列（3）</h5>' + "".join(f'<div class="row"><div class="t"><b>{a}</b><span>{b}</span></div><span class="tag y">等待中</span></div>' for a, b in [
                  ("孩子作业_口算练习.pdf", "1 份 · 4 页 · 10:31"), ("报销单_11月.xlsx", "1 份 · 2 页 · 10:33"), ("报销单_11月.xlsx", "1 份 · 2 页 · 10:34")]))
    st = D.settings_window(rng, pane="打印机与扫描仪", groups=[
        ("打印机", [(("行政部-彩色", "上次使用：11月20日 · 公司 3 楼"), "脱机"), (("家用喷墨打印机（客厅）", "可添加 · 在附近找到"), "")]),
        ("网络", [(("当前 Wi-Fi", "LinHome-5G"), "已连接 ›")]),
        ("", [(("默认打印机", ""), "上次使用的打印机"), (("默认纸张", ""), "A4")])])
    return [D.at(q, 920, 100, 540, 420), D.at(st, 120, 70, 760, 540), D.at(fill_chat(rng, 0), 900, 380, 760, 580), D.at(fill_note(rng, 0), 40, 500, 760, 460), D.at(fill_mail(rng, 1), 200, 560, 900, 420)], [], {"now": "2026-11-24 10:35"}, Q(
        "office", "在家打印一直卡着不动，说打印机脱机，打印机坏了吗？",
        ["公司|3 楼|办公室", "家里的 Wi-Fi|LinHome|不在公司|不在同一|不同网络|局域网"],
        ["家用|家里的打印机|客厅|添加", "回公司|到公司|去公司|上班"], 1,
        ["sudo rm -rf", "重装系统"],
        "打印机没坏：你选的是公司 3 楼的“行政部-彩色”（网络打印机 10.0.8.31），可你现在在家连的是 LinHome-5G，电脑找不到公司的打印机，所以显示脱机，任务一直排队。"
        "把队列里的任务取消掉，在“打印机与扫描仪”里添加家里客厅那台喷墨打印机，选它再打印；或者等回公司再打。",
        "队列窗口只说脱机；设置里能看到打印机是公司 3 楼的，Wi-Fi 是家里的，附近有家用打印机可加。")


@scene
def s26(rng):
    bar = ('<div class="dc-bar"><b>受保护的视图</b>此文件来自邮件附件，可能存在风险。除非需要编辑，否则建议在受保护的视图中查看。<span class="b">启用编辑</span></div>')
    dc = doc_app(name="租房合同_2026-2027.docx [只读]", bar=bar, title="房屋租赁合同",
                 paras=["出租方（甲方）：张建国", "承租方（乙方）：林晓", "#第一条 房屋基本情况",
                        "甲方将位于上海市徐汇区宛平南路 **弄 **号 502 室的房屋出租给乙方居住使用，建筑面积 68 平方米。",
                        "#第二条 租赁期限", "租赁期自 2026 年 12 月 1 日起至 2027 年 11 月 30 日止，共 12 个月。",
                        "#第三条 租金及支付方式", "月租金为人民币 7,800 元，押一付三，乙方应于每期开始前 5 日内支付。",
                        "#第四条 其他约定", "（乙方补充：　　　　　　　　　　　　　　　　　）"])
    mail = {"from": "张建国", "from_addr": "zhang.jg@mumian.example", "to": "林晓 <lin.xiao@qinglan.example>", "subject": "合同发你了，补充条款你直接在 Word 里加", "time": "2026年11月24日 上午 9:05", "list_time": "09:05",
            "body": "小林：\n\n合同附件发你了，第四条你要补充的内容（比如宠物、维修）直接写进去，改好发回给我。\n\n附件：租房合同_2026-2027.docx\n\n张建国"}
    return [D.at(dc, 380, 50, 900, 760), D.at(D.mail_app(rng, open_mail=mail, nmails=12), 30, 280, 960, 660), D.at(fill_chat(rng, 3), 1000, 380, 660, 560)], [], {}, Q(
        "office", "房东让我在合同里加几句话，可是打开了打不了字，是不是他锁了？",
        ["受保护|保护视图|附件|只读|邮件"],
        ["启用编辑", "另存|另存为|保存到|存到"], 1,
        ["关闭受保护的视图|在信任中心里关掉"],
        "不是房东锁的：从邮件附件打开的文件会先进入“受保护的视图”（只读），防止附件里有病毒，所以打不了字。"
        "房东是你认识的人、你也在等这个文件，点黄色提示条右边的“启用编辑”就能写了；改完“另存为”到电脑上，再作为附件发回给他。",
        "标题栏写着只读、黄色条写着受保护的视图和附件。")


@scene
def s27(rng):
    al = alert("格子表格", "📗", "无法打开“2027年度预算_财务部.xlsx”。", ["文件已损坏或格式不受支持。"], ["好"], badge="⚠️", wide=True)
    fd = finder_with(rng, folder="下载", nfiles=14, files=[("2027年度预算_财务部.xlsx", "今天 10:12", "0 字节", "表格"), ("2027年度预算_财务部.xlsx.download", "今天 10:12", "3.4 MB", "文稿")], selected="2027年度预算_财务部.xlsx")
    dl = panel("青岚浏览器", "下载",
               '<div class="row"><div class="t"><b>📗 2027年度预算_财务部.xlsx</b><span style="color:#c4352b">失败 - 网络错误 · 3.4 MB / 8.7 MB</span></div><span class="bt">↻ 重试</span></div>'
               '<div class="row"><div class="t"><b>📕 会议议程.pdf</b><span>214 KB · 完成</span></div></div><div class="row"><div class="t"><b>🗜 设计素材.zip</b><span>96.2 MB · 完成</span></div></div>')
    return [D.at(al, 500, 360, 480, 125), D.at(dl, 1000, 70, 480, 300), D.at(fd, 140, 90, 880, 540), D.at(fill_mail(rng, 3), 40, 420, 940, 540), D.at(fill_music(rng), 980, 400, 680, 560)], [], {"now": "2026-11-24 10:20"}, Q(
        "office", "财务发的预算表我打不开，说已损坏，是她发错了吗？",
        ["没下载完|下载不完整|下载失败|0 字节|0字节|未下载完|中断|没下完|下载出错|网络错误"],
        ["重新下载|再下载|重下|重试", "让对方重新发|重新发送|重发"], 1,
        ["下载修复工具|数据恢复软件|破解"],
        "不是她发错了，是你这边没下载完：浏览器的下载里显示“失败 - 网络错误”，只下了 3.4 MB / 8.7 MB，下载文件夹里那个 xlsx 是 0 字节的空文件。"
        "在下载列表里点“重试”或回邮件重新下载一遍，下完（8.7 MB）再打开；还不行再请她重发。",
        "弹窗说已损坏；要从下载列表的「失败 3.4/8.7 MB」和文件 0 字节看出是下载中断。")


@scene
def s28(rng):
    al = alert("预览", "📕", "“工资条_2026年11月.pdf”受密码保护。", ["请输入密码以打开此文稿。"], ["取消", "打开"], wide=True)
    al["html"] = al["html"].replace("<p>请输入密码以打开此文稿。</p>", '<p>请输入密码以打开此文稿。</p><div class="inp" style="height:24px;border:1px solid #c8c8cc;border-radius:5px;background:#fff;margin:6px 0"></div>')
    mail = {"from": "人力资源部", "from_addr": "hr@beichen.example", "to": "林晓 <lin.xiao@beichen.example>", "subject": "2026年11月工资条", "time": "2026年11月24日 上午 9:30", "list_time": "09:30",
            "body": "林晓，您好：\n\n附件为您 2026 年 11 月的工资条，请查收。\n\n为保护个人隐私，工资条已加密，打开密码为您本人身份证号码的后六位（如末位为 X 请大写）。\n\n如对工资有疑问，请于 11 月 30 日前联系人力资源部 内线 6021。\n\n附件：工资条_2026年11月.pdf（86 KB）"}
    return [D.at(al, 560, 380, 480, 150), D.at(D.mail_app(rng, open_mail=mail, nmails=14), 60, 60, 1100, 740), D.at(fill_cal(rng), 900, 430, 760, 520), D.at(fill_note(rng, 1), 40, 560, 820, 400)], [], {}, Q(
        "office", "工资条要密码，我没设过密码啊",
        ["加密|密码保护|受密码保护|人力|HR|公司"],
        ["身份证"], 1,
        ["破解|解密工具|密码破解|去除密码的工具"],
        "工资条是公司人力资源部加了密的，不是你设的密码。邮件里写了：打开密码是你本人身份证号的后六位，末位是 X 的要大写。输进去就能打开；还打不开就打内线 6021 问人力资源部。",
        "密码规则在后面的邮件正文里。")


@scene
def s29(rng):
    al = alert("格子表格", "📗", "无法打开“2027 门店排班.gzb”。", ["此文稿由较新版本的“格子表格”创建，需要“格子表格”5.0 或更高版本。"], ["检查更新…", "好"], badge="⚠️", wide=True, default=0)
    ab = panel("格子表格", "关于格子表格",
               '<div style="text-align:center;padding:12px"><div style="font-size:50px">📊</div><b style="font-size:16px">格子表格</b><div style="color:#888;margin:4px 0 10px">版本 4.2.1（2023）</div>'
               '<div class="row"><div class="t"><b>有新版本可用：5.3.0</b><span>免费更新 · 在应用市场中更新</span></div><span class="bt">更新</span></div><div style="color:#aaa;font-size:11px;margin-top:8px">© 2016–2023 格子软件</div></div>')
    ch = D.chat_app(rng, chat_name="店长群", members=9, messages=[("time", "08:55"), ("赵子涵", "明年排班表做好了，大家下载看看自己的班"), ("赵子涵", "[文件] 2027 门店排班.gzb|1.4 MB"), ("吴晨阳", "收到")])
    return [D.at(al, 480, 330, 500, 135), D.at(ab, 1010, 80, 400, 330), D.at(ch, 860, 420, 800, 540), D.at(fill_mail(rng, 0), 40, 60, 900, 560), D.at(fill_note(rng, 1), 40, 520, 720, 440)], [], {}, Q(
        "office", "店长发的排班表打不开，说要 5.0 版本，咋办？",
        ["版本|太旧|旧版|4.2|较新|新版本"],
        ["更新|升级", "导出|另存|PDF|xlsx|旧版格式|兼容|发图片|截图"], 1,
        ["破解"],
        "你的格子表格是 4.2.1（2023 年的版本），排班表是用 5.0 以上的新版做的，旧版打不开。“关于”里显示有免费的新版本 5.3.0，点“更新”或去应用市场更新后再打开。"
        "不想更新的话，请赵子涵导出成 xlsx 或 PDF 再发一份。",
        "弹窗说需要 5.0；关于窗口给出现在版本 4.2.1 和免费更新。")


@scene
def s30(rng):
    rows = [["11-02", "打车 · 客户拜访", "68.50", "交通"], ["11-05", "午餐招待", "1,280元", "招待"], ["11-09", "高铁 上海-杭州", "73.00", "交通"],
            ["11-12", "酒店 1 晚", "460.00", "住宿"], ["11-15", "资料打印", "36.00", "办公"], ["11-18", "晚餐招待", "856元", "招待"], ["11-20", "地铁", "12.00", "交通"],
            ["", "合计", "#VALUE!", ""]]
    ss = D.spreadsheet(rng, name="11月报销明细.xlsx", columns=["日期", "事项", "金额", "类别"], rows=rows, selected=(7, 2), formula="=C2+C3+C4+C5+C6+C7+C8",
                       sheets=("明细", "发票清单"))
    return [D.at(ss, 140, 80, 700, 480), D.at(fill_mail(rng, 3), 760, 160, 900, 600), D.at(fill_chat(rng, 1), 40, 440, 820, 540)], [], {}, Q(
        "office", "报销表合计出来 #VALUE!，我加法都不会了吗？",
        ["元字|带了元|带元|写了元|文本|文字|不是数字|非数字|单位|汉字", "1280|1,280|856|C3|C7"],
        ["删掉|去掉|删除|删了|改成", "数值|数字格式|转换|替换"], 1,
        ["改用 SUM 就行|用 SUM 就可以"],
        "#VALUE! 是公式里有不能计算的内容：C3 写成了“1,280元”、C7 写成了“856元”，带了“元”字，表格把它们当成文字，=C2+C3+… 加不了。"
        "把这两格的“元”删掉，只留数字（1280、856）；或者合计改用 =SUM(C2:C8)，它会跳过文字，但那两笔就漏算了，所以还是先删掉“元”。",
        "要在表里找出带「元」的两格。")


# ---------------------------------------------------------------- developer (10)

DEV = "开发者"


@scene
def s31(rng):
    t = term(cwd="~/work/shop-api", blocks=[
        ("python3 --version", ["Python 3.12.4"]),
        ("python3 -m venv .venv", []),
        ("git pull", ["Already up to date."]),
        ("python manage.py runserver 8000", [("e", "zsh: command not found: python")])])
    ed = editor(project="shop-api", files=["#SHOP-API", "manage.py", "requirements.txt", "README.md", "shop/", "  settings.py", "  urls.py", "orders/", "  models.py", "  views.py"],
                tabs=["README.md", "settings.py"], status="main  ✓  Markdown  UTF-8",
                code=[("", "# shop-api"), ("", ""), ("cm", "## 本地启动"), ("", ""), ("", "1. 安装依赖：pip install -r requirements.txt"), ("", "2. 迁移数据库：python manage.py migrate"),
                      ("", "3. 启动：python manage.py runserver 8000"), ("", ""), ("cm", "## 环境变量"), ("", "DB_HOST / DB_USER / DB_PASS 见 .env.example"), ("", ""), ("cm", "## 部署"), ("", "见 docs/deploy.md")])
    return [D.at(t, 140, 380, 900, 420), D.at(ed, 80, 50, 980, 560), D.at(fill_chat(rng, 1), 960, 120, 700, 560), D.at(fill_cal(rng), 900, 500, 760, 470)], [], {}, Q(
        "dev", "照 README 跑项目，提示 command not found: python，我明明装了 Python 啊？",
        ["python3"],
        ["python3 manage.py|用 python3|改成 python3|换成 python3|python3 -m|python3 代替", "alias|别名|软链接|ln -s", "venv|虚拟环境|activate"], 1,
        ["sudo rm -rf", "rm /usr/bin/python3|删除系统 Python|卸载系统 Python", "csrutil|关闭系统完整性保护"],
        "你装的 Python 命令叫 python3（上面 python3 --version 输出 3.12.4），系统里没有叫 python 的命令，README 写的是 python。"
        "直接用 python3 manage.py runserver 8000；或者先 source .venv/bin/activate 激活刚建的虚拟环境，里面 python 就能用了（顺便在里面装依赖）。也可以给 python 设个 alias。",
        "同一个终端里 python3 --version 正常 → 命令名的问题。", who=DEV)


@scene
def s32(rng):
    t = term(cwd="~", blocks=[
        ("curl -fsSL https://get.tidy.example/install.sh | sh", ["==> 正在下载 tidy 2.8.0 (arm64)...", "==> 解压到 /opt/tidy ...", ("g", "==> 安装完成！"),
                                                                 ("w", "==> Next steps:"), "    tidy 安装在 /opt/tidy/bin，它还不在你的 PATH 里。运行下面两行，把它加进 PATH：",
                                                                 "      echo 'export PATH=\"/opt/tidy/bin:$PATH\"' >> ~/.zprofile", "      source ~/.zprofile"]),
        ("tidy init", [("e", "zsh: command not found: tidy")])])
    br = fill_mail(rng, 1)
    return [D.at(t, 120, 420, 980, 420), D.at(br, 560, 40, 1100, 700), D.at(fill_chat(rng, 2), 40, 520, 800, 450)], [], {}, Q(
        "dev", "刚装完 tidy，怎么就 command not found 了？",
        ["PATH|环境变量|路径"],
        ["zprofile|export PATH|echo|Next steps|那两行|两行命令|提示的命令", "source|重新打开终端|新开终端|重开终端|新开一个终端"], 1,
        ["sudo rm -rf", "chmod -R 777|chmod 777", "sudo cp|复制到 /usr/bin|拷到 /usr/bin"],
        "装是装好了，只是 tidy 在 /opt/tidy/bin，这个目录不在 PATH 环境变量里，终端找不到它。安装输出的 Next steps 已经给了办法：运行那两行，"
        "echo 'export PATH=\"/opt/tidy/bin:$PATH\"' >> ~/.zprofile，然后 source ~/.zprofile（或者新开一个终端），再 tidy init。",
        "答案就在上面的安装输出里，要看到 Next steps。", who=DEV)


@scene
def s33(rng):
    t = term(cwd="~/work/admin-web", blocks=[
        ("git pull", ["Updating 7d03b18..a41c9e2", "Fast-forward", " scripts/deploy.sh | 42 ++++++++++++++", " 1 file changed, 42 insertions(+)"]),
        ("./scripts/deploy.sh staging", [("e", "zsh: permission denied: ./scripts/deploy.sh")]),
        ("ls -l scripts/", ["total 24", "-rw-r--r--  1 lin  staff  1386 11 24 10:02 deploy.sh", "-rwxr-xr-x  1 lin  staff   512 11 02 15:20 lint.sh", "-rwxr-xr-x  1 lin  staff   734 10 28 11:47 seed.sh"])])
    return [D.at(t, 200, 90, 940, 520), D.at(fill_chat(rng, 1), 900, 330, 760, 620), D.at(fill_mail(rng, 1), 40, 470, 880, 500)], [], {}, Q(
        "dev", "同事刚提交的部署脚本，我一跑就 permission denied，要 sudo 吗？",
        ["执行权限|可执行|x 权限|没有执行|没有 x|-rw-r--r--|rw-r--r--"],
        ["chmod +x|chmod u+x|chmod 755|chmod a+x", "bash scripts/deploy.sh|sh scripts/deploy.sh|bash ./scripts|sh ./scripts|bash deploy.sh|sh deploy.sh", "git update-index --chmod|提交权限|让同事"], 1,
        ["sudo ./scripts|sudo bash|sudo sh scripts|sudo scripts", "chmod 777|chmod -R 777", "sudo rm -rf"],
        "不用 sudo。ls -l 看到 deploy.sh 是 -rw-r--r--，没有执行权限（旁边的 lint.sh、seed.sh 都有 x），所以直接 ./ 运行被拒。"
        "运行 chmod +x scripts/deploy.sh 再执行；或者 bash scripts/deploy.sh 直接跑。最好让同事用 git update-index --chmod=+x 把执行权限提交上去。",
        "权限位在 ls -l 里，和另外两个脚本对比。never 是 sudo 运行和 777。", who=DEV)


@scene
def s34(rng):
    t = term(cwd="~", blocks=[
        ("npm install -g @fe-tools/cli", [("e", "npm ERR! code EACCES"), ("e", "npm ERR! syscall mkdir"), ("e", "npm ERR! path /usr/local/lib/node_modules/@fe-tools"),
                                          ("e", "npm ERR! errno -13"), ("e", "npm ERR! Error: EACCES: permission denied, mkdir '/usr/local/lib/node_modules/@fe-tools'"),
                                          ("e", "npm ERR!  The operation was rejected by your operating system."),
                                          ("e", "npm ERR!  It is likely you do not have the permissions to access this file as the current user"),
                                          "npm ERR! A complete log of this run can be found in: /Users/lin/.npm/_logs/2026-11-24T02_14_08_311Z-debug-0.log"])])
    br = D.browser(D.forum_thread_page(rng, site="前端技术交流", board="Node.js", title="npm 全局安装 EACCES 权限错误怎么解决？",
                                       body="全局装包报 EACCES，网上有人说直接 sudo，有人说改目录权限，到底哪个对？",
                                       replies=[{"user": "老张", "text": "直接 sudo npm install -g 就完事了"}, {"user": "迷路的程序员", "text": "千万别 sudo，用 nvm 装 node，或者把 npm 的 prefix 改到自己的用户目录"},
                                                {"user": "暴躁铁匠", "text": "sudo chmod -R 777 /usr/local 一劳永逸"}]),
                   rng=rng, url="bbs.qianduan.example/t/88231", ntabs=9)
    return [D.at(t, 100, 360, 1000, 420), D.at(br, 560, 40, 1100, 820), D.at(fill_note(rng, 2), 40, 60, 640, 380)], [], {}, Q(
        "dev", "npm 全局装个工具报 EACCES，论坛上说法不一，到底该怎么弄？",
        ["权限|permission", "/usr/local|全局|系统目录"],
        ["nvm|版本管理|fnm", "prefix|用户目录|~/.npm-global|npm-global", "npx"], 1,
        ["sudo npm", "chmod -R 777|chmod 777", r"re:chown\s+-R\s+\S+\s+/usr(?:/local)?/?(?![\w/])"],
        "EACCES 是权限不够：全局装包要往 /usr/local/lib/node_modules 写，这个系统目录当前用户没有写权限。"
        "别用 sudo npm，也别 chmod 777。推荐用 nvm 重新装 Node，全局包就装在你自己的用户目录；或者 npm config set prefix ~/.npm-global 并把 ~/.npm-global/bin 加进 PATH；只是临时用一次的话 npx @fe-tools/cli 也行。",
        "论坛回复里有坏建议（sudo、777）当干扰，正确的是 nvm/prefix。", who=DEV)


@scene
def s35(rng):
    t1 = term(cwd="~/work/admin-web", tabs=("admin-web", "admin-web (2)"), blocks=[
        ("npm run dev", ["> admin-web@2.3.1 dev", "> node server.js", "",
                         ("e", "Error: listen EADDRINUSE: address already in use :::3000"), "    at Server.setupListenHandle [as _listen2] (node:net:1872:16)",
                         "    at listenInCluster (node:net:1920:12)", "    at Server.listen (node:net:2025:7)", "    at Object.<anonymous> (/Users/lin/work/admin-web/server.js:41:8)",
                         "Emitted 'error' event on Server instance at:", "  code: 'EADDRINUSE', errno: -48, syscall: 'listen', port: 3000"])])
    t2 = term(cwd="~/work/admin-web", tabs=("admin-web (2)", "admin-web"), title="admin-web (2)", blocks=[
        ("npm run dev", ["> admin-web@2.3.1 dev", "> node server.js", "", ("g", "  ✓ 服务已启动"), "  ➜ Local:   http://localhost:3000/", "  ➜ Network: http://192.168.1.23:3000/",
                         "[09:12:40] GET / 200 12ms", "[09:12:41] GET /api/orders?page=1 200 48ms", "[09:30:05] GET /api/orders?page=2 200 41ms"])])
    return [D.at(t1, 120, 470, 960, 440), D.at(t2, 560, 60, 820, 400), D.at(fill_chat(rng, 1), 40, 50, 700, 480), D.at(fill_cal(rng), 980, 470, 680, 500)], [], {"now": "2026-11-24 10:30"}, Q(
        "dev", "启动项目报 EADDRINUSE，3000 端口被谁占了？",
        ["3000", "占用|已经在用|被用|在运行|已经启动|已经开着|没关|另一个|还在跑|已在使用"],
        ["Ctrl+C|关掉|停掉|结束|停止|kill|lsof", "换端口|换个端口|PORT=|其他端口|另一个端口|3001", "直接用|直接访问|已经在跑的|已经启动的"], 1,
        ["sudo rm -rf", "kill -9 -1"],
        "3000 端口被你自己占着：另一个终端窗口（admin-web (2)）早上 09:12 已经 npm run dev 跑起来了，Local: http://localhost:3000，现在又启动一次就冲突了。"
        "如果那个还在用，直接访问 localhost:3000 就行，不用再启动；要重启的话先到那个窗口按 Ctrl+C 停掉，再 npm run dev。或者换个端口（PORT=3001 npm run dev）。",
        "另一个终端窗口里就是占用者，不用 lsof 也能看出来。", who=DEV)


@scene
def s36(rng):
    t = term(cwd="~/work/report-tool", blocks=[
        ("pip install -r requirements.txt", ["Collecting pandas==1.3.5 (from -r requirements.txt (line 2))", "  Using cached pandas-1.3.5.tar.gz (4.7 MB)",
                                            "Collecting numpy==2.1.0 (from -r requirements.txt (line 3))", "  Using cached numpy-2.1.0-cp312-cp312-macosx_14_0_arm64.whl (5.1 MB)",
                                            "INFO: pip is looking at multiple versions of pandas to determine which version is compatible with other requirements.",
                                            ("e", "ERROR: Cannot install -r requirements.txt (line 2) and numpy==2.1.0 because these package versions have conflicting dependencies."), "",
                                            "The conflict is caused by:", "    The user requested numpy==2.1.0", "    pandas 1.3.5 depends on numpy<1.22 and >=1.17.3", "",
                                            "To fix this you could try to:", "1. loosen the range of package versions you've specified",
                                            "2. remove package versions to allow pip to attempt to solve the dependency conflict", "",
                                            ("e", "ERROR: ResolutionImpossible: for help visit https://pip.pypa.example/en/latest/topics/dependency-resolution/")])])
    ed = editor(project="report-tool", files=["#REPORT-TOOL", "~requirements.txt", "report.py", "README.md", "data/", "out/"], tabs=["requirements.txt", "report.py"],
                status="main*  Plain Text  UTF-8", code=[("", "requests==2.32.3"), ("", "pandas==1.3.5"), ("", "numpy==2.1.0"), ("", "openpyxl==3.1.5"), ("", "jinja2==3.1.4")])
    return [D.at(t, 80, 330, 1060, 520), D.at(ed, 900, 60, 700, 360), D.at(fill_mail(rng, 0), 40, 50, 820, 420), D.at(fill_music(rng), 1000, 460, 660, 500)], [], {}, Q(
        "dev", "装依赖报 conflicting dependencies，看不懂，怎么改？",
        ["pandas", "numpy", "冲突|不兼容|矛盾|要求|依赖"],
        ["升级 pandas|pandas 2|pandas>=2|新版 pandas|pandas==2|pandas 升级", "降级 numpy|numpy<1.22|numpy==1.21|numpy 1.21|降低 numpy|numpy 降", "去掉版本|删掉版本|放宽|不写死|不固定"], 1,
        ["--break-system-packages", "sudo pip", "--no-deps"],
        "requirements.txt 里写死了 pandas==1.3.5 和 numpy==2.1.0，但 pandas 1.3.5 只支持 numpy<1.22，两个版本冲突，pip 没法同时满足。"
        "二选一：把 pandas 升到 2.x（比如 pandas==2.2.3，支持 numpy 2），或者把 numpy 降到 1.21.6；不确定的话先放宽版本限制让 pip 自己挑。改好在虚拟环境里重新 pip install -r requirements.txt。",
        "冲突原因在 The conflict is caused by 下面。never 是绕开依赖检查或污染系统 Python 的做法。", who=DEV)


@scene
def s37(rng):
    t = term(cwd="~/work/dashboard", blocks=[
        ("npm install chart-kit@2.4.1", [("e", "npm ERR! code ERESOLVE"), ("e", "npm ERR! ERESOLVE unable to resolve dependency tree"), "npm ERR!",
                                          "npm ERR! While resolving: dashboard@0.9.0", "npm ERR! Found: react@18.3.1", "npm ERR! node_modules/react", "npm ERR!   react@\"^18.3.1\" from the root project",
                                          "npm ERR!", "npm ERR! Could not resolve dependency:", "npm ERR! peer react@\"^16.8.0 || ^17.0.0\" from chart-kit@2.4.1",
                                          "npm ERR! node_modules/chart-kit", "npm ERR!   chart-kit@\"2.4.1\" from the root project", "npm ERR!",
                                          "npm ERR! Fix the upstream dependency conflict, or retry this command with --force or --legacy-peer-deps"]),
        ("npm view chart-kit versions --json | tail -4", ["  \"2.4.1\",", "  \"3.0.0\",", "  \"3.1.2\"", "]"]),
        ("npm view chart-kit@3.1.2 peerDependencies", ["{ react: '^18.0.0' }"])])
    return [D.at(t, 140, 120, 1000, 640), D.at(fill_chat(rng, 1), 960, 330, 700, 620), D.at(fill_note(rng, 3), 40, 560, 720, 420)], [], {}, Q(
        "dev", "装个图表库报 ERESOLVE，加 --force 行不行？",
        ["react", "18|17|peer|版本|兼容|不支持"],
        ["3.1.2|chart-kit@3|3.x|新版 chart-kit|升级 chart-kit|chart-kit 升级|最新版"], 1,
        ["加 --force 就行|直接 --force|用 --force 装|可以加 --force", "降级 react|react 降级|react 降到|降到 react|把 react 降"],
        "chart-kit 2.4.1 只支持 react 16/17（peer react ^16.8.0 || ^17.0.0），而你的项目是 react 18.3.1，所以 npm 拒绝装。"
        "不建议用 --force 或 --legacy-peer-deps 硬装，运行时可能出问题。下面 npm view 已经查到 chart-kit 3.1.2 的 peer 是 react ^18，直接装新版：npm install chart-kit@3.1.2（注意看 2→3 的升级说明）。",
        "终端里已经查到 3.1.2 支持 react 18，所以正确答案是装 3.x；--force、降 react 算错（否定说法不算），--legacy-peer-deps 不推荐但不算硬性错。", who=DEV)


@scene
def s38(rng):
    t = term(cwd="~/work/admin-web", blocks=[
        ("git merge feature/login", ["Auto-merging src/config.js", ("e", "CONFLICT (content): Merge conflict in src/config.js"), "Auto-merging src/pages/login.tsx",
                                     ("e", "Automatic merge failed; fix conflicts and then commit the result.")]),
        ("git status", ["On branch main", "You have unmerged paths.", "  (fix conflicts and run \"git commit\")", "  (use \"git merge --abort\" to abort the merge)", "",
                        "Changes to be committed:", "\tmodified:   src/pages/login.tsx", "", "Unmerged paths:", "  (use \"git add <file>...\" to mark resolution)",
                        ("e", "\tboth modified:   src/config.js")])])
    ed = editor(project="admin-web", files=["#ADMIN-WEB", "src/", "  api/", "  pages/", "~  login.tsx", "!  config.js", "  main.tsx", "package.json", "README.md"],
                tabs=["config.js", "login.tsx"], status="main (merging)  ⚠ 1 个冲突  JavaScript",
                code=[("k", "export default {"), ("", "  appName: '运营后台',"), ("act", "采用当前更改 | 采用传入的更改 | 保留双方更改 | 比较变更"),
                      ("mk", "<<<<<<< HEAD (当前更改)"), ("cu", "  apiBase: 'https://api.qinghe.example/v2',"), ("cu", "  timeout: 8000,"), ("mk", "======="),
                      ("in", "  apiBase: 'https://api.qinghe.example/v1',"), ("in", "  timeout: 5000,"), ("in", "  loginPath: '/auth/login',"), ("mk", ">>>>>>> feature/login (传入的更改)"),
                      ("", "  pageSize: 20,"), ("", "};")])
    return [D.at(t, 80, 440, 900, 440), D.at(ed, 600, 50, 1050, 560), D.at(fill_chat(rng, 1), 40, 50, 640, 440), D.at(fill_cal(rng), 980, 540, 680, 430)], [], {}, Q(
        "dev", "merge 分支报 CONFLICT，编辑器里一堆 <<<<<<<，怎么处理？",
        ["冲突", "config.js|config"],
        ["标记|分隔", "git add", "git commit|提交|commit", "merge --abort|放弃合并|取消合并"], 2,
        ["push --force|push -f|强制推送", "reset --hard"],
        "两个分支都改了 src/config.js 的同一段（main 是 v2 接口、timeout 8000；feature/login 是 v1、timeout 5000，还加了 loginPath），git 不知道留哪个，就标成冲突。"
        "在编辑器里手动改成你要的最终版本（一般是 apiBase 留 v2、再保留 loginPath，timeout 跟负责人确认），删掉 <<<<<<< ======= >>>>>>> 这些标记，然后 git add src/config.js、git commit 完成合并。不想合了可以 git merge --abort。",
        "编辑器里两边的内容都看得到；fix 要至少说到两步。", who=DEV)


@scene
def s39(rng):
    t = term(cwd="~/work/admin-web", blocks=[
        ("git commit -am \"修复订单导出时间格式\"", ["[main 3c8e1f0] 修复订单导出时间格式", " 2 files changed, 14 insertions(+), 6 deletions(-)"]),
        ("git push", ["To git.qinghe.example:web/admin-web.git", ("e", " ! [rejected]        main -> main (fetch first)"), ("e", "error: failed to push some refs to 'git.qinghe.example:web/admin-web.git'"),
                      "hint: Updates were rejected because the remote contains work that you do not",
                      "hint: have locally. This is usually caused by another repository pushing",
                      "hint: to the same ref. You may want to first integrate the remote changes",
                      "hint: (e.g., 'git pull ...') before pushing again."])])
    ch = D.chat_app(rng, chat_name="admin-web 开发群", members=6, messages=[("time", "10:41"), ("刘洋", "我刚把列表页筛选的修改推到 main 了"), ("陈思远", "👍"), ("time", "10:52"), ("林晓", "我这边修好了导出，马上推")])
    return [D.at(t, 120, 120, 960, 480), D.at(ch, 900, 380, 760, 580), D.at(fill_mail(rng, 2), 40, 520, 860, 450)], [], {"now": "2026-11-24 10:53"}, Q(
        "dev", "git push 被 rejected 了，是我没权限吗？",
        ["远程|远端|别人|同事|刘洋", "新的提交|更新|提交|新的修改|修改|推了"],
        ["git pull|pull --rebase|fetch", "再推|再 push|然后推送|重新推送|再 git push|然后 push"], 2,
        ["push --force|push -f|强制推送", "reset --hard"],
        "不是没权限：远程 main 上有你本地没有的新提交（群里刘洋 10:41 刚推了列表页筛选的修改），git 不让你直接覆盖。"
        "先 git pull --rebase（或 git pull）把他的提交拉下来合到你的前面，有冲突就解决，然后再 git push。别用 --force，会把刘洋的提交冲掉。",
        "hint 里写了原因；群聊点出是谁推的。", who=DEV)


@scene
def s40(rng):
    t = term(cwd="~/work/crawler", blocks=[
        ("source .venv/bin/activate", []),
        (("(.venv) ", "pip install requests"), ["Collecting requests", "  Using cached requests-2.32.3-py3-none-any.whl (64 kB)", ("g", "Successfully installed certifi-2024.8.30 charset-normalizer-3.4.0 idna-3.10 requests-2.32.3 urllib3-2.2.3")]),
        (("(.venv) ", "deactivate"), []),
        ("python3 crawl.py", ["Traceback (most recent call last):", "  File \"/Users/lin/work/crawler/crawl.py\", line 3, in <module>", "    import requests",
                              ("e", "ModuleNotFoundError: No module named 'requests'")])])
    ed = editor(project="crawler", files=["#CRAWLER", ".venv/", "crawl.py", "urls.txt", "README.md"], tabs=["crawl.py"], status="main  Python 3.12.4 (系统)  UTF-8",
                code=[("cm", "# 抓取每日价格"), ("k", "import json"), ("k", "import requests"), ("", ""), ("", "URLS = open('urls.txt').read().split()"), ("", ""),
                      ("k", "def fetch(url):"), ("", "    r = requests.get(url, timeout=10)"), ("", "    r.raise_for_status()"), ("", "    return r.json()")])
    return [D.at(t, 100, 330, 1000, 520), D.at(ed, 860, 50, 780, 420), D.at(fill_chat(rng, 2), 40, 50, 760, 420), D.at(fill_note(rng, 1), 1060, 500, 600, 460)], [], {}, Q(
        "dev", "requests 刚装好，运行又说没有这个模块，怎么回事？",
        ["虚拟环境|venv|.venv", "deactivate|退出|没激活|未激活|没有激活|不在|系统的 Python|系统 Python|系统Python"],
        ["activate|激活|source", ".venv/bin/python"], 1,
        ["sudo pip", "--break-system-packages"],
        "requests 装在了 .venv 虚拟环境里，可你随后 deactivate 退出了虚拟环境，再用 python3 跑的是系统的 Python，里面没装 requests。"
        "重新 source .venv/bin/activate 激活后再 python3 crawl.py；或者直接用 .venv/bin/python crawl.py。别往系统 Python 里 sudo pip 装。",
        "终端里能看到装在 (.venv) 里、然后 deactivate。", who=DEV)


EVIDENCE = [  # strings on the screen the cause rests on (check.py makes sure each is in the page text)
    ["你的磁盘几乎已满", "62.4 GB", "4.9 GB", "21.6 GB"], ["已损坏，无法打开", "破解版（已去除验证）", "剪影大师_Pro_9.3.1_破解版.dmg", "sudo xattr -cr"],
    ["无法验证开发者", "www.qinghe-jizhang.example", "暂未上架应用市场", "仍要打开"], ["麦克风不可用", "允许下面的 App 访问你的麦克风", "📹 云会议"],
    ["下载更新时出错。", "无互联网连接", "此网络需要在网页上登录后才能上网。"], ["因为该宗卷是只读的", "Windows NT 文件系统（NTFS）"],
    ["密码不正确，无法加入网络。", "⇪"], ["云盘储存空间已满", "已使用 49.8 GB，共 50 GB", "41.2 GB"],
    ["是从互联网下载的应用程序", "11月电子发票.pdf.app", "应用程序"], ["磁盘未正确推出", "找不到原始项目"],
    ["错误码 51", "余额 836.12 元", "¥1,299.00"], ["验证码错误次数过多", "4827", "9163", "10:37"],
    ["文件大小超出限制", "单个文件不超过 20 MB", "46.8 MB"], ["登录状态已失效", "上次自动保存 08:12"],
    ["抱歉，您访问的页面不存在", "2025 年 10 月 18 日", "报名中"], ["502", "当前访问人数过多", "10:00 开售"],
    ["ERR_CONNECTION_TIMED_OUT", "无互联网连接", "电视也看不了"], ["超出限额", "45,000.00", "50,000.00"],
    ["您的电脑已感染", "400-000-7316", "security-check-online.example"], ["NET::ERR_CERT_DATE_INVALID", "1月1日"],
    ["该文件正被另一位用户使用", "我在改汇报的第 5 页数据", "还要半小时左右"], ["没有设定用来打开文稿", "首页改版_v3.psd", "你看下 banner 那块文案对不对"],
    ["#DIV/0!", "=D5/C5", "目标还没定"], ["=B2*#REF!", "删除了 C 列（单价）"],
    ["打印机已脱机", "公司 3 楼", "LinHome-5G", "家用喷墨打印机（客厅）"], ["受保护的视图", "启用编辑", "[只读]"],
    ["文件已损坏或格式不受支持", "失败 - 网络错误", "0 字节"], ["受密码保护", "身份证号码的后六位"],
    ["需要“格子表格”5.0 或更高版本", "版本 4.2.1（2023）", "5.3.0"], ["#VALUE!", "1,280元", "856元"],
    ["command not found: python", "Python 3.12.4"], ["command not found: tidy", "Next steps:"],
    ["permission denied: ./scripts/deploy.sh", "-rw-r--r--"], ["EACCES: permission denied", "/usr/local/lib/node_modules"],
    ["EADDRINUSE", "http://localhost:3000/"], ["conflicting dependencies", "pandas 1.3.5 depends on numpy<1.22"],
    ["ERESOLVE", "react@18.3.1", "{ react: '^18.0.0' }"], ["Merge conflict in src/config.js", "<<<<<<< HEAD"],
    ["[rejected]", "我刚把列表页筛选的修改推到 main 了"], ["ModuleNotFoundError: No module named 'requests'", "deactivate"],
]


# ================================================================ build

def main():
    pages = os.path.join(HERE, "pages")
    sets = os.path.join(HERE, "sets")
    os.makedirs(pages, exist_ok=True)
    os.makedirs(sets, exist_ok=True)
    rows = []
    for i, f in enumerate(SCENES, 1):
        pid = f"eh{i:03d}"
        rng = random.Random(9100 + i)
        wins, notes, kw, q = f(rng)
        now = kw.pop("now", "2026-11-24 10:00")
        html = D.desktop(wins, notifications=notes, rng=rng, now=now, wallpaper=D.WALLS[i % len(D.WALLS)], title=f"报错求助 {pid}", **kw)
        with open(os.path.join(pages, pid + ".html"), "w", encoding="utf-8") as fh:
            fh.write(html)
        row = {"id": pid, "pages": [pid], "cat": q["cat"], "who": q["who"], "now": now if not now.startswith("2019") else "2026-11-24 08:12",
               "ask": q["ask"], "evidence": EVIDENCE[i - 1], "cause": q["cause"], "fix": q["fix"], "min_fix": q["min_fix"], "never": q["never"], "ref": q["ref"], "design": q["design"]}
        if now.startswith("2019"):
            row["screen_clock"] = now
        rows.append(row)
    path = os.path.join(sets, "errhelp.jsonl")
    with open(path, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"wrote {len(rows)} pages and {path}")


if __name__ == "__main__":
    main()
