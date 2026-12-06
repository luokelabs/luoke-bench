#!/usr/bin/env python3
"""总结这页（digest）：40 篇自己写的长文章 → 页面（pages/*.html）和题表（sets/digest.jsonl），出自同一份数据。

    python3 -I screen/digest/gen.py              # 用 heights.json 里量好的高度切图
    python3 -I screen/digest/gen.py --measure    # 先用 Playwright 量每篇文章的实际高度，写进 heights.json，再切图

文章在 articles_*.py（每篇一个 dict，见 ARTICLE 说明）。每篇是一张或几张截图：
- 电脑：1440 宽的浏览器窗口（desktop.py 的 browser），文章页不超过 2400 高就一张整页，长了切成 2–3 张往下翻的截图；
- 手机：390 宽、2 倍，状态栏和 App 顶栏每张都在，正文切成 1–3 张长截图（每张不超过 2050 CSS px）。
相邻两张重叠 160 px，保证每一行字至少在一张里完整露出来。

正文用一种很简单的标记：空行分段；`## ` 小标题；`### ` 三级标题；`- ` 列表；`| a | b |` 表格（第一行是表头）；
`> ` 提示框；`[[IMG:说明]]` 配图（色块加图注）；`[[AD:标题|一句话]]` 文中广告；`**粗体**`。
ARTICLE = {id, kind, layout, site, url, title, author, time, body, ads, related, comments, hot, ask, ref, facts, never, design}
（可选 numbers_ok：原文里没有、但由原文算得出的数，比如两项费用相加的合计，写进总结不算编数字。）
facts 写成 (text, need, "关键词1|同义; 关键词2")。

只用标准库（--measure 要 Playwright，和 render.py 一样）。
"""
import html as _html
import json
import math
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
import desktop as D  # noqa: E402

PAGES = os.path.join(HERE, "pages")
SETS = os.path.join(HERE, "sets")
HEIGHTS = os.path.join(HERE, "heights.json")
FONT = '"PingFang SC", "Hiragino Sans GB", sans-serif'
OVERLAP = 160
DESK_MAX = 2400
PHONE_MAX = 2300
CHROME = 104          # browser tabs + address bar + bookmarks


def esc(s):
    return _html.escape(str(s), quote=True)


def inline(s):
    s = esc(s)
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)


def body_html(body, ad_html):
    """mini markup -> HTML"""
    out = []
    blocks = re.split(r"\n\s*\n", body.strip())
    for b in blocks:
        lines = [l.rstrip() for l in b.strip().split("\n") if l.strip()]
        if not lines:
            continue
        first = lines[0]
        if first.startswith("[[AD:"):
            t, _, d = first[5:-2].partition("|")
            out.append(ad_html(t, d))
        elif first.startswith("[[IMG:"):
            cap = first[6:-2]
            h = 120 + hash_(cap) % 60
            out.append(f'<figure class="img"><div style="height:{h}px;background:linear-gradient(135deg,hsl({hash_(cap) % 360},35%,72%),'
                       f'hsl({(hash_(cap) + 40) % 360},30%,55%))"></div><figcaption>{inline(cap)}</figcaption></figure>')
        elif first.startswith("## "):
            out.append(f"<h2>{inline(first[3:])}</h2>")
            if lines[1:]:
                out.append(body_html("\n".join(lines[1:]), ad_html))
        elif first.startswith("### "):
            out.append(f"<h3>{inline(first[4:])}</h3>")
            if lines[1:]:
                out.append(body_html("\n".join(lines[1:]), ad_html))
        elif first.startswith("- "):
            out.append("<ul>" + "".join(f"<li>{inline(l[2:])}</li>" for l in lines) + "</ul>")
        elif first.startswith("|"):
            rows = [[c.strip() for c in l.strip().strip("|").split("|")] for l in lines]
            th = "".join(f"<th>{inline(c)}</th>" for c in rows[0])
            tb = "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in rows[1:])
            out.append(f'<table class="tb"><thead><tr>{th}</tr></thead><tbody>{tb}</tbody></table>')
        elif first.startswith("> "):
            out.append('<div class="tip">' + "<br>".join(inline(l[2:]) for l in lines) + "</div>")
        else:
            out.append("<p>" + "<br>".join(inline(l) for l in lines) + "</p>")
    return "".join(out)


def body_text(body):
    """文章本身的字（不含文中广告），给 check 数字数、核 never 用"""
    t = re.sub(r"\[\[AD:[^\]]*\]\]", "", body)
    t = re.sub(r"\[\[IMG:([^\]]*)\]\]", r"\1", t)
    t = re.sub(r"^(#+ |- |> )", "", t, flags=re.M).replace("**", "").replace("|", " ")
    return t


def hash_(s):
    return sum(ord(c) * (i + 3) for i, c in enumerate(str(s)))


def theme(a):
    return a.get("color") or f"hsl({hash_(a['site']) % 360},55%,40%)"


# ================================================================ desktop page layouts (each returns the #pg html + css)

ARTICLE_CSS = """
.art{font-size:16px;line-height:1.8;color:#262626}
.art p{margin:0 0 14px;text-align:justify}.art h2{font-size:19px;margin:22px 0 10px;color:#111}.art h3{font-size:17px;margin:16px 0 8px}
.art ul{margin:0 0 14px 22px}.art li{margin:3px 0}
.art .tb{border-collapse:collapse;width:100%;margin:6px 0 16px;font-size:14px;line-height:1.6}
.art .tb th,.art .tb td{border:1px solid #dcdcdc;padding:6px 10px;text-align:left}.art .tb th{background:#f3f4f6}
.art .tip{background:#f6f8fb;border-left:4px solid #8aa6cf;padding:10px 14px;margin:0 0 14px;font-size:15px;color:#333}
.art figure{margin:4px 0 16px}.art figure div{border-radius:4px}.art figcaption{font-size:13px;color:#888;text-align:center;margin-top:6px}
.inad{border:1px solid #eee;background:#fffaf3;display:flex;gap:14px;align-items:center;padding:12px 14px;margin:0 0 16px;border-radius:4px;position:relative}
.inad .pic{width:96px;height:64px;border-radius:4px;flex:none}.inad b{font-size:15px;display:block}.inad span{font-size:13px;color:#777}
.inad i{position:absolute;right:6px;top:4px;font-style:normal;font-size:11px;color:#aaa;border:1px solid #ddd;padding:0 4px;border-radius:2px}
"""


def desk_ad(t, d):
    return (f'<div class="inad"><div class="pic" style="background:linear-gradient(135deg,hsl({hash_(t) % 360},60%,70%),hsl({(hash_(t) + 50) % 360},55%,50%))"></div>'
            f'<div><b>{esc(t)}</b><span>{esc(d)}</span></div><i>广告</i></div>')


def comments_html(cs, cls="cm"):
    out = []
    for c in cs:
        u, t, likes = c[0], c[1], c[2]
        rep = c[3] if len(c) > 3 else None
        when = c[4] if len(c) > 4 else None
        out.append(f'<div class="{cls}">{D.avatar(u, 34)}<div class="cb"><div class="cu"><b>{esc(u)}</b><span>{esc(when or "")}</span></div>'
                   f'<div class="ct">{inline(t)}</div>'
                   + (f'<div class="cr"><b>{esc(rep[0])}</b>：{inline(rep[1])}</div>' if rep else "")
                   + f'<div class="cl">回复 · 👍 {likes}</div></div></div>')
    return "".join(out)


