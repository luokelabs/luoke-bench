"""Phone screenshot templates for the screen-history set (390 x 844 at 2x, first screen only).

Every template takes the screen's data dict `p` (with `time` = "2026-11-19 15:20", the moment the screenshot was taken)
and returns a whole HTML page. The status bar shows that time. Content is what the data says plus filler drawn from the
neutral pools below (no dates, amounts or names that could answer a question). Standard library only.
"""
import datetime as _dt
import html as _html
import random

FONT = '"PingFang SC", "Hiragino Sans GB", sans-serif'
WEEK = "一二三四五六日"


def e(s):
    return _html.escape(str(s), quote=True)


def br(s):
    return e(s).replace("\n", "<br>")


def hue(s):
    return sum(ord(c) * (i + 7) for i, c in enumerate(str(s))) % 360


def day(t):
    return _dt.date.fromisoformat(t[:10])


def wk(t):
    return "周" + WEEK[day(t).weekday()]


def hm(t):
    return t[11:16]


def page(title, css, body, bg="#fff"):
    return (f'<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="shot" content="phone">'
            f'<meta name="shot-full" content="no"><title>{e(title)}</title><style>*{{box-sizing:border-box;margin:0;padding:0}}'
            f'body{{font-family:{FONT};-webkit-font-smoothing:antialiased;width:390px;height:844px;overflow:hidden;background:{bg};'
            f'position:relative;color:#111}}{BASE_CSS}{css}</style></head><body>{body}</body></html>')


BASE_CSS = """
.sb{height:47px;display:flex;justify-content:space-between;align-items:center;padding:6px 26px 0 34px;font-size:16px;font-weight:600;flex:none}
.sbi{display:flex;align-items:center;gap:5px;font-size:13px;font-weight:600}
.sig{display:inline-flex;align-items:flex-end;gap:1.5px;height:11px}.sig s{display:block;width:3px;background:currentColor;border-radius:1px}
.sig s:nth-child(1){height:4px}.sig s:nth-child(2){height:6px}.sig s:nth-child(3){height:8px}.sig s:nth-child(4){height:10.5px}
.bat{display:inline-block;width:24px;height:12px;border:1.2px solid currentColor;border-radius:3.5px;padding:1px;opacity:.9;position:relative}
.bat s{display:block;height:100%;background:currentColor;border-radius:1.5px}
.bat:after{content:"";position:absolute;right:-3.5px;top:3px;width:2px;height:4px;background:currentColor;border-radius:0 1px 1px 0}
.home{position:absolute;left:0;right:0;bottom:0;height:30px;display:flex;justify-content:center;align-items:center}.home i{width:134px;height:5px;border-radius:3px;background:#111}
.nav{height:44px;display:flex;align-items:center;justify-content:space-between;padding:0 14px;font-size:17px}
.nav b{font-weight:600;font-size:17px;max-width:250px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.nav span{font-size:16px;color:#333;min-width:40px}
.nav span:last-child{text-align:right}
.tabbar{position:absolute;left:0;right:0;bottom:0;display:flex;border-top:.5px solid #d8d8d8;background:#fafafa;padding:6px 0 26px}
.tabbar div{flex:1;text-align:center;font-size:10.5px;color:#999}.tabbar div b{display:block;font-size:20px;font-weight:400;line-height:25px}
.tabbar div.cur{color:var(--ac,#007aff)}
.av{display:inline-flex;align-items:center;justify-content:center;color:#fff;font-weight:600;flex:none}
"""


def sbar(t, color="#000", net="5G", batt=None):
    b = batt if batt is not None else 40 + hue(t) % 55
    return (f'<div class="sb" style="color:{color}"><span>{e(hm(t))}</span><span class="sbi"><i class="sig"><s></s><s></s><s></s><s></s></i>'
            f'{net}<i class="bat"><s style="width:{b}%"></s></i></span></div>')


def avatar(name, size=40, radius="6px"):
    ch = str(name)[-2:] if len(str(name)) in (2, 3) else str(name)[:1]
    fs = int(size * (0.34 if len(ch) > 1 else 0.44))
    return (f'<span class="av" style="width:{size}px;height:{size}px;border-radius:{radius};font-size:{fs}px;'
            f'background:hsl({hue(name)},40%,58%)">{e(ch)}</span>')


def tabbar(tabs, cur, ac="#007aff"):
    return ('<div class="tabbar" style="--ac:%s">' % ac + "".join(
        f'<div class="{"cur" if i == cur else ""}"><b>{ic}</b>{e(n)}</div>' for i, (ic, n) in enumerate(tabs)) + "</div>")


# ------------------------------------------------------------------------------------------------ chat

CHAT_CSS = """
.top{position:absolute;left:0;right:0;top:0;z-index:2}
.msgs{position:absolute;left:0;right:0;top:91px;bottom:84px;padding:0 12px;display:flex;flex-direction:column;justify-content:flex-end;overflow:hidden}
.tm{text-align:center;font-size:12px;color:#a0a0a0;margin:10px 0 4px}
.sys{text-align:center;font-size:12px;color:#888;margin:6px 30px;background:rgba(0,0,0,.05);border-radius:4px;padding:3px 8px}
.m{display:flex;gap:9px;margin:7px 0;align-items:flex-start}.m.me{flex-direction:row-reverse}
.who{font-size:11.5px;color:#999;margin:0 0 2px 2px}
.bb{padding:9px 12px;border-radius:6px;font-size:15.5px;line-height:1.5;max-width:262px;word-break:break-all;background:#fff}
.m.me .bb{background:var(--me);color:var(--mec)}
.card{background:#fff;border-radius:6px;width:230px;padding:10px 12px;font-size:14px}.card .s{font-size:12px;color:#999;margin-top:4px;border-top:1px solid #eee;padding-top:4px}
.tf{width:220px;border-radius:6px;padding:11px 12px;color:#fff;background:#f39b3b;font-size:13px}.tf b{display:block;font-size:17px}.tf .s{border-top:1px solid rgba(255,255,255,.35);margin-top:7px;padding-top:4px;font-size:11px;opacity:.9}
.tf.done{background:#f8cf9f}
.pic{width:150px;height:110px;border-radius:6px;display:flex;align-items:center;justify-content:center;font-size:40px}
.inp{position:absolute;left:0;right:0;bottom:0;height:84px;display:flex;align-items:flex-start;gap:10px;padding:9px 10px;border-top:.5px solid #d6d6d6}
.inp div{flex:1;height:38px;background:#fff;border-radius:6px}.inp span{font-size:24px;color:#333;line-height:38px}
"""


