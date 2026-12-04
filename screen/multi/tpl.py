"""多页对比（multi）的页面模板：手机页（390 宽）和电脑网页（1440 宽，带浏览器外框）。

每个模板吃一个 dict（场景数据），吐一整页 HTML。同一类页面至少两种长相（style 参数或不同模板）。
全部虚构：店名、App 名、公司名；域名 .example；地名可以是真的。只用系统字体，不引外部资源。
"""
import html as _html

FONT = '"PingFang SC", "Hiragino Sans GB", sans-serif'


def esc(s):
    return _html.escape(str(s), quote=False)


def hue(s):
    return sum(ord(c) * (i + 7) for i, c in enumerate(str(s))) % 360


BASE = """*{box-sizing:border-box;margin:0;padding:0}
body{font-family:%s;color:#222;-webkit-font-smoothing:antialiased;font-size:14px;line-height:1.5}
s{color:#999}.mu{color:#999}.sm{font-size:12px}b{font-weight:600}
""" % FONT

PHONE_CSS = """
body{width:390px;background:#f4f4f6}
.sb{height:47px;display:flex;justify-content:space-between;align-items:center;padding:0 26px 0 34px;font-size:15px;font-weight:600}
.sbr{display:flex;align-items:center;gap:6px;font-size:13px}
.sig{display:inline-flex;gap:2px;align-items:flex-end;height:11px}.sig b{width:3px;background:currentColor;border-radius:1px;display:block}
.sig b:nth-child(1){height:4px}.sig b:nth-child(2){height:6px}.sig b:nth-child(3){height:8px}.sig b:nth-child(4){height:11px}
.bat{display:inline-block;width:25px;height:12px;border:1.5px solid currentColor;border-radius:3.5px;position:relative;opacity:.85}
.bat em{position:absolute;left:1.5px;top:1.5px;bottom:1.5px;background:currentColor;border-radius:1px}
.nav{height:44px;display:flex;align-items:center;justify-content:space-between;padding:0 14px;font-size:17px;font-weight:600}
.nav .bk{font-size:26px;font-weight:300;width:56px;line-height:1}.nav .nr{width:56px;text-align:right;font-size:15px;font-weight:400}
.card{background:#fff;margin:10px 12px;border-radius:12px;padding:14px 16px}
.card h3{font-size:16px;margin-bottom:8px}
.kv{display:flex;justify-content:space-between;gap:16px;padding:9px 0;border-bottom:1px solid #f0f0f0;font-size:14px}
.kv:last-child{border-bottom:0}.kv .k{color:#888;flex:none}.kv .v{text-align:right}
.home{height:34px;display:flex;justify-content:center;align-items:center}.home i{width:134px;height:5px;border-radius:3px;background:#111;display:block}
.btm{position:sticky;bottom:0;background:#fff;border-top:1px solid #eee;display:flex;align-items:center;gap:10px;padding:8px 12px}
.tagr{display:inline-block;border:1px solid currentColor;border-radius:3px;font-size:11px;padding:0 5px;line-height:17px;margin-right:5px}
"""


def statusbar(time, bg="#fff", fg="#111", bat=78):
    return ('<div class="sb" style="background:%s;color:%s"><span>%s</span><span class="sbr">'
            '<i class="sig"><b></b><b></b><b></b><b></b></i>5G<i class="bat"><em style="width:%d%%"></em></i>'
            '</span></div>' % (bg, fg, time, bat))


def phone(title, body, css="", time="10:24", sb_bg="#fff", sb_fg="#111", bat=78, full=True):
    meta = '<meta name="shot" content="phone">' + ('' if full else '<meta name="shot-full" content="no">')
    return ('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">%s<title>%s</title><style>%s%s%s</style>'
            '</head><body>%s%s</body></html>' % (meta, esc(title), BASE, PHONE_CSS, css, statusbar(time, sb_bg, sb_fg, bat), body))


def nav(title, left="‹", right="···", bg="#fff", fg="#111", border=True):
    return ('<div class="nav" style="background:%s;color:%s;%s"><span class="bk">%s</span><span>%s</span><span class="nr">%s</span></div>'
            % (bg, fg, "border-bottom:1px solid #eee" if border else "", left, esc(title), right))


BROWSER_CSS = """
body{width:1440px;background:#fff}
.chrome{background:#dfe1e5;padding:8px 10px 0;display:flex;align-items:flex-end;gap:4px;height:42px}
.lights{display:flex;gap:8px;padding:0 14px 12px 6px}.lights i{width:12px;height:12px;border-radius:50%;display:block}
.tab{background:transparent;color:#555;border-radius:9px 9px 0 0;padding:8px 14px;font-size:12px;width:210px;display:flex;gap:8px;align-items:center;white-space:nowrap;overflow:hidden}
.tab.on{background:#fff;color:#222}.tab .fav{width:14px;height:14px;border-radius:3px;display:inline-block;flex:none}
.addr{background:#fff;display:flex;align-items:center;gap:16px;padding:6px 14px;border-bottom:1px solid #e3e3e3;color:#666;font-size:15px}
.url{flex:1;background:#f1f3f4;border-radius:16px;padding:6px 16px;font-size:13px;color:#333}.url b{color:#888;font-weight:400}
.bm{display:flex;gap:18px;padding:5px 16px;font-size:12px;color:#555;border-bottom:1px solid #e3e3e3}
"""


def browser(title, url, body, css="", tabs=(), active=0, full=True, shot="desktop"):
    """tabs: other tab titles (the page's own title is put at `active`)."""
    meta = '<meta name="shot" content="%s">' % shot + ('' if full else '<meta name="shot-full" content="no">')
    host, _, path = url.partition("/")
    ts = list(tabs)
    ts.insert(active, title)
    tab_html = "".join('<div class="tab%s"><span class="fav" style="background:hsl(%d,55%%,48%%)"></span>%s</div>'
                       % (" on" if i == active else "", hue(t), esc(t)) for i, t in enumerate(ts))
    chrome = ('<div class="chrome"><div class="lights"><i style="background:#ff5f57"></i><i style="background:#febc2e"></i>'
              '<i style="background:#28c840"></i></div>%s</div>'
              '<div class="addr"><span>←</span><span>→</span><span>↻</span><div class="url">🔒 %s<b>%s</b></div><span>☆</span><span>⋮</span></div>'
              '<div class="bm"><span>📁 工作</span><span>📁 常用</span><span>东方快讯</span><span>青岚邮箱</span><span>行旅出行</span><span>网盘</span><span>📁 购物</span><span>地图</span></div>'
              % (tab_html, esc(host), esc("/" + path if path else "")))
    return ('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">%s<title>%s</title><style>%s%s%s</style>'
            '</head><body>%s%s</body></html>' % (meta, esc(title), BASE, BROWSER_CSS, css, chrome, body))


# ================================================================ products

def appliance(kind, color="#e9e4dc"):
    """A product picture drawn in CSS for things that have no emoji (air fryer, monitor, toothbrush ...)."""
    if kind == "fryer":
        return ('<div style="width:150px;height:170px;border-radius:38px 38px 22px 22px;background:%s;position:relative;box-shadow:inset -10px -8px 0 rgba(0,0,0,.06)">'
                '<div style="position:absolute;left:22px;right:22px;top:16px;height:22px;border-radius:11px;background:#2b2b2b"></div>'
                '<div style="position:absolute;left:30px;right:30px;top:62px;height:60px;border-radius:14px;background:#3a3a3a;opacity:.85"></div>'
                '<div style="position:absolute;left:52px;right:52px;bottom:14px;height:12px;border-radius:6px;background:#2b2b2b"></div></div>' % color)
    if kind == "monitor":
        return ('<div style="display:flex;flex-direction:column;align-items:center"><div style="width:230px;height:140px;border:8px solid #222;border-radius:6px;'
                'background:linear-gradient(135deg,#4a7bd0,#9bc4f5 60%,#f4d6a0)"></div><div style="width:14px;height:40px;background:#555"></div>'
                '<div style="width:110px;height:10px;border-radius:5px;background:#444"></div></div>')
    if kind == "brush":
        return ('<div style="display:flex;gap:26px;align-items:flex-end"><div style="width:30px;height:200px;border-radius:15px 15px 12px 12px;background:%s;position:relative">'
                '<div style="position:absolute;left:9px;top:-30px;width:12px;height:40px;border-radius:6px;background:#ddd"></div>'
                '<div style="position:absolute;left:11px;top:80px;width:8px;height:8px;border-radius:50%%;background:#888"></div></div>'
                '<div style="width:70px;height:40px;border-radius:12px;background:#d9d9d9"></div></div>' % color)
    if kind == "bottle":
        return ('<div style="display:flex;flex-direction:column;align-items:center"><div style="width:54px;height:30px;border-radius:8px 8px 2px 2px;background:#333"></div>'
                '<div style="width:70px;height:190px;border-radius:6px 6px 18px 18px;background:linear-gradient(90deg,%s,#555 45%%,%s);margin-top:3px"></div></div>' % (color, color))
    if kind == "bag":
        return ('<div style="width:140px;height:190px;border-radius:14px 14px 8px 8px;background:linear-gradient(170deg,%s,#2c2c54);color:#fff;'
                'display:flex;flex-direction:column;align-items:center;justify-content:center;gap:6px;font-size:22px;font-weight:800;box-shadow:inset 0 10px 0 rgba(255,255,255,.15)">'
                '<span style="font-size:52px">🐟</span>喵语<span style="font-size:12px;font-weight:400">全价成猫粮</span></div>' % color)
    return kind