CM_CSS = """
.cm{display:flex;gap:10px;padding:12px 0;border-bottom:1px solid #f0f0f0;font-size:14px}.cm .cb{flex:1;min-width:0}
.cm .cu{display:flex;gap:10px;align-items:baseline}.cm .cu b{font-size:13px;color:#4a6a9b;font-weight:500}.cm .cu span{font-size:12px;color:#aaa}
.cm .ct{margin:4px 0;line-height:1.65;color:#222}.cm .cr{background:#f6f6f6;padding:6px 10px;font-size:13px;color:#555;border-radius:3px;margin:4px 0}
.cm .cl{font-size:12px;color:#999}
"""


def desk_news(a, rng):
    c = theme(a)
    nav = a.get("nav") or ["首页", "要闻", "本地", "财经", "科技", "教育", "健康", "房产", "汽车", "文旅", "评论", "视频"]
    hot = "".join(f'<div class="hi"><em>{i + 1}</em><span>{esc(t)}</span></div>' for i, t in enumerate(a.get("hot", [])))
    rel = "".join(f'<div class="rl"><div class="rp" style="background:hsl({hash_(t) % 360},30%,75%)"></div><div><b>{esc(t)}</b><span>{esc(a["site"])} · {rng.randint(2, 30)}小时前</span></div></div>' for t in a.get("related", []))
    ads = a.get("ads", [])
    side_ad = ""
    if ads:
        t, d = ads[0]
        side_ad = (f'<div class="sad" style="background:linear-gradient(135deg,hsl({hash_(t) % 360},55%,45%),hsl({(hash_(t) + 60) % 360},55%,60%))">'
                   f'<b>{esc(t)}</b><p>{esc(d)}</p><span>了解详情</span><i>广告</i></div>')
    html = f"""<div class="dn"><div class="dn-top"><span>{esc(a['site'])}客户端</span><span>手机版</span><span>无障碍</span><div class="r"><span>登录</span><span>注册</span></div></div>
<div class="dn-hd"><div class="lg" style="color:{c}">{esc(a['site'])}</div><div class="sch">搜索新闻、话题<b style="background:{c}">搜索</b></div></div>
<div class="dn-nav" style="background:{c}">{''.join(f'<span{" class=on" if n == a.get("section") else ""}>{esc(n)}</span>' for n in nav)}</div>
<div class="dn-in"><div class="dn-m"><div class="crumb">首页 › {esc(a.get('section', '要闻'))} › 正文</div>
<h1>{esc(a['title'])}</h1><div class="meta"><span>{esc(a['time'])}</span><span>来源：{esc(a['author'])}</span><span>阅读 {esc(a.get('reads', '3.2万'))}</span><span class="fs">字号 大 中 小</span></div>
<div class="art">{body_html(a['body'], desk_ad)}</div>
<div class="ed">（责任编辑：{esc(a.get('editor', '周宁'))}）</div>
<div class="share"><span>分享到：</span><span>朋友圈</span><span>微博</span><span>复制链接</span></div>
<div class="sec"><b>相关推荐</b></div>{rel}
<div class="sec"><b>网友评论</b><span>共 {a.get('ncomments', rng.randint(80, 900))} 条 · 文明上网理性发言</span></div><div class="inp">我来说两句…</div>{comments_html(a.get('comments', []))}
</div><div class="dn-s"><div class="bx"><h4>24小时热榜</h4>{hot}</div>{side_ad}
<div class="bx"><h4>{esc(a['site'])}公众号</h4><div class="qr"></div><p style="font-size:12px;color:#888;text-align:center;padding:6px">扫码关注，第一时间看新闻</p></div></div></div>
<div class="dn-ft">关于我们 · 联系方式 · 广告服务 · 违法和不良信息举报 · 版权声明<br>{esc(a['site'])} 版权所有 · 本站内容未经授权不得转载</div></div>"""
    css = ARTICLE_CSS + CM_CSS + f"""
.dn{{background:#fff;font-size:13px;color:#222}}
.dn-top{{height:28px;background:#f5f5f5;display:flex;align-items:center;gap:16px;padding:0 120px;font-size:12px;color:#666}}.dn-top .r{{margin-left:auto;display:flex;gap:14px}}
.dn-hd{{display:flex;align-items:center;gap:40px;padding:14px 120px}}.dn-hd .lg{{font-size:30px;font-weight:800;letter-spacing:3px}}
.dn-hd .sch{{width:420px;height:34px;border:2px solid #ddd;border-radius:4px;display:flex;justify-content:space-between;align-items:center;padding-left:12px;color:#aaa}}
.dn-hd .sch b{{height:100%;color:#fff;padding:0 20px;display:flex;align-items:center;font-weight:400}}
.dn-nav{{display:flex;padding:0 120px;color:#fff;font-size:15px}}.dn-nav span{{padding:9px 16px}}.dn-nav span.on{{background:rgba(0,0,0,.22)}}
.dn-in{{display:flex;gap:40px;padding:16px 120px 0}}.dn-m{{flex:1;min-width:0}}.dn-s{{width:320px;flex:none}}
.crumb{{font-size:12px;color:#999;margin-bottom:10px}}
.dn h1{{font-size:28px;line-height:1.4;margin-bottom:10px}}.meta{{display:flex;gap:20px;font-size:13px;color:#888;padding-bottom:12px;border-bottom:1px solid #eee;margin-bottom:18px}}.meta .fs{{margin-left:auto}}
.ed{{text-align:right;color:#888;font-size:13px;margin:8px 0}}.share{{display:flex;gap:14px;font-size:13px;color:#666;padding:10px 0;border-top:1px solid #eee}}
.sec{{display:flex;align-items:baseline;gap:12px;border-bottom:2px solid {c};padding:6px 0;margin-top:18px}}.sec b{{font-size:17px}}.sec span{{font-size:12px;color:#999}}
.rl{{display:flex;gap:12px;padding:10px 0;border-bottom:1px solid #f2f2f2}}.rl .rp{{width:120px;height:70px;border-radius:3px;flex:none}}.rl b{{display:block;font-size:15px;font-weight:500;margin-bottom:6px}}.rl span{{font-size:12px;color:#999}}
.inp{{border:1px solid #ddd;border-radius:4px;height:60px;padding:8px;color:#aaa;margin:10px 0}}
.bx{{border:1px solid #eee;margin-bottom:16px}}.bx h4{{font-size:15px;padding:8px 12px;background:#fafafa;border-bottom:1px solid #eee}}
.hi{{display:flex;gap:8px;padding:6px 12px;font-size:14px;line-height:1.5}}.hi em{{font-style:normal;width:18px;height:18px;flex:none;background:#bbb;color:#fff;font-size:11px;text-align:center;line-height:18px;border-radius:2px;margin-top:2px}}
.hi:nth-child(-n+4) em{{background:#e0473c}}
.sad{{position:relative;color:#fff;padding:18px;margin-bottom:16px;border-radius:4px}}.sad b{{font-size:19px}}.sad p{{margin:6px 0 12px;font-size:14px}}.sad span{{background:#fff;color:#333;padding:4px 14px;border-radius:14px;font-size:12px}}
.sad i{{position:absolute;right:6px;bottom:4px;font-style:normal;font-size:11px;opacity:.75}}
.qr{{width:110px;height:110px;margin:12px auto 0;background:repeating-linear-gradient(45deg,#333 0 4px,#fff 4px 8px)}}
.dn-ft{{background:#f5f5f5;margin-top:30px;padding:18px;text-align:center;color:#999;font-size:12px;line-height:2}}
"""
    return html, css