def t_chat(p):
    style = p.get("style", "green")
    bg, me, mec, rad = {"green": ("#ededed", "#95ec69", "#111", "6px"), "blue": ("#f4f6fa", "#2f7cf6", "#fff", "50%"),
                        "yellow": ("#f2f2f2", "#ffe15a", "#111", "8px")}[style]
    t = p["time"]
    out = [f'<div class="top" style="background:{bg}">{sbar(t)}<div class="nav"><span>‹ {e(p.get("back", ""))}</span>'
           f'<b>{e(p["title"])}{"（" + str(p["members"]) + "）" if p.get("members") else ""}</b><span>⋯</span></div></div><div class="msgs">']
    for m in p["msgs"]:
        if m[0] == "time":
            out.append(f'<div class="tm">{e(m[1])}</div>')
            continue
        if m[0] == "sys":
            out.append(f'<div class="sys">{e(m[1])}</div>')
            continue
        who, body = m[0], m[1]
        isme = who == "me"
        name = p.get("me", "我") if isme else who
        if isinstance(body, tuple):
            if body[0] == "tf":       # transfer: ("tf", amount, note, done?)
                body = (f'<div class="tf{" done" if len(body) > 3 and body[3] else ""}"><b>¥{e(body[1])}</b>{e(body[2])}'
                        f'<div class="s">{"已被接收" if len(body) > 3 and body[3] else "转账"}</div></div>')
            elif body[0] == "pic":
                body = f'<div class="pic" style="background:hsl({hue(body[1])},35%,80%)">{e(body[1])}</div>'
            else:                     # card: ("card", title, sub)
                body = f'<div class="card">{br(body[1])}<div class="s">{e(body[2])}</div></div>'
        else:
            body = f'<div class="bb">{br(body)}</div>'
        whoh = f'<div class="who">{e(name)}</div>' if p.get("group") and not isme else ""
        out.append(f'<div class="m{" me" if isme else ""}">{avatar(name, 40, rad)}<div>{whoh}{body}</div></div>')
    out.append(f'</div><div class="inp" style="background:{bg}"><span>🎙</span><div></div><span>☺</span><span>⊕</span></div><div class="home"><i></i></div>')
    tight = ".bb{font-size:14px;padding:6px 10px;line-height:1.45}.m{margin:4px 0}.tm{margin:6px 0 2px}.av{width:34px!important;height:34px!important}" if p.get("compact") else ""
    return page(p["title"], CHAT_CSS + tight + f"body{{--me:{me};--mec:{mec}}}", "".join(out), bg)


# ------------------------------------------------------------------------------------------------ chat list

LIST_CSS = """
.hd2{background:#ededed}.hd2 .nav b{font-size:17px}
.sr{margin:4px 10px 8px;height:36px;background:#fff;border-radius:6px;color:#aaa;font-size:15px;display:flex;align-items:center;justify-content:center}
.it{display:flex;gap:12px;padding:10px 14px;align-items:center;background:#fff;position:relative}
.it+.it:before{content:"";position:absolute;left:70px;right:0;top:0;border-top:.5px solid #e5e5e5}
.it.pin{background:#f7f7f7}
.it .c{flex:1;min-width:0}.it .r1{display:flex;justify-content:space-between}.it .r1 b{font-weight:500;font-size:16px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.it .r1 span{font-size:12px;color:#b0b0b0;flex:none;margin-left:6px}.it .lm{font-size:13.5px;color:#999;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;margin-top:3px}
.it em{position:absolute;left:46px;top:5px;background:#f43f3b;color:#fff;font-style:normal;font-size:11px;border-radius:9px;padding:0 5px;line-height:17px;min-width:17px;text-align:center}
"""


def t_chatlist(p):
    t = p["time"]
    rows = []
    for i, c in enumerate(p["chats"]):
        name, last, when, unread = c[:4]
        badge = f"<em>{unread}</em>" if unread else ""
        rows.append(f'<div class="it{" pin" if i < p.get("pinned", 1) else ""}">{avatar(name, 48)}{badge}<div class="c"><div class="r1"><b>{e(name)}</b>'
                    f'<span>{e(when)}</span></div><div class="lm">{e(last)}</div></div></div>')
    body = (f'<div class="hd2">{sbar(t)}<div class="nav"><span></span><b>{e(p.get("app", "知了"))}({p.get("total", 12)})</b><span>⊕</span></div>'
            f'<div class="sr">🔍 搜索</div></div>{"".join(rows)}'
            + tabbar([("💬", "消息"), ("👥", "通讯录"), ("🧭", "发现"), ("👤", "我")], 0, "#2fb36b"))
    return page("消息", LIST_CSS, body, "#fff")


# ------------------------------------------------------------------------------------------------ lock screen

LOCK_CSS = """
body{color:#fff}
.ck{text-align:center;margin-top:24px}.ck .d{font-size:19px;font-weight:500;opacity:.92}.ck .t{font-size:86px;font-weight:600;line-height:1.05;letter-spacing:-1px}
.wd{display:flex;justify-content:center;gap:10px;margin-top:8px;font-size:13px;opacity:.9}.wd span{background:rgba(255,255,255,.18);padding:3px 10px;border-radius:12px}
.ns{position:absolute;left:10px;right:10px;bottom:100px}
.n{background:rgba(245,245,247,.82);color:#111;border-radius:20px;padding:11px 14px;margin-top:8px;display:flex;gap:10px}
.n .ic{width:36px;height:36px;border-radius:9px;display:flex;align-items:center;justify-content:center;font-size:19px;flex:none}
.n .c{flex:1;min-width:0}.n .h{display:flex;justify-content:space-between;font-size:13px;color:#555}.n .h b{color:#111;font-size:14.5px}
.n .bd{font-size:14px;line-height:1.4;margin-top:1px}
.lk{position:absolute;bottom:40px;left:46px;right:46px;display:flex;justify-content:space-between}.lk span{width:50px;height:50px;border-radius:50%;background:rgba(0,0,0,.3);display:flex;align-items:center;justify-content:center;font-size:21px}
"""
WALL = ["linear-gradient(170deg,#21334d 0%,#4e6a8f 45%,#c98f7a 100%)", "linear-gradient(160deg,#1f3d3a 0%,#477a6c 50%,#d7c49a 100%)",
        "radial-gradient(120% 80% at 30% 0%,#f0a6a0 0%,#8a5a9e 45%,#2a2d5c 100%)", "linear-gradient(180deg,#0f2027 0%,#2c5364 60%,#7ba7b8 100%)"]