SPEC_CSS = """
.pa-opts{display:flex;flex-wrap:wrap;gap:8px}
.pa-o{border:1px solid #e3e3e3;border-radius:6px;padding:6px 10px;font-size:13px;background:#fafafa;position:relative;min-width:64px;text-align:center}
.pa-o small{display:block;color:#888;font-size:11.5px}
.pa-o.on{border-color:#f2270c;color:#f2270c;background:#fff6f4}.pa-o.on small{color:#f2270c}
.pa-o.no{color:#c3c3c3;border-style:dashed}.pa-o.no small{color:#c3c3c3}
.pa-o .bx{position:absolute;right:-1px;top:-9px;background:#bbb;color:#fff;font-size:10px;padding:0 4px;border-radius:3px;line-height:15px}
"""

PROD_A_CSS = SPEC_CSS + """
.pa-img{height:330px;display:grid;place-items:center;font-size:150px;position:relative}
.pa-img i{position:absolute;right:12px;bottom:12px;background:rgba(0,0,0,.35);color:#fff;font-style:normal;font-size:12px;padding:1px 9px;border-radius:10px}
.pa-pr{background:#fff;padding:12px 16px 6px}
.pa-pr .now{color:#f2270c;font-size:28px;font-weight:700}.pa-pr .now small{font-size:16px}
.pa-pr .r{display:flex;align-items:baseline;gap:8px}.pa-pr .sold{margin-left:auto;color:#999;font-size:12px}
.pa-tags{margin:6px 0 4px}.pa-tags span{color:#f2270c;border:1px solid #f7b3a8;font-size:11.5px;padding:0 6px;margin-right:6px;border-radius:2px;display:inline-block;line-height:18px}
.pa-t{background:#fff;padding:4px 16px 12px;font-size:16px;font-weight:600;line-height:1.45}
.pa-sec{background:#fff;margin-top:8px;padding:10px 16px}
.pa-row{display:flex;gap:14px;font-size:13.5px;padding:6px 0;align-items:flex-start}.pa-row .k{color:#999;width:36px;flex:none}
.pa-row .v{flex:1}.pa-row .v em{font-style:normal;color:#f2270c}
.pa-g{font-size:13px;color:#999;margin:6px 0}
.pa-rv{font-size:13px;padding:8px 0;border-bottom:1px solid #f3f3f3}.pa-rv .u{color:#999;font-size:12px}
.pa-rec{display:grid;grid-template-columns:1fr 1fr 1fr;gap:8px}.pa-rec div{background:#f7f7f7;border-radius:6px;padding:6px;font-size:12px}
.pa-rec div i{display:block;height:64px;font-size:36px;text-align:center;line-height:64px;font-style:normal}
.pa-rec div b{color:#f2270c;font-weight:600}
.pa-btm{display:flex;align-items:center;gap:8px;background:#fff;border-top:1px solid #eee;padding:8px 10px}
.pa-btm .ic{font-size:11px;color:#555;text-align:center;width:40px}
.pa-btm .b1,.pa-btm .b2{flex:1;color:#fff;text-align:center;padding:10px 0;border-radius:20px;font-size:15px}
.pa-btm .b1{background:#ffb02e}.pa-btm .b2{background:#f2270c}
"""


def spec_opts(opts):
    out = []
    for o in opts:
        name, price, state = (list(o) + [None, ""])[:3]
        cls = "pa-o" + (" on" if state == "on" else "") + (" no" if state == "no" else "")
        bx = '<span class="bx">缺货</span>' if state == "no" else ""
        out.append('<span class="%s">%s%s%s</span>' % (cls, bx, esc(name), "<small>%s</small>" % esc(price) if price else ""))
    return '<div class="pa-opts">%s</div>' % "".join(out)


def product_phone_a(p):
    """Red e-shop app product page. p: time, shop, title, emoji, img_bg, price, orig, sold, tags, promos [(k, v)],
    spec_groups [(label, [(name, price, state)])], ship, service, params, reviews [(user, spec, text)], recs [(emoji, name, price)]."""
    tags = "".join("<span>%s</span>" % esc(t) for t in p.get("tags", []))
    promos = "".join('<div class="pa-row"><span class="k">%s</span><span class="v">%s</span></div>' % (esc(k), v) for k, v in p.get("promos", []))
    groups = "".join('<div class="pa-g">%s</div>%s' % (esc(lbl), spec_opts(opts)) for lbl, opts in p.get("spec_groups", []))
    revs = "".join('<div class="pa-rv"><div class="u">%s　%s</div>%s</div>' % (esc(u), esc(s), esc(t)) for u, s, t in p.get("reviews", []))
    recs = "".join('<div><i>%s</i>%s<br><b>¥%s</b></div>' % (e, esc(n), esc(pr)) for e, n, pr in p.get("recs", []))
    orig = '<s>¥%s</s>' % esc(p["orig"]) if p.get("orig") else ""
    body = (nav("", "‹", "⋯", border=False).replace('<span></span>', '<span style="font-size:15px;font-weight:400;color:#333;letter-spacing:6px">商品 评价 详情 推荐</span>')
            + '<div class="pa-img" style="background:%s">%s<i>1/%d</i></div>' % (p.get("img_bg", "#f3efe8"), p["emoji"], p.get("nimg", 6))
            + '<div class="pa-pr"><div class="r"><span class="now"><small>¥</small>%s</span>%s<span class="sold">%s</span></div>'
              '<div class="pa-tags">%s</div></div>' % (esc(p["price"]), orig, esc(p.get("sold", "")), tags)
            + '<div class="pa-t">%s</div>' % esc(p["title"])
            + '<div class="pa-sec">%s</div>' % promos
            + '<div class="pa-sec"><b>选择规格</b>%s</div>' % groups
            + '<div class="pa-sec"><div class="pa-row"><span class="k">发货</span><span class="v">%s</span></div>'
              '<div class="pa-row"><span class="k">保障</span><span class="v">%s</span></div>'
              '<div class="pa-row"><span class="k">参数</span><span class="v">%s</span></div></div>' % (p["ship"], esc(p.get("service", "7天无理由退货")), esc(p.get("params", "")))
            + '<div class="pa-sec" style="display:flex;align-items:center;gap:10px"><span style="width:42px;height:42px;border-radius:8px;background:hsl(%d,45%%,55%%);color:#fff;display:grid;place-items:center;font-weight:700">%s</span>'
              '<div style="flex:1"><b>%s</b><div class="sm mu">%s</div></div><span class="tagr" style="color:#f2270c">进店</span></div>'
              % (hue(p["shop"]), esc(p["shop"][0]), esc(p["shop"]), esc(p.get("shop_sub", "粉丝 12.6万 · 综合体验 4.8")))
            + '<div class="pa-sec"><b>评价 (%s)</b>%s</div>' % (esc(p.get("nrev", "2300+")), revs)
            + '<div class="pa-sec"><b>看了又看</b><div class="pa-rec" style="margin-top:8px">%s</div></div>' % recs
            + '<div class="pa-btm"><span class="ic">🏪<br>店铺</span><span class="ic">💬<br>客服</span><span class="ic">☆<br>收藏</span>'
              '<span class="b1">加入购物车</span><span class="b2">立即购买</span></div><div class="home" style="background:#fff"><i></i></div>')
    return phone(p["title"][:12], body, PROD_A_CSS, time=p.get("time", "10:24"))