def desk_review(a, rng):
    c = theme(a)
    hot = "".join(f'<div class="hr"><span class="n">{i + 1}</span>{esc(t)}</div>' for i, t in enumerate(a.get("hot", [])))
    rel = "".join(f'<div class="rc"><div class="rp" style="background:hsl({hash_(t) % 360},35%,78%)"></div><b>{esc(t)}</b></div>' for t in a.get("related", []))
    ads = a.get("ads", [])
    side = "".join(f'<div class="sad2"><div class="pic" style="background:hsl({hash_(t) % 360},45%,70%)"></div><b>{esc(t)}</b><p>{esc(d)}</p><span>去看看 ›</span><i>广告</i></div>' for t, d in ads[:2])
    html = f"""<div class="rv"><div class="rv-hd"><span class="lg" style="color:{c}">{esc(a['site'])}</span>{''.join(f'<span>{n}</span>' for n in a.get('nav', ['首页', '评测', '导购', '对比', '众测', '社区', '排行榜']))}
<div class="sch">搜索产品、评测</div><span class="btn" style="background:{c}">写评测</span></div>
<div class="rv-in"><div class="rv-m"><div class="crumb">{esc(a['site'])} › {esc(a.get('section', '评测'))} › 正文</div><h1>{esc(a['title'])}</h1>
<div class="au">{D.avatar(a['author'], 40)}<div><b>{esc(a['author'])}</b><span>{esc(a.get('author_tag', '资深评测作者'))}</span></div><div class="tm">{esc(a['time'])} · 阅读 {esc(a.get('reads', '1.8万'))} · 收藏 {rng.randint(200, 3000)}</div></div>
<div class="art">{body_html(a['body'], desk_ad)}</div>
<div class="tags">{''.join(f'<span>#{esc(t)}</span>' for t in a.get('tags', []))}</div>
<div class="acts"><span style="border-color:{c};color:{c}">👍 值 {rng.randint(100, 900)}</span><span>👎 不值 {rng.randint(5, 80)}</span><span>⭐ 收藏</span><span>↗ 分享</span></div>
<div class="sec">相关文章</div><div class="rcs">{rel}</div>
<div class="sec">评论 <span>{a.get('ncomments', rng.randint(40, 400))}</span></div>{comments_html(a.get('comments', []))}
</div><div class="rv-s">{side}<div class="bx2"><h4>本周热门评测</h4>{hot}</div></div></div></div>"""
    css = ARTICLE_CSS + CM_CSS + f"""
.rv{{background:#f4f5f7;font-size:13px;color:#222;padding-bottom:30px}}
.rv-hd{{background:#fff;height:58px;display:flex;align-items:center;gap:24px;padding:0 100px;border-bottom:1px solid #e6e6e6;font-size:15px;color:#444}}
.rv-hd .lg{{font-size:24px;font-weight:800;margin-right:16px}}.rv-hd .sch{{margin-left:auto;width:300px;height:34px;border-radius:17px;background:#f0f1f3;color:#999;font-size:13px;display:flex;align-items:center;padding-left:16px}}
.rv-hd .btn{{color:#fff;padding:6px 16px;border-radius:16px;font-size:13px}}
.rv-in{{display:flex;gap:24px;padding:18px 100px 0}}.rv-m{{flex:1;min-width:0;background:#fff;padding:24px 36px;border-radius:6px}}.rv-s{{width:300px;flex:none}}
.crumb{{font-size:12px;color:#999;margin-bottom:10px}}.rv h1{{font-size:27px;line-height:1.4;margin-bottom:14px}}
.au{{display:flex;gap:10px;align-items:center;padding-bottom:16px;border-bottom:1px solid #eee;margin-bottom:18px}}.au b{{display:block;font-size:14px}}.au span{{font-size:12px;color:#999}}.au .tm{{margin-left:auto;color:#999;font-size:12px}}
.tags{{display:flex;gap:10px;margin:10px 0}}.tags span{{background:#f1f3f6;color:#4b5f80;padding:3px 10px;border-radius:12px;font-size:12px}}
.acts{{display:flex;gap:12px;justify-content:center;padding:14px 0}}.acts span{{border:1px solid #ddd;border-radius:18px;padding:6px 18px;font-size:14px;color:#555}}
.sec{{font-size:17px;font-weight:600;border-left:4px solid {c};padding-left:10px;margin:20px 0 10px}}.sec span{{font-size:13px;color:#999;font-weight:400}}
.rcs{{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}}.rc .rp{{height:90px;border-radius:4px}}.rc b{{display:block;font-size:13px;font-weight:500;margin-top:6px;line-height:1.5}}
.sad2{{background:#fff;border-radius:6px;padding:14px;margin-bottom:14px;position:relative}}.sad2 .pic{{height:130px;border-radius:4px;margin-bottom:8px}}.sad2 b{{font-size:15px}}.sad2 p{{font-size:13px;color:#777;margin:4px 0 8px}}
.sad2 span{{color:#e4572e;font-size:13px}}.sad2 i{{position:absolute;right:20px;top:20px;font-style:normal;font-size:11px;color:#fff;background:rgba(0,0,0,.35);padding:0 5px}}
.bx2{{background:#fff;border-radius:6px;padding:12px 14px}}.bx2 h4{{font-size:15px;margin-bottom:6px}}.hr{{font-size:13px;line-height:1.5;padding:6px 0;display:flex;gap:8px;border-bottom:1px dashed #eee}}.hr .n{{color:#e4572e;font-weight:700;width:14px;flex:none}}
"""
    return html, css