def t_lock(p):
    t = p["time"]
    d = day(t)
    ns = []
    for n in p["notes"]:
        app, icon, color, title, body, when = n
        ns.append(f'<div class="n"><div class="ic" style="background:{color}">{e(icon)}</div><div class="c"><div class="h"><span>{e(app)}</span><span>{e(when)}</span></div>'
                  f'<b>{e(title)}</b><div class="bd">{br(body)}</div></div></div>')
    wx = p.get("weather", ("☁️ 12°", "空气 良"))
    body = (f'{sbar(t, "#fff")}<div class="ck"><div class="d">{d.month}月{d.day}日 星期{WEEK[d.weekday()]}</div><div class="t">{e(hm(t))}</div>'
            f'<div class="wd"><span>{e(wx[0])}</span><span>{e(wx[1])}</span></div></div>'
            f'<div class="ns">{"".join(ns)}</div><div class="lk"><span>🔦</span><span>📷</span></div><div class="home"><i style="background:#fff"></i></div>')
    return page("锁屏", LOCK_CSS, body, WALL[hue(t) % len(WALL)])


# ------------------------------------------------------------------------------------------------ product page

SHOP_CSS = """
.img{height:330px;display:flex;align-items:center;justify-content:center;font-size:120px;position:relative}
.img .bk{position:absolute;top:52px;left:12px;width:32px;height:32px;border-radius:50%;background:rgba(0,0,0,.3);color:#fff;font-size:18px;display:flex;align-items:center;justify-content:center}
.img .ix{position:absolute;right:12px;bottom:10px;background:rgba(0,0,0,.35);color:#fff;font-size:12px;padding:1px 8px;border-radius:10px}
.pz{background:linear-gradient(90deg,#ff4d4f,#ff7a45);color:#fff;padding:8px 14px;display:flex;align-items:flex-end;justify-content:space-between}
.pz .a{font-size:13px}.pz .a b{font-size:30px}.pz .a s{opacity:.75;margin-left:6px;font-size:13px}.pz .r{font-size:12px;text-align:right;opacity:.95}
.fin{background:#fff3f0;color:#e53935;padding:6px 14px;font-size:13.5px;display:flex;justify-content:space-between}.fin b{font-size:16px}
.cps{display:flex;gap:6px;padding:8px 14px 0;flex-wrap:wrap}.cps span{border:1px solid #ffb3a7;color:#e53935;font-size:11.5px;padding:0 6px;border-radius:3px}
.tt{padding:8px 14px 4px;font-size:16px;font-weight:600;line-height:1.4}
.ms{display:flex;justify-content:space-between;padding:0 14px 8px;font-size:12px;color:#999}
.sec{background:#fff;margin-top:8px;padding:9px 14px;font-size:13.5px}.sec .r{display:flex;gap:14px;padding:4px 0}.sec .r b{color:#999;font-weight:400;width:40px;flex:none}
.rv{padding:4px 0;font-size:13px;line-height:1.45}.rv b{font-weight:500;color:#555;margin-right:6px}
.bt{position:absolute;left:0;right:0;bottom:0;background:#fff;display:flex;gap:8px;align-items:center;padding:8px 12px 28px;border-top:.5px solid #e5e5e5}
.bt .ic{font-size:11px;color:#666;text-align:center;width:40px}.bt .ic b{display:block;font-size:19px;font-weight:400}
.bt .b1,.bt .b2{flex:1;height:40px;border-radius:20px;color:#fff;display:flex;align-items:center;justify-content:center;font-size:15px}
.bt .b1{background:#ffb02e}.bt .b2{background:#ff4d4f}
"""


def t_shop(p):
    t = p["time"]
    cps = "".join(f"<span>{e(c)}</span>" for c in p.get("coupons", []))
    fin = (f'<div class="fin"><span>{e(p.get("fin_label", "券后到手价"))} <b>¥{e(p["final"])}</b></span><span>{e(p.get("fin_note", ""))}</span></div>'
           if p.get("final") else "")
    specs = "".join(f'<div class="r"><b>{e(k)}</b><span>{e(v)}</span></div>' for k, v in p.get("specs", []))
    rv = "".join(f'<div class="rv"><b>{e(u)}</b>{e(x)}</div>' for u, x in p.get("reviews", []))
    body = (f'<div class="img" style="background:hsl({hue(p["title"])},28%,90%)"><div style="position:absolute;top:0;left:0;right:0">{sbar(t)}</div>'
            f'<span class="bk">‹</span>{e(p.get("emoji", "📦"))}<span class="ix">1/{p.get("npics", 6)}</span></div>'
            f'<div class="pz"><div class="a">¥<b>{e(p["price"])}</b>{"<s>¥" + e(p["orig"]) + "</s>" if p.get("orig") else ""}</div>'
            f'<div class="r">{e(p.get("promo", "限时特惠"))}<br>{e(p.get("sales", ""))}</div></div>{fin}<div class="cps">{cps}</div>'
            f'<div class="tt">{e(p["title"])}</div><div class="ms"><span>{e(p.get("ship", "快递 免运费"))}</span><span>{e(p.get("from", ""))}</span></div>'
            f'<div class="sec">{specs}</div><div class="sec"><b style="font-size:14px">评价（{e(p.get("nrev", "2000+"))}）</b>{rv}</div>'
            f'<div class="sec" style="display:flex;justify-content:space-between"><span>🏪 {e(p["shop"])}</span><span style="color:#999">{e(p.get("score", "描述 4.8 服务 4.8"))}</span></div>'
            f'<div class="bt"><div class="ic"><b>🏪</b>店铺</div><div class="ic"><b>💬</b>客服</div><div class="ic"><b>🛒</b>购物车</div>'
            f'<div class="b1">加入购物车</div><div class="b2">{e(p.get("buy", "立即购买"))}</div></div>')
    return page(p["title"], SHOP_CSS, body, "#f4f4f4")


# ------------------------------------------------------------------------------------------------ receipts (pay / order / ride / booking)