PROD_B_CSS = SPEC_CSS + """
body{background:#f2f3f5}
.pb-top{background:#fff}.pb-img{height:300px;display:grid;place-items:center;font-size:140px;border-radius:0 0 18px 18px}
.pb-dots{text-align:center;color:#ccc;font-size:18px;letter-spacing:3px;margin-top:-28px;position:relative}
.pb-band{margin:10px 12px 0;border-radius:12px;padding:10px 14px;color:#fff;display:flex;align-items:center;gap:10px}
.pb-band .p{font-size:26px;font-weight:700}.pb-band .p small{font-size:15px}.pb-band .lab{font-size:12px;background:rgba(255,255,255,.25);padding:1px 6px;border-radius:9px}
.pb-band .r{margin-left:auto;text-align:right;font-size:11.5px;line-height:1.4;opacity:.95}
.pb-c{background:#fff;margin:10px 12px;border-radius:12px;padding:12px 14px}
.pb-c h2{font-size:16.5px;line-height:1.45}.pb-c .sub{color:#888;font-size:12.5px;margin-top:4px}
.pb-li{display:flex;gap:12px;font-size:13.5px;padding:8px 0;border-bottom:1px solid #f2f2f2;align-items:flex-start}.pb-li:last-child{border-bottom:0}
.pb-li .k{color:#999;width:40px;flex:none}.pb-li .v{flex:1}.pb-li .ar{color:#ccc}
.pb-cp{display:inline-flex;border-radius:4px;overflow:hidden;font-size:12px;margin:2px 6px 2px 0}.pb-cp span{padding:1px 7px}
.pb-c .grid{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;text-align:center;margin-top:6px}.pb-c .grid b{display:block;font-size:15px}.pb-c .grid span{font-size:11.5px;color:#999}
.pb-btm{display:flex;gap:8px;align-items:center;padding:8px 12px;background:#fff}
.pb-btm .ic{font-size:11px;color:#555;text-align:center;width:38px}
.pb-btm .b{flex:1;text-align:center;color:#fff;padding:10px 0;border-radius:8px;font-size:15px}
"""


def product_phone_b(p):
    """Second look: coloured price band, coupons as chips, rows with arrows. p: time, accent, title, sub, emoji, img_bg,
    price, price_label, band_right, coupons [(left, right)], rows [(k, v)], specs_html (from spec_opts), grid [(v, label)],
    shop, reviews [(user, text)]."""
    ac = p.get("accent", "#ff6a00")
    cps = "".join('<span class="pb-cp" style="border:1px solid %s"><span style="background:%s;color:#fff">%s</span><span style="color:%s">%s</span></span>'
                  % (ac, ac, esc(a), ac, esc(b)) for a, b in p.get("coupons", []))
    rows = "".join('<div class="pb-li"><span class="k">%s</span><span class="v">%s</span><span class="ar">›</span></div>' % (esc(k), v) for k, v in p.get("rows", []))
    grid = "".join("<div><b>%s</b><span>%s</span></div>" % (esc(v), esc(l)) for v, l in p.get("grid", []))
    revs = "".join('<div class="pb-li"><span class="v"><span class="sm mu">%s</span><br>%s</span></div>' % (esc(u), esc(t)) for u, t in p.get("reviews", []))
    body = (nav("", "‹", "⇪", border=False).replace('<span></span>', '<span style="font-size:15px;font-weight:400;color:#333;letter-spacing:8px">商品 评价 详情</span>')
            + '<div class="pb-top"><div class="pb-img" style="background:%s">%s</div><div class="pb-dots">● ○ ○ ○ ○</div></div>' % (p.get("img_bg", "#eef3f7"), p["emoji"])
            + '<div class="pb-band" style="background:linear-gradient(90deg,%s,%s)"><span class="p"><small>¥</small>%s</span><span class="lab">%s</span>'
              '<span class="r">%s</span></div>' % (ac, p.get("accent2", "#ff9a3c"), esc(p["price"]), esc(p.get("price_label", "")), p.get("band_right", ""))
            + '<div class="pb-c"><h2>%s</h2><div class="sub">%s</div></div>' % (esc(p["title"]), esc(p.get("sub", "")))
            + '<div class="pb-c"><div class="pb-li"><span class="k">优惠</span><span class="v">%s</span><span class="ar">›</span></div>%s</div>' % (cps or '<span class="mu">暂无可用优惠</span>', rows)
            + '<div class="pb-c"><b>规格</b><div style="margin-top:8px">%s</div></div>' % p.get("specs_html", "")
            + '<div class="pb-c"><b>商品参数</b><div class="grid">%s</div></div>' % grid
            + '<div class="pb-c" style="display:flex;gap:10px;align-items:center"><span style="width:40px;height:40px;border-radius:50%%;background:hsl(%d,40%%,55%%);color:#fff;display:grid;place-items:center">%s</span>'
              '<div style="flex:1"><b>%s</b><div class="sm mu">%s</div></div><span class="sm" style="color:%s">进店逛逛 ›</span></div>'
              % (hue(p["shop"]), esc(p["shop"][0]), esc(p["shop"]), esc(p.get("shop_sub", "店铺评分 4.8 · 回头客 3万+")), ac)
            + '<div class="pb-c"><b>评价 %s</b>%s</div>' % (esc(p.get("nrev", "")), revs)
            + '<div class="pb-btm"><span class="ic">🏪<br>店铺</span><span class="ic">💬<br>客服</span><span class="ic">🛒<br>购物车</span>'
              '<span class="b" style="background:%s">加入购物车</span><span class="b" style="background:%s">立即购买</span></div><div class="home" style="background:#fff"><i></i></div>'
              % (p.get("accent2", "#ff9a3c"), ac))
    return phone(p["title"][:12], body, PROD_B_CSS, time=p.get("time", "10:24"))


PROD_D_CSS = """
body{background:#f4f4f4}
.dtop{background:#fff;border-bottom:1px solid #e6e6e6}.wrap{width:1200px;margin:0 auto}
.dtop .wrap{display:flex;align-items:center;height:72px;gap:28px}.dlogo{font-size:24px;font-weight:800}
.dsch{flex:1;display:flex;height:38px}.dsch span{flex:1;border:2px solid;border-right:0;padding:0 12px;line-height:34px;font-size:13px;color:#999}
.dsch b{color:#fff;padding:0 26px;line-height:38px;font-weight:400}
.dnav{display:flex;gap:26px;font-size:14px;padding:8px 0;color:#333}
.crumb{font-size:12px;color:#888;padding:12px 0}
.dpd{display:flex;gap:30px;background:#fff;padding:24px}
.dgal{width:400px;flex:none}.dbig{height:400px;display:grid;place-items:center;font-size:170px;border:1px solid #eee}
.dth{display:flex;gap:10px;margin-top:10px}.dth span{width:70px;height:70px;border:1px solid #e5e5e5;display:grid;place-items:center;font-size:30px;background:#f7f7f7}
.dinf{flex:1;min-width:0}.dinf h1{font-size:20px;line-height:1.45}.dsub{font-size:13px;margin:6px 0 12px}
.dpb{background:#f7f8fa;padding:12px 18px;display:flex;flex-direction:column;gap:8px}
.dpb .r{display:flex;align-items:baseline;gap:14px;font-size:13px}.dpb .k{color:#999;width:64px;flex:none}
.dpb .now{font-size:30px;font-weight:700}.dpb .lab{color:#fff;font-size:12px;padding:1px 6px;border-radius:2px}
.dtag{border:1px solid;font-size:12px;padding:0 6px;margin-right:8px}
.dopt{display:flex;gap:12px;align-items:center;margin-top:14px;font-size:13px;flex-wrap:wrap}.dopt .k{color:#999;width:64px}
.dopt span.o{border:1px solid #ddd;padding:6px 12px}.dopt span.on{border-width:2px;padding:5px 11px}.dopt span.no{color:#bbb;border-style:dashed}
.dbtn{margin-top:20px;display:flex;gap:12px}.dbtn b{padding:12px 40px;font-size:16px;border-radius:3px;font-weight:400}
.dside{width:220px;flex:none;border-left:1px solid #f0f0f0;padding-left:20px;font-size:13px}
.dside h4{font-size:14px;margin-bottom:8px}.dside .it{display:flex;gap:8px;padding:6px 0;border-bottom:1px dashed #eee}.dside .it i{font-style:normal;font-size:30px;width:48px;text-align:center}
.dlow{display:flex;gap:16px;margin-top:14px}
.dbox{background:#fff;padding:16px 20px;flex:1}.dbox h3{font-size:15px;border-bottom:2px solid;padding-bottom:6px;margin-bottom:8px}
.dbox table{width:100%;border-collapse:collapse;font-size:13px}.dbox td,.dbox th{border:1px solid #eee;padding:7px 10px;text-align:left}.dbox th{background:#fafafa;color:#666;font-weight:400;width:150px}
.drv{padding:8px 0;border-bottom:1px solid #f2f2f2;font-size:13px}.drv .u{color:#999;font-size:12px}
.drec{background:#fff;margin-top:14px;padding:14px 20px}.drec h3{font-size:15px;margin-bottom:10px}
.drec .g{display:grid;grid-template-columns:repeat(6,1fr);gap:14px}.drec .g div{font-size:12.5px;line-height:1.5}.drec .g i{display:grid;place-items:center;height:110px;background:#f6f6f6;font-style:normal;font-size:46px;margin-bottom:6px}
.dft{background:#fff;margin-top:16px;padding:18px 0;font-size:12px;color:#999;text-align:center;line-height:2}
"""