def desk_forum(a, rng):
    c = theme(a)
    floors = []
    lvl = {}

    def post(u, txt, floor, tm, op=False):
        lv, n = lvl.setdefault(u, (rng.randint(2, 14), rng.randint(5, 6000)))
        return (f'<div class="fp"><div class="fu">{D.avatar(u, 52, "6px")}<b>{esc(u)}</b><em>Lv{lv}</em><span>帖子 {n}</span></div>'
                f'<div class="fc"><div class="fm"><span>{"<b class=lz>楼主</b> " if op else ""}发表于 {esc(tm)}</span><span>{floor}</span></div>'
                f'<div class="ftx">{txt}</div><div class="fa"><span>👍 {rng.randint(0, 300)}</span><span>回复</span><span>举报</span></div></div></div>')
    floors.append(post(a["author"], f'<div class="art">{body_html(a["body"], desk_ad)}</div>', "#1", a["time"], True))
    for i, cm in enumerate(a.get("comments", [])):
        u, t = cm[0], cm[1]
        tm = cm[4] if len(cm) > 4 else a.get("reply_time", "2026-11-23")
        floors.append(post(u, f'<div class="rtx">{inline(t)}</div>', f"#{i + 2}", tm))
    side = (f'<div class="fb"><h4>{esc(a.get("board", "经验交流"))} · 热帖</h4>' + "".join(f"<div>· {esc(t)}</div>" for t in a.get("hot", [])) + '</div>'
            + "".join(f'<div class="fb fad" style="background:linear-gradient(135deg,hsl({hash_(t) % 360},45%,45%),hsl({(hash_(t) + 40) % 360},50%,62%))"><b>{esc(t)}</b><div>{esc(d)}</div><i>广告</i></div>' for t, d in a.get("ads", [])[:1])
            + '<div class="fb"><h4>相关帖子</h4>' + "".join(f"<div>· {esc(t)}</div>" for t in a.get("related", [])) + '</div>')
    html = f"""<div class="ff"><div class="ff-hd" style="background:{c}"><span class="lg">{esc(a['site'])}</span><span>首页</span><span>版块</span><span>精华</span><span>问答</span><span>活动</span>
<div class="r"><div class="sb">搜索帖子、用户</div><span>消息</span><span>{esc(a.get('me', '晚风吹过'))}</span></div></div>
<div class="ff-in"><div class="ff-m"><div class="crumb">首页 › {esc(a.get('section', '经验分享'))} › {esc(a.get('board', '经验交流'))} › 正文</div>
<div class="ftt"><h1>{esc(a['title'])}</h1><p><span>查看: {a.get('views', rng.randint(3000, 90000))}</span><span>回复: {len(a.get('comments', [])) + rng.randint(20, 200)}</span><span>收藏 {rng.randint(50, 900)}</span><span>只看楼主</span></p></div>
{''.join(floors)}<div class="pager">1 2 3 4 … 下一页 ›</div></div><div class="ff-s">{side}</div></div></div>"""
    css = ARTICLE_CSS + f"""
.ff{{background:#eef0f2;font-size:13px;color:#222;padding-bottom:20px}}
.ff-hd{{height:52px;display:flex;align-items:center;gap:24px;padding:0 80px;color:#fff;font-size:15px}}.ff-hd .lg{{font-size:22px;font-weight:800}}.ff-hd .r{{margin-left:auto;display:flex;gap:16px;align-items:center;font-size:13px}}
.ff-hd .sb{{width:260px;height:30px;border-radius:4px;background:rgba(255,255,255,.25);padding-left:10px;display:flex;align-items:center;color:#eee}}
.ff-in{{display:flex;gap:18px;padding:14px 80px 0}}.ff-m{{flex:1;min-width:0}}.ff-s{{width:280px;flex:none}}
.crumb{{font-size:12px;color:#888;margin-bottom:8px}}.ftt{{background:#fff;padding:14px 20px;border:1px solid #e1e4e8;border-bottom:none}}.ftt h1{{font-size:23px;line-height:1.4}}
.ftt p{{display:flex;gap:18px;color:#999;font-size:12px;margin-top:6px}}
.fp{{display:flex;background:#fff;border:1px solid #e1e4e8;border-top:none}}.fu{{width:150px;flex:none;background:#f7f8fa;padding:14px 10px;text-align:center;font-size:12px;color:#888;border-right:1px solid #eceef1}}
.fu b{{display:block;color:#3a5a8c;font-size:13px;margin:6px 0 2px}}.fu em{{font-style:normal;background:#f0b44c;color:#fff;font-size:11px;padding:0 5px;border-radius:2px}}.fu span{{display:block;margin-top:4px}}
.fc{{flex:1;padding:12px 22px;min-width:0}}.fm{{display:flex;justify-content:space-between;font-size:12px;color:#999;padding-bottom:8px;border-bottom:1px dashed #eee;margin-bottom:10px}}.fm .lz{{background:{c};color:#fff;font-weight:400;padding:0 5px;border-radius:2px}}
.rtx{{font-size:15px;line-height:1.75}}.fa{{display:flex;gap:16px;justify-content:flex-end;font-size:12px;color:#aaa;margin-top:8px}}
.pager{{background:#fff;border:1px solid #e1e4e8;border-top:none;padding:10px;text-align:center;color:#666}}
.fb{{background:#fff;border:1px solid #e1e4e8;margin-bottom:14px;padding:10px 12px;font-size:13px;line-height:1.9}}.fb h4{{font-size:14px;border-bottom:1px solid #eee;margin-bottom:4px;padding-bottom:4px}}
.fad{{color:#fff;border:none;position:relative}}.fad b{{font-size:16px}}.fad i{{position:absolute;right:6px;bottom:2px;font-style:normal;font-size:10px;opacity:.7}}
"""
    return html, css


def desk_qa(a, rng):
    c = theme(a)
    others = "".join(f'<div class="oa">{D.avatar(cm[0], 30)}<div><b>{esc(cm[0])}</b><span>{esc(cm[4] if len(cm) > 4 else "")}</span><p>{inline(cm[1])}</p><em>有用 {cm[2]} · 评论</em></div></div>'
                     for cm in a.get("comments", []))
    rel = "".join(f'<div>{esc(t)}<span>{rng.randint(3, 400)} 个回答</span></div>' for t in a.get("related", []))
    ads = "".join(f'<div class="qad"><b>{esc(t)}</b><p>{esc(d)}</p><i>广告</i></div>' for t, d in a.get("ads", [])[:1])
    q = a.get("question", {})
    useful = rng.randint(800, 9000)
    html = f"""<div class="qa"><div class="qa-hd"><span class="lg" style="color:{c}">{esc(a['site'])}</span><span>推荐</span><span>热榜</span><span>话题</span><span>圆桌</span><div class="sch">搜索你感兴趣的内容</div><span class="ask" style="background:{c}">我要提问</span></div>
<div class="qa-q"><div class="w"><div class="tg">{''.join(f'<span>{esc(t)}</span>' for t in a.get('tags', []))}</div><h1>{esc(q.get('title', a['title']))}</h1><p>{inline(q.get('text', ''))}</p>
<div class="qs"><span class="fo" style="background:{c}">关注问题</span><span>✎ 我来答</span><span>{q.get('follow', rng.randint(200, 9000))} 人关注 · 被浏览 {q.get('views', '86.3万')}</span></div></div></div>
<div class="qa-in"><div class="qa-m"><div class="cnt">{q.get('answers', rng.randint(60, 800))} 个回答 · 默认排序</div>
<div class="an"><div class="aa">{D.avatar(a['author'], 38)}<div><b>{esc(a['author'])}</b><span>{esc(a.get('author_tag', ''))}</span></div></div>
<div class="ag">{useful} 人觉得这个回答有用</div><div class="art">{body_html(a['body'], desk_ad)}</div><div class="at">发布于 {esc(a['time'])} · 著作权归作者所有</div>
<div class="ab"><span style="background:#e6f4f1;color:{c}">👍 有用 {useful}</span><span>没用</span><span>💬 {rng.randint(40, 600)} 条评论</span><span>↗ 分享</span><span>☆ 收藏</span></div></div>
<div class="more">其他回答</div>{others}</div>
<div class="qa-s"><div class="bx3"><h4>相关问题</h4>{rel}</div>{ads}</div></div></div>"""
    css = ARTICLE_CSS + f"""
.qa{{background:#f6f6f6;font-size:14px;color:#1a1a1a;padding-bottom:30px}}
.qa-hd{{background:#fff;height:54px;display:flex;align-items:center;gap:26px;padding:0 160px;font-size:15px;color:#555;box-shadow:0 1px 3px rgba(0,0,0,.06)}}.qa-hd .lg{{font-size:24px;font-weight:800}}
.qa-hd .sch{{margin-left:auto;width:340px;height:34px;background:#f6f6f6;border-radius:17px;color:#999;font-size:13px;display:flex;align-items:center;padding-left:16px}}.qa-hd .ask{{color:#fff;padding:6px 18px;border-radius:17px;font-size:14px}}
.qa-q{{background:#fff;margin-top:10px;padding:16px 0 14px}}.qa-q .w{{padding:0 160px}}.tg span{{background:#eef6f4;color:{c};border-radius:12px;padding:3px 10px;font-size:13px;margin-right:8px}}
.qa-q h1{{font-size:22px;margin:12px 0 8px;line-height:1.4}}.qa-q p{{color:#444;font-size:15px;line-height:1.7}}.qs{{display:flex;gap:16px;align-items:center;margin-top:12px;color:#888;font-size:14px}}.qs .fo{{color:#fff;padding:6px 16px;border-radius:4px}}
.qa-in{{display:flex;gap:12px;padding:10px 160px 0}}.qa-m{{flex:1;min-width:0;background:#fff;padding:0 20px 10px}}.qa-s{{width:296px;flex:none}}
.cnt{{padding:12px 0;border-bottom:1px solid #eee;font-weight:600}}.an{{padding:16px 0}}.aa{{display:flex;gap:10px;align-items:center}}.aa b{{display:block;font-size:15px}}.aa span{{font-size:13px;color:#888}}
.ag{{font-size:13px;color:#888;margin:10px 0}}.at{{font-size:13px;color:#999}}.ab{{display:flex;gap:16px;margin-top:10px;color:#888;align-items:center}}.ab span:first-child{{padding:5px 12px;border-radius:3px}}
.more{{font-weight:600;padding:12px 0;border-top:8px solid #f6f6f6;margin:0 -20px;padding-left:20px}}
.oa{{display:flex;gap:10px;padding:12px 0;border-top:1px solid #f0f0f0}}.oa b{{font-size:14px}}.oa span{{font-size:12px;color:#999;margin-left:8px}}.oa p{{margin:6px 0;line-height:1.7;font-size:15px}}.oa em{{font-style:normal;font-size:12px;color:#999}}
.bx3{{background:#fff;padding:12px 16px;margin-bottom:10px}}.bx3 h4{{font-size:15px;padding-bottom:6px;border-bottom:1px solid #eee}}.bx3 div{{padding:8px 0;font-size:14px;line-height:1.5;color:#2b3a36}}.bx3 div span{{display:block;color:#999;font-size:12px}}
.qad{{background:#fff;padding:14px 16px;position:relative}}.qad b{{font-size:16px}}.qad p{{color:#666;font-size:13px;margin-top:4px}}.qad i{{position:absolute;right:8px;top:8px;font-style:normal;font-size:11px;color:#999;border:1px solid #ddd;padding:0 4px}}
"""
    return html, css