REC_CSS = """
.hdr{color:#fff;padding-bottom:22px}
.st{text-align:center;padding-top:8px}.st .ok{width:56px;height:56px;border-radius:50%;background:rgba(255,255,255,.22);display:inline-flex;align-items:center;justify-content:center;font-size:30px}
.st b{display:block;font-size:19px;margin-top:8px}.st .amt{font-size:38px;font-weight:700;margin-top:4px}.st .sub{font-size:13px;opacity:.9;margin-top:4px}
.box{background:#fff;margin:10px 12px;border-radius:12px;padding:6px 14px}
.row{display:flex;justify-content:space-between;gap:16px;padding:9px 0;font-size:14px;border-bottom:.5px solid #f0f0f0}.row:last-child{border:none}
.row span:first-child{color:#888;flex:none}.row span:last-child{text-align:right}
.itm{display:flex;gap:10px;padding:10px 0;border-bottom:.5px solid #f0f0f0}.itm .ph{width:64px;height:64px;border-radius:8px;display:flex;align-items:center;justify-content:center;font-size:32px;flex:none}
.itm .c{flex:1;font-size:14px;line-height:1.4}.itm .c i{font-style:normal;color:#999;font-size:12px;display:block}.itm .pr{font-size:14px;text-align:right}
.btns{display:flex;gap:10px;margin:12px}.btns span{flex:1;height:40px;border-radius:20px;border:1px solid #ccc;display:flex;align-items:center;justify-content:center;font-size:14px;background:#fff}
.btns span.p{border-color:var(--c);color:var(--c)}
.rec h4{font-size:14px;color:#666;text-align:center;margin:6px 0}.rec .g{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin:0 12px}
.rec .g div{background:#fff;border-radius:8px;overflow:hidden;font-size:12.5px}.rec .g .im{height:92px;display:flex;align-items:center;justify-content:center;font-size:36px}
.rec .g p{padding:5px 8px 0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.rec .g b{display:block;color:#ff4d4f;padding:2px 8px 6px}
.note{margin:0 14px;font-size:12px;color:#999;line-height:1.6}
.map{height:200px;position:relative;overflow:hidden;background:#e8eef0}
.map .rd{position:absolute;background:#fff}.map .rt{position:absolute;border:4px solid #2fb36b;border-radius:30px}
.map .pin{position:absolute;font-size:11px;background:#fff;padding:2px 7px;border-radius:10px;box-shadow:0 1px 4px rgba(0,0,0,.2)}
.big{font-size:15px;line-height:1.5;padding:12px 0;border-bottom:.5px solid #f0f0f0}.big b{display:block;font-size:20px}
.dot{display:flex;gap:8px;align-items:center;font-size:15px;padding:5px 0}.dot i{width:8px;height:8px;border-radius:50%;flex:none}
"""
REC_POOL = [("🧦", "加厚羊毛袜 5双装", "39.9"), ("🧴", "护手霜 冬季保湿", "29.9"), ("🔋", "迷你充电宝 10000mAh", "69"), ("☕", "挂耳咖啡 30包", "49.9"),
            ("🧣", "针织围巾 纯色", "59"), ("🥛", "全脂纯牛奶 24盒", "62.9"), ("🪴", "桌面绿植 小盆栽", "19.9"), ("🎧", "有线耳机 type-c", "35"),
            ("🧤", "触屏手套 加绒", "25.8"), ("🍫", "黑巧克力 85%", "28"), ("🕯", "香薰蜡烛 木质调", "45"), ("🧻", "抽纸 24包整箱", "52.9")]


def rows_html(rows):
    return "".join(f'<div class="row"><span>{e(k)}</span><span>{br(v)}</span></div>' for k, v in rows)


def t_receipt(p):
    """look: pay | order | ride | booking. Fields: app, color, status, amount?, sub?, item? (emoji, name, spec, price), rows, notice?."""
    t = p["time"]
    look = p.get("look", "pay")
    c = p.get("color", {"pay": "#1aad5f", "order": "#ff5a36", "ride": "#2fb36b", "booking": "#2f6fde"}[look])
    rng = random.Random(p["time"] + p.get("status", ""))
    head = f'<div class="nav" style="color:#fff"><span>‹</span><b>{e(p["app"])}</b><span>{e(p.get("navr", "⋯"))}</span></div>'
    out = []
    if look == "ride":
        streets = "".join(f'<span class="rd" style="left:{rng.randint(0, 360)}px;top:0;bottom:0;width:{rng.choice([6, 10])}px"></span>' for _ in range(5)) + \
                  "".join(f'<span class="rd" style="top:{rng.randint(0, 190)}px;left:0;right:0;height:{rng.choice([6, 10])}px"></span>' for _ in range(5))
        out.append(f'<div class="map">{streets}<div class="rt" style="left:60px;top:60px;width:250px;height:100px;border-top-color:transparent;border-left-color:transparent"></div>'
                   f'<span class="pin" style="left:20px;top:40px">起 {e(p["from"])}</span><span class="pin" style="left:200px;top:150px">终 {e(p["to"])}</span>'
                   f'<div style="position:absolute;top:0;left:0;right:0">{sbar(t)}</div></div>')
        out.append(f'<div class="box"><div class="big">{e(p["status"])}<b>¥{e(p["amount"])}</b></div>'
                   f'<div class="dot"><i style="background:#2fb36b"></i>{e(p["from"])}</div><div class="dot"><i style="background:#ff5a36"></i>{e(p["to"])}</div>'
                   f'{rows_html(p.get("rows", []))}</div>')
    else:
        amt = f'<div class="amt">{"¥" if p.get("amount") and str(p["amount"])[0].isdigit() else ""}{e(p.get("amount", ""))}</div>' if p.get("amount") else ""
        out.append(f'<div class="hdr" style="background:{c}">{sbar(t, "#fff")}{head}<div class="st"><span class="ok">{e(p.get("icon", "✓"))}</span>'
                   f'<b>{e(p["status"])}</b>{amt}<div class="sub">{br(p.get("sub", ""))}</div></div></div>')
        box = ""
        if p.get("item"):
            em, name, spec, price = p["item"]
            box += (f'<div class="itm"><div class="ph" style="background:hsl({hue(name)},30%,90%)">{e(em)}</div><div class="c">{e(name)}<i>{e(spec)}</i></div>'
                    f'<div class="pr">{e(price)}</div></div>')
        if p.get("big"):
            box += f'<div class="big">{br(p["big"][0])}<b>{e(p["big"][1])}</b></div>'
        out.append(f'<div class="box">{box}{rows_html(p.get("rows", []))}</div>')
    if p.get("notice"):
        out.append(f'<div class="note">{br(p["notice"])}</div>')
    out.append(f'<div class="btns" style="--c:{c}">' + "".join(f'<span class="{"p" if i == len(p.get("btns", ["完成"])) - 1 else ""}">{e(b)}</span>'
                                                         for i, b in enumerate(p.get("btns", ["完成"]))) + "</div>")
    if p.get("recommend"):
        items = rng.sample(REC_POOL, 4)
        out.append('<div class="rec"><h4>—— 为你推荐 ——</h4><div class="g">' + "".join(
            f'<div><div class="im" style="background:hsl({hue(n)},30%,92%)">{em}</div><p>{e(n)}</p><b>¥{pr}</b></div>' for em, n, pr in items) + "</div></div>")
    return page(p["app"], REC_CSS, "".join(out), "#f3f4f6")


# ------------------------------------------------------------------------------------------------ takeout order