MORE = [("🧺", "可折叠收纳筐 3 个装", "39.9", "已售 2万+"), ("🕯", "香薰蜡烛礼盒", "69", "已售 5000+"), ("🧦", "加厚羊毛袜 5 双", "59", "已售 3万+"),
        ("🔋", "20000mAh 充电宝", "129", "已售 1万+"), ("☂️", "全自动晴雨伞", "49", "已售 8000+"), ("🛏", "乳胶枕 一对", "199", "已售 6000+")]


def product_desk(p):
    """Desktop shop product page in a browser. p: site, domain, color, query, crumb, title, sub, emoji, price, orig, price_label,
    price_rows [(k, html)], opt_groups [(label, [(name, state)])], side [(emoji, name, price)], params [(k, v)], reviews [(u, t)], tabs."""
    c = p.get("color", "#c81623")
    rows = "".join('<div class="r"><span class="k">%s</span><span>%s</span></div>' % (esc(k), v) for k, v in p.get("price_rows", []))
    opts = "".join('<div class="dopt"><span class="k">%s</span>%s</div>' % (esc(lbl), "".join(
        '<span class="o%s"%s>%s</span>' % (" on" if st == "on" else (" no" if st == "no" else ""), ' style="border-color:%s;color:%s"' % (c, c) if st == "on" else "", esc(n))
        for n, st in opts)) for lbl, opts in p.get("opt_groups", []))
    side = "".join('<div class="it"><i>%s</i><div>%s<br><b style="color:%s">¥%s</b></div></div>' % (e, esc(n), c, esc(pr)) for e, n, pr in p.get("side", []))
    params = "".join("<tr><th>%s</th><td>%s</td></tr>" % (esc(k), esc(v)) for k, v in p.get("params", []))
    revs = "".join('<div class="drv"><div class="u">%s</div>%s</div>' % (esc(u), esc(t)) for u, t in p.get("reviews", []))
    orig = "<s>¥%s</s>" % esc(p["orig"]) if p.get("orig") else ""
    lab = '<span class="lab" style="background:%s">%s</span>' % (c, esc(p["price_label"])) if p.get("price_label") else ""
    navs = "".join("<span>%s</span>" % esc(x) for x in p.get("navs", ["首页", "家电", "手机数码", "电脑办公", "家居", "服饰", "美妆", "食品生鲜", "会员", "企业采购"]))
    body = ('<div class="dtop"><div class="wrap"><span class="dlogo" style="color:%s">%s</span><div class="dsch"><span style="border-color:%s">%s</span><b style="background:%s">搜索</b></div>'
            '<span class="sm">你好，请登录　|　我的订单　|　🛒 购物车</span></div><div class="wrap dnav">%s</div></div>'
            % (c, esc(p["site"]), c, esc(p.get("query", "")), c, navs)
            + '<div class="wrap"><div class="crumb">%s</div><div class="dpd"><div class="dgal"><div class="dbig" style="background:%s">%s</div>'
              '<div class="dth"><span>%s</span><span>📦</span><span>📐</span><span>🧾</span><span>🎁</span></div></div>'
              % (esc(p.get("crumb", "")), p.get("img_bg", "#f6f6f6"), p["emoji"], p["emoji"] if len(p["emoji"]) < 4 else "🖼")
            + '<div class="dinf"><h1>%s</h1><div class="dsub" style="color:%s">%s</div><div class="dpb"><div class="r"><span class="k">价　格</span>'
              '<span class="now" style="color:%s">¥%s</span>%s%s</div>%s</div>%s<div class="dopt"><span class="k">数量</span><span class="o">－</span><span>1</span><span class="o">＋</span></div>'
              '<div class="dbtn"><b style="border:1px solid %s;color:%s">加入购物车</b><b style="background:%s;color:#fff">立即购买</b></div></div>'
              % (esc(p["title"]), c, esc(p.get("sub", "")), c, esc(p["price"]), orig, lab, rows, opts, c, c, c)
            + '<div class="dside"><h4>%s</h4><div class="sm mu" style="margin-bottom:8px">%s</div><h4 style="margin-top:12px">店铺热销</h4>%s</div></div>'
              % (esc(p.get("shop", p["site"] + "自营")), esc(p.get("shop_sub", "商品 4.9 · 物流 4.8 · 售后 4.9")), side)
            + '<div class="dlow"><div class="dbox" style="flex:1.3"><h3 style="border-color:%s">规格参数</h3><table>%s</table></div>'
              '<div class="dbox"><h3 style="border-color:%s">商品评价 %s</h3>%s</div></div></div>'
              % (c, params, c, esc(p.get("nrev", "")), revs)
            + '<div class="drec"><h3>为你推荐</h3><div class="g">%s</div></div>' % "".join(
                '<div><i>%s</i>%s<br><b style="color:%s">¥%s</b> <span class="mu">%s</span></div>' % (e, esc(n), c, esc(pr), esc(sold)) for e, n, pr, sold in p.get("more", MORE))
            + '<div class="dft">关于我们 · 联系客服 · 商家入驻 · 隐私政策 · 帮助中心<br>© 2014–2026 %s %s 版权所有</div>' % (esc(p["site"]), esc(p["domain"])))
    return browser(p["title"][:18] + " - " + p["site"], p["domain"] + p.get("path", "/item"), body, PROD_D_CSS,
                   tabs=p.get("tabs", ["新标签页"]), active=p.get("active", 0))


# ================================================================ plans (phone + desktop)

PLAN_P_CSS = """
.pl-hd{padding:16px 18px 22px;color:#fff}.pl-hd h1{font-size:22px}.pl-hd .p{font-size:34px;font-weight:700;margin-top:6px}.pl-hd .p small{font-size:15px;font-weight:400}
.pl-hd .tg span{display:inline-block;background:rgba(255,255,255,.22);font-size:12px;padding:1px 8px;border-radius:10px;margin:6px 6px 0 0}
.pl-g{display:grid;grid-template-columns:repeat(3,1fr);text-align:center;background:#fff;margin:-12px 12px 0;border-radius:12px;padding:14px 0;position:relative;box-shadow:0 2px 8px rgba(0,0,0,.06)}
.pl-g b{display:block;font-size:20px}.pl-g span{font-size:12px;color:#888}
.pl-ul{padding-left:18px;font-size:13px;color:#555;line-height:1.75}
.pl-btn{margin:14px 12px 6px;color:#fff;text-align:center;padding:12px;border-radius:24px;font-size:16px}
"""