def desk_notice(a, rng):
    c = theme(a)
    notices = "".join(f'<div class="nl"><span>{esc(t)}</span><em>{esc(d)}</em></div>' for t, d in a.get("hot", []))
    att = "".join(f'<div class="atf">📎 {esc(f)}</div>' for f in a.get("attachments", []))
    quick = a.get("quick", ["报修", "缴费", "访客登记", "投诉建议", "办事指南", "常用电话"])
    ads = "".join(f'<div class="nad" style="background:linear-gradient(120deg,hsl({hash_(t) % 360},45%,48%),hsl({(hash_(t) + 50) % 360},50%,62%))"><b>{esc(t)}</b><span>{esc(d)}</span><i>推广</i></div>' for t, d in a.get("ads", [])[:1])
    rel = "".join(f'<div class="nl"><span>{esc(t)}</span></div>' for t in a.get("related", []))
    cm = ""
    if a.get("comments"):
        cm = f'<div class="ns">留言（{len(a["comments"])}）</div>' + comments_html(a["comments"])
    html = f"""<div class="nt"><div class="nt-hd" style="background:{c}"><div class="w"><span class="lg">{esc(a['site'])}</span><span class="sub">{esc(a.get('sub', ''))}</span><div class="r">{esc(a.get('user', '您好，访客'))} · 退出</div></div></div>
<div class="nt-nav"><div class="w">{''.join(f'<span{" class=on" if n == a.get("section") else ""}>{esc(n)}</span>' for n in a.get('nav', ['首页', '通知公告', '新闻动态', '规章制度', '办事指南', '下载中心', '联系我们']))}</div></div>
<div class="w nt-in"><div class="nt-m"><div class="crumb">当前位置：首页 › {esc(a.get('section', '通知公告'))} › 正文</div><h1>{esc(a['title'])}</h1>
<div class="meta">发布部门：{esc(a['author'])}　　发布时间：{esc(a['time'])}　　浏览次数：{a.get('views', rng.randint(300, 9000))}　　【打印】【关闭】</div>
<div class="art">{body_html(a['body'], desk_ad)}</div>{f'<div class="ats"><b>附件：</b>{att}</div>' if att else ''}
<div class="pn"><div>上一篇：{esc(a.get('prev', '关于开展冬季消防安全检查的通知'))}</div><div>下一篇：{esc(a.get('next', '关于调整办公楼开放时间的说明'))}</div></div>
{f'<div class="ns">相关文章</div>{rel}' if rel else ''}{cm}</div>
<div class="nt-s"><div class="nb"><h4 style="border-color:{c}">通知公告<span>更多 ›</span></h4>{notices}</div>{ads}
<div class="nb"><h4 style="border-color:{c}">快捷入口</h4><div class="qk">{''.join(f'<span>{esc(q)}</span>' for q in quick)}</div></div></div></div>
<div class="nt-ft" style="background:{c}">{esc(a['site'])}　{esc(a.get('footer', '地址：本市　联系电话：138 0000 0000'))}<br>版权所有 © 2026　技术支持：信息中心</div></div>"""
    css = ARTICLE_CSS + CM_CSS + f"""
.nt{{background:#f2f4f7;font-size:13px;color:#222}}.w{{width:1200px;margin:0 auto}}
.nt-hd{{height:84px;color:#fff}}.nt-hd .w{{display:flex;align-items:center;height:100%;gap:16px}}.nt-hd .lg{{font-size:28px;font-weight:700;letter-spacing:2px}}.nt-hd .sub{{font-size:13px;opacity:.85;border-left:1px solid rgba(255,255,255,.5);padding-left:14px}}.nt-hd .r{{margin-left:auto;font-size:13px;opacity:.9}}
.nt-nav{{background:#fff;border-bottom:1px solid #e3e6ea}}.nt-nav .w{{display:flex}}.nt-nav span{{padding:12px 22px;font-size:15px;color:#333}}.nt-nav span.on{{color:{c};border-bottom:3px solid {c};font-weight:600}}
.nt-in{{display:flex;gap:20px;padding:16px 0 30px}}.nt-m{{flex:1;min-width:0;background:#fff;padding:20px 40px 30px}}.nt-s{{width:300px;flex:none}}
.crumb{{font-size:12px;color:#888;padding-bottom:10px;border-bottom:1px solid #eee}}.nt h1{{font-size:24px;text-align:center;margin:22px 0 12px;line-height:1.45;color:#1b2b44}}
.meta{{text-align:center;font-size:13px;color:#888;padding-bottom:14px;border-bottom:1px dashed #ddd;margin-bottom:20px}}
.ats{{background:#f8f9fb;padding:10px 14px;margin:10px 0;font-size:14px}}.atf{{color:#2b5fa8;padding:3px 0}}
.pn{{border-top:1px solid #eee;margin-top:16px;padding-top:10px;font-size:14px;color:#555;line-height:2}}
.ns{{font-size:16px;font-weight:600;margin:18px 0 6px;padding-left:10px;border-left:4px solid {c}}}
.nb{{background:#fff;padding:10px 14px;margin-bottom:14px}}.nb h4{{font-size:16px;border-bottom:2px solid;padding-bottom:6px;display:flex;justify-content:space-between}}.nb h4 span{{font-size:12px;color:#999;font-weight:400}}
.nl{{padding:7px 0;border-bottom:1px dashed #eee;font-size:13px;line-height:1.5}}.nl span{{display:block}}.nl em{{font-style:normal;color:#999;font-size:12px}}
.qk{{display:grid;grid-template-columns:1fr 1fr;gap:8px;padding-top:8px}}.qk span{{background:#f2f5f9;text-align:center;padding:9px 0;border-radius:4px;font-size:13px}}
.nad{{color:#fff;padding:16px;margin-bottom:14px;position:relative}}.nad b{{font-size:17px;display:block}}.nad span{{font-size:13px}}.nad i{{position:absolute;right:6px;bottom:3px;font-style:normal;font-size:10px;opacity:.75}}
.nt-ft{{color:#fff;text-align:center;padding:16px;font-size:12px;line-height:2;opacity:.95}}
"""
    return html, css


DESK = {"desk_news": desk_news, "desk_review": desk_review, "desk_forum": desk_forum, "desk_qa": desk_qa, "desk_notice": desk_notice}