TK_CSS = """
.tk{background:linear-gradient(180deg,#ffd43b 0,#ffd43b 150px,#f4f4f4 150px)}
.tks{padding:0 16px}.tks b{font-size:23px;display:block}.tks span{font-size:13px;color:#555}
.card2{background:#fff;border-radius:12px;margin:10px 10px;padding:10px 14px;font-size:14px}
.card2 h3{font-size:15px;display:flex;justify-content:space-between;padding-bottom:6px;border-bottom:.5px solid #eee}.card2 h3 span{font-weight:400;color:#999;font-size:13px}
.li{display:flex;justify-content:space-between;padding:6px 0}.li i{font-style:normal;color:#999;margin-left:6px}
.li.s{color:#666;font-size:13px}.li.t{border-top:.5px solid #eee;margin-top:4px;padding-top:8px;font-weight:600}
.rd{display:flex;gap:10px;align-items:center}.rd .c{flex:1;font-size:13px;color:#666}.rd .c b{font-size:15px;color:#111;display:block}
.rd span{width:34px;height:34px;border-radius:50%;background:#f4f4f4;display:flex;align-items:center;justify-content:center}
"""


def t_takeout(p):
    t = p["time"]
    items = "".join(f'<div class="li"><span>{e(n)}<i>×{q}</i></span><span>¥{e(pr)}</span></div>' for n, q, pr in p["items"])
    fees = "".join(f'<div class="li s"><span>{e(k)}</span><span>{e(v)}</span></div>' for k, v in p.get("fees", []))
    rider = (f'<div class="card2 rd">{avatar(p["rider"], 40, "50%")}<div class="c"><b>骑手 {e(p["rider"])}</b>{e(p.get("rider_note", ""))}</div><span>💬</span><span>📞</span></div>'
             if p.get("rider") else "")
    body = (f'<div class="tk">{sbar(t)}<div class="nav"><span>‹</span><b></b><span>客服</span></div><div class="tks"><b>{e(p["status"])}</b>'
            f'<span>{e(p.get("status_sub", ""))}</span></div><div style="height:22px"></div>{rider}'
            f'<div class="card2"><h3>{e(p["shop"])} ›<span>{e(p.get("shop_sub", ""))}</span></h3>{items}{fees}'
            f'<div class="li t"><span>实付</span><span>¥{e(p["paid"])}</span></div></div>'
            f'<div class="card2">{"".join(f"<div class=li><span style=color:#888>{e(k)}</span><span style=text-align:right>{br(v)}</span></div>" for k, v in p.get("rows", []))}</div>'
            f'<div class="card2" style="display:flex;justify-content:space-around;color:#666;font-size:13px"><span>再来一单</span><span>评价</span><span>申请售后</span><span>开发票</span></div></div>')
    return page(p.get("app", "外卖"), TK_CSS, body, "#f4f4f4")


# ------------------------------------------------------------------------------------------------ parcel tracking

EX_CSS = """
.exh{background:#fff;padding-bottom:10px}
.exi{display:flex;gap:12px;padding:6px 16px;align-items:center}.exi .ph{width:58px;height:58px;border-radius:8px;display:flex;align-items:center;justify-content:center;font-size:30px}
.exi b{font-size:20px;display:block}.exi span{font-size:13px;color:#777}
.cr{display:flex;gap:10px;align-items:center;background:#fff;margin:8px 0;padding:10px 16px;font-size:13.5px}.cr .c{flex:1}.cr .c b{display:block;font-size:15px}
.tl{background:#fff;padding:12px 16px 12px 40px;position:relative}
.ev{position:relative;padding:0 0 14px 0;font-size:14px;line-height:1.45;color:#888}
.ev:before{content:"";position:absolute;left:-19px;top:6px;width:9px;height:9px;border-radius:50%;background:#ccc}
.ev:after{content:"";position:absolute;left:-15px;top:17px;bottom:-4px;width:1px;background:#e2e2e2}
.ev:last-child:after{display:none}
.ev.on{color:#111}.ev.on:before{background:var(--c);width:13px;height:13px;left:-21px;top:4px}
.ev i{display:block;font-style:normal;font-size:12px;color:#aaa;margin-top:2px}
"""


def t_express(p):
    t = p["time"]
    c = p.get("color", "#1677ff")
    evs = "".join(f'<div class="ev{" on" if i == 0 else ""}">{br(x)}<i>{e(w)}</i></div>' for i, (w, x) in enumerate(p["events"]))
    cour = (f'<div class="cr">{avatar(p["courier"][0], 40, "50%")}<div class="c"><b>{e(p["courier"][0])}</b>{e(p["courier"][1])}</div><span style="font-size:20px">📞</span></div>'
            if p.get("courier") else "")
    body = (f'<div class="exh">{sbar(t)}<div class="nav"><span>‹</span><b>{e(p["carrier"])}</b><span>⋯</span></div>'
            f'<div class="exi"><div class="ph" style="background:hsl({hue(p["item"])},30%,90%)">{e(p.get("emoji", "📦"))}</div><div><b style="color:{c}">{e(p["status"])}</b>'
            f'<span>{e(p["item"])}</span><br><span>运单号 {e(p["no"])}　复制</span></div></div></div>{cour}<div class="tl" style="--c:{c}">{evs}</div>')
    return page(p["carrier"], EX_CSS, body, "#f4f5f7")


# ------------------------------------------------------------------------------------------------ ticket (flight / train)

TI_CSS = """
.thd{color:#fff;padding-bottom:70px}
.tst{padding:4px 18px;font-size:22px;font-weight:600}.tst span{display:block;font-size:13px;font-weight:400;opacity:.9;margin-top:2px}
.tc{background:#fff;margin:-60px 12px 0;border-radius:14px;padding:14px 16px;box-shadow:0 2px 10px rgba(0,0,0,.06)}
.tc .dt{font-size:13px;color:#666;display:flex;justify-content:space-between}
.rt{display:flex;align-items:center;justify-content:space-between;margin:10px 0}.rt div{text-align:center}.rt b{display:block;font-size:30px;font-weight:600}.rt span{font-size:13.5px;color:#444}
.rt .mid{flex:1;font-size:12px;color:#999;padding:0 8px}.rt .mid i{display:block;border-top:1px solid #ccc;margin:4px 0;font-style:normal}
.sec2{background:#fff;margin:10px 12px;border-radius:14px;padding:4px 16px}
.chg{margin:10px 12px;background:#fff4e5;color:#b45309;border-radius:10px;padding:10px 12px;font-size:13.5px;line-height:1.5}
"""