def plan_phone(p):
    """Operator / provider app: one plan's detail. p: time, app, color, color2, name, price, unit, tags, grid [(v, label)],
    cards [(title, [(k, v)] or html)], notes [..], button, ad (title, sub) optional."""
    c = p.get("color", "#2b6de8")
    grid = "".join("<div><b>%s</b><span>%s</span></div>" % (esc(v), esc(l)) for v, l in p.get("grid", []))
    cards = ""
    for title, rows in p.get("cards", []):
        inner = rows if isinstance(rows, str) else "".join('<div class="kv"><span class="k">%s</span><span class="v">%s</span></div>' % (esc(k), v) for k, v in rows)
        cards += '<div class="card"><h3>%s</h3>%s</div>' % (esc(title), inner)
    notes = "".join("<li>%s</li>" % esc(n) for n in p.get("notes", []))
    ad = ""
    if p.get("ad"):
        ad = ('<div class="card" style="background:linear-gradient(90deg,#ff8a3d,#ff5b5b);color:#fff;position:relative"><b>%s</b><div class="sm">%s</div>'
              '<span style="position:absolute;right:10px;top:8px;font-size:10px;border:1px solid #fff;padding:0 4px;border-radius:3px">广告</span></div>' % (esc(p["ad"][0]), esc(p["ad"][1])))
    body = (nav(p.get("nav", "套餐详情"), "‹", "分享", bg=c, fg="#fff", border=False)
            + '<div class="pl-hd" style="background:linear-gradient(160deg,%s,%s)"><div class="sm" style="opacity:.85">%s</div><h1>%s</h1>'
              '<div class="p">¥%s<small> %s</small></div><div class="tg">%s</div></div>'
              % (c, p.get("color2", c), esc(p.get("app", "")), esc(p["name"]), esc(p["price"]), esc(p.get("unit", "/月")), "".join("<span>%s</span>" % esc(t) for t in p.get("tags", [])))
            + ('<div class="pl-g">%s</div>' % grid if grid else "")
            + cards
            + ('<div class="card"><h3>%s</h3><ul class="pl-ul">%s</ul></div>' % (esc(p.get("notes_title", "办理须知")), notes) if notes else "")
            + ad
            + '<div class="pl-btn" style="background:%s">%s</div><div class="home"><i></i></div>' % (c, esc(p.get("button", "立即办理"))))
    return phone(p["name"], body, PLAN_P_CSS, time=p.get("time", "10:24"), sb_bg=c, sb_fg="#fff")


PLAN_D_CSS = """
body{background:#f5f7fa}
.ph{background:#fff;border-bottom:1px solid #e8e8e8}.wrap{width:1180px;margin:0 auto}
.ph .wrap{display:flex;align-items:center;height:64px;gap:34px}.plogo{font-size:22px;font-weight:800}.ph .wrap span{font-size:14px;color:#444}
.pban{color:#fff;padding:34px 0 40px}.pban h1{font-size:30px}.pban p{opacity:.9;margin-top:6px}
.pmain{display:flex;gap:20px;margin-top:-22px}
.pcard{background:#fff;border-radius:10px;padding:22px 26px;flex:1;box-shadow:0 2px 10px rgba(0,0,0,.05)}
.pcard h2{font-size:20px}.pcard .p{font-size:36px;font-weight:700;margin:6px 0}.pcard .p small{font-size:15px;color:#888;font-weight:400}
.pcard table{width:100%;border-collapse:collapse;font-size:14px;margin-top:10px}.pcard td{padding:10px 8px;border-bottom:1px solid #f0f0f0}.pcard td:first-child{color:#888;width:170px}
.pside{width:300px;flex:none}
.psec{background:#fff;border-radius:10px;padding:18px 22px;margin-top:16px}.psec h3{font-size:16px;margin-bottom:8px}
.psec ol,.psec ul{padding-left:20px;font-size:13.5px;line-height:1.9;color:#444}
.pfaq{font-size:13.5px;padding:8px 0;border-bottom:1px solid #f1f1f1}.pfaq b{display:block}
.plk{display:grid;grid-template-columns:repeat(5,1fr);gap:10px;background:#fff;border-radius:10px;padding:18px 26px;margin-top:16px;font-size:13px;line-height:2;color:#666}.plk b{color:#333;display:block}
.pft{text-align:center;color:#999;font-size:12px;padding:24px 0;line-height:2}
"""


def plan_desk(p):
    """Provider website: one offer in detail with side boxes. p: site, domain, color, navs, banner (title, sub), name, price, unit,
    rows [(k, v)], side [(title, html)], sections [(title, html)], faq [(q, a)], tabs."""
    c = p.get("color", "#1769e0")
    rows = "".join("<tr><td>%s</td><td>%s</td></tr>" % (esc(k), v) for k, v in p.get("rows", []))
    side = "".join('<div class="psec" style="margin-top:0;margin-bottom:16px"><h3>%s</h3>%s</div>' % (esc(t), h) for t, h in p.get("side", []))
    secs = "".join('<div class="psec"><h3>%s</h3>%s</div>' % (esc(t), h) for t, h in p.get("sections", []))
    faq = "".join('<div class="pfaq"><b>问：%s</b>答：%s</div>' % (esc(q), esc(a)) for q, a in p.get("faq", []))
    navs = "".join("<span>%s</span>" % esc(n) for n in p.get("navs", []))
    body = ('<div class="ph"><div class="wrap"><span class="plogo" style="color:%s">%s</span>%s<span style="margin-left:auto;color:%s">登录 / 注册</span></div></div>'
            % (c, esc(p["site"]), navs, c)
            + '<div class="pban" style="background:linear-gradient(120deg,%s,%s)"><div class="wrap"><h1>%s</h1><p>%s</p></div></div>'
              % (c, p.get("color2", c), esc(p["banner"][0]), esc(p["banner"][1]))
            + '<div class="wrap"><div class="pmain"><div class="pcard"><h2>%s</h2><div class="p" style="color:%s">¥%s<small> %s</small></div><table>%s</table>%s'
              '<div style="margin-top:12px;background:%s;color:#fff;display:inline-block;padding:9px 40px;border-radius:20px">%s</div></div><div class="pside">%s</div></div>'
              % (esc(p["name"]), c, esc(p["price"]), esc(p.get("unit", "")), rows, secs, c, esc(p.get("button", "立即办理")), side)
            + ('<div class="psec"><h3>常见问题</h3>%s</div>' % faq if faq else "")
            + '<div class="plk">%s</div>' % "".join("<div><b>%s</b>%s</div>" % (h, "<br>".join(xs)) for h, xs in [
                ("新手指南", ["账号注册", "实名认证", "在线缴费", "发票开具"]), ("业务办理", ["套餐变更", "号码携转", "宽带报装", "停复机"]),
                ("服务支持", ["网点查询", "故障报修", "资费公示", "投诉建议"]), ("热门活动", ["老用户回馈", "校园专享", "家庭融合", "积分商城"]),
                ("关于我们", ["公司简介", "新闻中心", "加入我们", "隐私政策"])])
            + '<div class="pft">%s · 客服热线 400-000-0000 · %s</div></div>' % (esc(p["site"]), esc(p["domain"])))
    return browser(p.get("title", p["name"] + " - " + p["site"]), p["domain"] + p.get("path", ""), body, PLAN_D_CSS,
                   tabs=p.get("tabs", ["新标签页"]), active=p.get("active", 0))


# ================================================================ generic phone detail (orders, bookings, invoices, notices)

DET_CSS = """
.dt-hd{padding:14px 18px 20px;color:#fff}.dt-hd h1{font-size:21px}.dt-hd p{font-size:13px;opacity:.9;margin-top:4px}
.dt-sec{font-size:13px;color:#888;margin:14px 18px 0}
.dt-big{display:flex;justify-content:space-between;align-items:center;padding:6px 0}
.dt-big .t{font-size:26px;font-weight:700}.dt-big .s{font-size:13px;color:#666}.dt-mid{text-align:center;font-size:12px;color:#888;flex:1}
.dt-mid i{display:block;border-top:1px solid #ccc;margin:2px 14px}
.dt-p{font-size:14px;line-height:1.8;color:#333}
.dt-btns{display:flex;gap:10px;justify-content:flex-end;padding:4px 0}.dt-btns span{border:1px solid #ccc;border-radius:16px;padding:4px 14px;font-size:13px}
"""


def detail_phone(p):
    """Generic app detail page. p: time, title (nav), color, header (h1, sub) or None, blocks: list of
    ("kv", title, [(k, v)]) / ("html", title, html) / ("sec", text) / ("btns", [labels])."""
    c = p.get("color", "#1677ff")
    out = []
    for b in p["blocks"]:
        if b[0] == "kv":
            rows = "".join('<div class="kv"><span class="k">%s</span><span class="v">%s</span></div>' % (esc(k), v) for k, v in b[2])
            out.append('<div class="card">%s%s</div>' % ("<h3>%s</h3>" % esc(b[1]) if b[1] else "", rows))
        elif b[0] == "html":
            out.append('<div class="card">%s%s</div>' % ("<h3>%s</h3>" % esc(b[1]) if b[1] else "", b[2]))
        elif b[0] == "sec":
            out.append('<div class="dt-sec">%s</div>' % esc(b[1]))
        elif b[0] == "btns":
            out.append('<div class="card dt-btns">%s</div>' % "".join("<span>%s</span>" % esc(x) for x in b[1]))
    hd = ""
    if p.get("header"):
        hd = '<div class="dt-hd" style="background:%s"><h1>%s</h1><p>%s</p></div>' % (c, esc(p["header"][0]), esc(p["header"][1]))
    dark_nav = bool(p.get("header"))
    body = (nav(p["title"], "‹", p.get("nav_right", "···"), bg=c if dark_nav else "#fff", fg="#fff" if dark_nav else "#111", border=not dark_nav)
            + hd + "".join(out) + p.get("tail", "") + '<div class="home"><i></i></div>')
    return phone(p["title"], body, DET_CSS + p.get("css", ""), time=p.get("time", "10:24"),
                 sb_bg=c if dark_nav else "#fff", sb_fg="#fff" if dark_nav else "#111")