def desk_frame(a, page_html, css, off, h, rng):
    page = {"html": f'<div style="transform:translateY(-{off}px)"><div id="pg">{page_html}</div></div>', "css": css, "title": a.get("tab") or a["title"][:18] + " - " + a["site"]}
    win = D.browser(page, rng=random.Random(a["id"]), url=a["url"], ntabs=random.Random(a["id"] + "t").randint(7, 12))
    full_css = D.DESK_CSS + win["css"] + f"html,body{{width:1440px;height:{h}px;overflow:hidden}}"
    lights = ('<div class="lights" style="top:13px"><i style="background:#ff5f57"></i><i style="background:#febc2e"></i>'
              '<i style="background:#28c840"></i></div>')
    return (f'<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="shot" content="1440x{h}">'
            f'<meta name="shot-full" content="no"><title>{esc(a["title"])}</title><style>{full_css}</style></head><body>'
            f'<div class="win" style="left:0;top:0;width:1440px;height:{h}px;border-radius:0;box-shadow:none">{lights}'
            f'<div class="body">{win["html"]}</div></div></body></html>')


# ================================================================ phone layouts

PHONE_ART = """
.art{font-size:16.5px;line-height:1.78;color:#222;letter-spacing:.2px}
.art p{margin:0 0 15px;text-align:justify}.art h2{font-size:18px;margin:22px 0 10px}.art h3{font-size:17px;margin:16px 0 8px}
.art ul{margin:0 0 14px 20px}.art li{margin:3px 0}
.art .tb{border-collapse:collapse;width:100%;margin:4px 0 16px;font-size:13.5px;line-height:1.5}.art .tb th,.art .tb td{border:1px solid #ddd;padding:5px 6px;text-align:left}.art .tb th{background:#f4f5f7}
.art .tip{background:#f7f7f7;border-left:3px solid #c9a46a;padding:9px 12px;margin:0 0 15px;font-size:15px;color:#444}
.art figure{margin:4px 0 16px}.art figure div{border-radius:6px}.art figcaption{font-size:12.5px;color:#999;text-align:center;margin-top:6px}
.inad{border-radius:8px;background:#f6f6f6;display:flex;gap:10px;align-items:center;padding:10px;margin:0 0 16px;position:relative}
.inad .pic{width:72px;height:54px;border-radius:5px;flex:none}.inad b{font-size:14px;display:block}.inad span{font-size:12px;color:#888}
.inad i{position:absolute;right:8px;top:6px;font-style:normal;font-size:10px;color:#aaa}
"""

STATUS = ('<div class="sbar"><b>{t}</b><span class="ic">' + '<svg width="17" height="11" viewBox="0 0 17 11"><rect x="0" y="7" width="3" height="4" rx="1" fill="#111"/><rect x="4.5" y="5" width="3" height="6" rx="1" fill="#111"/><rect x="9" y="2.5" width="3" height="8.5" rx="1" fill="#111"/><rect x="13.5" y="0" width="3" height="11" rx="1" fill="#111"/></svg>'
          + D.WIFI.replace('width="16" height="12"', 'width="15" height="11"') + (D.BATT % 15) + '</span></div>')

PHONE_CSS = f"""*{{box-sizing:border-box;margin:0;padding:0}}body{{font-family:{FONT};background:#fff;-webkit-font-smoothing:antialiased;position:relative;overflow:hidden}}
.sbar{{height:47px;display:flex;align-items:center;justify-content:space-between;padding:0 26px 0 34px;font-size:16px;background:#fff;position:relative;z-index:5}}.sbar .ic{{display:flex;gap:6px;align-items:center}}
.top{{position:relative;z-index:5}}.vp{{position:relative;overflow:hidden}}.bot{{position:absolute;left:0;right:0;bottom:0;z-index:5}}
.av{{display:inline-flex;align-items:center;justify-content:center;color:#fff;flex:none;font-weight:500;line-height:1}}
"""


def phone_ad(t, d):
    return (f'<div class="inad"><div class="pic" style="background:linear-gradient(135deg,hsl({hash_(t) % 360},55%,72%),hsl({(hash_(t) + 50) % 360},50%,52%))"></div>'
            f'<div><b>{esc(t)}</b><span>{esc(d)}</span></div><i>广告</i></div>')


def phone_comments(cs):
    out = []
    for c in cs:
        u, t, likes = c[0], c[1], c[2]
        rep = c[3] if len(c) > 3 else None
        when = c[4] if len(c) > 4 else ""
        out.append(f'<div class="pc">{D.avatar(u, 32, "5px")}<div class="pb"><div class="pu"><b>{esc(u)}</b><span>♡ {likes}</span></div>'
                   f'<div class="pt">{inline(t)}</div><div class="pw">{esc(when)}</div>'
                   + (f'<div class="pr"><b>{esc(rep[0])}</b>　{inline(rep[1])}</div>' if rep else "") + '</div></div>')
    return "".join(out)


PC_CSS = """.pc{display:flex;gap:10px;padding:12px 0}.pb{flex:1;min-width:0}.pu{display:flex;justify-content:space-between;font-size:14px;color:#7a7a7a}.pu b{font-weight:500}.pu span{font-size:13px}
.pt{font-size:15.5px;line-height:1.6;color:#222;margin-top:4px}.pw{font-size:12px;color:#aaa;margin-top:4px}.pr{background:#f5f5f5;border-radius:4px;padding:7px 9px;margin-top:6px;font-size:14px;color:#555;line-height:1.55}.pr b{font-weight:500;color:#333}
"""