def t_ticket(p):
    t = p["time"]
    c = p.get("color", "#2f6fde")
    chg = f'<div class="chg">{br(p["change"])}</div>' if p.get("change") else ""
    body = (f'<div class="thd" style="background:{c}">{sbar(t, "#fff")}<div class="nav" style="color:#fff"><span>‹</span><b>{e(p["app"])}</b><span>分享</span></div>'
            f'<div class="tst">{e(p["status"])}<span>{e(p.get("status_sub", ""))}</span></div></div>'
            f'<div class="tc"><div class="dt"><span>{e(p["date"])}</span><span>{e(p["code"])}</span></div>'
            f'<div class="rt"><div><b>{e(p["dep_t"])}</b><span>{e(p["dep"])}</span></div><div class="mid">{e(p.get("dur", ""))}<i></i>{e(p.get("mid", ""))}</div>'
            f'<div><b>{e(p["arr_t"])}</b><span>{e(p["arr"])}</span></div></div></div>{chg}'
            f'<div class="sec2">{rows_html(p.get("rows", []))}</div>'
            f'<div class="note" style="margin:0 16px;font-size:12px;color:#999;line-height:1.6">{br(p.get("notice", ""))}</div>'
            f'<div class="btns" style="display:flex;gap:10px;margin:12px">' + "".join(
                f'<span style="flex:1;height:40px;border-radius:20px;border:1px solid #ccc;display:flex;align-items:center;justify-content:center;font-size:14px;background:#fff">{e(b)}</span>'
                for b in p.get("btns", ["退票", "改签", "值机选座"])) + "</div>")
    return page(p["app"], REC_CSS + TI_CSS, body, "#f3f4f6")


# ------------------------------------------------------------------------------------------------ SMS

SMS_CSS = """
.sh{background:#f7f7f7;border-bottom:.5px solid #ddd;text-align:center;padding-bottom:8px}
.sh .av2{width:50px;height:50px;border-radius:50%;background:#a3a8b3;color:#fff;display:inline-flex;align-items:center;justify-content:center;font-size:22px}
.sh b{display:block;font-size:12.5px;font-weight:400;margin-top:3px}
.sm{position:absolute;top:150px;bottom:84px;left:0;right:0;padding:0 14px;display:flex;flex-direction:column;justify-content:flex-end;overflow:hidden}
.sm .tm{text-align:center;font-size:11.5px;color:#999;margin:10px 0 4px}
.sm .b{background:#e9e9eb;border-radius:18px;padding:9px 13px;font-size:15px;line-height:1.45;max-width:300px;margin:3px 0}
.sm .b.me{align-self:flex-end;background:#34c759;color:#fff}
.sin{position:absolute;left:0;right:0;bottom:0;height:84px;padding:8px 12px;display:flex;gap:10px}.sin div{flex:1;height:36px;border:1px solid #ccc;border-radius:18px;color:#bbb;font-size:14px;padding:8px 14px}
"""


def t_sms(p):
    t = p["time"]
    ms = []
    for m in p["msgs"]:
        if m[0] == "time":
            ms.append(f'<div class="tm">{e(m[1])}</div>')
        else:
            ms.append(f'<div class="b{" me" if m[0] == "me" else ""}">{br(m[1])}</div>')
    body = (f'<div class="sh">{sbar(t)}<div style="display:flex;justify-content:space-between;padding:0 14px;color:#007aff;font-size:16px"><span>‹ {e(p.get("back", ""))}</span><span></span></div>'
            f'<span class="av2">{e(p.get("icon", "👤"))}</span><b>{e(p["sender"])} ›</b></div><div class="sm">{"".join(ms)}</div>'
            f'<div class="sin"><span style="font-size:24px;color:#999">⊕</span><div>短信</div></div><div class="home"><i></i></div>')
    return page(p["sender"], SMS_CSS, body, "#fff")


# ------------------------------------------------------------------------------------------------ mail on the phone

MP_CSS = """
.mh{padding:0 16px}.mh h1{font-size:21px;line-height:1.35;margin:6px 0 10px}
.mf{display:flex;gap:10px;align-items:center;padding-bottom:10px;border-bottom:.5px solid #e5e5e5}.mf .c{flex:1;font-size:13px;color:#888;line-height:1.5}.mf .c b{color:#111;font-size:15px}
.mb{padding:12px 16px;font-size:15.5px;line-height:1.7}.mb p{margin-bottom:10px}
.mat{margin:0 16px;border:1px solid #e5e5e5;border-radius:10px;padding:10px;display:flex;gap:10px;align-items:center;font-size:13px}
.mbt{position:absolute;left:0;right:0;bottom:0;height:80px;border-top:.5px solid #ddd;display:flex;justify-content:space-around;padding-top:10px;color:#007aff;font-size:21px;background:#fafafa}
"""


def t_mailp(p):
    t = p["time"]
    paras = "".join(f"<p>{br(x)}</p>" for x in p["body"].split("\n\n"))
    att = "".join(f'<div class="mat"><span style="font-size:26px">📄</span><div>{e(n)}<br><span style="color:#999">{e(s)}</span></div></div>' for n, s in p.get("attach", []))
    body = (f'{sbar(t)}<div class="nav" style="color:#007aff"><span>‹ {e(p.get("box", "收件箱"))}</span><b></b><span>⌃ ⌄</span></div>'
            f'<div class="mh"><h1>{e(p["subject"])}</h1><div class="mf">{avatar(p["from"], 40, "50%")}<div class="c"><b>{e(p["from"])}</b>&nbsp; {e(p.get("addr", ""))}<br>'
            f'收件人：{e(p.get("to", "我"))}{"<br>抄送：" + e(p["cc"]) if p.get("cc") else ""}<br>{e(p["when"])}</div></div></div>'
            f'<div class="mb">{paras}</div>{att}<div class="mbt"><span>🗑</span><span>📁</span><span>↩</span><span>✎</span></div>')
    return page(p["subject"], MP_CSS, body, "#fff")


# ------------------------------------------------------------------------------------------------ article in the phone browser

AR_CSS = """
.ub{background:#f2f2f2;padding:0 12px 8px}.ub div{height:36px;border-radius:10px;background:#fff;display:flex;align-items:center;justify-content:center;font-size:14px;color:#333}
.ar{padding:10px 16px}.ar .ch{font-size:12px;color:#c0392b;font-weight:600}.ar h1{font-size:22px;line-height:1.4;margin:4px 0 6px}
.ar .mt{font-size:12.5px;color:#999;margin-bottom:10px}.ar p{font-size:16px;line-height:1.75;margin-bottom:12px;color:#222}
.ad{margin:4px 16px 12px;border-radius:10px;padding:12px;color:#fff;position:relative}.ad b{font-size:17px;display:block}.ad span{font-size:13px}
.ad i{position:absolute;right:8px;top:6px;font-style:normal;font-size:10px;background:rgba(0,0,0,.3);padding:0 5px;border-radius:3px}
.rl{padding:0 16px}.rl h4{font-size:14px;color:#666;margin-bottom:4px}.rl div{font-size:14.5px;padding:7px 0;border-bottom:.5px solid #eee}
.bb2{position:absolute;left:0;right:0;bottom:0;height:78px;background:#f7f7f7;border-top:.5px solid #ddd;display:flex;justify-content:space-around;padding-top:12px;font-size:20px;color:#007aff}
"""