# ================================================================ chat / sms

CHAT_CSS = """
body{background:#ededed}
.ct-ms{padding:6px 12px 14px}
.ct-ts{text-align:center;color:#999;font-size:12px;margin:12px 0 6px}
.ct-r{display:flex;gap:9px;margin:9px 0;align-items:flex-start}.ct-r.me{flex-direction:row-reverse}
.ct-av{width:38px;height:38px;border-radius:6px;color:#fff;display:grid;place-items:center;font-size:14px;flex:none}
.ct-nm{font-size:11.5px;color:#999;margin-bottom:2px}
.ct-bb{background:#fff;border-radius:6px;padding:8px 11px;font-size:15px;line-height:1.55;max-width:262px;overflow-wrap:anywhere}
.ct-r.me .ct-bb{background:#95ec69}
.ct-card{background:#fff;border-radius:6px;width:250px;overflow:hidden;font-size:13px}.ct-card b{display:block;padding:8px 10px 2px;font-size:14px}
.ct-card p{padding:0 10px 8px;color:#666;line-height:1.5}.ct-card span{display:block;border-top:1px solid #eee;padding:4px 10px;color:#999;font-size:11px}
.ct-in{background:#f7f7f7;border-top:1px solid #ddd;display:flex;gap:10px;align-items:center;padding:8px 10px;font-size:22px;color:#555}
.ct-in div{flex:1;height:36px;background:#fff;border-radius:6px}
.ct-pin{background:#fff8e6;color:#a26b00;font-size:13px;padding:8px 14px;border-bottom:1px solid #f3e2b5}
"""


def chat_phone(p):
    """Chat. p: time, title, me, msgs: ("ts", "昨天 21:03") / (who, text) / (who, ("card", title, text, foot)); pin (text) optional."""
    me = p.get("me", "我")
    rows = []
    for m in p["msgs"]:
        if m[0] == "ts":
            rows.append('<div class="ct-ts">%s</div>' % esc(m[1]))
            continue
        who, text = m[0], m[1]
        mine = who == me
        av = '<span class="ct-av" style="background:hsl(%d,40%%,55%%)">%s</span>' % (hue(who), esc(who[-1] if mine else who[0]))
        if isinstance(text, tuple):
            bb = '<div class="ct-card"><b>%s</b><p>%s</p><span>%s</span></div>' % (esc(text[1]), esc(text[2]), esc(text[3]))
        else:
            bb = '<div class="ct-bb">%s</div>' % esc(text).replace("\n", "<br>")
        nm = "" if mine or not p.get("group", True) else '<div class="ct-nm">%s</div>' % esc(who)
        rows.append('<div class="ct-r%s">%s<div>%s%s</div></div>' % (" me" if mine else "", av, nm, bb))
    pin = '<div class="ct-pin">📌 %s</div>' % esc(p["pin"]) if p.get("pin") else ""
    body = (nav(p["title"], "‹", "···", bg="#ededed") + pin + '<div class="ct-ms">%s</div>' % "".join(rows)
            + '<div class="ct-in">🎙<div></div>☺ ⊕</div><div class="home" style="background:#f7f7f7"><i></i></div>')
    return phone(p["title"], body, CHAT_CSS, time=p.get("time", "10:24"), sb_bg="#ededed")


SMS_CSS = """
body{background:#fff}
.sm-hd{text-align:center;padding:4px 0 10px;border-bottom:1px solid #eee}.sm-hd i{display:inline-grid;place-items:center;width:46px;height:46px;border-radius:50%;background:#a0a7b4;color:#fff;font-style:normal;font-size:20px}
.sm-hd div{font-size:13px;margin-top:3px}
.sm-ts{text-align:center;color:#8e8e93;font-size:12px;margin:14px 0 6px}
.sm-b{background:#e9e9eb;border-radius:18px;padding:9px 13px;font-size:15px;line-height:1.5;margin:4px 60px 4px 14px}
.sm-in{display:flex;gap:10px;align-items:center;padding:8px 12px;border-top:1px solid #eee;margin-top:20px}.sm-in div{flex:1;border:1px solid #ddd;border-radius:18px;height:34px;color:#bbb;font-size:14px;padding:6px 14px}
"""


def sms_phone(p):
    """SMS thread from one sender. p: time, sender, msgs: ("ts", text) / text."""
    rows = "".join('<div class="sm-ts">%s</div>' % esc(m[1]) if isinstance(m, tuple) else '<div class="sm-b">%s</div>' % esc(m) for m in p["msgs"])
    body = ('<div class="nav" style="justify-content:flex-start;color:#1677ff;font-weight:400"><span class="bk">‹</span></div>'
            '<div class="sm-hd"><i>%s</i><div>%s ›</div><div class="sm mu">短信</div></div>%s<div class="sm-in">⊕<div>短信</div>🎙</div><div class="home"><i></i></div>'
            % (esc(p["sender"][0]), esc(p["sender"]), rows))
    return phone(p["sender"], body, SMS_CSS, time=p.get("time", "10:24"))


# ================================================================ travel

FL_CSS = """
.fl-hd{color:#fff;padding:4px 16px 12px}.fl-hd .rt{font-size:20px;font-weight:700}.fl-hd .sm{opacity:.9}
.fl-days{display:flex;background:#fff;font-size:12px;text-align:center}.fl-days div{flex:1;padding:6px 0;color:#666}.fl-days div b{display:block;font-size:13px;color:#222}
.fl-days .on{border-bottom:2px solid}.fl-days .on b{color:inherit}
.fl-flt{display:flex;gap:8px;background:#fff;padding:8px 12px;font-size:12.5px;border-top:1px solid #f0f0f0}.fl-flt span{background:#f3f4f6;border-radius:12px;padding:2px 10px}
.fl-it{background:#fff;margin:8px 10px;border-radius:10px;padding:12px 14px}
.fl-r{display:flex;align-items:center;gap:8px}.fl-t{font-size:22px;font-weight:700}.fl-ap{font-size:12.5px;color:#666}
.fl-mid{flex:1;text-align:center;font-size:11.5px;color:#999}.fl-mid i{display:block;border-top:1px solid #ccc;margin:2px 6px}
.fl-pr{text-align:right;min-width:72px}.fl-pr b{font-size:20px}.fl-pr small{display:block;font-size:11px;color:#999}
.fl-ft{font-size:12px;color:#888;margin-top:6px;display:flex;gap:10px;flex-wrap:wrap}
.fl-note{font-size:12.5px;color:#a26b00;background:#fff8e6;margin:8px 10px;border-radius:8px;padding:8px 12px;line-height:1.6}
"""