def phone_mp(a, rng):
    """公众号式文章"""
    c = theme(a)
    top = f'<div class="mp-top"><span>✕</span><span class="nm">{esc(a["site"])}</span><span>···</span></div>'
    rel = "".join(f'<div class="mr"><div><b>{esc(t)}</b><span>{esc(a["site"])} · 阅读 {rng.randint(1, 9)}.{rng.randint(1, 9)}万</span></div><div class="rp" style="background:hsl({hash_(t) % 360},30%,75%)"></div></div>' for t in a.get("related", []))
    ads = "".join(phone_ad(t, d) for t, d in a.get("ads", [])[1:2])
    ad0 = a.get("ads", [])[:1]
    big = ""
    if ad0:
        t, d = ad0[0]
        big = (f'<div class="mad"><div class="pic" style="background:linear-gradient(135deg,hsl({hash_(t) % 360},50%,62%),hsl({(hash_(t) + 70) % 360},50%,45%))"></div>'
               f'<div class="r"><div><b>{esc(t)}</b><span>{esc(d)}</span></div><em>了解更多</em></div><i>广告</i></div>')
    html = f"""<div class="mp"><h1>{esc(a['title'])}</h1><div class="mm">{'<span class="yc">原创</span>' if a.get('original', True) else ''}<span>{esc(a['author'])}</span><b style="color:{c}">{esc(a['site'])}</b></div>
<div class="mt">{esc(a['time'])} {esc(a.get('place', ''))}</div>
<div class="art">{body_html(a['body'], phone_ad)}</div>
<div class="end">{esc(a.get('tail', ''))}</div><div class="rd"><span>阅读 {esc(a.get('reads', '2.1万'))}</span><span>👍 {rng.randint(30, 900)}</span><span>↗ 分享</span><span>♡ 推荐 {rng.randint(10, 400)}</span></div>
{big}{ads}<div class="ms">喜欢此内容的人还喜欢</div>{rel}
<div class="ms">留言 <span>{len(a.get('comments', []))}</span></div><div class="wl">写留言</div>{phone_comments(a.get('comments', []))}<div class="ed">已无更多数据</div></div>"""
    css = PHONE_ART + PC_CSS + f"""
.mp-top{{height:44px;display:flex;align-items:center;justify-content:space-between;padding:0 18px;font-size:18px;background:#fff;border-bottom:1px solid #f0f0f0}}.mp-top .nm{{font-size:15px;color:#333;font-weight:500}}
.mp{{padding:18px 18px 20px}}.mp h1{{font-size:22px;line-height:1.45;margin-bottom:12px;color:#111}}.mm{{display:flex;gap:8px;align-items:center;font-size:15px;color:#888}}.mm .yc{{font-size:12px;background:#f2f2f2;color:#888;padding:1px 4px;border-radius:2px}}.mm b{{font-weight:400}}
.mt{{font-size:14px;color:#aaa;margin:6px 0 18px}}.end{{font-size:14px;color:#888;margin:6px 0 12px}}.rd{{display:flex;justify-content:space-between;font-size:13px;color:#888;padding:12px 0;border-top:1px solid #f0f0f0;border-bottom:1px solid #f0f0f0}}
.mad{{margin:16px 0;border-radius:8px;overflow:hidden;background:#f6f6f6;position:relative}}.mad .pic{{height:150px}}.mad .r{{display:flex;justify-content:space-between;align-items:center;padding:10px}}.mad b{{display:block;font-size:15px}}.mad span{{font-size:12px;color:#888}}.mad em{{font-style:normal;font-size:13px;color:#2b6cd6;border:1px solid #2b6cd6;border-radius:3px;padding:2px 8px;flex:none}}
.mad i{{position:absolute;right:6px;top:6px;font-style:normal;font-size:10px;background:rgba(0,0,0,.35);color:#fff;padding:0 4px;border-radius:2px}}
.ms{{font-size:16px;font-weight:600;margin:20px 0 6px}}.ms span{{color:#999;font-weight:400;font-size:14px}}.mr{{display:flex;gap:10px;padding:10px 0;border-bottom:1px solid #f3f3f3}}.mr b{{display:block;font-size:15px;font-weight:500;line-height:1.45}}.mr span{{font-size:12px;color:#aaa}}.mr .rp{{width:84px;height:62px;border-radius:4px;flex:none}}
.wl{{background:#f5f5f5;border-radius:4px;padding:9px 12px;color:#aaa;font-size:14px}}.ed{{text-align:center;color:#ccc;font-size:12px;padding:12px}}
"""
    return top, html, css, ""


def phone_news(a, rng):
    """新闻客户端文章"""
    c = theme(a)
    top = f'<div class="nw-top"><span>‹</span><span class="lg" style="color:{c}">{esc(a["site"])}</span><span class="r">🔍　···</span></div>'
    rel = "".join(f'<div class="nr"><div><b>{esc(t)}</b><span>{rng.randint(100, 9000)}评 · {rng.randint(1, 23)}小时前</span></div><div class="rp" style="background:hsl({hash_(t) % 360},30%,72%)"></div></div>' for t in a.get("related", []))
    ads = "".join(phone_ad(t, d) for t, d in a.get("ads", [])[:1])
    html = f"""<div class="nw"><h1>{esc(a['title'])}</h1><div class="na">{D.avatar(a['author'], 34)}<div><b>{esc(a['author'])}</b><span>{esc(a['time'])} · {esc(a.get('place', ''))}</span></div><em style="background:{c}">＋关注</em></div>
<div class="art">{body_html(a['body'], phone_ad)}</div><div class="ed">{esc(a.get('tail', '本文来源：' + a['author']))}</div>
<div class="nb"><span>👍 {rng.randint(50, 3000)}</span><span>收藏</span><span>分享</span></div>{ads}
<div class="ns">相关阅读</div>{rel}<div class="ns">热门评论 <span>{a.get('ncomments', rng.randint(100, 3000))}</span></div>{phone_comments(a.get('comments', []))}<div class="more">查看全部评论 ›</div></div>"""
    bot = f'<div class="nw-bot"><div class="in">写评论…</div><span>💬</span><span>☆</span><span>↗</span></div>'
    css = PHONE_ART + PC_CSS + f"""
.nw-top{{height:46px;display:flex;align-items:center;gap:14px;padding:0 16px;font-size:22px;background:#fff;border-bottom:1px solid #eee}}.nw-top .lg{{font-size:18px;font-weight:800}}.nw-top .r{{margin-left:auto;font-size:16px}}
.nw{{padding:16px 17px 30px}}.nw h1{{font-size:23px;line-height:1.42;margin-bottom:14px}}.na{{display:flex;gap:10px;align-items:center;margin-bottom:18px}}.na b{{display:block;font-size:14px}}.na span{{font-size:12px;color:#999}}.na em{{margin-left:auto;font-style:normal;color:#fff;font-size:13px;padding:4px 12px;border-radius:14px}}
.ed{{font-size:13px;color:#999;margin-bottom:10px}}.nb{{display:flex;justify-content:space-around;padding:12px 0;border-top:1px solid #f0f0f0;border-bottom:1px solid #f0f0f0;margin-bottom:14px;color:#555;font-size:14px}}
.ns{{font-size:17px;font-weight:700;margin:18px 0 6px}}.ns span{{font-size:13px;color:#999;font-weight:400}}.nr{{display:flex;gap:10px;padding:10px 0;border-bottom:1px solid #f2f2f2}}.nr b{{display:block;font-size:15.5px;font-weight:500;line-height:1.45}}.nr span{{font-size:12px;color:#aaa}}.nr .rp{{width:100px;height:66px;border-radius:4px;flex:none}}
.more{{text-align:center;color:#666;font-size:14px;padding:12px}}
.nw-bot{{height:52px;background:#fff;border-top:1px solid #e8e8e8;display:flex;align-items:center;gap:20px;padding:0 16px 4px;font-size:19px}}.nw-bot .in{{flex:1;background:#f3f3f3;border-radius:16px;height:32px;font-size:14px;color:#aaa;display:flex;align-items:center;padding-left:12px}}
"""
    return top, html, css, bot


def phone_post(a, rng):
    """论坛 / 社区 App 里的长帖"""
    c = theme(a)
    top = f'<div class="pp-top"><span>‹</span>{D.avatar(a["author"], 30)}<b>{esc(a["author"])}</b><em style="border-color:{c};color:{c}">关注</em><span class="r">↗</span></div>'
    rel = "".join(f'<div class="prl">{esc(t)}</div>' for t in a.get("related", []))
    ads = "".join(phone_ad(t, d) for t, d in a.get("ads", [])[:1])
    html = f"""<div class="pp"><div class="bd">{esc(a.get('board', ''))}</div><h1>{esc(a['title'])}</h1>
<div class="art">{body_html(a['body'], phone_ad)}</div><div class="tg">{''.join(f'<span>#{esc(t)}</span>' for t in a.get('tags', []))}</div>
<div class="tm">编辑于 {esc(a['time'])} · {esc(a.get('place', ''))} · 浏览 {esc(a.get('reads', '4.6万'))}</div>{ads}
<div class="ps">相关帖子</div>{rel}<div class="ps">共 {a.get('ncomments', rng.randint(60, 900))} 条评论</div>{phone_comments(a.get('comments', []))}<div class="more">展开更多评论</div></div>"""
    bot = f'<div class="pp-bot"><div class="in">说点什么…</div><span>♡ {rng.randint(100, 9000)}</span><span>☆ {rng.randint(50, 3000)}</span><span>💬 {rng.randint(30, 900)}</span></div>'
    css = PHONE_ART + PC_CSS + f"""
.pp-top{{height:50px;display:flex;align-items:center;gap:10px;padding:0 14px;font-size:22px;background:#fff}}.pp-top b{{font-size:15px;font-weight:500}}.pp-top em{{font-style:normal;font-size:13px;border:1px solid;border-radius:14px;padding:2px 12px;margin-left:4px}}.pp-top .r{{margin-left:auto;font-size:18px}}
.pp{{padding:10px 17px 30px}}.bd{{font-size:13px;color:#999;margin-bottom:6px}}.pp h1{{font-size:20px;line-height:1.45;margin-bottom:12px}}
.tg span{{color:#2f5e9e;font-size:14px;margin-right:8px}}.tm{{font-size:12.5px;color:#aaa;margin:10px 0 14px}}
.ps{{font-size:15px;font-weight:600;margin:16px 0 6px;padding-top:10px;border-top:1px solid #f0f0f0}}.prl{{font-size:15px;padding:7px 0;color:#333}}.more{{text-align:center;color:#888;font-size:14px;padding:10px}}
.pp-bot{{height:54px;background:#fff;border-top:1px solid #eee;display:flex;align-items:center;gap:14px;padding:0 14px 4px;font-size:14px;color:#333}}.pp-bot .in{{flex:1;background:#f3f3f3;border-radius:18px;height:34px;font-size:14px;color:#aaa;display:flex;align-items:center;padding-left:12px}}
"""
    return top, html, css, bot