def t_article(p):
    t = p["time"]
    paras = "".join(f"<p>{br(x)}</p>" for x in p["paras"])
    ad = (f'<div class="ad" style="background:{p["ad"][2]}"><i>广告</i><b>{e(p["ad"][0])}</b><span>{e(p["ad"][1])}</span></div>' if p.get("ad") else "")
    rl = ('<div class="rl"><h4>相关阅读</h4>' + "".join(f"<div>{e(x)}</div>" for x in p.get("related", [])) + "</div>") if p.get("related") else ""
    body = (f'<div style="background:#f2f2f2">{sbar(t)}</div><div class="ub"><div>🔒 {e(p["domain"])}</div></div>'
            f'<div class="ar"><div class="ch">{e(p.get("channel", ""))}</div><h1>{e(p["title"])}</h1><div class="mt">{e(p.get("meta", ""))}</div>{paras}</div>'
            f'{ad}{rl}<div class="bb2"><span>‹</span><span style="color:#bbb">›</span><span>⬆</span><span>📖</span><span>⧉</span></div>')
    return page(p["title"], AR_CSS, body, "#fff")


# ------------------------------------------------------------------------------------------------ notes

NO_CSS = """
.nh{display:flex;justify-content:space-between;padding:0 14px;color:#d69e00;font-size:16px;height:40px;align-items:center}
.nd{text-align:center;font-size:12px;color:#aaa;margin:4px 0}
.nb{padding:6px 20px;font-size:16px;line-height:1.75}.nb h1{font-size:24px;margin-bottom:4px}
.nb .ck{display:flex;gap:9px;align-items:center}.nb .ck i{width:20px;height:20px;border:1.5px solid #bbb;border-radius:50%;flex:none}
.nb .ck.d i{background:#e8b923;border-color:#e8b923}.nb .ck.d span{color:#999;text-decoration:line-through}
"""


def t_note(p):
    t = p["time"]
    lines = []
    for ln in p["body"].split("\n"):
        if ln[:4] in ("[ ] ", "[x] "):
            lines.append(f'<div class="ck{" d" if ln[1] == "x" else ""}"><i></i><span>{e(ln[4:])}</span></div>')
        else:
            lines.append(f"<div>{e(ln) or '&nbsp;'}</div>")
    d = day(t)
    body = (f'{sbar(t)}<div class="nh"><span>‹ 备忘录</span><span>⬆ ⋯</span></div><div class="nd">{d.year}年{d.month}月{d.day}日 {e(p.get("edited", hm(t)))}</div>'
            f'<div class="nb"><h1>{e(p["title"])}</h1>{"".join(lines)}</div>'
            f'<div style="position:absolute;bottom:34px;left:0;right:0;display:flex;justify-content:space-around;color:#d69e00;font-size:20px"><span>☑</span><span>📷</span><span>✎</span><span>📝</span></div>')
    return page(p["title"], NO_CSS, body, "#fff")


# ------------------------------------------------------------------------------------------------ settings / plain list

SE_CSS = """
.sh2{font-size:32px;font-weight:700;padding:4px 16px 10px}
.gt{font-size:13px;color:#888;padding:14px 32px 6px}
.gr{background:#fff;margin:0 16px;border-radius:11px}
.sr2{display:flex;justify-content:space-between;align-items:center;padding:11px 14px;font-size:15.5px;border-bottom:.5px solid #e5e5ea}.sr2:last-child{border:none}
.sr2 span{color:#888;font-size:15px}.sr2 small{display:block;font-size:12px;color:#999}
.sw{display:inline-block;width:51px;height:31px;border-radius:16px;background:#e5e5ea;position:relative}.sw i{position:absolute;top:2px;left:2px;width:27px;height:27px;border-radius:50%;background:#fff;box-shadow:0 2px 4px rgba(0,0,0,.2)}
.sw.on{background:#34c759}.sw.on i{left:22px}
"""


def t_settings(p):
    t = p["time"]
    gs = []
    for gt, rows in p["groups"]:
        rh = []
        for lab, val in rows:
            sub = ""
            if isinstance(lab, tuple):
                lab, sub = lab
            v = f'<i class="sw{" on" if val else ""}"><i></i></i>' if isinstance(val, bool) else f"<span>{e(val)}</span>"
            rh.append(f'<div class="sr2"><div>{e(lab)}{f"<small>{e(sub)}</small>" if sub else ""}</div>{v}</div>')
        gs.append((f'<div class="gt">{e(gt)}</div>' if gt else '<div style="height:16px"></div>') + f'<div class="gr">{"".join(rh)}</div>')
    body = f'{sbar(t)}<div class="nav" style="color:#007aff"><span>‹ {e(p.get("back", "设置"))}</span><b></b><span></span></div><div class="sh2">{e(p["title"])}</div>{"".join(gs)}'
    return page(p["title"], SE_CSS, body, "#f2f2f7")


# ------------------------------------------------------------------------------------------------ records (a wallet / card statement)

RC_CSS = """
.rh{color:#fff;padding-bottom:16px}.rh .bl{padding:6px 18px}.rh .bl span{font-size:13px;opacity:.9}.rh .bl b{display:block;font-size:34px}
.mo{font-size:13px;color:#888;padding:10px 16px 4px;display:flex;justify-content:space-between}
.rr{display:flex;gap:12px;align-items:center;background:#fff;padding:10px 16px;border-bottom:.5px solid #eee}
.rr .ic{width:38px;height:38px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:18px;flex:none}
.rr .c{flex:1;min-width:0;font-size:15px}.rr .c i{display:block;font-style:normal;font-size:12px;color:#999;margin-top:2px}.rr b{font-weight:500;font-size:15.5px}
.rr b.in{color:#e8590c}
"""