def flight_list_phone(p):
    """Flight / train search results. p: time, app, color, route, date_label, days [(d, w, price)], on, items:
    {dep, arr, dep_ap, arr_ap, no, dur, price, tags, extra}, notes [..], kind ("机票"/"火车票")."""
    c = p.get("color", "#2f7bf5")
    days = "".join('<div class="%s" style="%s"><b>%s</b>%s<br>¥%s</div>' % ("on" if i == p.get("on", 1) else "", "color:%s;border-color:%s" % (c, c) if i == p.get("on", 1) else "", esc(d), esc(w), esc(pr))
                   for i, (d, w, pr) in enumerate(p.get("days", [])))
    items = ""
    for it in p["items"]:
        tags = "".join('<span class="tagr" style="color:%s">%s</span>' % (t[1], esc(t[0])) if isinstance(t, tuple) else "<span>%s</span>" % esc(t) for t in it.get("tags", []))
        items += ('<div class="fl-it"><div class="fl-r"><div><div class="fl-t">%s</div><div class="fl-ap">%s</div></div><div class="fl-mid">%s<i></i>%s</div>'
                  '<div style="text-align:right"><div class="fl-t">%s</div><div class="fl-ap">%s</div></div><div class="fl-pr"><b style="color:%s">¥%s</b><small>%s</small></div></div>'
                  '<div class="fl-ft">%s</div></div>'
                  % (esc(it["dep"]), esc(it["dep_ap"]), esc(it["dur"]), esc(it["no"]), esc(it["arr"]), esc(it["arr_ap"]), c, esc(it["price"]), esc(it.get("cls", "经济舱")), tags + esc(it.get("extra", ""))))
    notes = "".join('<div class="fl-note">%s</div>' % esc(n) for n in p.get("notes", []))
    body = (nav(p.get("app", "行旅出行"), "‹", "⋯", bg=c, fg="#fff", border=False)
            + '<div class="fl-hd" style="background:%s"><div class="rt">%s</div><div class="sm">%s</div></div>' % (c, esc(p["route"]), esc(p["date_label"]))
            + '<div class="fl-days">%s</div><div class="fl-flt">%s</div>' % (days, "".join("<span>%s</span>" % x for x in (
                ["只看高铁", "出发时间 ↑", "价格", "坐席 ▾", "筛选 ▾"] if "火车" in p.get("app", "") else ["直飞", "时间 ↑", "价格", "航司 ▾", "筛选 ▾"])))
            + notes + items + '<div style="text-align:center;color:#bbb;font-size:12px;padding:10px">— 共 %d 个结果 —</div><div class="home"><i></i></div>' % len(p["items"]))
    return phone(p["route"], body, FL_CSS, time=p.get("time", "10:24"), sb_bg=c, sb_fg="#fff")


CAL_CSS = """
body{background:#fff}
.cl-hd{padding:4px 18px 8px}.cl-hd h1{font-size:28px}.cl-hd span{color:#f23d3d}
.cl-wk{display:flex;padding:0 8px;text-align:center;font-size:12px;color:#888}.cl-wk div{flex:1}.cl-wk b{display:block;font-size:17px;color:#222;width:34px;height:34px;line-height:34px;margin:2px auto;border-radius:50%;font-weight:500}
.cl-wk .on b{background:#f23d3d;color:#fff}.cl-wk .td b{color:#f23d3d}
.cl-day{font-size:14px;color:#555;padding:8px 18px;border-top:1px solid #eee;border-bottom:1px solid #eee;background:#fafafa}
.cl-grid{position:relative;margin-left:56px;margin-right:10px}
.cl-h{position:absolute;left:-50px;font-size:11px;color:#aaa;width:42px;text-align:right}
.cl-l{position:absolute;left:0;right:0;border-top:1px solid #eee}
.cl-e{position:absolute;left:4px;right:4px;border-radius:5px;padding:3px 8px;font-size:12.5px;line-height:1.35;overflow:hidden;border-left:3px solid}
.cl-e b{font-weight:600;display:block}
.cl-tab{display:flex;justify-content:space-around;border-top:1px solid #eee;padding:8px 0 2px;font-size:13px;color:#f23d3d}
"""