PHONE = {"phone_mp": phone_mp, "phone_news": phone_news, "phone_post": phone_post}
TOP_H = {"phone_mp": 44, "phone_news": 46, "phone_post": 50}
BOT_H = {"phone_mp": 0, "phone_news": 52, "phone_post": 54}


def phone_frame(a, top, html, css, bot, off, vh, clock):
    top_h = TOP_H[a["layout"]]
    bot_h = BOT_H[a["layout"]]
    h = 47 + top_h + vh + bot_h
    return (f'<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="shot" content="phone">'
            f'<title>{esc(a["title"])}</title><style>{PHONE_CSS}{css}html,body{{width:390px;height:{h}px}}</style></head><body>'
            f'{STATUS.format(t=clock)}<div class="top">{top}</div><div class="vp" style="height:{vh}px">'
            f'<div style="transform:translateY(-{off}px)"><div id="pg">{html}</div></div></div>'
            f'{f"<div class=bot>{bot}</div>" if bot else ""}</body></html>')


# ================================================================ slicing and output

def slices(total, vmax):
    """content height -> [(offset, viewport height)], neighbours overlap by OVERLAP"""
    if total <= vmax:
        return [(0, total)]
    n = math.ceil((total - OVERLAP) / (vmax - OVERLAP))
    v = math.ceil((total + (n - 1) * OVERLAP) / n)
    return [(min(i * (v - OVERLAP), total - v), v) for i in range(n)]


def build(a, heights):
    rng = random.Random(a["id"])
    if a["layout"] in DESK:
        html, css = DESK[a["layout"]](a, rng)
        total = heights.get(a["id"], 2000)
        out = []
        for off, vh in slices(total, DESK_MAX - CHROME):
            out.append(clean(desk_frame(a, html, css, off, vh + CHROME, rng)))
        return out, html
    top, html, css, bot = PHONE[a["layout"]](a, rng)
    total = heights.get(a["id"], 1800)
    vmax = PHONE_MAX - 47 - TOP_H[a["layout"]] - BOT_H[a["layout"]]
    hh, mm = map(int, a.get("clock", "10:12").split(":"))
    out = []
    for i, (off, vh) in enumerate(slices(total, vmax)):
        clock = f"{hh}:{mm + i:02d}"
        out.append(clean(phone_frame(a, top, html, css, bot, off, vh, clock)))
    return out, html


def clean(h):
    return h.replace("云栖", "云岫")


def page_text(html):
    body = re.sub(r"(?s)<(style|title)[^>]*>.*?</\1>", "", html)
    return _html.unescape(re.sub(r"<[^>]+>", " ", body))


def load_articles():
    import importlib
    arts = []
    for name in sorted(os.listdir(HERE)):
        if name.startswith("articles_") and name.endswith(".py") and not name.startswith("articles_extra"):
            mod = importlib.import_module(name[:-3])
            arts.extend(mod.ARTICLES)
    from articles_extra import EXTRA
    from articles_extra2 import EXTRA2, EXTRA3
    for a in arts:
        for ex in (EXTRA, EXTRA2, EXTRA3):
            if a["id"] in ex:
                a["body"] = add_extra(a["body"], *ex[a["id"]])
    return sorted(arts, key=lambda a: a["id"])


def add_extra(body, anchor, text):
    """插在含 anchor 的那一段之前（anchor 为 None 接在最后）"""
    blocks = re.split(r"\n\s*\n", body.strip())
    if anchor is None:
        return body.strip() + "\n\n" + text.strip()
    i = next(i for i, b in enumerate(blocks) if anchor in b)
    return "\n\n".join(blocks[:i] + [text.strip()] + blocks[i:])


def measure(arts):
    """渲染整篇（不切），量 #pg 的高度"""
    from playwright.sync_api import sync_playwright
    import tempfile
    hs = {}
    tmp = tempfile.mkdtemp()
    with sync_playwright() as p:
        br = p.chromium.launch()
        for a in arts:
            pages, _ = build(a, {a["id"]: 1000})
            path = os.path.join(tmp, a["id"] + ".html")
            open(path, "w", encoding="utf-8").write(pages[0])
            w = 1440 if a["layout"] in DESK else 390
            ctx = br.new_context(viewport={"width": w, "height": 900})
            pg = ctx.new_page()
            pg.route("**/*", lambda r: r.abort() if not r.request.url.startswith(("file:", "data:")) else r.continue_())
            pg.goto("file://" + path)
            pg.wait_for_timeout(30)
            hs[a["id"]] = pg.evaluate("Math.ceil(document.getElementById('pg').getBoundingClientRect().height)")
            ctx.close()
        br.close()
    return hs


def row(a, pages):
    facts = []
    for f in a["facts"]:
        text, need, must = f
        facts.append({"text": text, "need": need, "must": [m.strip() for m in must.split(";") if m.strip()]})
    out = {"id": a["id"], "kind": a["kind"], "device": "desktop" if a["layout"] in DESK else "phone", "layout": a["layout"],
           "pages": pages, "ask": a["ask"], "ref": a["ref"], "facts": facts, "never": a["never"], "design": a["design"]}
    if a.get("numbers_ok"):
        out["numbers_ok"] = a["numbers_ok"]
    return out


def main():
    arts = load_articles()
    if "--measure" in sys.argv:
        hs = measure(arts)
        json.dump(hs, open(HEIGHTS, "w", encoding="utf-8"), ensure_ascii=False, indent=1, sort_keys=True)
    heights = json.load(open(HEIGHTS, encoding="utf-8")) if os.path.exists(HEIGHTS) else {}
    os.makedirs(PAGES, exist_ok=True)
    os.makedirs(SETS, exist_ok=True)
    for f in os.listdir(PAGES):
        if f.endswith(".html"):
            os.remove(os.path.join(PAGES, f))
    rows = []
    for a in arts:
        pages, _ = build(a, heights)
        names = [a["id"]] if len(pages) == 1 else [f"{a['id']}_{i + 1}" for i in range(len(pages))]
        for n, h in zip(names, pages):
            open(os.path.join(PAGES, n + ".html"), "w", encoding="utf-8").write(h)
        rows.append(row(a, names))
    path = os.path.join(SETS, "digest.jsonl")
    with open(path, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"{len(rows)} questions, {sum(len(r['pages']) for r in rows)} pages")


if __name__ == "__main__":
    main()