def t_records(p):
    t = p["time"]
    c = p.get("color", "#1f8ef1")
    rows = "".join(f'<div class="rr"><span class="ic" style="background:hsl({hue(n)},45%,92%)">{e(ic)}</span><div class="c">{e(n)}<i>{e(w)}</i></div>'
                   f'<b class="{"in" if a.startswith("+") else ""}">{e(a)}</b></div>' for ic, n, w, a in p["rows"])
    body = (f'<div class="rh" style="background:{c}">{sbar(t, "#fff")}<div class="nav" style="color:#fff"><span>‹</span><b>{e(p["app"])}</b><span>筛选</span></div>'
            f'<div class="bl"><span>{e(p.get("bal_label", "余额（元）"))}</span><b>{e(p.get("bal", ""))}</b></div></div>'
            f'<div class="mo"><span>{e(p.get("month", "11月"))} ⌄</span><span>{e(p.get("sum", ""))}</span></div>{rows}')
    return page(p["app"], RC_CSS, body, "#f4f5f7")


# ------------------------------------------------------------------------------------------------ calendar agenda (phone)

CA_CSS = """
.ch2{display:flex;justify-content:space-between;align-items:center;padding:0 16px;color:#e5484d;font-size:16px;height:40px}
.mt2{font-size:30px;font-weight:700;padding:0 16px 6px}
.wk{display:grid;grid-template-columns:repeat(7,1fr);text-align:center;font-size:12px;color:#999;padding:0 8px}
.wd2{display:grid;grid-template-columns:repeat(7,1fr);text-align:center;font-size:18px;padding:4px 8px 8px;border-bottom:.5px solid #ddd}
.wd2 span{display:inline-block;width:34px;height:34px;line-height:34px;margin:0 auto;border-radius:50%}.wd2 .t{background:#e5484d;color:#fff;font-weight:600}
.wd2 .s{background:#111;color:#fff}
.dg{font-size:13px;color:#666;background:#f5f5f7;padding:6px 16px;font-weight:600}
.ce{display:flex;gap:10px;padding:9px 16px;border-bottom:.5px solid #eee;font-size:15px}.ce .tm2{width:52px;color:#666;font-size:13px;flex:none;line-height:1.4}
.ce .bar{width:4px;border-radius:2px;flex:none}.ce .c{flex:1}.ce .c i{display:block;font-style:normal;font-size:12.5px;color:#888;margin-top:2px}
"""


def t_cal(p):
    t = p["time"]
    d = day(t)
    sel = _dt.date.fromisoformat(p.get("sel", t[:10]))
    mon = d - _dt.timedelta(d.weekday())
    if sel >= mon + _dt.timedelta(7):
        mon = sel - _dt.timedelta(sel.weekday())
    cells = []
    for i in range(7):
        x = mon + _dt.timedelta(i)
        cls = "t" if x == d else ("s" if x == sel else "")
        cells.append(f'<div><span class="{cls}">{x.day}</span></div>')
    out = []
    for label, evs in p["days"]:
        out.append(f'<div class="dg">{e(label)}</div>')
        for tm, title, place, col in evs:
            out.append(f'<div class="ce"><div class="tm2">{br(tm)}</div><div class="bar" style="background:{col}"></div><div class="c">{e(title)}<i>{e(place)}</i></div></div>')
    body = (f'{sbar(t)}<div class="ch2"><span>‹ {mon.year}年</span><span>🔍 ＋</span></div><div class="mt2">{mon.month}月</div>'
            f'<div class="wk">{"".join(f"<div>{x}</div>" for x in WEEK)}</div><div class="wd2">{"".join(cells)}</div>{"".join(out)}'
            + tabbar([("📅", "日历"), ("📥", "收件箱"), ("⚙️", "设置")], 0, "#e5484d"))
    return page("日历", CA_CSS, body, "#fff")


# ------------------------------------------------------------------------------------------------ app home feed (ads, recommendations)

FD_CSS = """
.fh{background:var(--c);color:#fff;padding-bottom:10px}
.fh .ad1{font-size:14px;padding:2px 14px}.fh .sr3{margin:6px 12px 0;height:36px;border-radius:18px;background:#fff;color:#999;font-size:14px;display:flex;align-items:center;padding-left:14px}
.bn{margin:10px 12px;border-radius:12px;padding:14px;color:#fff;position:relative}.bn b{font-size:20px;display:block}.bn span{font-size:13px}.bn i{position:absolute;right:8px;bottom:6px;font-size:10px;font-style:normal;opacity:.8}
.cats{display:grid;grid-template-columns:repeat(5,1fr);gap:8px;padding:4px 10px;text-align:center;font-size:12px}.cats b{display:block;font-size:24px;font-weight:400}
.sp{display:flex;gap:10px;padding:10px 12px;background:#fff;border-bottom:.5px solid #eee}.sp .ph{width:76px;height:76px;border-radius:8px;display:flex;align-items:center;justify-content:center;font-size:34px;flex:none}
.sp .c{flex:1;min-width:0;font-size:13px;color:#777;line-height:1.55}.sp .c b{display:block;color:#111;font-size:15.5px}.sp .c em{font-style:normal;color:#ff5a36;border:1px solid #ffc2b3;font-size:11px;padding:0 4px;border-radius:3px;margin-right:4px}
"""


def t_feed(p):
    t = p["time"]
    c = p.get("color", "#ffc300")
    bn = "".join(f'<div class="bn" style="background:{col}"><b>{e(a)}</b><span>{e(b)}</span><i>广告</i></div>' for a, b, col in p.get("banners", []))
    cats = "".join(f"<div><b>{ic}</b>{e(n)}</div>" for ic, n in p.get("cats", []))
    sps = "".join(f'<div class="sp"><div class="ph" style="background:hsl({hue(n)},35%,90%)">{e(ic)}</div><div class="c"><b>{e(n)}</b>{e(sub)}<br>'
                  f'{"".join(f"<em>{e(x)}</em>" for x in tags)}</div></div>' for ic, n, sub, tags in p.get("items", []))
    body = (f'<div class="fh" style="--c:{c}">{sbar(t)}<div class="ad1">📍 {e(p.get("loc", ""))} ⌄</div><div class="sr3">🔍 {e(p.get("search", "搜索"))}</div></div>'
            f'{bn}<div class="cats">{cats}</div>{sps}' + tabbar(p.get("tabs", [("🏠", "首页"), ("🧾", "订单"), ("👤", "我的")]), 0, "#ff5a36"))
    return page(p.get("app", ""), FD_CSS + f"body{{--c:{c}}}", body, "#f4f4f4")


TEMPLATES = {"chat": t_chat, "chatlist": t_chatlist, "lock": t_lock, "shop": t_shop, "receipt": t_receipt, "takeout": t_takeout,
             "express": t_express, "ticket": t_ticket, "sms": t_sms, "mailp": t_mailp, "article": t_article, "note": t_note,
             "settings": t_settings, "records": t_records, "cal": t_cal, "feed": t_feed}