def calendar_day_phone(p):
    """iOS-like day view. p: time, month_title, week [(wd, d)], on (index), today (index), day_label, hours (h0, h1),
    events [{start, end, title, place, color}], all_day [title]."""
    h0, h1 = p.get("hours", (7, 22))
    ph = 52
    wk = "".join('<div class="%s">%s<b>%s</b></div>' % (" ".join(x for x in ("on" if i == p["on"] else "", "td" if i == p.get("today") else "") if x), esc(w), esc(d))
                 for i, (w, d) in enumerate(p["week"]))
    lines = "".join('<div class="cl-l" style="top:%dpx"></div><div class="cl-h" style="top:%dpx">%02d:00</div>' % ((h - h0) * ph, (h - h0) * ph - 7, h) for h in range(h0, h1 + 1))
    evs = ""
    for e in p.get("events", []):
        a = int(e["start"][:2]) * 60 + int(e["start"][3:])
        b = int(e["end"][:2]) * 60 + int(e["end"][3:])
        col = e.get("color", "#3b82f6")
        if (b - a) >= 60:
            inner = "<b>%s</b>%s<br>%s–%s" % (esc(e["title"]), esc(e.get("place", "")), e["start"], e["end"])
        else:   # a short event: one line, title and time side by side
            inner = '<b style="display:inline">%s</b>　%s–%s　<span style="color:#666">%s</span>' % (esc(e["title"]), e["start"], e["end"], esc(e.get("place", "")))
        evs += ('<div class="cl-e" style="top:%dpx;height:%dpx;background:%s22;border-color:%s;color:#222;white-space:nowrap">%s</div>'
                % ((a - h0 * 60) * ph // 60 + 1, max(22, (b - a) * ph // 60 - 2), col, col, inner))
    ad = "".join('<div style="margin:6px 18px 0;background:#f3e8ff;border-radius:5px;padding:3px 8px;font-size:12.5px">全天 · %s</div>' % esc(t) for t in p.get("all_day", []))
    body = ('<div class="nav" style="color:#f23d3d;font-weight:400"><span class="bk" style="width:auto;font-size:17px">‹ %s</span><span></span><span class="nr" style="color:#f23d3d">🔍 ＋</span></div>'
            % esc(p.get("back", "11月"))
            + '<div class="cl-hd"><h1>%s</h1></div><div class="cl-wk">%s</div><div class="cl-day">%s</div>%s'
              % (esc(p["month_title"]), wk, esc(p["day_label"]), ad)
            + '<div class="cl-grid" style="height:%dpx;margin-top:14px">%s%s</div>' % ((h1 - h0) * ph + 10, lines, evs)
            + '<div class="cl-tab"><span>今天</span><span>日历</span><span>收件箱</span></div><div class="home"><i></i></div>')
    return phone(p.get("title", "日历"), body, CAL_CSS, time=p.get("time", "10:24"))


MAP_CSS = """
.mp-map{height:300px;position:relative;overflow:hidden;background:#e9efe3}
.mp-map .rd{position:absolute;background:#fff;border:1px solid #dcdcdc}
.mp-map .rv{position:absolute;background:#a9cdf2}
.mp-map .pk{position:absolute;background:#cfe6c3;border-radius:30px}
.mp-map .rt{position:absolute;border-top:6px solid;border-radius:3px}
.mp-map .pin{position:absolute;font-size:26px}
.mp-map .lb{position:absolute;font-size:11px;color:#666;background:rgba(255,255,255,.75);padding:0 3px}
.mp-od{background:#fff;padding:10px 16px;border-bottom:1px solid #eee;font-size:14px;line-height:1.9}.mp-od i{font-style:normal;display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:8px}
.mp-tabs{display:flex;background:#fff;font-size:14px;text-align:center}.mp-tabs div{flex:1;padding:8px 0;color:#666}.mp-tabs .on{font-weight:600;border-bottom:2px solid}
.mp-op{background:#fff;margin:8px 10px;border-radius:10px;padding:12px 14px}
.mp-op .t{font-size:20px;font-weight:700}.mp-op .s{font-size:12.5px;color:#777;margin-top:2px}
.mp-st{font-size:13px;color:#444;line-height:1.9;margin-top:6px;border-top:1px dashed #eee;padding-top:6px}
"""


def map_phone(p):
    """Route planning. p: time, app, color, frm, to, tabs, on, options [{t, s, steps?, tag?}], when (出发时间说明)."""
    c = p.get("color", "#1a73e8")
    tabs = "".join('<div class="%s" style="%s">%s</div>' % ("on" if t == p["on"] else "", "color:%s;border-color:%s" % (c, c) if t == p["on"] else "", esc(t)) for t in p["tabs"])
    ops = ""
    for o in p["options"]:
        steps = "".join("<div>%s</div>" % esc(s) for s in o.get("steps", []))
        tag = '<span class="tagr" style="color:%s;margin-left:8px;vertical-align:middle">%s</span>' % (c, esc(o["tag"])) if o.get("tag") else ""
        ops += '<div class="mp-op"><div class="t">%s%s</div><div class="s">%s</div>%s</div>' % (esc(o["t"]), tag, esc(o["s"]), '<div class="mp-st">%s</div>' % steps if steps else "")
    mapd = ('<div class="mp-map"><div class="pk" style="left:220px;top:30px;width:140px;height:90px"></div><div class="rv" style="left:-20px;top:200px;width:460px;height:26px;transform:rotate(-8deg)"></div>'
            '<div class="rd" style="left:0;top:120px;width:390px;height:12px"></div><div class="rd" style="left:150px;top:0;width:12px;height:300px"></div>'
            '<div class="rd" style="left:0;top:250px;width:390px;height:9px;transform:rotate(4deg)"></div><div class="rd" style="left:300px;top:0;width:9px;height:300px;transform:rotate(10deg)"></div>'
            '<div class="rt" style="left:60px;top:124px;width:96px;border-color:%s"></div><div class="rt" style="left:153px;top:40px;width:6px;height:84px;border-left:6px solid %s;border-top:0"></div>'
            '<div class="rt" style="left:156px;top:40px;width:160px;border-color:%s"></div>'
            '<span class="pin" style="left:44px;top:100px">🟢</span><span class="pin" style="left:306px;top:12px">📍</span>'
            '<span class="lb" style="left:30px;top:140px">%s</span><span class="lb" style="left:250px;top:58px">%s</span></div>'
            % (c, c, c, esc(p.get("frm_label", p["frm"])), esc(p.get("to_label", p["to"]))))
    body = (nav(p.get("app", "路路通地图"), "‹", "⋯") + mapd
            + '<div class="mp-od"><div><i style="background:#2bb24c"></i>%s</div><div><i style="background:#e8453c"></i>%s</div><div class="sm mu">%s</div></div>'
              % (esc(p["frm"]), esc(p["to"]), esc(p.get("when", "现在出发")))
            + '<div class="mp-tabs">%s</div>%s<div class="home"><i></i></div>' % (tabs, ops))
    return phone(p.get("app", "路路通地图"), body, MAP_CSS, time=p.get("time", "10:24"))


# ================================================================ notices / articles

NOTE_CSS = """
body{background:#fff}
.nt{padding:6px 20px 24px}.nt h1{font-size:21px;line-height:1.45}.nt .meta{color:#999;font-size:12.5px;margin:8px 0 14px}
.nt p{font-size:15.5px;line-height:1.85;margin:10px 0;color:#333}.nt .box{background:#f6f8fa;border-left:3px solid;padding:10px 14px;font-size:15px;line-height:1.85}
.nt .tag{display:inline-block;font-size:12px;padding:0 6px;border-radius:3px;color:#fff;margin-right:6px;vertical-align:2px}
.nt-ft{border-top:8px solid #f4f4f4;padding:12px 20px;font-size:13px;color:#888}
.nt-cm{padding:8px 20px;border-bottom:1px solid #f2f2f2;font-size:14px}.nt-cm .u{color:#888;font-size:12px}
"""


def notice_phone(p):
    """Notice / article page. p: time, app, title, tag (text, color), meta, paras [text or ("box", html)], sign, reads, comments [(u, t, text)]."""
    paras = "".join('<div class="box" style="border-color:%s">%s</div>' % (p.get("color", "#1677ff"), x[1]) if isinstance(x, tuple) else "<p>%s</p>" % esc(x) for x in p["paras"])
    tag = '<span class="tag" style="background:%s">%s</span>' % (p["tag"][1], esc(p["tag"][0])) if p.get("tag") else ""
    cms = "".join('<div class="nt-cm"><div class="u">%s · %s</div>%s</div>' % (esc(u), esc(t), esc(x)) for u, t, x in p.get("comments", []))
    body = (nav(p.get("app", "公告"), "‹", "···")
            + '<div class="nt"><h1>%s%s</h1><div class="meta">%s</div>%s<p style="text-align:right">%s</p></div>' % (tag, esc(p["title"]), esc(p["meta"]), paras, p.get("sign", ""))
            + '<div class="nt-ft">%s</div>%s<div class="home"><i></i></div>' % (esc(p.get("reads", "")), cms))
    return phone(p["title"], body, NOTE_CSS, time=p.get("time", "10:24"))


# ================================================================ desktop OA form

OA_CSS = """
body{background:#f0f2f5}
.oa-top{height:52px;background:#1f2d3d;color:#fff;display:flex;align-items:center;padding:0 22px;gap:30px;font-size:14px}.oa-top b{font-size:17px}
.oa-top span{opacity:.8}.oa-top .r{margin-left:auto;opacity:.9}
.oa-b{display:flex}
.oa-sd{width:200px;background:#fff;min-height:860px;border-right:1px solid #e6e6e6;font-size:14px;padding-top:10px}.oa-sd div{padding:10px 24px;color:#555}.oa-sd .on{background:#e8f1ff;color:#1677ff;border-right:3px solid #1677ff}
.oa-sd h6{font-size:12px;color:#aaa;font-weight:400;padding:12px 24px 4px}
.oa-mn{flex:1;padding:18px 24px}
.oa-cr{font-size:12.5px;color:#999;margin-bottom:12px}
.oa-card{background:#fff;border-radius:6px;padding:18px 24px;margin-bottom:14px}.oa-card h2{font-size:17px;margin-bottom:12px}
.oa-f{display:grid;grid-template-columns:repeat(3,1fr);gap:14px 30px;font-size:14px}
.oa-f label{display:block;color:#888;font-size:12.5px;margin-bottom:4px}.oa-f .in{border:1px solid #d9d9d9;border-radius:4px;padding:6px 10px;background:#fafafa}
.oa-t{width:100%;border-collapse:collapse;font-size:13.5px}.oa-t th{background:#fafafa;color:#666;font-weight:400;text-align:left}.oa-t td,.oa-t th{border:1px solid #eee;padding:9px 12px}
.oa-flow{display:flex;gap:0;font-size:13px}.oa-flow div{flex:1;text-align:center;color:#999;position:relative}.oa-flow div b{display:block;width:26px;height:26px;line-height:26px;border-radius:50%;background:#ddd;color:#fff;margin:0 auto 4px}
.oa-flow .ok b{background:#52c41a}.oa-flow .cur b{background:#1677ff}.oa-flow .cur{color:#1677ff}
.oa-btn{display:inline-block;padding:7px 22px;border-radius:4px;font-size:14px;margin-right:10px}
"""


def oa_form(p):
    """Company OA system: a filled form in a browser. p: site, domain, menu [(group, [items])], on, crumb, title, fields [(label, value)],
    table (cols, rows), flow [(name, state)], notes, tabs."""
    menu = ""
    for g, items in p["menu"]:
        menu += "<h6>%s</h6>" % esc(g) + "".join('<div class="%s">%s</div>' % ("on" if it == p["on"] else "", esc(it)) for it in items)
    fields = "".join('<div><label>%s</label><div class="in">%s</div></div>' % (esc(k), esc(v)) for k, v in p["fields"])
    cols, rows = p.get("table", ([], []))
    table = ('<table class="oa-t"><tr>%s</tr>%s</table>' % ("".join("<th>%s</th>" % esc(c) for c in cols), "".join(
        "<tr>%s</tr>" % "".join("<td>%s</td>" % esc(x) for x in r) for r in rows))) if cols else ""
    flow = "".join('<div class="%s"><b>%d</b>%s</div>' % (st, i + 1, esc(n)) for i, (n, st) in enumerate(p.get("flow", [])))
    body = ('<div class="oa-top"><b>%s</b><span>工作台</span><span>审批</span><span>报销</span><span>考勤</span><span>通讯录</span><span>知识库</span><span class="r">🔔 3　%s</span></div>'
            % (esc(p["site"]), esc(p.get("user", "林舟")))
            + '<div class="oa-b"><div class="oa-sd">%s</div><div class="oa-mn"><div class="oa-cr">%s</div>' % (menu, esc(p["crumb"]))
            + '<div class="oa-card"><h2>%s</h2><div class="oa-f">%s</div></div>' % (esc(p["title"]), fields)
            + ('<div class="oa-card"><h2>%s</h2>%s</div>' % (esc(p.get("table_title", "明细")), table) if table else "")
            + ('<div class="oa-card"><h2>审批流程</h2><div class="oa-flow">%s</div></div>' % flow if flow else "")
            + '<div class="oa-card sm mu">%s<div style="margin-top:12px"><span class="oa-btn" style="background:#1677ff;color:#fff">提交</span><span class="oa-btn" style="border:1px solid #ccc">保存草稿</span></div></div>'
              % "".join("<div>%s</div>" % esc(n) for n in p.get("notes", []))
            + '</div></div>')
    return browser(p.get("title_tab", p["title"] + " - " + p["site"]), p["domain"] + p.get("path", ""), body, OA_CSS,
                   tabs=p.get("tabs", ["新标签页"]), active=p.get("active", 0))
