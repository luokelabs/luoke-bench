#!/usr/bin/env python3
"""Writes the made-up Chinese web pages (pages/w001.html ...) and their questions (sets/webqa_zh.jsonl).

    python3 -I screen/webqa/gen.py
    python3 -I screen/render.py screen/webqa/pages --out ~/.cache/luoke-bench/screen/img
    python3 -I screen/webqa/check.py

Each page is one function below: it returns the page's HTML and the questions about it, so a page and its answers come
from the same place. Everything on the pages is invented: names, shops, apps, venues (city + made-up venue), numbers,
and every domain is `.example`. "Today" is 2026-11-24 (Tuesday) unless a question says otherwise.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = '"PingFang SC", "Hiragino Sans GB", sans-serif'
PAGES = []


def page(fn):
    PAGES.append(fn)
    return fn


def Q(type_, q, answers, design, **extra):
    d = {"q": q, "answers": answers, "type": type_, "design": design}
    d.update(extra)
    return d


BASE = """*{box-sizing:border-box;margin:0;padding:0}
body{font-family:%s;color:#222;-webkit-font-smoothing:antialiased;font-size:14px;line-height:1.5}
a{color:inherit;text-decoration:none} s{color:#999} .muted{color:#999} .small{font-size:12px}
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
.nav .bk{font-size:28px;font-weight:300;width:40px;line-height:1}.nav .nr{width:40px;text-align:right;font-size:18px;letter-spacing:1px}
"""


def statusbar(time="10:24", bg="#fff", fg="#111", bat=78):
    return ('<div class="sb" style="background:%s;color:%s"><span>%s</span><span class="sbr">'
            '<i class="sig"><b></b><b></b><b></b><b></b></i>5G<i class="bat"><em style="width:%d%%"></em></i>'
            '</span></div>' % (bg, fg, time, bat))


def phone(title, body, css="", time="10:24", sb_bg="#fff", sb_fg="#111", full=True, bat=78):
    meta = '<meta name="shot" content="phone">' + ('' if full else '<meta name="shot-full" content="no">')
    return ('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">%s<title>%s</title><style>%s%s%s</style>'
            '</head><body>%s%s</body></html>' % (meta, title, BASE, PHONE_CSS, css, statusbar(time, sb_bg, sb_fg, bat), body))


BROWSER_CSS = """
body{width:1440px;background:#fff}
.chrome{background:#dfe1e5;padding:8px 10px 0;display:flex;align-items:flex-end;gap:14px;height:42px}
.lights{display:flex;gap:8px;padding:0 6px 12px}.lights i{width:12px;height:12px;border-radius:50%;display:block}
.tab{background:#fff;color:#333;border-radius:9px 9px 0 0;padding:8px 14px;font-size:12px;width:240px;display:flex;gap:8px;align-items:center;white-space:nowrap;overflow:hidden}
.tab.off{background:transparent;color:#555}.tab .fav{width:14px;height:14px;border-radius:3px;display:inline-block;flex:none}
.addr{background:#fff;color:#666;display:flex;align-items:center;gap:16px;padding:6px 14px;border-bottom:1px solid #e3e3e3;color:#666;font-size:15px}
.url{flex:1;background:#f1f3f4;border-radius:16px;padding:6px 16px;font-size:13px;color:#333}.url b{color:#888;font-weight:400}
"""


def browser(title, url, body, css="", fav="#3b7", other_tab="新标签页", full=True):
    meta = '<meta name="shot" content="desktop">' + ('' if full else '<meta name="shot-full" content="no">')
    host, _, path = url.partition("/")
    chrome = ('<div class="chrome"><div class="lights"><i style="background:#ff5f57"></i><i style="background:#febc2e"></i>'
              '<i style="background:#28c840"></i></div><div class="tab"><span class="fav" style="background:%s"></span>%s</div>'
              '<div class="tab off"><span class="fav" style="background:#bbb"></span>%s</div></div>'
              '<div class="addr"><span>←</span><span>→</span><span>↻</span><div class="url">🔒 %s<b>%s</b></div><span>☆</span><span>⋮</span></div>'
              % (fav, title, other_tab, host, "/" + path if path else ""))
    return ('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">%s<title>%s</title><style>%s%s%s</style>'
            '</head><body>%s%s</body></html>' % (meta, title, BASE, BROWSER_CSS, css, chrome, body))


# ---------------------------------------------------------------- w001 活动页：讲座列表（桌面）
@page
def w001():
    talks = [
        ("11月28日", "周六", "14:00–16:00", "宋词里的城市生活", "林知远", "3楼 302", "免费", "余位 12", True),
        ("11月28日", "周六", "19:00–20:30", "从零读懂城市规划图", "周曼", "3楼 302", "¥30", "已满", False),
        ("11月29日", "周日", "10:00–11:30", "冬季观鸟入门", "何川", "2楼 多功能厅", "¥20", "余位 35", True),
        ("12月5日", "周六", "14:30–16:30", "老照片修复：动手工作坊", "陈一禾", "3楼 305", "¥80（含材料）", "余位 6", True),
        ("12月6日", "周日", "15:00–17:00", "给孩子讲天文", "苏念", "2楼 多功能厅", "免费", "余位 40", True),
        ("12月12日", "周六", "10:00–11:30", "城市里的野生植物", "顾小满", "3楼 302", "免费", "已满", False),
    ]
    cards = ""
    for d, wd, t, title, sp, room, fee, left, ok in talks:
        m, dd = d.split("月")
        cards += ('<div class="card"><div class="date"><b>%s</b><span>%s月 · %s</span></div><div class="info"><h3>%s</h3>'
                  '<p>主讲：%s　|　%s　|　杭州 · 青澜会议中心 %s</p><p class="tags"><span class="fee%s">%s</span></p></div>'
                  '<div class="act"><span class="left">%s</span><a class="btn%s">%s</a></div></div>'
                  % (dd.rstrip("日"), m, wd, title, sp, t, room, " free" if fee == "免费" else "", fee, left,
                     "" if ok else " dis", "立即报名" if ok else "已报满"))
    css = """
.top{border-bottom:1px solid #eee}.wrap{width:1180px;margin:0 auto}
.top .wrap{display:flex;align-items:center;height:64px;gap:48px}
.logo{display:flex;align-items:center;gap:10px;font-size:20px;font-weight:700;color:#1f4e3d}
.lg{width:34px;height:34px;border-radius:8px;background:#1f4e3d;color:#fff;display:grid;place-items:center;font-size:18px}
nav{display:flex;gap:32px;font-size:15px;color:#444;flex:1}nav .on{color:#1f4e3d;font-weight:600;border-bottom:2px solid #1f4e3d;padding-bottom:4px}
.login{color:#666;font-size:14px}
.hero{background:linear-gradient(120deg,#e9f2ec,#f6efe2);padding:28px 0 30px}.crumb{color:#888;font-size:12px}
.hero h1{font-size:30px;margin:10px 0 6px;color:#1f3a30}.hero p{color:#5b6b63}
.main{display:flex;gap:28px;padding:26px 0 40px}.list{flex:1}
.card{display:flex;align-items:center;border:1px solid #eceae4;border-radius:10px;padding:16px 20px;margin-bottom:14px;gap:22px}
.date{width:96px;white-space:nowrap;text-align:center;border-right:1px dashed #ddd;padding-right:18px}.date b{font-size:30px;color:#1f4e3d;display:block;line-height:1.1}.date span{font-size:12px;color:#888}
.info{flex:1}.info h3{font-size:18px;margin-bottom:4px}.info p{color:#666;font-size:13px}
.tags{margin-top:6px}.fee{background:#fff3e6;color:#d26a00;border-radius:4px;padding:1px 8px;font-size:12px}.fee.free{background:#e8f5ee;color:#1f7a4d}
.act{text-align:right;width:140px}.left{display:block;font-size:12px;color:#999;margin-bottom:6px}
.btn{display:inline-block;background:#1f4e3d;color:#fff;border-radius:18px;padding:6px 20px;font-size:13px}.btn.dis{background:#ddd;color:#999}
aside{width:300px}.box{background:#faf8f4;border-radius:10px;padding:18px 20px;margin-bottom:16px;font-size:13px;color:#555}
.box h4{font-size:15px;color:#222;margin-bottom:8px}.box li{margin:0 0 6px 16px}
.foot{border-top:1px solid #eee;padding:18px 0;color:#aaa;font-size:12px;text-align:center}
"""
    body = """<header class="top"><div class="wrap"><div class="logo"><span class="lg">青</span>青澜读书会</div>
<nav><a>首页</a><a class="on">讲座活动</a><a>读书小组</a><a>会员中心</a><a>关于我们</a></nav><div class="login">登录 / 注册</div></div></header>
<div class="hero"><div class="wrap"><div class="crumb">首页 › 讲座活动 › 冬季讲座</div><h1>2026 冬季讲座</h1>
<p>11 月底至 12 月中旬，每个周末都有讲座，面向所有读者开放。地点：杭州 · 青澜会议中心</p></div></div>
<div class="wrap main"><div class="list">%s</div><aside>
<div class="box"><h4>报名须知</h4><ul><li>所有场次均需提前在线报名，凭报名短信入场。</li><li>开场 15 分钟后不再入场。</li><li>收费场次报名后 48 小时内可取消并全额退款。</li></ul></div>
<div class="box"><h4>会员权益</h4><ul><li>会员报名收费场次享 8 折（免费场次不适用）。</li><li>每月可带 1 位朋友免费参加读书小组。</li></ul><p class="small muted" style="margin-top:8px">会员年费 ¥199，在「会员中心」开通。</p></div>
<div class="box"><h4>联系我们</h4><p>邮箱 hello@qinglan-reading.example</p><p>工作日 10:00–18:00 回复</p></div>
</aside></div><div class="foot">© 2026 青澜读书会 · qinglan-reading.example</div>""" % cards
    html = browser("冬季讲座 - 青澜读书会", "qinglan-reading.example/events/winter-2026", body, css, fav="#1f4e3d")
    return html, [
        Q("find", "12月的讲座里，哪一场要收费？", ["老照片修复：动手工作坊", "老照片修复", "老照片修复工作坊"],
          "12 月有三场，只有 12月5日 的老照片修复收费（¥80）；另两场免费，其中一场已满，别把『已满』当成收费。"),
        Q("infer", "我是会员，报名冬季观鸟入门要付多少钱？", ["¥16", "16元", "16"],
          "原价 ¥20，会员 8 折写在右侧『会员权益』小框里，要找到并算 20×0.8=16。"),
        Q("count", "这些讲座里免费的有几场？", ["3场", "3", "三场"],
          "6 场里免费 3 场（含一场已满的），收费的有 ¥30、¥20、¥80（含材料）；容易漏掉已满的那场。"),
    ]


# ---------------------------------------------------------------- w002 活动页：展览（手机）
@page
def w002():
    css = """
.nav{background:#fff}
.kv{height:230px;background:linear-gradient(160deg,#0f3b5c 0%,#1e7fa8 55%,#f0c27b 100%);position:relative;color:#fff;padding:26px 22px}
.kv .t1{font-size:13px;letter-spacing:4px;opacity:.85}.kv h1{font-size:34px;letter-spacing:6px;margin-top:40px}.kv .t2{font-size:13px;opacity:.9}
.kv .dots{position:absolute;right:16px;bottom:14px;font-size:11px;background:rgba(0,0,0,.3);border-radius:10px;padding:1px 8px}
.sec{background:#fff;margin-top:10px;padding:16px 18px}
h2{font-size:20px}.tagr span{display:inline-block;font-size:11px;color:#1e7fa8;background:#e8f4fa;border-radius:3px;padding:1px 6px;margin:6px 6px 0 0}
.row{display:flex;gap:12px;padding:10px 0;border-bottom:1px solid #f2f2f2;font-size:14px}.row:last-child{border:0}
.row .k{color:#999;width:64px;flex:none}
h3{font-size:16px;margin-bottom:8px}
.tk{display:flex;justify-content:space-between;align-items:center;padding:11px 0;border-bottom:1px solid #f2f2f2}
.tk .p{color:#e4393c;font-weight:600;font-size:16px}.tk .n small{display:block;color:#999;font-size:11px}
.tk.off .n,.tk.off .p{color:#bbb}
.note{font-size:12px;color:#888;line-height:1.7}
.buy{display:flex;align-items:center;gap:10px;background:#fff;padding:10px 16px 26px;margin-top:10px;border-top:1px solid #eee}
.buy .ic{font-size:11px;color:#666;text-align:center;width:44px}.buy .b{flex:1;background:#1e7fa8;color:#fff;text-align:center;border-radius:22px;padding:11px;font-size:16px;font-weight:600}
"""
    body = """<div class="nav"><span class="bk">‹</span><span>展览详情</span><span class="nr">···</span></div>
<div class="kv"><div class="t1">云杉美术馆 年度特展</div><h1>海与光</h1><div class="t2">近现代海洋绘画与摄影 120 件</div><span class="dots">1/6</span></div>
<div class="sec"><h2>「海与光」近现代海洋艺术特展</h2><div class="tagr"><span>特展</span><span>可带儿童</span><span>需预约</span></div>
<div class="row"><span class="k">展期</span><span>2026.11.15 – 2027.02.28</span></div>
<div class="row"><span class="k">开放时间</span><span>周二至周日 9:30–17:30（17:00 停止入场）<br>周一闭馆（法定节假日除外）</span></div>
<div class="row"><span class="k">夜场</span><span>每周五、周六延长至 21:00<br><span class="muted small">夜场 20:30 停止入场</span></span></div>
<div class="row"><span class="k">地点</span><span>成都 · 云杉美术馆 2 号展厅</span></div></div>
<div class="sec"><h3>票价</h3>
<div class="tk off"><span class="n">早鸟票<small>11月14日前购买，已结束</small></span><span class="p"><s>¥45</s></span></div>
<div class="tk"><span class="n">成人票</span><span class="p">¥60</span></div>
<div class="tk"><span class="n">学生票<small>凭有效学生证，入场时查验</small></span><span class="p">¥30</span></div>
<div class="tk"><span class="n">长者票<small>60 周岁及以上</small></span><span class="p">¥30</span></div>
<div class="tk"><span class="n">儿童<small>1.2 米以下，需成人陪同</small></span><span class="p">免费</span></div></div>
<div class="sec"><h3>讲解服务</h3><p style="font-size:14px">每天 14:00 在 2 号展厅入口有一场免费人工讲解，约 40 分钟，无需预约，名额 30 人。</p></div>
<div class="sec"><h3>观展须知</h3><p class="note">1. 本展览实行实名预约，每个手机号每天最多预约 5 张。<br>2. 展厅内可拍照，请勿使用闪光灯和自拍杆。<br>3. 大件行李请存放在一楼服务台。<br>4. 已预约未到场且未取消的，累计 3 次将暂停预约 30 天。</p></div>
<div class="buy"><span class="ic">☆<br>收藏</span><span class="ic">↗<br>分享</span><span class="b">¥30 起 · 立即预约</span></div>"""
    html = phone("海与光 特展", body, css)
    return html, [
        Q("infer", "这周六晚上 8 点 45 到美术馆，还能进去看展吗？", ["不能", "不能进", "进不去", "不可以"],
          "周六有夜场到 21:00，但小字写 20:30 停止入场；只看 21:00 会答能。"),
        Q("read", "学生票多少钱？", ["¥30", "30元", "30"],
          "学生票 ¥30；早鸟票 ¥45 划掉了，成人 ¥60，容易读错行。"),
        Q("none", "这个展有语音导览吗？租一次多少钱？", ["页面上没有"],
          "页面只有每天 14:00 的免费人工讲解，没有语音导览和租金，容易编一个价格。"),
    ]


# ---------------------------------------------------------------- w003 活动页：市集推文（手机）
@page
def w003():
    css = """
body{background:#fff}.nav{border-bottom:1px solid #f0f0f0}
.art{padding:18px 20px 30px}.art h1{font-size:21px;line-height:1.45}
.meta{font-size:13px;color:#999;margin:10px 0 18px}.meta b{color:#4a6fa5;font-weight:400}
.art p{font-size:16px;line-height:1.85;color:#333;margin-bottom:14px}
.pic{height:170px;border-radius:6px;background:linear-gradient(135deg,#f7d9a8,#e88f6a 60%,#9c5a46);margin-bottom:14px;display:grid;place-items:center;color:#fff;font-size:26px;letter-spacing:6px}
.card{background:#fbf6ef;border-radius:8px;padding:14px 16px;margin:6px 0 16px;font-size:15px;line-height:1.9}
.card b{color:#b5562b}
h2{font-size:17px;border-left:4px solid #e88f6a;padding-left:9px;margin:22px 0 10px}
table{width:100%;border-collapse:collapse;font-size:14px;margin-bottom:12px}td,th{border:1px solid #eee;padding:7px 8px;text-align:left}th{background:#faf5ee}
.tip{font-size:13px;color:#888;line-height:1.7}
.end{display:flex;justify-content:space-between;color:#999;font-size:13px;margin-top:20px}
"""
    body = """<div class="nav"><span class="bk">✕</span><span></span><span class="nr">···</span></div>
<div class="art"><h1>周末去哪儿｜拾光创意园暖冬市集来啦，60 多家摊位等你</h1>
<div class="meta"><b>拾光创意园</b>　2026年11月21日 18:30　浙江</div>
<p>天冷了，来园子里晒太阳、喝热咖啡吧！这周末的暖冬市集有手作、咖啡、旧物和宠物友好区，入场免费。</p>
<div class="pic">暖 冬 市 集</div>
<div class="card"><b>时间</b>　11月28日（周六）– 11月29日（周日）11:00–20:00<br><b>地点</b>　杭州 · 拾光创意园 1 号草坪<br><b>门票</b>　免费入场，无需预约</div>
<h2>摊位一览</h2>
<table><tr><th>分类</th><th>摊位数</th><th>看点</th></tr>
<tr><td>手作</td><td>18 家</td><td>陶艺、皮具、蜡烛</td></tr>
<tr><td>咖啡饮品</td><td>9 家</td><td>热红酒、手冲</td></tr>
<tr><td>旧物</td><td>12 家</td><td>黑胶、老相机</td></tr>
<tr><td>小吃</td><td>15 家</td><td>烤红薯、关东煮</td></tr>
<tr><td>宠物友好区</td><td>6 家</td><td>宠物摄影、零食</td></tr></table>
<p>🥤 自带杯子买咖啡，每杯立减 3 元。</p>
<h2>停车怎么收费</h2>
<p>园区地面停车场共 120 个车位，<b>前 1 小时免费</b>，之后每小时 8 元，单日最高 40 元。周末车位紧张，建议坐公交或骑车来。</p>
<h2>下雨怎么办</h2>
<p>如遇下雨，市集移到室内 B 馆照常举办，部分摊位会减少。</p>
<p class="tip">* 宠物请全程牵绳，大型犬请佩戴嘴套。<br>* 现场仅接受电子支付，部分摊位可收现金。</p>
<div class="end"><span>阅读 8,416</span><span>♡ 312　👍 96</span></div></div>"""
    html = phone("暖冬市集", body, css, time="10:24")
    return html, [
        Q("infer", "开车去市集停 3 个小时，停车费多少？", ["¥16", "16元", "16"],
          "前 1 小时免费，之后每小时 8 元：2×8=16；直接 3×8=24 或套单日上限 40 都是错。"),
        Q("read", "旧物摊位有几家？", ["12家", "12", "12 家"], "表里各类摊位数相近（18、9、12、15、6），要读对行。"),
        Q("compare", "手作和咖啡饮品，哪类摊位更多？", ["手作"], "手作 18 家，咖啡饮品 9 家。"),
    ]


# ---------------------------------------------------------------- w004 活动页：大会议程（桌面）
@page
def w004():
    d1 = [("09:30–10:00", "开幕致辞", "组委会", "A 厅"),
          ("10:00–11:00", "主题演讲：步行友好的街区", "许砚秋", "A 厅"),
          ("11:15–12:15", "圆桌：老城区的更新", "多位嘉宾", "A 厅"),
          ("14:00–15:00", "分享：公共座椅的设计", "罗安", "A 厅"),
          ("14:00–15:30", "★ 工作坊：手绘街道地图", "钟晴", "B 厅"),
          ("15:30–16:30", "分享：夜间经济与照明", "唐书瑶", "A 厅")]
    d2 = [("09:30–10:30", "主题演讲：社区花园十年", "梁静", "A 厅"),
          ("10:45–12:00", "★ 工作坊：社区访谈方法", "方禾", "C 厅"),
          ("14:00–15:00", "分享：校园周边的交通安全", "韩立", "A 厅"),
          ("15:15–16:15", "分享：旧厂房改造案例", "宋可", "B 厅"),
          ("16:30–17:00", "闭幕与合影", "组委会", "A 厅")]

    def table(rows):
        s = '<table><tr><th style="width:150px">时间</th><th>议程</th><th style="width:140px">嘉宾</th><th style="width:100px">地点</th></tr>'
        for t, n, p, r in rows:
            s += '<tr><td>%s</td><td>%s</td><td>%s</td><td><span class="room">%s</span></td></tr>' % (t, n.replace("★", '<b class="star">★</b>'), p, r)
        return s + "</table>"
    css = """
body{background:#f7f7f2}.hd{background:#1d1d1b;color:#fff}.wrap{width:1100px;margin:0 auto}
.hd .wrap{display:flex;align-items:center;height:60px;gap:40px}.brand{font-weight:800;font-size:18px;letter-spacing:1px}.brand i{color:#ffcf33;font-style:normal}
.hd nav{display:flex;gap:28px;font-size:14px;color:#bbb}.hd nav .on{color:#ffcf33}
.hd .cta{margin-left:auto;background:#ffcf33;color:#1d1d1b;font-weight:700;padding:7px 18px;border-radius:4px;font-size:14px}
.ban{background:#ffcf33;padding:34px 0}.ban h1{font-size:40px;color:#1d1d1b}.ban p{font-size:16px;color:#3a3a30}
h2{font-size:22px;margin:30px 0 12px;display:flex;align-items:baseline;gap:12px}h2 span{font-size:14px;color:#888;font-weight:400}
table{width:100%;border-collapse:collapse;background:#fff;font-size:15px}th,td{padding:12px 16px;border-bottom:1px solid #ecebe5;text-align:left}
th{background:#efeee6;font-size:13px;color:#666}.room{background:#f1f1ea;border-radius:3px;padding:1px 8px;font-size:13px}
.star{color:#e0a800}.note{font-size:13px;color:#777;margin-top:10px}
.price{display:flex;gap:16px;margin:30px 0 50px}.pc{flex:1;background:#fff;border:1px solid #e5e4dc;border-radius:8px;padding:18px 22px}
.pc b{font-size:26px}.pc p{color:#777;font-size:13px}
"""
    body = """<div class="hd"><div class="wrap"><span class="brand">城市设计周<i>·</i>2026</span><nav><a>大会介绍</a><a class="on">议程</a><a>嘉宾</a><a>场地交通</a><a>往届回顾</a></nav><span class="cta">购票</span></div></div>
<div class="ban"><div class="wrap"><h1>大会议程</h1><p>2026 年 12 月 5 日 – 6 日 · 杭州 · 青澜会议中心</p></div></div>
<div class="wrap"><h2>第一天<span>12月5日（周六）</span></h2>%s
<h2>第二天<span>12月6日（周日）</span></h2>%s
<p class="note">★ 标星场次为工作坊，限 40 人，需在通票之外单独购票 ¥99。议程如有调整，以现场公告为准。</p>
<div class="price"><div class="pc"><p>通票（两天）</p><b>¥199</b><p>含所有演讲、圆桌和分享</p></div><div class="pc"><p>学生通票</p><b>¥99</b><p>入场时出示学生证</p></div><div class="pc"><p>单日票</p><b>¥129</b><p>任选一天</p></div></div></div>""" % (table(d1), table(d2))
    html = browser("议程 | 城市设计周 2026", "cityweek.example/2026/agenda", body, css, fav="#ffcf33")
    return html, [
        Q("find", "12月6日下午在 B 厅的是哪一场？", ["旧厂房改造案例", "分享：旧厂房改造案例"],
          "第二天下午 B 厅只有旧厂房改造；第一天下午 B 厅有手绘地图工作坊，要分清日期。"),
        Q("count", "两天里要另外买票的工作坊一共几场？", ["2场", "2", "两场"],
          "标★的两场（手绘街道地图、社区访谈方法）；★ 的含义写在表下小字里。"),
        Q("read", "唐书瑶分享的题目是什么？", ["夜间经济与照明", "分享：夜间经济与照明"], "在第一天表格最后一行。"),
    ]


# ---------------------------------------------------------------- w005 商品详情：羽绒外套（手机）
@page
def w005():
    sizes = [("S", "¥399", ""), ("M", "¥399", ""), ("L", "¥419", ""), ("XL", "¥419", "缺货")]
    grid = "".join('<div class="sz%s"><b>%s</b><span>%s</span>%s</div>' % (" no" if x else (" on" if s == "M" else ""), s, p,
                   '<i>%s</i>' % x if x else "") for s, p, x in sizes)
    css = """
body{background:#f2f2f2}.nav{background:#fff}
.img{height:320px;background:linear-gradient(180deg,#efe9df,#d9cfbf);display:grid;place-items:center;font-size:120px;position:relative}
.img .n{position:absolute;right:14px;bottom:12px;font-size:12px;background:rgba(0,0,0,.35);color:#fff;border-radius:10px;padding:1px 8px}
.pr{background:#fff;padding:14px 16px}.pr .now{color:#ff3b30;font-size:28px;font-weight:700}.pr .now small{font-size:16px}
.pr s{margin-left:8px;font-size:13px}.pr .sold{float:right;color:#999;font-size:12px;margin-top:14px}
.cp{display:flex;gap:8px;margin-top:8px}.cp span{border:1px solid #ffb3ad;color:#ff3b30;font-size:12px;border-radius:3px;padding:1px 6px}
.ttl{font-size:16px;font-weight:600;margin-top:10px;line-height:1.5}
.blk{background:#fff;margin-top:8px;padding:12px 16px}
.line{display:flex;font-size:13px;padding:8px 0;gap:14px}.line .k{color:#999;width:36px;flex:none}
.colors{display:flex;gap:10px;margin:8px 0 14px}.colors span{border:1px solid #ddd;border-radius:4px;padding:4px 12px;font-size:13px}.colors .on{border-color:#ff3b30;color:#ff3b30;background:#fff5f4}
.grid{display:grid;grid-template-columns:repeat(4,1fr);gap:8px}
.grid>div{border:1px solid #ddd;border-radius:6px;text-align:center;padding:6px 0;position:relative}
.grid b{display:block;font-size:15px}.grid span{font-size:12px;color:#666}
.grid .on{border-color:#ff3b30;background:#fff5f4}.grid .no{background:#f5f5f5;color:#bbb;border-style:dashed}.grid .no span{color:#bbb}
.grid i{position:absolute;top:-8px;right:-4px;background:#bbb;color:#fff;font-style:normal;font-size:10px;padding:0 4px;border-radius:3px}
h4{font-size:14px;margin-bottom:4px}
.rv{font-size:13px;color:#444;line-height:1.7}.rv .u{color:#999;font-size:12px}
.bar{display:flex;align-items:center;background:#fff;margin-top:8px;padding:8px 12px 28px;gap:8px}
.bar .ic{width:40px;text-align:center;font-size:11px;color:#555}.bar .a{flex:1;text-align:center;padding:11px 0;color:#fff;font-weight:600;border-radius:22px}
"""
    body = """<div class="nav"><span class="bk">‹</span><span style="font-size:15px;font-weight:400;color:#666">宝贝　评价　详情　推荐</span><span class="nr">⋯</span></div>
<div class="img">🧥<span class="n">1/8</span></div>
<div class="pr"><span class="now"><small>¥</small>399<small> 起</small></span><s>¥599</s><span class="sold">已售 2.1万+</span>
<div class="cp"><span>店铺券 满300减30</span><span>7天无理由</span><span>运费险</span></div>
<div class="ttl">禾木衣橱 轻暖白鸭绒羽绒短外套 立领 男女同款 冬季加厚面包服</div></div>
<div class="blk"><h4>选择规格</h4><p class="small muted">颜色</p><div class="colors"><span>雾灰</span><span class="on">燕麦</span><span>黑色</span></div>
<p class="small muted" style="margin-bottom:10px">尺码（燕麦）</p><div class="grid">%s</div>
<p class="small muted" style="margin-top:10px">参考：身高 170cm / 体重 60kg 选 M；喜欢宽松选大一码</p></div>
<div class="blk"><div class="line"><span class="k">发货</span><span>杭州 · 付款后 48 小时内发货　快递：包邮</span></div>
<div class="line"><span class="k">保障</span><span>7天无理由退货（吊牌未拆）· 退货包运费</span></div>
<div class="line"><span class="k">参数</span><span>含绒量 90%% · 充绒量 160g（M 码）· 面料 锦纶</span></div></div>
<div class="blk"><h4>评价 (6800+)　<span class="small muted">好评率 96%%</span></h4>
<p class="rv"><span class="u">阿**吖　燕麦 / M</span><br>很轻很暖，M 码刚好，袖子稍长一点点。</p>
<p class="rv" style="margin-top:8px"><span class="u">t**3　黑色 / L</span><br>颜色正，蓬松度不错，就是发货慢了一天。</p></div>
<div class="bar"><span class="ic">🏪<br>店铺</span><span class="ic">💬<br>客服</span><span class="ic">☆<br>收藏</span><span class="a" style="background:#ffa22e">加入购物车</span><span class="a" style="background:#ff3b30">立即购买</span></div>""" % grid
    html = phone("轻暖羽绒短外套", body, css)
    return html, [
        Q("read", "燕麦色 L 码多少钱？", ["¥419", "419元", "419"], "顶部写 ¥399 起、划线 ¥599；L 码要看规格格子里的 ¥419。"),
        Q("find", "燕麦色哪个尺码现在买不了？", ["XL", "XL码"], "XL 格子灰色、角标『缺货』。"),
        Q("infer", "买一件燕麦色 M 码，用上店铺券实付多少？", ["¥369", "369元", "369"],
          "M 码 ¥399，满300减30 → 369；用划线价 599 或 L 码价算会错。"),
    ]


# ---------------------------------------------------------------- w006 商品详情：降噪耳机（桌面）
@page
def w006():
    specs = [("型号", "听岸 Q3"), ("佩戴方式", "头戴式"), ("重量", "约 268g"), ("蓝牙版本", "5.3"),
             ("续航（降噪开）", "约 30 小时"), ("续航（降噪关）", "约 42 小时"), ("充电接口", "USB-C"),
             ("快充", "充电 10 分钟，播放约 5 小时"), ("降噪深度", "最高 45dB"), ("麦克风", "6 麦克风通话降噪"),
             ("支持编码", "AAC / SBC / LDAC"), ("包装清单", "耳机 ×1、充电线 ×1、3.5mm 音频线 ×1、说明书")]
    rows = "".join('<tr><th>%s</th><td>%s</td></tr>' % kv for kv in specs)
    css = """
body{background:#f5f5f5}.top{background:#fff;border-bottom:1px solid #e8e8e8}.wrap{width:1200px;margin:0 auto}
.top .wrap{display:flex;align-items:center;height:70px;gap:30px}.logo{font-size:22px;font-weight:800;color:#0b5cad}
.search{flex:1;display:flex}.search input{flex:1;border:2px solid #0b5cad;border-right:0;height:38px;padding:0 12px;font-size:14px;font-family:inherit}
.search b{background:#0b5cad;color:#fff;padding:0 26px;line-height:38px;font-weight:400}
.cart{border:1px solid #ddd;padding:7px 16px;border-radius:3px;font-size:13px}
.crumb{font-size:12px;color:#888;padding:12px 0}
.pd{display:flex;gap:36px;background:#fff;padding:26px}
.gal{width:420px}.big{height:420px;background:radial-gradient(circle at 50% 45%,#fdfdfd,#e3e7ec);display:grid;place-items:center;font-size:170px;border:1px solid #eee}
.th{display:flex;gap:10px;margin-top:10px}.th span{width:72px;height:72px;border:1px solid #e5e5e5;display:grid;place-items:center;font-size:30px;background:#f6f7f9}.th .on{border:2px solid #0b5cad}
.inf{flex:1}.inf h1{font-size:22px;line-height:1.4}.sub{color:#e4393c;font-size:13px;margin:6px 0 14px}
.pbox{background:#f7f8fa;padding:14px 18px;display:flex;flex-direction:column;gap:8px}
.pbox .r{display:flex;align-items:baseline;gap:16px;font-size:13px}.pbox .k{color:#999;width:60px}
.pbox .now{color:#e4393c;font-size:30px;font-weight:700}.pbox .lab{background:#e4393c;color:#fff;font-size:12px;padding:1px 6px;border-radius:2px}
.tag{border:1px solid #f3b7b8;color:#e4393c;font-size:12px;padding:0 6px;margin-right:6px}
.opt{display:flex;gap:16px;align-items:center;margin-top:16px;font-size:13px}.opt .k{color:#999;width:60px}
.opt span.o{border:1px solid #ddd;padding:7px 14px;font-size:13px}.opt span.on{border:2px solid #0b5cad;padding:6px 13px}
.btns{margin-top:22px;display:flex;gap:12px}.btns b{padding:12px 40px;font-size:16px;border-radius:3px}
.tabs{margin-top:16px;background:#fff;border-bottom:2px solid #0b5cad;display:flex}.tabs span{padding:12px 26px;font-size:14px}.tabs .on{background:#0b5cad;color:#fff}
.spec{background:#fff;padding:20px 26px 40px}.spec table{width:780px;border-collapse:collapse;font-size:14px}
.spec th{width:200px;background:#f7f8fa;text-align:left;font-weight:400;color:#666;padding:10px 16px;border:1px solid #eee}.spec td{padding:10px 16px;border:1px solid #eee}
"""
    body = """<div class="top"><div class="wrap"><span class="logo">听岸数码</span><div class="search"><input value="降噪耳机"><b>搜索</b></div><span class="cart">🛒 购物车 (2)</span></div></div>
<div class="wrap"><div class="crumb">首页 › 耳机 › 头戴式耳机 › 听岸 Q3</div>
<div class="pd"><div class="gal"><div class="big">🎧</div><div class="th"><span class="on">🎧</span><span>🎒</span><span>🔌</span><span>📦</span></div></div>
<div class="inf"><h1>听岸 Q3 主动降噪头戴式蓝牙耳机 长续航 低延迟 雾银色</h1><div class="sub">双十二提前购：限时直降 ¥100，12月12日 24:00 结束</div>
<div class="pbox"><div class="r"><span class="k">价　格</span><span class="now">¥699</span><s>¥799</s><span class="lab">限时直降</span></div>
<div class="r"><span class="k">促　销</span><span><span class="tag">以旧换新</span>旧耳机回收，补贴最高 ¥150</span></div>
<div class="r"><span class="k">分　期</span><span>可 12 期免息，每期 ¥58.25</span></div>
<div class="r"><span class="k">配　送</span><span>满 99 包邮 · 现货，今天 17:00 前下单今天发货</span></div></div>
<div class="opt"><span class="k">颜色</span><span class="o on">雾银</span><span class="o">曜黑</span><span class="o">雾蓝</span></div>
<div class="opt"><span class="k">版本</span><span class="o on">标准版 ¥699</span><span class="o">尊享版（含硬壳收纳包）¥799</span></div>
<div class="opt"><span class="k">数量</span><span class="o">－</span><span>1</span><span class="o">＋</span></div>
<div class="btns"><b style="background:#fff3e8;color:#e4393c;border:1px solid #e4393c">加入购物车</b><b style="background:#e4393c;color:#fff">立即购买</b></div></div></div>
<div class="tabs"><span>商品介绍</span><span class="on">规格参数</span><span>售后保障</span><span>评价 (1.2万+)</span></div>
<div class="spec"><table>%s</table><p class="small muted" style="margin-top:12px">* 续航为实验室数据，音量 50%% 时测得，实际使用会因音量和环境不同而变化。</p></div></div>""" % rows
    html = browser("听岸 Q3 主动降噪头戴式耳机 - 听岸数码", "tingan-digital.example/item/q3", body, css, fav="#0b5cad")
    return html, [
        Q("read", "这副耳机关掉降噪能用多久？", ["约 42 小时", "42小时", "42个小时", "约42小时"],
          "规格表里降噪开 30 小时、关 42 小时两行挨着；快充写的 5 小时也是干扰。"),
        Q("compare", "尊享版比标准版贵多少？", ["¥100", "100元", "100"],
          "版本按钮上写 ¥699 和 ¥799，差 100；限时直降也是 ¥100，答案碰巧一样但要从版本价算。"),
        Q("none", "这副耳机的防水等级是多少？", ["页面上没有"],
          "规格表很全（重量、蓝牙、编码……）但没有防水，容易编 IPX4 之类。"),
    ]


# ---------------------------------------------------------------- w007 商品详情：电饭煲（手机）
@page
def w007():
    css = """
body{background:#f6f6f6}.nav{background:#fff}
.img{height:300px;background:linear-gradient(160deg,#fdfbf6,#efe6d6);display:grid;place-items:center;font-size:110px}
.pr{background:#fff;padding:12px 16px}.pr .now{color:#f2541b;font-size:26px;font-weight:700}.pr .now small{font-size:15px}
.badge{display:inline-block;background:linear-gradient(90deg,#f2541b,#ff8a3d);color:#fff;font-size:12px;border-radius:3px;padding:1px 6px;margin-left:8px;vertical-align:4px}
.ttl{font-size:16px;font-weight:600;margin-top:6px}.gift{font-size:12px;color:#f2541b;margin-top:6px}
.blk{background:#fff;margin-top:8px;padding:6px 16px}
.ln{display:flex;gap:14px;padding:11px 0;border-bottom:1px solid #f3f3f3;font-size:13px}.ln:last-child{border:0}.ln .k{color:#999;width:40px;flex:none}.ln .v{flex:1}
.ops{display:flex;gap:10px;margin:10px 0}.ops span{border:1px solid #ddd;border-radius:4px;padding:6px 12px;font-size:13px}.ops .on{border-color:#f2541b;color:#f2541b;background:#fff6f2}
h4{font-size:15px;padding:10px 0 4px}
.par{display:grid;grid-template-columns:1fr 1fr 1fr;gap:10px;text-align:center;padding:8px 0 14px}
.par b{display:block;font-size:15px}.par span{font-size:11px;color:#999}
.bar{display:flex;background:#fff;margin-top:8px;padding:8px 12px 28px;gap:8px;align-items:center}
.bar .ic{width:40px;text-align:center;font-size:11px;color:#555}.bar .a{flex:1;text-align:center;padding:11px 0;color:#fff;font-weight:600;border-radius:22px}
"""
    body = """<div class="nav"><span class="bk">‹</span><span style="font-size:15px;font-weight:400;color:#666">商品　评价　详情</span><span class="nr">⇪</span></div>
<div class="img">🍚</div>
<div class="pr"><span class="now"><small>¥</small>259</span><span class="badge">新品</span><span class="small muted" style="float:right;margin-top:12px">月销 3000+</span>
<div class="ttl">麦田家电 3L 智能电饭煲 球釜内胆 家用小型 预约定时</div><div class="gift">🎁 赠：量杯、饭勺、蒸笼</div></div>
<div class="blk"><div class="ln"><span class="k">已选</span><span class="v">3L 奶白色，1 件</span><span class="muted">›</span></div>
<div class="ops"><span class="on">3L（2–4 人）¥259</span><span>4L（3–6 人）¥299</span></div>
<div class="ln"><span class="k">运费</span><span class="v">¥10　<span class="muted">单笔订单满 ¥299 包邮</span></span></div>
<div class="ln"><span class="k">发货</span><span class="v">佛山发货 · 预计 11月27日 前送达</span></div>
<div class="ln"><span class="k">保障</span><span class="v">7天无理由 · 主机保修 1 年 · 加热盘保修 3 年</span></div></div>
<div class="blk"><h4>商品参数</h4><div class="par"><div><b>3L</b><span>容量</span></div><div><b>600W</b><span>额定功率</span></div><div><b>24h</b><span>预约</span></div>
<div><b>球釜</b><span>内胆</span></div><div><b>12 种</b><span>烹饪模式</span></div><div><b>2.9kg</b><span>净重</span></div></div></div>
<div class="blk"><h4>评价 2.3万+ <span class="small muted">好评率 97%</span></h4><p style="font-size:13px;padding:6px 0 12px;color:#444">煮饭香，一个人用 3L 完全够，预约功能很方便。<span class="muted"> —— 用户 c**9</span></p></div>
<div class="bar"><span class="ic">🏪<br>店铺</span><span class="ic">💬<br>客服</span><span class="ic">🛒<br>购物车</span><span class="a" style="background:#ffb03b">加入购物车</span><span class="a" style="background:#f2541b">立即购买</span></div>"""
    html = phone("3L 智能电饭煲", body, css, time="10:24")
    return html, [
        Q("infer", "我要买 3L 的，再凑多少钱就能包邮？", ["¥40", "40元", "40"],
          "3L ¥259，满 ¥299 包邮，差 40；4L 正好 ¥299 是干扰。"),
        Q("read", "加热盘保修几年？", ["3年", "3 年", "三年"], "主机 1 年、加热盘 3 年在同一行。"),
    ]


# ---------------------------------------------------------------- w008 商品详情：茶叶礼盒（桌面）
@page
def w008():
    css = """
body{background:#f4f1ea}.hd{background:#2e3b2c;color:#e8e2d0}.wrap{width:1160px;margin:0 auto}
.hd .wrap{display:flex;height:66px;align-items:center;gap:44px}.lg{font-size:22px;letter-spacing:4px;font-family:"Songti SC",serif}
.hd nav{display:flex;gap:30px;font-size:14px;flex:1}.hd .r{font-size:13px}
.pd{display:flex;gap:40px;background:#fff;margin-top:22px;padding:30px}
.pic{width:440px;height:440px;background:linear-gradient(150deg,#dfe8d2,#9fb58c);display:grid;place-items:center;font-size:150px}
.inf{flex:1}.inf h1{font-size:26px;font-family:"Songti SC",serif}.inf .s{color:#8a7a5a;margin:6px 0 16px}
.pre{background:#fbf3e4;border-left:3px solid #c08a3e;padding:10px 14px;font-size:13px;color:#7a5520;margin-bottom:16px}
table{border-collapse:collapse;width:100%;font-size:14px}th,td{border-bottom:1px solid #eee;padding:12px 10px;text-align:left}th{color:#888;font-weight:400;font-size:13px}
.p{color:#b3372e;font-weight:700;font-size:17px}.out td{color:#bbb}.out .p{color:#bbb}.so{border:1px solid #ccc;color:#aaa;font-size:12px;padding:1px 6px;border-radius:2px}
.sel{background:#2e3b2c;color:#fff;font-size:12px;padding:3px 12px;border-radius:2px}
.promo{margin-top:16px;font-size:13px;line-height:2}.promo b{display:inline-block;background:#b3372e;color:#fff;font-weight:400;font-size:12px;padding:0 6px;margin-right:8px;border-radius:2px}
.btns{margin-top:18px}.btns span{display:inline-block;padding:12px 44px;font-size:16px;margin-right:12px}
.desc{background:#fff;margin:18px 0 40px;padding:26px 30px;display:flex;gap:40px}
.desc dl{flex:1;font-size:14px}.desc dt{color:#999;float:left;width:90px;clear:left;padding:6px 0}.desc dd{padding:6px 0}
.desc h3{font-size:16px;margin-bottom:10px}
"""
    body = """<div class="hd"><div class="wrap"><span class="lg">山岚茶事</span><nav><a>首页</a><a>绿茶</a><a>红茶</a><a>白茶</a><a>茶器</a><a>企业定制</a></nav><span class="r">登录　购物车(0)</span></div></div>
<div class="wrap"><div class="pd"><div class="pic">🍵</div><div class="inf"><h1>明前溪岚青 · 春山礼盒</h1><div class="s">杭州产区　手工炒制　豆香清雅</div>
<div class="pre">预售商品：12月1日起按下单顺序陆续发货</div>
<table><tr><th>规格</th><th>包装</th><th>价格</th><th></th></tr>
<tr><td>125g</td><td>简装纸罐</td><td class="p">¥168</td><td></td></tr>
<tr><td>250g</td><td>春山礼盒（含手提袋）</td><td><span class="p">¥398</span> <s>¥458</s></td><td><span class="sel">已选</span></td></tr>
<tr class="out"><td>500g</td><td>双罐礼盒</td><td class="p">¥758</td><td><span class="so">已售罄</span></td></tr></table>
<div class="promo"><div><b>第二件半价</b>同一订单购买第 2 件 250g 礼盒，第 2 件按半价计（仅限 250g 礼盒）</div>
<div><b>企业团购</b>10 盒以上 9 折，请联系客服</div><div><b>运费</b>全国包邮；新疆、西藏地区每单加收 ¥20</div></div>
<div class="btns"><span style="border:1px solid #2e3b2c;color:#2e3b2c">加入购物车</span><span style="background:#2e3b2c;color:#fff">立即购买</span></div></div></div>
<div class="desc"><dl><h3>商品信息</h3><dt>品名</dt><dd>溪岚青（绿茶）</dd><dt>产地</dt><dd>浙江杭州</dd><dt>等级</dt><dd>特级</dd><dt>净含量</dt><dd>按所选规格</dd>
<dt>保质期</dt><dd>18 个月</dd><dt>生产日期</dt><dd>见包装</dd><dt>储存</dt><dd>密封、避光、冷藏 0–5℃</dd></dl>
<dl><h3>冲泡建议</h3><dt>水温</dt><dd>80–85℃</dd><dt>投茶量</dt><dd>3g / 150ml</dd><dt>器具</dt><dd>玻璃杯或盖碗</dd><dt>出汤</dt><dd>首泡 30 秒，可冲 3–4 次</dd></dl></div></div>"""
    html = browser("明前溪岚青 春山礼盒 - 山岚茶事", "shanlan-tea.example/goods/xilanqing-gift", body, css, fav="#2e3b2c")
    return html, [
        Q("infer", "一单买两盒 250g 礼盒，一共多少钱（寄到杭州）？", ["¥597", "597元", "597"],
          "第二件半价：398+199=597；用划线价 458 或忘了半价（796）都会错；杭州不加运费。"),
        Q("find", "哪种规格现在买不到？", ["500g 双罐礼盒", "500g", "500g双罐礼盒"], "500g 那行灰掉、标『已售罄』。"),
        Q("none", "买这款茶能开发票吗？", ["页面上没有"],
          "页面讲了团购、运费、预售，没提发票；模型容易按常识答『可以』。"),
    ]


# ---------------------------------------------------------------- w009 订单详情：外卖（手机）
@page
def w009():
    css = """
body{background:#f3f4f6}.nav{background:#fff}
.st{background:#fff;padding:18px 18px 16px}.st h2{font-size:22px}.st p{color:#888;font-size:13px;margin-top:4px}
.st .bs{display:flex;gap:10px;margin-top:14px}.st .bs span{flex:1;text-align:center;border:1px solid #ddd;border-radius:18px;padding:7px 0;font-size:14px}
.st .bs .y{background:#ffd23f;border-color:#ffd23f;font-weight:600}
.card{background:#fff;margin:10px 12px 0;border-radius:12px;padding:14px 16px}
.shop{font-size:16px;font-weight:600;margin-bottom:10px}
.it{display:flex;align-items:center;gap:10px;padding:8px 0}.it .pic{width:48px;height:48px;border-radius:6px;background:#fbefe0;display:grid;place-items:center;font-size:26px}
.it .n{flex:1;font-size:14px}.it .n small{display:block;color:#999;font-size:12px}.it .p{font-size:14px}
.fee{display:flex;justify-content:space-between;font-size:13px;padding:6px 0;color:#555}.fee .r{color:#ff4d2d}
.tot{display:flex;justify-content:flex-end;align-items:baseline;gap:8px;border-top:1px solid #f2f2f2;margin-top:6px;padding-top:12px;font-size:13px}
.tot b{font-size:22px}
.kv{display:flex;font-size:13px;padding:7px 0;gap:12px}.kv .k{color:#999;width:64px;flex:none}
h3{font-size:15px;margin-bottom:6px}
"""
    items = [("🍜", "招牌红烧牛肉面", "大份", 1, "¥28"), ("🥚", "卤蛋", "", 2, "¥6"), ("🍋", "冰柠檬茶", "少冰 · 少糖", 1, "¥12")]
    its = "".join('<div class="it"><span class="pic">%s</span><span class="n">%s<small>%s ×%d</small></span><span class="p">%s</span></div>' % (e, n, (s + " ") if s else "", c, p) for e, n, s, c, p in items)
    body = """<div class="nav"><span class="bk">‹</span><span>订单详情</span><span class="nr">客服</span></div>
<div class="st"><h2>订单已送达</h2><p>感谢您对小禾外卖的信任，期待再次光临</p><div class="bs"><span>申请售后</span><span>评价得积分</span><span class="y">再来一单</span></div></div>
<div class="card"><div class="shop">老街坊牛肉面（青澜店） ›</div>%s
<div class="fee"><span>打包费</span><span>¥2</span></div>
<div class="fee"><span>配送费</span><span><s>¥6</s> ¥4</span></div>
<div class="fee"><span>满减（满40减8）</span><span class="r">-¥8</span></div>
<div class="fee"><span>红包</span><span class="r">-¥3</span></div>
<div class="tot"><span class="muted">已优惠 ¥13</span><span>实付</span><b>¥41</b></div></div>
<div class="card"><h3>配送信息</h3>
<div class="kv"><span class="k">送达时间</span><span>2026-11-24 12:18</span></div>
<div class="kv"><span class="k">收货地址</span><span>杭州 · 青澜公寓 3 幢 1202<br><span class="muted">陈先生 138****0214</span></span></div>
<div class="kv"><span class="k">配送骑手</span><span>王师傅　☎</span></div></div>
<div class="card" style="margin-bottom:30px"><h3>订单信息</h3>
<div class="kv"><span class="k">订单号</span><span>4028 1150 6631 2207　<span style="color:#4a7bd0">复制</span></span></div>
<div class="kv"><span class="k">下单时间</span><span>2026-11-24 11:36</span></div>
<div class="kv"><span class="k">支付方式</span><span>在线支付</span></div>
<div class="kv"><span class="k">餐具</span><span>1 份</span></div>
<div class="kv"><span class="k">备注</span><span>不要香菜，面多加点汤</span></div></div>"""
    html = phone("订单详情", body % its, css, time="12:41", bat=64)
    return html, [
        Q("infer", "这单从下单到送达用了多久？", ["42分钟", "42分"],
          "下单 11:36（订单信息里）、送达 12:18（配送信息里），两处分开，要相减得 42 分钟。"),
        Q("count", "这单一共点了几份东西（按份数算，卤蛋两个算两份）？", ["4份", "4", "四份"],
          "三行商品，卤蛋 ×2：1+2+1=4；只数行数会答 3。"),
    ]


# ---------------------------------------------------------------- w010 订单详情：网购（桌面）
@page
def w010():
    css = """
body{background:#f5f6f8}.hd{background:#fff;border-bottom:1px solid #eaeaea}.wrap{width:1180px;margin:0 auto}
.hd .wrap{display:flex;align-items:center;height:62px;gap:36px}.lg{font-size:21px;font-weight:800;color:#e85d2a}
.hd nav{display:flex;gap:26px;font-size:14px;color:#555;flex:1}.hd .u{font-size:13px;color:#666}
.lay{display:flex;gap:20px;margin-top:20px}.side{width:190px;background:#fff;padding:16px 0;align-self:flex-start}
.side h4{font-size:14px;padding:8px 22px}.side a{display:block;padding:7px 30px;font-size:13px;color:#666}.side .on{color:#e85d2a;background:#fff4ef}
.mainc{flex:1}.box{background:#fff;padding:20px 24px;margin-bottom:14px}
.box h3{font-size:16px;margin-bottom:12px}
.steps{display:flex;justify-content:space-between;font-size:13px;color:#999;margin-top:8px}.steps .on{color:#e85d2a}
.pkg{border:1px solid #eee;margin-bottom:12px}.pkg .ph{background:#fafafa;padding:10px 16px;font-size:13px;display:flex;gap:20px}
.pkg .ph b{color:#e85d2a;font-weight:600}.pkg .ph .ok{color:#2a9d5c}
.it{display:flex;align-items:center;padding:12px 16px;gap:16px;border-top:1px solid #f3f3f3;font-size:14px}
.it .pic{width:56px;height:56px;background:#f2efe9;display:grid;place-items:center;font-size:28px}.it .n{flex:1}
.it .q{width:60px;color:#888}.it .pr{width:90px}.it .st{width:120px;font-size:13px}
.rf{color:#2a9d5c}
.sum{display:flex;justify-content:flex-end}.sum table{font-size:14px}.sum td{padding:5px 0 5px 40px;text-align:right}
.sum .big{font-size:22px;color:#e85d2a;font-weight:700}
.kv{display:grid;grid-template-columns:repeat(2,1fr);font-size:13px;gap:8px 30px;color:#555}.kv span{color:#999}
"""
    body = """<div class="hd"><div class="wrap"><span class="lg">青柚优选</span><nav><a>首页</a><a>图书</a><a>家居</a><a>数码</a><a>食品</a></nav><span class="u">你好，青柚用户_7731　|　我的订单</span></div></div>
<div class="wrap lay"><div class="side"><h4>交易管理</h4><a class="on">我的订单</a><a>退款 / 售后</a><a>评价晒单</a><h4>账户</h4><a>收货地址</a><a>优惠券</a><a>发票管理</a></div>
<div class="mainc"><div class="box"><h3>订单号：QY2026111798213　<span class="small muted" style="font-weight:400">下单时间 2026-11-17 21:04</span></h3>
<div class="steps"><span class="on">✓ 提交订单</span><span class="on">✓ 付款成功</span><span class="on">✓ 商品出库</span><span class="on">● 部分已签收</span><span>○ 完成</span></div></div>
<div class="box"><h3>商品与物流</h3>
<div class="pkg"><div class="ph"><span>包裹 1</span><span class="ok">已签收</span><span>云驿快运 YY8800 1234 5521</span><span class="muted">2026-11-20 15:32 签收</span></div>
<div class="it"><span class="pic">📘</span><span class="n">《城市的形状》（精装）</span><span class="q">×1</span><span class="pr">¥59.00</span><span class="st">已签收</span></div>
<div class="it"><span class="pic">📗</span><span class="n">《慢慢走》散文集</span><span class="q">×1</span><span class="pr">¥42.00</span><span class="st rf">退款成功 ¥42.00</span></div></div>
<div class="pkg"><div class="ph"><span>包裹 2</span><b>运输中</b><span>云驿快运 YY8800 1234 5566</span><span>预计 11月26日 送达</span></div>
<div class="it"><span class="pic">💡</span><span class="n">护眼台灯 LED 无频闪 三档调光</span><span class="q">×1</span><span class="pr">¥189.00</span><span class="st">运输中</span></div>
<div style="padding:8px 16px 12px;font-size:12px;color:#888">最新：11-24 08:12　快件已到达【杭州转运中心】，正在发往下一站</div></div></div>
<div class="box"><h3>付款信息</h3><div class="sum"><table>
<tr><td class="muted">商品总额</td><td>¥290.00</td></tr><tr><td class="muted">运费</td><td>¥0.00</td></tr>
<tr><td class="muted">优惠券</td><td>-¥20.00</td></tr><tr><td>实付款</td><td class="big">¥270.00</td></tr>
<tr><td class="muted">已退款</td><td class="rf">¥42.00</td></tr></table></div></div>
<div class="box" style="margin-bottom:40px"><h3>订单信息</h3><div class="kv"><div><span>收货人：</span>陈**</div><div><span>手机：</span>138****0214</div>
<div><span>收货地址：</span>浙江省杭州市 · 青澜公寓 3 幢</div><div><span>支付方式：</span>在线支付</div><div><span>发票：</span>电子普通发票 · 个人</div><div><span>配送：</span>工作日、周末均可</div></div></div></div></div>"""
    html = browser("订单详情 - 青柚优选", "qingyou-mall.example/order/detail?id=QY2026111798213", body, css, fav="#e85d2a")
    return html, [
        Q("find", "这单里还在路上没送到的是哪件商品？", ["护眼台灯", "台灯", "护眼台灯 LED 无频闪 三档调光"],
          "两个包裹，包裹 1 已签收（含一件已退款），包裹 2 运输中的是台灯。"),
        Q("read", "台灯预计哪天送到？", ["11月26日", "11月26号", "11-26", "2026-11-26", "26号"],
          "包裹 2 头上写预计 11月26日；页面上还有 11-17 下单、11-20 签收、11-24 物流时间。"),
        Q("infer", "扣掉退款，这单最后实际花了多少钱？", ["¥228", "228元", "228", "¥228.00"],
          "实付 270 减已退 42 = 228；用商品总额 290 算会错。"),
    ]


# ---------------------------------------------------------------- w011 订单详情：酒店（手机）
@page
def w011():
    css = """
body{background:#eef2f7}.nav{background:#1c6fd1;color:#fff}
.hero{background:#1c6fd1;color:#fff;padding:6px 18px 50px}.hero h2{font-size:22px}.hero p{font-size:13px;opacity:.85;margin-top:4px}
.card{background:#fff;margin:0 12px 10px;border-radius:12px;padding:16px}.up{margin-top:-38px}
.hn{font-size:18px;font-weight:700}.addr{font-size:12px;color:#888;margin:4px 0 12px}
.dt{display:flex;align-items:center;justify-content:space-between;background:#f5f8fc;border-radius:8px;padding:12px 14px}
.dt b{font-size:18px;display:block}.dt small{color:#888;font-size:12px}.dt .n{font-size:12px;color:#1c6fd1;border:1px solid #1c6fd1;border-radius:10px;padding:0 8px}
.room{font-size:14px;margin-top:12px;line-height:1.8}.room span{color:#888}
h3{font-size:15px;margin-bottom:8px}
.ln{display:flex;justify-content:space-between;font-size:13px;padding:5px 0;color:#555}.ln .r{color:#ff6a00}
.pay{display:flex;justify-content:space-between;align-items:baseline;border-top:1px solid #f0f0f0;margin-top:6px;padding-top:10px}.pay b{font-size:22px;color:#ff6a00}
.pol{font-size:13px;color:#444;line-height:1.8}.pol em{font-style:normal;color:#ff6a00}
.fac{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;text-align:center;font-size:12px;color:#555}.fac i{display:block;font-style:normal;font-size:22px}
.bt{display:flex;gap:10px;margin:14px 12px 30px}.bt span{flex:1;text-align:center;background:#fff;border-radius:22px;padding:11px;font-size:15px}.bt .p{background:#1c6fd1;color:#fff}
"""
    body = """<div class="nav"><span class="bk">‹</span><span>订单详情</span><span class="nr">⋯</span></div>
<div class="hero"><h2>预订成功，待入住</h2><p>订单号 HT26112400318 · 酒店已确认</p></div>
<div class="card up"><div class="hn">成都云杉酒店</div><div class="addr">成都 · 云杉酒店（距市中心 3.2km）　📍 地图　☎ 电话</div>
<div class="dt"><div><small>入住</small><b>12月11日</b><small>周五 14:00 后</small></div><span class="n">共 2 晚</span><div style="text-align:right"><small>离店</small><b>12月13日</b><small>周日 12:00 前</small></div></div>
<div class="room">高级大床房 × 1 间<br><span>1.8m 大床 · 32㎡ · 含双早 · 可住 2 人</span><br><span>入住人：陈** </span></div></div>
<div class="card"><h3>费用明细</h3><div class="ln"><span>房费 ¥468 × 2 晚</span><span>¥936</span></div>
<div class="ln"><span>会员立减</span><span class="r">-¥50</span></div><div class="pay"><span>在线已付</span><b>¥886</b></div></div>
<div class="card"><h3>取消政策</h3><p class="pol"><em>12月9日 18:00 前</em>可免费取消，全额退款。<br>之后取消或未入住，将收取首晚房费 ¥468，剩余款项原路退回。</p></div>
<div class="card"><h3>酒店设施</h3><div class="fac"><span><i>📶</i>免费 Wi-Fi</span><span><i>🍳</i>早餐 7:00–10:00</span><span><i>🧳</i>行李寄存</span><span><i>👕</i>洗衣服务</span></div>
<p class="small muted" style="margin-top:12px">早餐在 2 楼餐厅，加早 ¥58/位。</p></div>
<div class="bt"><span>联系酒店</span><span>取消订单</span><span class="p">再次预订</span></div>"""
    html = phone("酒店订单详情", body, css, sb_bg="#1c6fd1", sb_fg="#fff")
    return html, [
        Q("infer", "如果我 12 月 10 日才取消这个订单，会被扣多少钱？", ["¥468", "468元", "468"],
          "免费取消截止 12月9日 18:00，10 日已过，收首晚房费 ¥468；容易答全额 886 或 0。"),
        Q("read", "退房最晚是几点？", ["12:00", "12点", "中午12点", "12:00前", "12点前", "中午12点前"], "离店日期下的小字『12:00 前』；入住 14:00 是干扰。"),
        Q("none", "这家酒店有停车场吗？", ["页面上没有"],
          "设施只列了 Wi-Fi、早餐、行李寄存、洗衣，没提停车，容易编『有免费停车』。"),
    ]


# ---------------------------------------------------------------- w012 通知公告：物业停水（手机）
@page
def w012():
    css = """
body{background:#fff}.nav{border-bottom:1px solid #f0f0f0}
.art{padding:18px 20px}.art h1{font-size:20px;line-height:1.5}
.meta{display:flex;align-items:center;gap:10px;margin:12px 0 18px;font-size:12px;color:#999}
.av{width:30px;height:30px;border-radius:50%;background:#2f8f6f;color:#fff;display:grid;place-items:center;font-size:13px}
.meta b{color:#333;font-size:14px;font-weight:500;display:block}
.art p{font-size:16px;line-height:1.9;margin-bottom:14px;color:#333}
.hl{background:#f2f8f5;border-radius:8px;padding:12px 14px;margin-bottom:14px;font-size:15px;line-height:1.9}
.hl b{color:#2f8f6f}
.sign{text-align:right;color:#555;font-size:15px;line-height:1.8;margin-top:20px}
.ft{display:flex;justify-content:space-between;color:#999;font-size:13px;padding:16px 20px;border-top:1px solid #f3f3f3}
.cm{padding:4px 20px 30px}.cm h4{font-size:15px;margin-bottom:10px}
.c{display:flex;gap:10px;margin-bottom:14px;font-size:14px}.c .a{width:28px;height:28px;border-radius:50%;background:#ddd;flex:none}
.c small{display:block;color:#999;font-size:12px}
"""
    body = """<div class="nav"><span class="bk">‹</span><span>公告</span><span class="nr">⋯</span></div>
<div class="art"><h1>关于小区二期供水管道改造停水的通知</h1>
<div class="meta"><span class="av">云</span><span><b>云溪苑物业服务中心</b>2026-11-24 09:30 发布</span></div>
<p>尊敬的业主、住户：</p>
<p>为解决二期部分楼栋水压偏低的问题，物业将对二期供水主管道进行改造。施工期间需临时停水，具体安排如下：</p>
<div class="hl"><b>停水时间：</b>11月27日（周五）9:00 – 17:00<br><b>停水范围：</b>二期 5 – 9 幢<br><b>不受影响：</b>一期 1 – 4 幢正常供水</div>
<p>请受影响的住户提前储水，关好家中水龙头，以免来水时跑水。施工当天在<b>二期 7 幢东侧</b>设临时供水点，可自带水桶接水。</p>
<p>另：11月28日（周六）22:00 至次日 6:00，一期地下车库照明线路检修，届时车库照明会间断关闭，请慢速行驶。</p>
<p>如有疑问，请拨打物业服务电话 400-000-0000（24 小时）。给大家带来不便，敬请谅解。</p>
<div class="sign">云溪苑物业服务中心<br>2026 年 11 月 24 日</div></div>
<div class="ft"><span>阅读 1,286</span><span>👍 23　💬 8</span></div>
<div class="cm"><h4>评论</h4><div class="c"><span class="a"></span><span>6 幢 业主<small>09:52</small>17 点能准时来水吗？晚上要做饭。</span></div>
<div class="c"><span class="a" style="background:#cfe3d9"></span><span>物业客服<small>10:05</small>施工方承诺 17:00 前恢复，有变化会第一时间通知。</span></div></div>"""
    html = phone("物业公告", body, css, time="10:24")
    return html, [
        Q("infer", "我住 3 幢，这周五会停水吗？", ["不会", "不停水", "不会停水", "不会，正常供水"],
          "停水是二期 5–9 幢，一期 1–4 幢不受影响；3 幢属于后者。"),
        Q("read", "停水那天临时供水点在哪？", ["二期 7 幢东侧", "二期7幢东侧", "7幢东侧", "7号楼东侧", "二期7号楼东侧"], "正文中间加粗的一处；6 幢、5–9 幢都是干扰数字。"),
    ]


# ---------------------------------------------------------------- w013 通知公告：公司内网（桌面）
@page
def w013():
    css = """
body{background:#eef1f5}.hd{background:#203a5c;color:#fff;height:56px;display:flex;align-items:center;padding:0 30px;gap:40px}
.hd b{font-size:18px}.hd nav{display:flex;gap:26px;font-size:14px;color:#b9c6d8;flex:1}.hd nav .on{color:#fff}
.hd .me{font-size:13px;color:#cdd6e2}
.lay{width:1180px;margin:22px auto;display:flex;gap:20px}
.doc{flex:1;background:#fff;padding:36px 56px 46px;border-radius:4px}
.doc h1{text-align:center;font-size:24px}.doc .m{text-align:center;color:#999;font-size:13px;margin:10px 0 26px;padding-bottom:16px;border-bottom:1px solid #eee}
.doc p{font-size:15px;line-height:2;margin-bottom:10px;text-indent:2em}.doc h3{font-size:16px;margin:16px 0 6px}
.doc ol{padding-left:2em;font-size:15px;line-height:2}
.att{margin-top:24px;background:#f6f8fb;padding:14px 18px;font-size:14px}.att a{color:#2563b0;display:block;line-height:1.9}
.side{width:280px}.sb2{background:#fff;padding:16px 18px;border-radius:4px;margin-bottom:14px;font-size:13px}
.sb2 h4{font-size:14px;margin-bottom:8px}.sb2 li{list-style:none;padding:6px 0;border-bottom:1px dashed #eee;color:#444}
.sb2 li span{color:#aaa;float:right}
"""
    body = """<div class="hd"><b>启明科技 · 内部门户</b><nav><a>工作台</a><a class="on">公告</a><a>审批</a><a>通讯录</a><a>知识库</a></nav><span class="me">张晓 · 产品部</span></div>
<div class="lay"><div class="doc"><h1>关于 2027 年年会及年假安排的通知</h1><div class="m">发布部门：行政部　发布时间：2026-11-20 16:45　阅读：412</div>
<p>各部门同事：</p><p>一年辛苦了！公司 2027 年年会安排及年假相关事项通知如下：</p>
<h3>一、年会时间和地点</h3><p>2027 年 1 月 15 日（周五）18:00 开始，17:30 起签到。地点：杭州 · 青澜会议中心 1 楼宴会厅。当天 16:30 后可提前下班。</p>
<h3>二、报名</h3><p>请各部门助理统计参加人数，于 <b>12 月 10 日</b>前在「审批 → 活动报名」提交。节目报名请在 12 月 5 日前发给行政部王悦，每个节目不超过 6 分钟。</p>
<h3>三、不参加年会的部门</h3><p>因出差或值班整个部门无法参加的，可在 1 月内自行组织部门聚餐，按每人 ¥150 标准凭发票报销，超出部分自理。</p>
<h3>四、年假</h3><p>2026 年未休完的年假可顺延至 2027 年 3 月 31 日，逾期作废，不折算工资。请提前与直属上级沟通休假安排。</p>
<h3>五、其他</h3><ol><li>年会着装不限，欢迎有创意的装扮。</li><li>家属不参加年会，请理解。</li><li>有疑问请联系行政部王悦（分机 8021）。</li></ol>
<div class="att">📎 附件<a>2027年会节目报名表.xlsx</a><a>部门聚餐报销说明.pdf</a></div></div>
<div class="side"><div class="sb2"><h4>最新公告</h4><ul><li>关于 2027 年年会及年假安排的通知<span>11-20</span></li><li>11 月 28 日机房停电维护<span>11-18</span></li><li>冬季流感疫苗接种登记<span>11-12</span></li><li>办公区新增两间电话间<span>11-06</span></li></ul></div>
<div class="sb2"><h4>我的待办</h4><ul><li>报销单待提交<span>2</span></li><li>审批待处理<span>0</span></li></ul></div></div></div>"""
    html = browser("公告详情 - 启明科技内部门户", "portal.qiming-tech.example/notice/2026-1120", body, css, fav="#203a5c")
    return html, [
        Q("read", "年会报名截止到哪天？", ["12月10日", "12月10号", "12-10", "2026-12-10"],
          "人数报名 12月10日；节目报名 12月5日 是干扰。"),
        Q("infer", "我们部门 8 个人都要值班去不了年会，自己聚餐最多能报销多少？", ["¥1200", "1200元", "1200", "1,200元"],
          "第三条：每人 ¥150 × 8 = 1200。"),
    ]


# ---------------------------------------------------------------- w014 通知公告：图书馆（桌面，长页）
@page
def w014():
    css = """
body{background:#fff}.top{background:#8a2a2b;color:#fff}.wrap{width:1100px;margin:0 auto}
.top .wrap{height:90px;display:flex;align-items:center;gap:16px}.seal{width:52px;height:52px;border:2px solid #fff;border-radius:50%;display:grid;place-items:center;font-size:20px;font-family:"Songti SC",serif}
.top h1{font-size:24px;font-family:"Songti SC",serif;letter-spacing:2px}.top small{display:block;font-size:12px;opacity:.8;letter-spacing:1px}
.mn{background:#6e1f20}.mn .wrap{display:flex;gap:0}.mn a{color:#f2dede;padding:12px 26px;font-size:15px}.mn .on{background:#8a2a2b;color:#fff}
.crumb{font-size:13px;color:#888;padding:16px 0;border-bottom:1px solid #eee}
.art{padding:30px 80px 50px}.art h2{text-align:center;font-size:24px;font-family:"Songti SC",serif}
.art .m{text-align:center;color:#999;font-size:13px;margin:14px 0 30px}
.art p{font-size:16px;line-height:2.1;text-indent:2em;margin-bottom:10px;color:#333}
.art h3{font-size:17px;margin:22px 0 8px;color:#8a2a2b}
table{border-collapse:collapse;margin:8px auto 14px;font-size:15px;width:640px}th,td{border:1px solid #ddd;padding:9px 14px;text-align:center}th{background:#f7eeee}
.foot{background:#f4f4f4;color:#888;font-size:12px;text-align:center;padding:20px}
"""
    body = """<div class="top"><div class="wrap"><span class="seal">澜</span><h1>青澜图书馆<small>QINGLAN LIBRARY · 杭州</small></h1></div></div>
<div class="mn"><div class="wrap"><a>首页</a><a class="on">通知公告</a><a>读者服务</a><a>数字资源</a><a>活动讲座</a><a>少儿天地</a><a>关于本馆</a></div></div>
<div class="wrap"><div class="crumb">当前位置：首页 › 通知公告 › 正文</div>
<div class="art"><h2>关于调整冬季开放时间及寒假借阅规则的公告</h2><div class="m">发布时间：2026-11-18　来源：读者服务部　浏览次数：3,027</div>
<p>为更好地服务广大读者，结合冬季天气和寒假期间读者需求，经研究决定，自 2026 年 12 月 1 日起调整本馆开放时间，并在寒假期间放宽借阅数量。现将有关事项公告如下。</p>
<h3>一、开放时间（自 12 月 1 日起）</h3>
<table><tr><th>区域</th><th>周二至周日</th><th>周一</th></tr>
<tr><td>综合借阅区、阅览室</td><td>9:00 – 20:30</td><td>闭馆</td></tr>
<tr><td>少儿阅览室</td><td>9:00 – 17:00</td><td>闭馆</td></tr>
<tr><td>自助还书区</td><td>8:00 – 21:00</td><td>9:00 – 12:00</td></tr></table>
<p>寒假期间（2027 年 1 月 20 日至 2 月 28 日），少儿阅览室开放时间延长至 19:00。法定节假日开放安排另行通知。</p>
<h3>二、寒假借阅规则</h3>
<p>平时每张读者证可同时借阅图书 10 册，借期 30 天。寒假期间（2027 年 1 月 20 日至 2 月 28 日）借阅的图书，每证最多可借 15 册，借期延长至 60 天。期刊、工具书及古籍不外借。</p>
<h3>三、续借与逾期</h3>
<p>图书到期前 7 天内可在网站或自助机续借 1 次，续借期 30 天。逾期未还的，暂停借阅权限，归还后按逾期天数恢复。</p>
<h3>四、其他</h3>
<p>入馆请出示读者证或电子读者证。馆内请保持安静，不在阅览区饮食。如有疑问，请致电读者服务部 0571-0000 0000，或在工作时间到一楼总服务台咨询。</p>
<p style="text-align:right;text-indent:0">青澜图书馆<br>2026 年 11 月 18 日</p></div></div>
<div class="foot">青澜图书馆 版权所有　|　lib.qinglan.example　|　开放时间以本馆公告为准</div>"""
    html = browser("关于调整冬季开放时间及寒假借阅规则的公告 - 青澜图书馆", "lib.qinglan.example/notice/1118", body, css, fav="#8a2a2b")
    return html, [
        Q("read", "寒假期间每张读者证最多能借几本书？", ["15册", "15本", "15"], "平时 10 册、寒假 15 册，在长页下半部的一段文字里。"),
        Q("infer", "12 月 3 日（周四）晚上 6 点，能带孩子去少儿阅览室吗？", ["不能", "不可以", "去不了", "不行"],
          "12 月起少儿阅览室 9:00–17:00；延长到 19:00 只在寒假（1月20日起），12月3日不算。"),
    ]


# ---------------------------------------------------------------- w015 搜索结果：火锅店（手机）
@page
def w015():
    shops = [
        ("广告", "鲜辣道·重庆老火锅", "4.9", "¥88", "5.6km", "营业中", "🌶️", ["人气榜第 1 名"]),
        ("", "蜀味源老火锅", "4.8", "¥98", "1.2km", "营业中", "🍲", ["牛油锅底", "可订座"]),
        ("", "牛小炉潮汕牛肉火锅", "4.9", "¥86", "2.5km", "营业中", "🐂", ["鲜切牛肉", "排队 12 桌"]),
        ("", "山城九宫格", "4.6", "¥75", "0.8km", "营业中", "🔥", ["深夜营业"]),
        ("", "椰林鸡火锅", "4.7", "¥92", "3.1km", "休息中 · 17:00 营业", "🥥", ["椰子鸡"]),
        ("", "一人一锅小火锅", "4.5", "¥42", "0.5km", "营业中", "🫕", ["一人食", "免排队"]),
        ("", "山谷菌菇汤锅", "4.8", "¥110", "1.9km", "营业中", "🍄", ["菌汤锅", "包间"]),
    ]
    rows = ""
    for ad, n, r, p, d, st, e, tags in shops:
        rows += ('<div class="sh"><div class="pic">%s</div><div class="in"><div class="n">%s%s</div>'
                 '<div class="r"><span class="star">★ %s</span><span>人均 %s</span><span class="d">%s</span></div>'
                 '<div class="st%s">%s</div><div class="tg">%s</div></div></div>'
                 % (e, n, '<span class="ad">广告</span>' if ad else "", r, p, d, " off" if "休息" in st else "", st,
                    "".join("<span>%s</span>" % t for t in tags)))
    css = """
body{background:#fff}.srch{display:flex;align-items:center;gap:10px;padding:6px 14px 8px}
.srch .bk{font-size:28px;font-weight:300}.srch .box{flex:1;background:#f3f3f3;border-radius:18px;padding:7px 14px;font-size:14px}.srch .go{color:#ff7a00;font-size:15px}
.flt{display:flex;justify-content:space-around;font-size:13px;color:#444;padding:10px 0;border-bottom:1px solid #f0f0f0}.flt .on{color:#ff7a00}
.chips{display:flex;gap:8px;padding:10px 14px}.chips span{background:#f5f5f5;border-radius:4px;font-size:12px;padding:3px 10px;color:#555}
.sh{display:flex;gap:12px;padding:14px;border-bottom:1px solid #f4f4f4}
.pic{width:84px;height:84px;border-radius:8px;background:#fdf0e5;display:grid;place-items:center;font-size:40px;flex:none}
.in{flex:1}.n{font-size:16px;font-weight:600}.ad{font-size:10px;color:#999;border:1px solid #ccc;border-radius:2px;padding:0 3px;margin-left:6px;font-weight:400;vertical-align:2px}
.r{display:flex;gap:12px;font-size:13px;color:#666;margin-top:4px}.star{color:#ff7a00;font-weight:600}.d{margin-left:auto;color:#999}
.st{font-size:12px;color:#2a9d5c;margin-top:3px}.st.off{color:#bbb}
.tg{margin-top:5px}.tg span{font-size:11px;color:#b86b2a;background:#fff4ea;border-radius:3px;padding:1px 6px;margin-right:6px}
.end{text-align:center;color:#bbb;font-size:12px;padding:16px}
"""
    body = """<div class="srch"><span class="bk">‹</span><span class="box">🔍 火锅</span><span class="go">搜索</span></div>
<div class="flt"><span class="on">综合排序 ▾</span><span>距离优先</span><span>人均 ▾</span><span>筛选 ▾</span></div>
<div class="chips"><span>可订座</span><span>免排队</span><span>4.5 分以上</span><span>人均 100 以下</span></div>%s
<div class="end">— 附近共 7 家结果 —</div>""" % rows
    html = phone("搜索 火锅", body, css, time="18:05", bat=41)
    return html, [
        Q("count", "搜出来的店里，评分 4.8 及以上的有几家？广告那家不算。", ["3家", "3", "三家"],
          "蜀味源 4.8、牛小炉 4.9、山谷菌菇 4.8；最上面广告 4.9 不算，椰林 4.7 不够。"),
        Q("find", "离我最近的是哪家？", ["一人一锅小火锅", "一人一锅"], "0.5km 的一人一锅；山城九宫格 0.8km 是次近。"),
        Q("compare", "蜀味源老火锅和山谷菌菇汤锅，哪家人均更贵？", ["山谷菌菇汤锅", "菌菇汤锅", "山谷菌菇"], "¥98 对 ¥110，两家评分都是 4.8。"),
    ]


# ---------------------------------------------------------------- w016 搜索结果：酒店（桌面）
@page
def w016():
    hotels = [
        ("云杉酒店", "4.7", "高档型", "距市中心 3.2km", "¥468", "", "含早", "免费取消", ""),
        ("锦里栖居民宿", "4.9", "民宿", "距市中心 1.1km", "¥328", "", "不含早", "不可取消", ""),
        ("青砖精品酒店", "4.6", "舒适型", "距市中心 2.4km", "¥399", "¥520", "含早", "免费取消", ""),
        ("城南商务酒店", "4.4", "经济型", "距市中心 6.8km", "¥259", "", "不含早", "免费取消", ""),
        ("竹林小院", "4.8", "民宿", "距市中心 9.5km", "¥612", "", "含早", "不可取消", "仅剩 1 间"),
        ("半山宾馆", "4.5", "舒适型", "距市中心 4.0km", "¥299", "", "含早", "免费取消", "满房"),
    ]
    rows = ""
    for n, sc, lv, dist, p, op, br, cc, flag in hotels:
        full = flag == "满房"
        rows += ('<div class="h%s"><div class="pic"></div><div class="in"><h3>%s <small>%s</small></h3><p class="ds">%s</p>'
                 '<p class="tg"><span class="%s">%s</span><span class="%s">%s</span></p></div>'
                 '<div class="sc"><b>%s</b><small>分</small></div><div class="pr">%s<b>%s</b><small>起/晚</small>%s<a>%s</a></div></div>'
                 % (" full" if full else "", n, lv, dist, "ok" if br == "含早" else "no", br, "ok" if cc == "免费取消" else "no", cc,
                    sc, "<s>%s</s>" % op if op else "", p, '<em>%s</em>' % flag if flag and not full else "",
                    "满房" if full else "查看房型"))
    css = """
body{background:#f2f4f7}.hd{background:#fff;border-bottom:1px solid #e6e6e6}.wrap{width:1180px;margin:0 auto}
.hd .wrap{display:flex;align-items:center;height:60px;gap:36px}.lg{font-size:21px;font-weight:800;color:#1c6fd1}
.hd nav{display:flex;gap:26px;font-size:15px;color:#444}.hd nav .on{color:#1c6fd1;font-weight:600}
.bar{background:#fff;margin-top:16px;padding:14px 18px;display:flex;gap:12px;border-radius:8px}
.bar div{border:1px solid #ddd;border-radius:6px;padding:6px 14px;font-size:14px}.bar small{display:block;color:#999;font-size:11px}
.bar .go{background:#1c6fd1;color:#fff;border:0;display:grid;place-items:center;padding:0 30px}
.lay{display:flex;gap:16px;margin-top:16px}.flt{width:230px;background:#fff;border-radius:8px;padding:16px;align-self:flex-start;font-size:13px}
.flt h4{font-size:14px;margin:10px 0 6px}.flt label{display:block;padding:3px 0;color:#555}
.res{flex:1}.cnt{font-size:13px;color:#666;margin-bottom:10px}
.h{display:flex;gap:16px;background:#fff;border-radius:8px;padding:14px;margin-bottom:12px;align-items:center}
.pic{width:150px;height:110px;border-radius:6px;background:linear-gradient(135deg,#c7d8ea,#8fb0cf)}
.in{flex:1}.in h3{font-size:18px}.in h3 small{font-size:12px;color:#888;font-weight:400;margin-left:6px}.ds{font-size:13px;color:#777;margin:4px 0 8px}
.tg span{font-size:12px;border-radius:3px;padding:1px 7px;margin-right:6px}.tg .ok{background:#e7f6ee;color:#1f8a52}.tg .no{background:#f3f3f3;color:#888}
.sc{width:70px;text-align:center}.sc b{font-size:22px;color:#1c6fd1}.sc small{color:#999}
.pr{width:160px;text-align:right}.pr s{display:block;font-size:12px}.pr b{font-size:24px;color:#ff6a00}.pr small{color:#999;font-size:12px}
.pr em{display:block;font-style:normal;color:#e4393c;font-size:12px}.pr a{display:block;width:fit-content;margin-left:auto;margin-top:6px;background:#ff6a00;color:#fff;padding:5px 16px;border-radius:4px;font-size:13px}
.h.full{opacity:.55}.h.full .pr a{background:#bbb}
"""
    body = """<div class="hd"><div class="wrap"><span class="lg">行旅出行</span><nav><a class="on">酒店</a><a>机票</a><a>火车票</a><a>门票</a><a>攻略</a></nav></div></div>
<div class="wrap"><div class="bar"><div><small>目的地</small>成都</div><div><small>入住</small>12月11日 周五</div><div><small>离店</small>12月13日 周日</div><div><small>房间及住客</small>1 间，2 成人</div><div style="flex:1"><small>关键词</small>酒店名 / 地标</div><div class="go">搜索</div></div>
<div class="lay"><div class="flt"><h4>价格</h4><label>☐ ¥300 以下</label><label>☐ ¥300–500</label><label>☐ ¥500 以上</label><h4>早餐</h4><label>☐ 含早餐</label><h4>取消政策</h4><label>☐ 免费取消</label><h4>评分</h4><label>☐ 4.5 分以上</label><label>☐ 4.8 分以上</label></div>
<div class="res"><div class="cnt">成都 · 共找到 6 家酒店　排序：推荐 ▾</div>%s</div></div></div>""" % rows
    html = browser("成都酒店预订 - 行旅出行", "xinglv-travel.example/hotel/list?city=chengdu&in=2026-12-11&out=2026-12-13", body, css, fav="#1c6fd1")
    return html, [
        Q("find", "现在还能订、含早又能免费取消的里面，哪家最便宜？", ["青砖精品酒店", "青砖"],
          "含早+免费取消有云杉 468、青砖 399、半山 299，但半山已满房；答半山就错了。"),
        Q("count", "列表里不可取消的有几家？", ["2家", "2", "两家"], "锦里栖居民宿、竹林小院。"),
        Q("none", "云杉酒店离机场多远？", ["页面上没有"], "页面只写距市中心 3.2km，没有到机场的距离。"),
    ]


# ---------------------------------------------------------------- w017 搜索结果：招聘（桌面）
@page
def w017():
    jobs = [
        ("UI 设计师", "12-18K·13薪", "3-5年", "本科", "青柚科技", "移动互联网 · 100-499人", ["设计规范", "B 端"], "3 天前", ""),
        ("资深视觉设计师", "18-25K", "5-10年", "本科", "云溪文化传媒", "文化传媒 · 500-999人", ["品牌视觉", "带团队"], "今天", ""),
        ("交互设计师", "10-15K", "1-3年", "本科", "知更鸟软件", "企业服务 · 20-99人", ["原型", "用户研究"], "昨天", ""),
        ("平面设计（实习）", "150元/天", "在校/应届", "本科", "拾光创意园", "文创 · 20-99人", ["每周 4 天", "可转正"], "5 天前", ""),
        ("品牌设计师", "15-22K·14薪", "3-5年", "大专", "山岚茶事", "食品 · 100-499人", ["包装", "电商视觉"], "今天", ""),
        ("游戏美术设计师", "20-30K", "3-5年", "本科", "星砂互动", "游戏 · 500-999人", ["原画", "3D"], "1 周前", "急聘"),
    ]
    rows = ""
    for t, s, ex, ed, co, ind, tags, when, hot in jobs:
        rows += ('<div class="j"><div class="l"><h3>%s%s <span class="sal">%s</span></h3><p class="req"><span>杭州</span><span>%s</span><span>%s</span></p>'
                 '<p class="tg">%s</p></div><div class="c"><div class="lo">%s</div><div><b>%s</b><p>%s</p></div></div><div class="w">%s</div></div>'
                 % (t, '<em>%s</em>' % hot if hot else "", s, ex, ed, "".join("<span>%s</span>" % x for x in tags),
                    co[0], co, ind, when))
    css = """
body{background:#f4f6f9}.hd{background:#0e2433;color:#fff}.wrap{width:1180px;margin:0 auto}
.hd .wrap{height:58px;display:flex;align-items:center;gap:36px}.lg{font-size:20px;font-weight:800;color:#3fd1b0}
.hd nav{display:flex;gap:24px;font-size:14px;color:#a9b8c4}.hd nav .on{color:#fff}
.sr{background:#0e2433;padding:6px 0 22px}.sr .wrap{display:flex}.sr input{flex:1;height:44px;border:0;padding:0 16px;font-size:15px;font-family:inherit;border-radius:4px 0 0 4px}
.sr b{background:#3fd1b0;color:#0e2433;padding:0 34px;line-height:44px;border-radius:0 4px 4px 0}
.fl{background:#fff;padding:14px 20px;margin-top:16px;font-size:13px;color:#555;display:flex;gap:24px;border-radius:6px}.fl b{color:#222}
.cnt{margin:14px 0 8px;font-size:13px;color:#777}
.j{background:#fff;border-radius:6px;padding:18px 22px;margin-bottom:10px;display:flex;align-items:center;gap:20px}
.l{flex:1}.l h3{font-size:17px}.l h3 em{font-style:normal;font-size:11px;background:#ff5a5f;color:#fff;border-radius:3px;padding:0 5px;margin-left:6px;vertical-align:2px}
.sal{color:#ff5a5f;margin-left:14px;font-size:17px}
.req{margin:6px 0;font-size:13px;color:#666}.req span{margin-right:10px;padding-right:10px;border-right:1px solid #ddd}.req span:last-child{border:0}
.tg span{background:#f1f4f7;color:#666;font-size:12px;padding:2px 8px;margin-right:6px;border-radius:3px}
.c{width:330px;display:flex;gap:12px;align-items:center}.lo{width:44px;height:44px;border-radius:8px;background:#e3f6f1;color:#169b7c;display:grid;place-items:center;font-weight:700}
.c b{font-size:14px}.c p{font-size:12px;color:#999}.w{width:80px;text-align:right;color:#aaa;font-size:12px}
"""
    body = """<div class="hd"><div class="wrap"><span class="lg">职途</span><nav><a>首页</a><a class="on">职位</a><a>公司</a><a>校园</a><a>资讯</a></nav></div></div>
<div class="sr"><div class="wrap"><input value="设计师"><b>搜 索</b></div></div>
<div class="wrap"><div class="fl"><span><b>城市：</b>杭州</span><span><b>经验：</b>不限</span><span><b>学历：</b>不限</span><span><b>薪资：</b>不限</span><span><b>行业：</b>不限</span></div>
<div class="cnt">为你找到 6 个职位</div>%s</div>""" % rows
    html = browser("杭州 设计师 招聘 - 职途", "zhitu-jobs.example/search?q=设计师&city=杭州", body, css, fav="#3fd1b0")
    return html, [
        Q("count", "要求 3-5 年经验的职位有几个？", ["3个", "3", "三个"], "UI 设计师、品牌设计师、游戏美术设计师；5-10 年和 1-3 年不算。"),
        Q("find", "学历只要大专的是哪个职位？", ["品牌设计师"], "其余都是本科；实习那条写『在校/应届』但学历也是本科。"),
        Q("compare", "UI 设计师和品牌设计师，哪个一年发的月数多？", ["品牌设计师", "品牌设计师（14薪）"], "13 薪对 14 薪，写在薪资后面的小字。"),
    ]


# ---------------------------------------------------------------- w018 搜索结果：保温杯（手机，双列）
@page
def w018():
    goods = [
        ("☕", "316 不锈钢保温杯 500ml 大容量办公", "¥59", "", "已售 1万+", True, "暖杯小铺"),
        ("🧃", "儿童吸管保温杯 防摔 带背带", "¥79", "", "已售 3000+", False, "童趣家"),
        ("🚗", "车载保温杯 可放杯架 不锈钢", "券后¥45", "¥65", "已售 600+", False, "途悠车品"),
        ("🥤", "便携迷你保温杯 300ml 口袋杯", "¥39", "", "已售 5000+", True, "暖杯小铺"),
        ("🧊", "大容量运动水壶 1L 保温保冷", "¥89", "", "已售 2000+", True, "动起来运动"),
        ("🍵", "陶瓷内胆保温杯 带滤网 泡茶", "¥129", "", "已售 800+", False, "山岚茶事"),
    ]
    cells = ""
    for e, n, p, op, sold, ship, shop in goods:
        cells += ('<div class="g"><div class="pic">%s</div><div class="n">%s</div><div class="tg">%s</div>'
                  '<div class="p"><b>%s</b>%s<span>%s</span></div><div class="s">%s ›</div></div>'
                  % (e, n, '<span>包邮</span>' if ship else "", p, '<s>%s</s>' % op if op else "", sold, shop))
    css = """
body{background:#f3f3f3}.srch{display:flex;align-items:center;gap:10px;padding:6px 14px 8px;background:#fff}
.srch .bk{font-size:28px;font-weight:300}.srch .box{flex:1;border:1.5px solid #ff4f3a;border-radius:18px;padding:6px 14px;font-size:14px}.srch .go{color:#ff4f3a}
.flt{display:flex;justify-content:space-around;font-size:13px;padding:10px 0;background:#fff;color:#444}.flt .on{color:#ff4f3a;font-weight:600}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:8px;padding:8px}
.g{background:#fff;border-radius:8px;overflow:hidden;padding-bottom:10px}
.pic{height:170px;background:#f7f4ef;display:grid;place-items:center;font-size:70px}
.n{font-size:14px;padding:8px 10px 0;line-height:1.4;height:48px;overflow:hidden}
.tg{padding:4px 10px 0;height:22px}.tg span{font-size:11px;color:#ff4f3a;border:1px solid #ffb4aa;border-radius:3px;padding:0 4px}
.p{padding:4px 10px 0;display:flex;align-items:baseline;gap:5px}.p b{color:#ff4f3a;font-size:17px}.p s{font-size:11px}.p span{font-size:11px;color:#999;margin-left:auto}
.s{font-size:12px;color:#888;padding:4px 10px 0}
.tab{display:flex;justify-content:space-around;background:#fff;padding:8px 0 26px;font-size:11px;color:#666;text-align:center;border-top:1px solid #eee}.tab i{font-style:normal;font-size:20px;display:block}
"""
    body = """<div class="srch"><span class="bk">‹</span><span class="box">保温杯</span><span class="go">搜索</span></div>
<div class="flt"><span class="on">综合</span><span>销量</span><span>价格 ⇅</span><span>筛选</span></div>
<div class="grid">%s</div>
<div class="tab"><span><i>🏠</i>首页</span><span><i>📂</i>分类</span><span style="color:#ff4f3a"><i>🔍</i>搜索</span><span><i>🛒</i>购物车</span><span><i>👤</i>我的</span></div>""" % cells
    html = phone("保温杯 搜索结果", body, css, time="21:17", bat=55)
    return html, [
        Q("count", "这页结果里标了『包邮』的有几个？", ["3个", "3", "三个"], "500ml 不锈钢、300ml 迷你、1L 运动水壶三个。"),
        Q("find", "这页里价格最低的是哪个？", ["便携迷你保温杯", "便携迷你保温杯 300ml 口袋杯", "迷你保温杯"],
          "车载杯写『券后¥45』显得便宜，但迷你杯 ¥39 更低。"),
        Q("read", "车载保温杯不用券是多少钱？", ["¥65", "65元", "65"], "券后 ¥45、划线 ¥65。"),
    ]


# ---------------------------------------------------------------- w019 设置页：日历通知（手机）
@page
def w019():
    def tog(on):
        return '<span class="tg%s"><i></i></span>' % (" on" if on else "")
    css = """
body{background:#f2f2f7}.nav{background:#f2f2f7}
.gh{font-size:13px;color:#6d6d72;padding:22px 20px 6px}
.grp{background:#fff;margin:0 16px;border-radius:10px;overflow:hidden}
.it{display:flex;align-items:center;min-height:48px;padding:0 16px;border-bottom:.5px solid #e2e2e6;font-size:16px;gap:10px}.it:last-child{border:0}
.it .t{flex:1}.it .v{color:#8e8e93;font-size:15px}.it .ar{color:#c7c7cc;font-size:18px}
.tg{width:51px;height:31px;border-radius:16px;background:#e5e5ea;position:relative;flex:none}.tg i{position:absolute;left:2px;top:2px;width:27px;height:27px;border-radius:50%;background:#fff;box-shadow:0 2px 4px rgba(0,0,0,.2)}
.tg.on{background:#34c759}.tg.on i{left:22px}
.ft{font-size:12px;color:#6d6d72;padding:6px 32px 0;line-height:1.6}
"""
    body = """<div class="nav"><span class="bk" style="color:#e0533d">‹</span><span>通知</span><span class="nr"></span></div>
<div class="gh">日程</div><div class="grp">
<div class="it"><span class="t">日程提醒</span>%s</div>
<div class="it"><span class="t">默认提醒时间</span><span class="v">提前 15 分钟</span><span class="ar">›</span></div>
<div class="it"><span class="t">全天日程提醒</span><span class="v">前一天 09:00</span><span class="ar">›</span></div>
<div class="it"><span class="t">生日提醒</span>%s</div>
<div class="it"><span class="t">节假日提醒</span>%s</div></div>
<div class="gh">每日摘要</div><div class="grp">
<div class="it"><span class="t">每日日程摘要</span>%s</div>
<div class="it"><span class="t">推送时间</span><span class="v">07:30</span><span class="ar">›</span></div></div>
<div class="ft">每天早上把当天的日程汇总成一条通知发给你。</div>
<div class="gh">免打扰</div><div class="grp">
<div class="it"><span class="t">定时免打扰</span>%s</div>
<div class="it"><span class="t">时间段</span><span class="v">22:30 – 07:00</span><span class="ar">›</span></div></div>
<div class="ft">免打扰时段内的提醒不响铃、不震动，只在通知中心显示。</div>
<div class="gh">样式</div><div class="grp">
<div class="it"><span class="t">提醒声音</span><span class="v">清脆</span><span class="ar">›</span></div>
<div class="it"><span class="t">应用角标</span>%s</div>
<div class="it"><span class="t">锁屏显示日程详情</span>%s</div>
<div class="it"><span class="t">共享日历更新通知</span>%s</div></div>
<div class="ft" style="padding-bottom:40px">青柚日历 v6.4.2</div>""" % (tog(1), tog(0), tog(1), tog(1), tog(1), tog(1), tog(0), tog(0))
    html = phone("通知设置 - 青柚日历", body, css, sb_bg="#f2f2f7")
    return html, [
        Q("infer", "我晚上 11 点有个日程，到提醒的时候手机会响铃吗？", ["不会", "不会响", "不响"],
          "提醒在 22:45 或 23:00，落在免打扰 22:30–07:00 里；小字写明免打扰时不响铃。"),
        Q("count", "这页里关着的开关有几个？", ["3个", "3", "三个"],
          "生日提醒、锁屏显示日程详情、共享日历更新通知三个灰色；开着的有 5 个，要看清开关颜色。"),
    ]


# ---------------------------------------------------------------- w020 设置页：网盘账号（桌面）
@page
def w020():
    css = """
body{background:#f6f7fb}.hd{background:#fff;height:58px;display:flex;align-items:center;padding:0 28px;gap:12px;border-bottom:1px solid #eceef3}
.hd .lg{width:30px;height:30px;border-radius:8px;background:linear-gradient(135deg,#5b8def,#7f5bef)}.hd b{font-size:18px}.hd .sp{flex:1}.hd .av{width:32px;height:32px;border-radius:50%;background:#ffd7a8;display:grid;place-items:center}
.lay{display:flex}.sd{width:220px;background:#fff;min-height:1100px;padding:18px 0;border-right:1px solid #eceef3}
.sd a{display:block;padding:10px 28px;font-size:14px;color:#555}.sd .on{background:#eef3ff;color:#3b6fe0;border-right:3px solid #3b6fe0}
.mc{flex:1;padding:26px 40px}.mc h1{font-size:22px;margin-bottom:18px}
.card{background:#fff;border-radius:10px;padding:6px 26px;margin-bottom:18px;max-width:900px}
.card h2{font-size:15px;padding:16px 0 8px}
.row{display:flex;align-items:center;padding:14px 0;border-top:1px solid #f1f2f6;font-size:14px}
.row .k{width:160px;color:#888}.row .v{flex:1}.row .a{color:#3b6fe0;font-size:13px}
.warn{color:#e5832a}.bar{height:8px;border-radius:4px;background:#eceef3;width:360px;margin-top:6px;overflow:hidden}.bar i{display:block;height:100%;background:#f0883e;width:93%}
table{width:100%;border-collapse:collapse;font-size:14px;margin-bottom:12px}td,th{padding:12px 0;border-top:1px solid #f1f2f6;text-align:left}th{color:#888;font-weight:400;font-size:13px}
.cur{background:#e7f6ee;color:#1f8a52;font-size:12px;padding:1px 6px;border-radius:3px;margin-left:6px}
"""
    body = """<div class="hd"><span class="lg"></span><b>云笺网盘</b><span class="sp"></span><span class="small muted">帮助　消息</span><span class="av">🙂</span></div>
<div class="lay"><div class="sd"><a>📁 我的文件</a><a>🕘 最近</a><a>👥 共享</a><a>🗑 回收站</a><a class="on">⚙️ 账号设置</a><a>💎 会员中心</a></div>
<div class="mc"><h1>账号设置</h1>
<div class="card"><h2>基本信息</h2>
<div class="row"><span class="k">用户名</span><span class="v">晨间散步的人</span><span class="a">修改</span></div>
<div class="row"><span class="k">账号 ID</span><span class="v">YJ-20871466</span></div>
<div class="row"><span class="k">绑定手机</span><span class="v">138****0214</span><span class="a">更换</span></div>
<div class="row"><span class="k">绑定邮箱</span><span class="v">c***@yunjian.example</span><span class="a">更换</span></div></div>
<div class="card"><h2>会员与空间</h2>
<div class="row"><span class="k">会员</span><span class="v">黄金会员　有效期至 2027-03-15</span><span class="a">续费</span></div>
<div class="row"><span class="k">自动续费</span><span class="v">已开启 · 每月 ¥15 · 下次扣款 2026-12-15</span><span class="a">管理</span></div>
<div class="row"><span class="k">存储空间</span><span class="v">已用 186.4 GB / 共 200 GB <span class="warn">（空间快满了）</span><div class="bar"><i></i></div></span><span class="a">扩容</span></div></div>
<div class="card"><h2>安全</h2>
<div class="row"><span class="k">登录密码</span><span class="v">上次修改 2025-08-02</span><span class="a">修改</span></div>
<div class="row"><span class="k">两步验证</span><span class="v warn">未开启</span><span class="a">开启</span></div>
<h2 style="padding-top:18px">登录设备</h2><table><tr><th>设备</th><th>地点</th><th>最近登录</th><th></th></tr>
<tr><td>笔记本电脑 · 网页版<span class="cur">当前设备</span></td><td>杭州</td><td>2026-11-24 10:12</td><td class="a"></td></tr>
<tr><td>安卓手机 · 云笺 App</td><td>杭州</td><td>2026-11-23 22:40</td><td class="a">下线</td></tr>
<tr><td>台式电脑 · 客户端</td><td>成都</td><td>2026-11-20 09:05</td><td class="a">下线</td></tr>
<tr><td>平板 · 云笺 App</td><td>杭州</td><td>2026-10-02 19:18</td><td class="a">下线</td></tr></table></div></div></div>"""
    html = browser("账号设置 - 云笺网盘", "pan.yunjian.example/settings/account", body, css, fav="#5b8def")
    return html, [
        Q("infer", "网盘还剩多少空间？", ["13.6 GB", "13.6GB", "13.6G", "13.6"], "200 − 186.4 = 13.6 GB；页面只写已用和总量。"),
        Q("find", "在成都登录过的是哪台设备？", ["台式电脑", "台式电脑 · 客户端", "台式电脑客户端"], "四台设备里只有台式电脑在成都，其余都是杭州。"),
    ]


# ---------------------------------------------------------------- w021 设置页：会员套餐（桌面）
@page
def w021():
    plans = [
        ("连续包月", "¥15", "/月", "首月 ¥6，之后每月 ¥15，可随时取消", "", True),
        ("月卡", "¥18", "/月", "一次性购买 1 个月，到期不续费", "", False),
        ("季卡", "¥48", "/3个月", "一次性购买 3 个月", "", False),
        ("年卡", "¥168", "/年", "一次性购买 12 个月", "¥216", False),
        ("家庭年卡", "¥258", "/年", "主账号 + 最多 4 位家人，共 5 人使用", "", False),
    ]
    cards = ""
    for n, p, u, d, op, hot in plans:
        cards += ('<div class="pl%s">%s<h3>%s</h3><div class="p"><b>%s</b><span>%s</span></div>%s<p>%s</p><a>立即开通</a></div>'
                  % (" hot" if hot else "", '<i>推荐</i>' if hot else "", n, p, u, '<s>%s</s>' % op if op else '<s style="visibility:hidden">-</s>', d))
    css = """
body{background:#121218;color:#eee}.hd{height:60px;display:flex;align-items:center;padding:0 40px;gap:36px;border-bottom:1px solid #26262e}
.lg{font-size:20px;font-weight:800;color:#ff5d7a}.hd nav{display:flex;gap:26px;font-size:14px;color:#aaa;flex:1}.hd .u{font-size:13px;color:#aaa}
.wrap{width:1180px;margin:0 auto}.ttl{text-align:center;padding:40px 0 10px}.ttl h1{font-size:32px}.ttl p{color:#999;margin-top:6px}
.cur{background:#1d1d26;border-radius:10px;padding:14px 22px;margin:20px 0;display:flex;gap:20px;font-size:14px;color:#bbb}.cur b{color:#fff}
.pls{display:flex;gap:16px}.pl{flex:1;background:#1d1d26;border:1px solid #2c2c38;border-radius:14px;padding:24px 18px;text-align:center;position:relative}
.pl.hot{border-color:#ff5d7a;background:linear-gradient(180deg,#2a1820,#1d1d26)}.pl i{position:absolute;top:-11px;left:50%;transform:translateX(-50%);background:#ff5d7a;color:#fff;font-style:normal;font-size:12px;padding:1px 12px;border-radius:10px}
.pl h3{font-size:17px;color:#ddd}.pl .p{margin-top:14px}.pl .p b{font-size:36px;color:#fff}.pl .p span{color:#999;font-size:13px}
.pl s{display:block;color:#777;font-size:13px;height:20px}.pl p{font-size:12px;color:#999;height:40px;margin-top:6px}
.pl a{display:block;margin-top:14px;background:#ff5d7a;color:#fff;border-radius:20px;padding:8px 0;font-size:14px}
.rt{margin:40px 0}.rt h2{font-size:18px;margin-bottom:14px}.rt table{width:100%;border-collapse:collapse;font-size:14px}
.rt td,.rt th{border-bottom:1px solid #26262e;padding:12px 16px;text-align:center}.rt th{color:#999;font-weight:400}.rt td:first-child{text-align:left;color:#ccc}
.fine{font-size:12px;color:#777;line-height:1.9;margin-bottom:50px}
"""
    body = """<div class="hd"><span class="lg">回声音乐</span><nav><a>发现</a><a>歌单</a><a>排行榜</a><a>电台</a><a>我的音乐</a></nav><span class="u">用户 eko_2231　|　设置</span></div>
<div class="wrap"><div class="ttl"><h1>开通回声会员</h1><p>无损音质 · 海量曲库 · 免广告</p></div>
<div class="cur">当前状态：<b>未开通会员</b><span>上次会员到期：2026-08-31</span></div>
<div class="pls">%s</div>
<div class="rt"><h2>会员权益</h2><table><tr><th>权益</th><th>普通用户</th><th>会员</th><th>家庭年卡</th></tr>
<tr><td>无损音质</td><td>—</td><td>✓</td><td>✓</td></tr><tr><td>免广告</td><td>—</td><td>✓</td><td>✓</td></tr>
<tr><td>离线下载</td><td>每月 30 首</td><td>不限</td><td>不限</td></tr><tr><td>同时登录设备</td><td>1 台</td><td>3 台</td><td>每人 3 台</td></tr></table></div>
<p class="fine">1. 连续包月到期前 1 天自动扣费，可在「设置 → 会员 → 自动续费」随时取消。<br>2. 首月 ¥6 优惠每个账号限享一次。<br>3. 家庭年卡由主账号购买后邀请家人加入，家人须为不同账号。<br>4. 虚拟商品开通后不支持退款。</p></div>""" % cards
    html = browser("会员中心 - 回声音乐", "music.huisheng.example/vip", body, css, fav="#ff5d7a")
    return html, [
        Q("compare", "季卡和连续包月，按每个月算哪个更便宜？", ["连续包月"],
          "季卡 48/3=16 元/月，连续包月 15 元/月（首月 6 元更便宜）；看总价 48 容易选错。"),
        Q("infer", "家庭年卡按 5 个人平摊，每人一年多少钱？", ["¥51.6", "51.6元", "51.6"], "258 ÷ 5 = 51.6；人数在小字『共 5 人使用』。"),
        Q("none", "学生开会员多少钱？", ["页面上没有"], "页面没有学生价，模型容易按常见做法编一个。"),
    ]


# ---------------------------------------------------------------- w022 群公告：家长群（手机）
@page
def w022():
    css = """
body{background:#ededed}.nav{background:#ededed;border-bottom:.5px solid #d8d8d8}
.chat{padding:10px 12px 20px}.tm{text-align:center;font-size:12px;color:#999;margin:10px 0}
.m{display:flex;gap:9px;margin:12px 0;align-items:flex-start}.m .a{width:40px;height:40px;border-radius:5px;flex:none;display:grid;place-items:center;font-size:20px}
.m .nm{font-size:12px;color:#888;margin-bottom:3px}.m .bb{background:#fff;border-radius:6px;padding:9px 11px;font-size:15px;line-height:1.55;max-width:270px}
.ann{background:#fff;border-radius:6px;max-width:290px;overflow:hidden}.ann .h{display:flex;align-items:center;gap:6px;padding:10px 12px 6px;font-size:13px;color:#2f7d4f;font-weight:600}
.ann .b{padding:2px 12px 10px;font-size:15px;line-height:1.65}.ann .f{border-top:.5px solid #eee;font-size:12px;color:#999;padding:6px 12px}
.inp{display:flex;align-items:center;gap:8px;background:#f7f7f7;border-top:.5px solid #ddd;padding:8px 10px 30px}
.inp span{font-size:24px}.inp .box{flex:1;background:#fff;height:38px;border-radius:5px}
"""
    body = """<div class="nav"><span class="bk">‹</span><span>三年级2班家长群(46)</span><span class="nr">···</span></div>
<div class="chat"><div class="tm">昨天 20:15</div>
<div class="m"><span class="a" style="background:#c8e0f4">👩‍🏫</span><div><div class="nm">周老师（班主任）</div><div class="ann"><div class="h">📢 群公告</div>
<div class="b">各位家长好：<br>本周五（11月27日）下午 2:30 召开家长会，地点：教学楼 3 楼 302 教室。请带上孩子的成长手册。<br>当天孩子 2:00 放学，请家长接回；参加家长会的家长，孩子可在 301 教室等候。<br>不方便到场的家长，请在家长会前一天中午 12 点前私信周老师。<br>另：12 月 1 日起执行冬季作息，早上 8:00 前到校。</div>
<div class="f">@所有人 · 46 人已读</div></div></div></div>
<div class="m"><span class="a" style="background:#f8d9c6">🐱</span><div><div class="nm">乐乐妈妈</div><div class="bb">收到</div></div></div>
<div class="m"><span class="a" style="background:#d6ecd2">🌳</span><div><div class="nm">小宇爸爸</div><div class="bb">请问是 3 楼 305 吗？上次好像在 305</div></div></div>
<div class="m"><span class="a" style="background:#c8e0f4">👩‍🏫</span><div><div class="nm">周老师（班主任）</div><div class="bb">是 302，305 是美术教室，上次是因为 302 在装投影。</div></div></div>
<div class="tm">10:02</div>
<div class="m"><span class="a" style="background:#f5e3a8">🌻</span><div><div class="nm">豆豆妈妈</div><div class="bb">收到，谢谢周老师🌹</div></div></div>
<div class="m"><span class="a" style="background:#e3d4f2">🎈</span><div><div class="nm">朵朵奶奶</div><div class="bb">我来参加，孩子爸妈出差</div></div></div></div>
<div class="inp"><span>🔈</span><span class="box"></span><span>😊</span><span>⊕</span></div>"""
    html = phone("三年级2班家长群", body, css, sb_bg="#ededed", bat=66)
    return html, [
        Q("read", "家长会在哪个教室开？", ["302", "302教室", "302室", "3楼302", "3楼302教室"],
          "公告写 302，家长追问 305，老师更正 305 是美术教室；301 是孩子等候教室。"),
        Q("infer", "我去不了家长会，最晚什么时候要跟周老师说？", ["11月26日中午12点", "11月26日12点", "11月26日 12:00", "11月26日中午", "周四中午12点", "后天中午12点", "11月26号中午12点", "11月26号12点", "周四12:00"],
          "『家长会前一天中午 12 点前』，家长会 11月27日周五 → 11月26日（周四）中午 12 点。"),
        Q("none", "家长会大概开到几点结束？", ["页面上没有"], "公告只有开始时间 2:30 和孩子放学时间，没有结束时间。"),
    ]


# ---------------------------------------------------------------- w023 群公告：徒步群接龙（手机）
@page
def w023():
    css = """
body{background:#f1f1f1}.nav{background:#fff;border-bottom:.5px solid #ddd}
.pin{background:#fff8e5;margin:8px;border-radius:8px;padding:10px 12px;font-size:13px;color:#7a5a00;line-height:1.6}
.pin b{color:#c27c00}
.chat{padding:0 12px 16px}.tm{text-align:center;font-size:12px;color:#999;margin:12px 0}
.m{display:flex;gap:9px;margin:12px 0;align-items:flex-start}.m.me{flex-direction:row-reverse}
.a{width:38px;height:38px;border-radius:50%;flex:none;display:grid;place-items:center;font-size:18px}
.nm{font-size:12px;color:#999;margin-bottom:3px}.bb{background:#fff;border-radius:10px;padding:9px 12px;font-size:15px;line-height:1.6;max-width:275px}
.me .bb{background:#c9f0c1}
.jl{background:#fff;border-radius:10px;max-width:285px;overflow:hidden}.jl .h{background:#3aa26b;color:#fff;font-size:13px;padding:7px 12px}
.jl .b{padding:8px 12px;font-size:15px;line-height:1.75}.jl .f{border-top:.5px solid #eee;color:#3aa26b;text-align:center;padding:7px;font-size:13px}
"""
    body = """<div class="nav"><span class="bk">‹</span><span>山野徒步俱乐部(213)</span><span class="nr">···</span></div>
<div class="pin">📌 <b>群公告</b>：12月5日（周六）青峰岭环线 · 15 km · 累计爬升 800 m · 强度 ★★★<br>
集合：7:00 杭州 · 云溪体育馆北门，7:15 准时发车，过时不候<br>
费用：AA ¥85/人（含往返大巴、户外保险）<br>
报名：12月2日（周三）20:00 前接龙并交费，截止后不再加人<br>
装备：登山鞋、1.5L 水、午餐、头灯、雨衣　如遇大雨活动取消，费用全退</div>
<div class="chat"><div class="tm">11月23日 21:40</div>
<div class="m"><span class="a" style="background:#cfe8d8">⛰️</span><div><div class="nm">领队 阿峰</div><div class="bb">周六这条线秋景很好，新人也可以来，路不难但长，体力要够～</div></div></div>
<div class="tm">今天 09:12</div>
<div class="m"><span class="a" style="background:#f6d6d6">🍓</span><div><div class="nm">七七</div><div class="jl"><div class="h">#接龙　12月5日 青峰岭环线</div>
<div class="b">1. 阿峰<br>2. 小雨 +1<br>3. Momo<br>4. 老陈<br>5. 大鹏<br>6. 晴天<br>7. 七七 +1</div><div class="f">参与接龙</div></div></div></div>
<div class="m"><span class="a" style="background:#dbe4f7">🐳</span><div><div class="nm">鲸鱼</div><div class="bb">我先不接了，等周四看看天气预报再说</div></div></div>
<div class="m"><span class="a" style="background:#f3e6c4">🐶</span><div><div class="nm">老陈</div><div class="bb">+1 是带朋友的意思吧？费用一样吗</div></div></div>
<div class="m"><span class="a" style="background:#cfe8d8">⛰️</span><div><div class="nm">领队 阿峰</div><div class="bb">对，+1 就是多带一个人，费用一样 85，交两份</div></div></div></div>"""
    html = phone("山野徒步俱乐部", body, css, time="10:24")
    return html, [
        Q("count", "接龙里现在一共报了几个人（带的朋友也算）？", ["9人", "9", "9个人", "九个"],
          "7 行接龙，其中两行 +1，共 9 人；领队在聊天里解释了 +1；『鲸鱼』说先不接，不算。"),
        Q("infer", "我 12 月 3 日才想报名，还来得及吗？", ["来不及", "不行", "不能", "来不及了"],
          "报名截止 12月2日（周三）20:00，截止后不再加人；3 日已过。"),
    ]


# ---------------------------------------------------------------- w024 群公告：办公聊天客户端（桌面窗口）
@page
def w024():
    duty = [("11月30日", "周一", "林安"), ("12月1日", "周二", "赵敏"), ("12月2日", "周三", "林安"), ("12月3日", "周四", "孙航"), ("12月4日", "周五", "赵敏")]
    rows = "".join('<tr><td>%s</td><td>%s</td><td>%s</td></tr>' % r for r in duty)
    css = """
body{width:1440px;height:900px;background:linear-gradient(135deg,#7a8fb0,#c4a6c9);padding:30px 40px;overflow:hidden}
.win{width:1360px;height:840px;background:#fff;border-radius:12px;box-shadow:0 20px 60px rgba(0,0,0,.35);display:flex;overflow:hidden}
.rail{width:70px;background:#2b2d3a;padding-top:40px;display:flex;flex-direction:column;align-items:center;gap:20px;color:#999;font-size:20px;position:relative}
.lights{position:absolute;top:14px;left:14px;display:flex;gap:7px}.lights i{width:12px;height:12px;border-radius:50%;display:block}
.rail .me{width:38px;height:38px;border-radius:8px;background:#f0b46c;color:#fff;display:grid;place-items:center;font-size:15px}
.lst{width:280px;background:#f5f6f8;border-right:1px solid #e5e6ea}.lst .s{margin:46px 14px 10px;background:#e8e9ed;border-radius:6px;padding:6px 10px;font-size:13px;color:#999}
.cv{display:flex;gap:10px;padding:12px 14px;font-size:14px}.cv.on{background:#e3e9f6}.cv .a{width:40px;height:40px;border-radius:8px;flex:none;display:grid;place-items:center;color:#fff;font-size:14px}
.cv>div{flex:1;min-width:0}.cv p{font-size:12px;color:#999;width:150px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.cv .r{font-size:11px;color:#aaa;white-space:nowrap;flex:none}
.main{flex:1;display:flex;flex-direction:column}.top{height:56px;border-bottom:1px solid #eee;display:flex;align-items:center;padding:0 22px;font-size:16px;font-weight:600;gap:8px}
.top small{font-weight:400;color:#999;font-size:13px}
.pin{margin:14px 22px 0;border:1px solid #f0e2b8;background:#fffaf0;border-radius:8px;padding:12px 16px;font-size:14px}
.pin h4{font-size:14px;color:#a86d00;margin-bottom:6px}.pin table{border-collapse:collapse;margin:6px 0;font-size:14px}
.pin td,.pin th{border:1px solid #eadfc4;padding:5px 18px;text-align:center}.pin th{background:#fbf0d6;font-weight:500}
.pin p{color:#666;font-size:13px}
.msgs{flex:1;padding:6px 22px}.m{display:flex;gap:10px;margin:16px 0}.m .a{width:36px;height:36px;border-radius:8px;flex:none;display:grid;place-items:center;color:#fff;font-size:13px}
.m .n{font-size:12px;color:#999}.m .b{font-size:14px;margin-top:2px;background:#f3f4f7;border-radius:6px;padding:8px 12px;display:inline-block}
.ed{height:120px;border-top:1px solid #eee;padding:12px 22px;color:#bbb;font-size:14px}
"""
    body = """<div class="win"><div class="rail"><div class="lights"><i style="background:#ff5f57"></i><i style="background:#febc2e"></i><i style="background:#28c840"></i></div>
<span class="me">晓</span><span>💬</span><span>📅</span><span>📄</span><span>✅</span><span>👥</span></div>
<div class="lst"><div class="s">🔍 搜索</div>
<div class="cv on"><span class="a" style="background:#4b7bec">产品</span><div><b>产品部</b><p>李主管：值班表已更新，大家看一下</p></div><span class="r">10:02</span></div>
<div class="cv"><span class="a" style="background:#20bf6b">设计</span><div><b>设计评审</b><p>宋可：新版首页稿子发群里了</p></div><span class="r">09:47</span></div>
<div class="cv"><span class="a" style="background:#fa8231">行政</span><div><b>行政通知</b><p>年会节目报名截止 12 月 5 日</p></div><span class="r">昨天</span></div>
<div class="cv"><span class="a" style="background:#a55eea">赵</span><div><b>赵敏</b><p>好的，那我周二来</p></div><span class="r">昨天</span></div>
<div class="cv"><span class="a" style="background:#778ca3">孙</span><div><b>孙航</b><p>[文件] 需求清单 v3.docx</p></div><span class="r">周日</span></div></div>
<div class="main"><div class="top">产品部 <small>（12 人）</small></div>
<div class="pin"><h4>📌 群公告 · 下周值班表（11月30日–12月4日）</h4><table><tr><th>日期</th><th>星期</th><th>值班人</th></tr>%s</table>
<p>值班时间 9:00–21:00，负责线上反馈和紧急问题。需要换班的请提前一天在群里说明并 @李主管。</p></div>
<div class="msgs"><div class="m"><span class="a" style="background:#4b7bec">李</span><div><div class="n">李主管　10:02</div><div class="b">值班表已更新，大家看一下，有问题今天内提。</div></div></div>
<div class="m"><span class="a" style="background:#a55eea">赵</span><div><div class="n">赵敏　10:05</div><div class="b">收到 👌</div></div></div>
<div class="m"><span class="a" style="background:#26de81">林</span><div><div class="n">林安　10:11</div><div class="b">收到，下周两天没问题。</div></div></div></div>
<div class="ed">发送给 产品部</div></div></div>""" % rows
    html = ('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="shot" content="desktop"><meta name="shot-full" content="no">'
            '<title>产品部 - 协同</title><style>%s%s</style></head><body>%s</body></html>' % (BASE, css, body))
    return html, [
        Q("find", "12月3日谁值班？", ["孙航"], "表里第 4 行；左侧会话列表里也有赵敏、孙航，容易串。"),
        Q("count", "公告里那一周，林安要值几天班？", ["2天", "2", "两天"], "11月30日、12月2日两天；林安自己在聊天里也说了『下周两天』。"),
    ]


# ---------------------------------------------------------------- w025 场馆：游泳馆（手机）
@page
def w025():
    css = """
body{background:#eef6fa}.nav{background:#fff}
.kv{height:180px;background:linear-gradient(180deg,#5cc6e8,#1b8bbd);color:#fff;padding:24px 20px;position:relative}
.kv h1{font-size:26px}.kv p{opacity:.9;font-size:13px;margin-top:4px}.kv .sc{position:absolute;right:18px;top:24px;background:rgba(255,255,255,.25);border-radius:14px;padding:2px 10px;font-size:13px}
.kv .wave{position:absolute;bottom:14px;left:20px;font-size:13px}
.card{background:#fff;margin:10px 12px;border-radius:12px;padding:14px 16px}.card h3{font-size:16px;margin-bottom:8px}
.oh{font-size:14px;line-height:2}.oh b{display:inline-block;width:90px;font-weight:400;color:#888}
.alert{background:#fff4e5;color:#b26a00;font-size:12px;border-radius:6px;padding:6px 10px;margin-top:6px}
.pt{display:flex;justify-content:space-between;align-items:center;padding:10px 0;border-bottom:1px solid #f2f2f2;font-size:14px}.pt:last-child{border:0}
.pt small{display:block;color:#999;font-size:12px}.pt b{color:#1b8bbd;font-size:17px}
.rule{font-size:13px;color:#555;line-height:1.9}
.btn{margin:14px 12px 30px;background:#1b8bbd;color:#fff;text-align:center;border-radius:22px;padding:12px;font-size:16px}
"""
    body = """<div class="nav"><span class="bk">‹</span><span>场馆详情</span><span class="nr">⇪</span></div>
<div class="kv"><h1>清波游泳馆</h1><p>杭州 · 清波体育中心 B 座 1 楼</p><span class="sc">4.7 分</span><span class="wave">🏊 室内恒温 28℃ · 50 米标准池 + 儿童池</span></div>
<div class="card"><h3>营业时间</h3><div class="oh"><b>周二至周日</b>6:30 – 21:30<br><b>周一</b>14:00 – 21:30（上午设备保养）<br><b>每日清场</b>12:00 – 13:00 换水消毒</div>
<div class="alert">停止售票：闭馆前 1 小时</div></div>
<div class="card"><h3>价目表</h3>
<div class="pt"><span>早场单次<small>6:30–9:00 入场</small></span><b>¥35</b></div>
<div class="pt"><span>成人单次<small>限时 2 小时</small></span><b>¥45</b></div>
<div class="pt"><span>儿童单次<small>身高 1.4m 以下</small></span><b>¥30</b></div>
<div class="pt"><span>十次卡<small>有效期 6 个月，本人使用</small></span><b>¥380</b></div>
<div class="pt"><span>月卡<small>30 天内不限次</small></span><b>¥398</b></div></div>
<div class="card"><h3>入场须知</h3><p class="rule">· 必须佩戴泳帽，馆内有售 ¥15<br>· 1.4m 以下儿童须由成人陪同下水<br>· 深水区（1.8m）需出示深水证<br>· 饮酒后、患有传染性疾病者请勿入场</p></div>
<div class="btn">购票入场</div>"""
    html = phone("清波游泳馆", body, css, sb_bg="#fff")
    return html, [
        Q("infer", "下周一早上 8 点能去游泳吗？", ["不能", "不行", "不可以", "不开门"],
          "周一 14:00 才开；早场 6:30–9:00 只适用周二至周日。"),
        Q("compare", "十次卡平均下来每次比成人单次便宜多少？", ["¥7", "7元", "7", "便宜7元"],
          "380÷10=38，45−38=7；拿早场 35 比会错。"),
    ]


# ---------------------------------------------------------------- w026 场馆：自然博物馆（桌面）
@page
def w026():
    css = """
body{background:#fbfaf7}.hd{height:72px;display:flex;align-items:center;padding:0 60px;gap:16px;background:#fff;border-bottom:1px solid #ece8df}
.hd .lg{width:40px;height:40px;border-radius:50%;background:#3d6b4f;color:#fff;display:grid;place-items:center;font-size:20px}
.hd b{font-size:20px;color:#2d4c39}.hd nav{display:flex;gap:30px;margin-left:50px;font-size:15px;color:#555}.hd nav .on{color:#3d6b4f;font-weight:600}
.hd .bk{margin-left:auto;background:#3d6b4f;color:#fff;padding:8px 22px;border-radius:20px;font-size:14px}
.hero{height:260px;background:linear-gradient(110deg,#2d4c39 0%,#5f8b6b 60%,#c9b98f 100%);color:#fff;padding:60px 120px}
.hero h1{font-size:40px}.hero p{font-size:17px;margin-top:10px;opacity:.9}
.wrap{width:1200px;margin:0 auto;padding:36px 0 50px;display:grid;grid-template-columns:1fr 1fr;gap:24px}
.bx{background:#fff;border:1px solid #ece8df;border-radius:10px;padding:22px 26px}.bx h2{font-size:18px;margin-bottom:12px;color:#2d4c39}
.bx p,.bx li{font-size:15px;line-height:1.9;color:#444}.bx li{list-style:none}
table{width:100%;border-collapse:collapse;font-size:15px}td{padding:10px 0;border-bottom:1px dashed #e6e1d6}td:last-child{text-align:right;color:#a5522b;font-weight:600}
.sm{font-size:13px;color:#888;margin-top:8px}
"""
    body = """<div class="hd"><span class="lg">🦕</span><b>青澜自然博物馆</b><nav><a class="on">参观指南</a><a>展览</a><a>教育活动</a><a>文创</a><a>关于</a></nav><span class="bk">预约参观</span></div>
<div class="hero"><h1>参观指南</h1><p>杭州 · 青澜自然博物馆　免费开放，实名预约</p></div>
<div class="wrap"><div class="bx"><h2>开放时间</h2><p>周二至周日 9:00–17:00<br>16:00 停止入馆<br>周一闭馆（法定节假日除外）</p><p class="sm">每日限 6000 人，可提前 7 天预约；当天余票可在入口扫码领取。</p></div>
<div class="bx"><h2>门票与服务</h2><table><tr><td>常设展厅</td><td>免费（需预约）</td></tr><tr><td>特展「恐龙蛋化石」</td><td>¥30</td></tr>
<tr><td>人工讲解（30 人以内一场）</td><td>¥100/场</td></tr><tr><td>语音导览器租用</td><td>¥20/台</td></tr><tr><td>4D 影院（每场 15 分钟）</td><td>¥25</td></tr></table>
<p class="sm">1.2 米以下儿童 4D 影院免费，须成人陪同。语音导览器租用需押身份证或 ¥200 押金。</p></div>
<div class="bx"><h2>馆内设施</h2><ul><li>🧳 一楼寄存柜（免费）</li><li>🍼 二楼母婴室</li><li>♿ 轮椅、婴儿车借用（服务台）</li><li>🛍 一楼文创商店</li></ul></div>
<div class="bx"><h2>交通与停车</h2><p>园区地下停车场，小型车 ¥5/小时，每日最高 ¥40。<br>周末车位紧张，建议乘坐公共交通。</p></div></div>"""
    html = browser("参观指南 - 青澜自然博物馆", "museum.qinglan.example/visit", body, css, fav="#3d6b4f")
    return html, [
        Q("read", "语音导览器租一台多少钱？", ["¥20", "20元", "20"], "表里 ¥30、¥100、¥20、¥25 挨着，下面还有押金 ¥200。"),
        Q("infer", "这周六下午 4 点 20 到博物馆，还能进去吗？", ["不能", "进不去", "不行", "不可以"], "17:00 闭馆但 16:00 停止入馆。"),
    ]


# ---------------------------------------------------------------- w027 场馆：健身房价目（手机）
@page
def w027():
    css = """
body{background:#111;color:#eee}.nav{background:#111;color:#fff}
.hd{padding:10px 20px 18px}.hd h1{font-size:24px}.hd p{color:#999;font-size:13px;margin-top:4px}.hd .t{display:flex;gap:8px;margin-top:10px}
.hd .t span{font-size:11px;border:1px solid #444;border-radius:3px;padding:1px 6px;color:#bbb}
.sec{background:#1c1c1e;margin:10px 12px;border-radius:12px;padding:14px 16px}.sec h3{font-size:15px;color:#d9ff3f;margin-bottom:6px}
.it{display:flex;justify-content:space-between;align-items:center;padding:11px 0;border-bottom:1px solid #2b2b2e;font-size:15px}.it:last-child{border:0}
.it small{display:block;color:#888;font-size:12px}.it b{font-size:18px;color:#fff}.it s{color:#666;font-size:12px;margin-right:6px}
.hot{background:#d9ff3f;color:#111;font-size:10px;border-radius:3px;padding:0 4px;margin-left:6px;vertical-align:2px}
.oh{font-size:14px;line-height:2;color:#ccc}
.fine{font-size:12px;color:#888;line-height:1.8}
.btn{margin:14px 12px 30px;background:#d9ff3f;color:#111;text-align:center;border-radius:22px;padding:12px;font-size:16px;font-weight:700}
"""
    body = """<div class="nav"><span class="bk">‹</span><span></span><span class="nr">⋯</span></div>
<div class="hd"><h1>铁匠健身 · 云溪店</h1><p>杭州 · 云溪广场 2 楼　距你 1.4km</p><div class="t"><span>24 台跑步机</span><span>自由力量区</span><span>淋浴</span><span>团课</span></div></div>
<div class="sec"><h3>营业时间</h3><p class="oh">平日 7:00 – 23:00<br>法定节假日 9:00 – 21:00</p></div>
<div class="sec"><h3>会籍价目</h3>
<div class="it"><span>次卡<small>单次入场，当天有效</small></span><b>¥68</b></div>
<div class="it"><span>月卡<small>30 天</small></span><b>¥399</b></div>
<div class="it"><span>季卡<small>90 天</small></span><b>¥999</b></div>
<div class="it"><span>年卡<span class="hot">赠 4 节私教</span><small>365 天，可暂停 1 次（最长 30 天）</small></span><span><s>¥3280</s><b>¥2680</b></span></div></div>
<div class="sec"><h3>私教课</h3>
<div class="it"><span>单节私教<small>60 分钟，一对一</small></span><b>¥300</b></div>
<div class="it"><span>10 节私教包<small>有效期 4 个月</small></span><b>¥2600</b></div>
<div class="it"><span>团课<small>会员免费，需提前 1 天预约</small></span><b>免费</b></div></div>
<div class="sec"><p class="fine">* 会籍卡不退不换，可转让 1 次（手续费 ¥200）。<br>* 首次到店可免费体验 1 次，需本人身份证。<br>* 价格有效期至 2026 年 12 月 31 日。</p></div>
<div class="btn">预约到店体验</div>"""
    html = phone("铁匠健身 云溪店", body, css, sb_bg="#111", sb_fg="#fff")
    return html, [
        Q("compare", "买一张季卡比连着买 3 个月的月卡省多少钱？", ["¥198", "198元", "198"], "3×399=1197，减 999 = 198。"),
        Q("infer", "私教买 10 节的包，算下来一节多少钱？", ["¥260", "260元", "260"], "2600÷10=260；单节 ¥300 是干扰。"),
    ]


# ---------------------------------------------------------------- w028 帮助中心：退货规则（桌面）
@page
def w028():
    css = """
body{background:#f5f6f8}.hd{background:#fff;border-bottom:1px solid #eaeaea}.wrap{width:1180px;margin:0 auto}
.hd .wrap{display:flex;align-items:center;height:62px;gap:16px}.lg{font-size:21px;font-weight:800;color:#e85d2a}.hd .t{font-size:16px;color:#666;padding-left:16px;border-left:1px solid #ddd}
.hd .s{margin-left:auto;width:320px;border:1px solid #ddd;border-radius:18px;padding:6px 14px;font-size:13px;color:#aaa}
.lay{display:flex;gap:20px;margin:20px auto 40px}.sd{width:230px;background:#fff;border-radius:6px;padding:12px 0;align-self:flex-start}
.sd h4{font-size:14px;padding:10px 20px 4px}.sd a{display:block;padding:7px 30px;font-size:13px;color:#666}.sd .on{color:#e85d2a;background:#fff4ef;font-weight:600}
.doc{flex:1;background:#fff;border-radius:6px;padding:30px 40px}.doc h1{font-size:24px}.doc .m{color:#999;font-size:13px;margin:8px 0 22px}
.doc h2{font-size:17px;margin:24px 0 8px;padding-left:10px;border-left:3px solid #e85d2a}
.doc p,.doc li{font-size:15px;line-height:1.95;color:#444}.doc ul{padding-left:22px}
table{border-collapse:collapse;width:100%;font-size:14px;margin:6px 0}th,td{border:1px solid #eee;padding:10px 14px;text-align:left}th{background:#fafafa;font-weight:500}
.tip{background:#fff8ec;border:1px solid #f6dfb3;border-radius:6px;padding:10px 14px;font-size:13px;color:#8a5a00;margin-top:10px}
.fb{margin-top:30px;padding-top:16px;border-top:1px solid #f0f0f0;font-size:13px;color:#888}.fb span{border:1px solid #ddd;border-radius:14px;padding:3px 14px;margin-left:10px}
"""
    body = """<div class="hd"><div class="wrap"><span class="lg">青柚优选</span><span class="t">帮助中心</span><span class="s">🔍 搜索问题，如：怎么退货</span></div></div>
<div class="wrap lay"><div class="sd"><h4>售后服务</h4><a class="on">退货与退款规则</a><a>换货规则</a><a>价格保护</a><a>发票问题</a><h4>购物指南</h4><a>如何下单</a><a>优惠券使用</a><a>运费说明</a><h4>账户</h4><a>修改手机号</a><a>注销账户</a></div>
<div class="doc"><h1>退货与退款规则</h1><div class="m">更新时间：2026-10-08　|　适用：青柚优选自营及入驻商家</div>
<h2>一、七天无理由退货</h2><p>支持「7 天无理由退货」的商品，自签收次日零点起 7 天内（含第 7 天）可申请退货。商品需保持完好，不影响二次销售；赠品需一并退回。</p>
<h2>二、不支持无理由退货的商品</h2><ul><li>定制类商品（刻字、尺寸定做等）</li><li>生鲜、鲜花等易腐商品</li><li>已拆封的个人护理用品（如牙刷、内衣）</li><li>虚拟商品（充值卡、会员卡、电子券）</li></ul>
<p>以上商品如有质量问题，仍可申请退换。</p>
<h2>三、退货运费</h2><table><tr><th>情况</th><th>谁承担运费</th></tr><tr><td>商品质量问题、发错货</td><td>商家承担</td></tr><tr><td>无理由退货</td><td>买家承担；已购买运费险的按保单赔付</td></tr></table>
<h2>四、退款多久到账</h2><table><tr><th>原支付方式</th><th>到账时间</th></tr><tr><td>账户余额</td><td>即时到账</td></tr><tr><td>银行卡</td><td>1–5 个工作日</td></tr><tr><td>信用卡分期</td><td>3–15 个工作日，已产生的分期手续费不退</td></tr></table>
<div class="tip">💡 商家收到退货后 48 小时内处理退款；超时未处理，系统将自动退款。</div>
<h2>五、换货</h2><p>商品有质量问题的，签收后 15 天内可申请换货，换货往返运费由商家承担。</p>
<div class="fb">这篇内容对你有帮助吗？<span>👍 有帮助</span><span>👎 没帮助</span></div></div></div>"""
    html = browser("退货与退款规则 - 青柚优选帮助中心", "help.qingyou-mall.example/aftersale/return", body, css, fav="#e85d2a")
    return html, [
        Q("infer", "我 11 月 20 日签收的衣服，最晚哪天申请无理由退货？", ["11月27日", "11月27号", "11-27", "2026-11-27", "27号"],
          "签收次日零点起 7 天、含第 7 天：11月21日起算到 11月27日；从 20 日起算会答 26 日。"),
        Q("read", "退款退回账户余额要多久？", ["即时到账", "即时", "立即到账", "马上到账"],
          "余额即时、银行卡 1–5 个工作日、信用卡分期 3–15 个工作日，三行要分清；商家 48 小时处理是另一回事。"),
        Q("count", "页面列了几类不支持无理由退货的商品？", ["4类", "4", "四类", "4种"], "定制、生鲜鲜花、已拆封个护、虚拟商品，共 4 条。"),
    ]


# ---------------------------------------------------------------- w029 规则页：配送费说明（手机）
@page
def w029():
    css = """
body{background:#f7f7f7}.nav{background:#fff;border-bottom:.5px solid #eee}
.hd{background:linear-gradient(135deg,#3cb371,#7bd389);color:#fff;padding:20px 20px 24px}.hd h1{font-size:22px}.hd p{font-size:13px;opacity:.9;margin-top:4px}
.sec{background:#fff;margin:10px 12px;border-radius:10px;padding:14px 16px}.sec h3{font-size:16px;margin-bottom:8px}
table{width:100%;border-collapse:collapse;font-size:14px}td,th{border-bottom:1px solid #f0f0f0;padding:9px 4px;text-align:left}th{color:#999;font-weight:400;font-size:13px}
td b{color:#3cb371}
.li{font-size:14px;line-height:1.95;color:#444}.li em{font-style:normal;color:#e5532d}
.q{font-size:14px;margin-top:10px}.q b{display:block}.q p{color:#666;font-size:13px;line-height:1.7}
"""
    body = """<div class="nav"><span class="bk">‹</span><span>配送说明</span><span class="nr"></span></div>
<div class="hd"><h1>鲜果集 · 配送说明</h1><p>杭州 · 鲜果集（云溪店）　营业 8:00–23:30</p></div>
<div class="sec"><h3>配送范围与起送</h3><p class="li">配送范围：门店 5 公里以内<br>起送价：商品金额满 ¥20 起送</p></div>
<div class="sec"><h3>配送费</h3><table><tr><th>距离</th><th>配送费</th></tr><tr><td>3 公里以内</td><td><b>¥3</b></td></tr><tr><td>3 – 5 公里</td><td><b>¥6</b></td></tr></table>
<p class="li" style="margin-top:8px">· 商品金额满 <em>¥58</em> 免配送费<br>· 22:00 以后下单，每单另加夜间费 ¥2（满 ¥58 也收）<br>· 雨雪天气每单另加 ¥2</p></div>
<div class="sec"><h3>送达时间</h3><p class="li">下单后约 30–45 分钟送达，高峰期可能延迟。</p></div>
<div class="sec" style="margin-bottom:30px"><h3>常见问题</h3>
<div class="q"><b>水果坏了怎么办？</b><p>签收 24 小时内在订单页上传照片申请，核实后退款或补发。</p></div>
<div class="q"><b>可以开发票吗？</b><p>可以，在订单详情页申请电子发票。</p></div>
<div class="q"><b>优惠券能抵配送费吗？</b><p>不能，优惠券只抵扣商品金额。</p></div></div>"""
    html = phone("配送说明 - 鲜果集", body, css, time="22:41", bat=23)
    return html, [
        Q("infer", "我离店 4 公里，买了 45 块的水果，晚上 10 点半下单（没下雨），配送费多少？", ["¥8", "8元", "8"],
          "3–5 公里 ¥6，45 不到 58 不免，22:00 后加夜间 ¥2，共 8；雨雪加价不适用。"),
        Q("compare", "3 公里以内和 3 到 5 公里，配送费差多少？", ["¥3", "3元", "3"], "¥3 对 ¥6。"),
        Q("none", "下单的时候能指定几点送到吗？", ["页面上没有"], "只写约 30–45 分钟送达，没说能否预约时间。"),
    ]


# ---------------------------------------------------------------- w030 规则页：会员积分（桌面）
@page
def w030():
    css = """
body{background:#f3f1fa}.hd{background:#3b2a6b;color:#fff;height:64px;display:flex;align-items:center;padding:0 60px;gap:40px}
.hd b{font-size:20px}.hd nav{display:flex;gap:26px;font-size:14px;color:#cbbfec}.hd nav .on{color:#fff}
.wrap{width:1100px;margin:30px auto 50px;background:#fff;border-radius:12px;padding:36px 50px}
h1{font-size:26px;color:#3b2a6b}.m{color:#999;font-size:13px;margin:6px 0 24px}
h2{font-size:17px;margin:24px 0 10px;color:#3b2a6b}p,li{font-size:15px;line-height:1.95;color:#444}ol{padding-left:22px}
table{border-collapse:collapse;width:100%;font-size:15px}td,th{border:1px solid #e8e4f3;padding:11px 16px;text-align:center}th{background:#f6f3fd;font-weight:500}
.tags{display:flex;gap:12px;margin-top:6px}.tags span{flex:1;border-radius:10px;padding:14px;text-align:center;font-size:14px}
.tags b{display:block;font-size:22px}
"""
    body = """<div class="hd"><b>云溪会员中心</b><nav><a>首页</a><a>积分商城</a><a class="on">积分规则</a><a>我的权益</a></nav></div>
<div class="wrap"><h1>积分规则</h1><div class="m">适用于云溪生活馆全部门店及线上商城　|　2026 年 7 月 1 日起执行</div>
<h2>一、怎么得积分</h2><p>每实付 ¥1 得 1 积分（不足 ¥1 的部分不计），按会员等级加倍：</p>
<div class="tags"><span style="background:#f2f2f2">普通会员<b>1 倍</b></span><span style="background:#eef0f4">银卡会员<b>1.2 倍</b></span><span style="background:#fbf1d9">金卡会员<b>1.5 倍</b></span></div>
<p style="margin-top:10px">生日当月消费额外再得双倍积分（与等级倍数叠加计算）。</p>
<h2>二、积分怎么用</h2><ol><li>每 100 积分抵 ¥1，下单时勾选使用。</li><li>单笔订单最多抵扣订单实付金额的 20%。</li><li>积分不可兑换现金，不可转赠他人。</li></ol>
<h2>三、会员等级</h2><table><tr><th>等级</th><th>年度成长值</th><th>主要权益</th></tr>
<tr><td>普通会员</td><td>0 – 1999</td><td>积分 1 倍</td></tr><tr><td>银卡会员</td><td>2000 – 9999</td><td>积分 1.2 倍，每月 1 张免运费券</td></tr>
<tr><td>金卡会员</td><td>10000 及以上</td><td>积分 1.5 倍，每月 3 张免运费券，专属客服</td></tr></table>
<h2>四、积分有效期</h2><p>积分自获得之日起，有效期至次年 12 月 31 日，到期自动清零。例如 2026 年获得的积分，在 2027 年 12 月 31 日 24:00 清零。</p>
<h2>五、其他</h2><p>发生退货的，对应积分将被扣回；积分不足扣回的，从退款中按 100 积分 = ¥1 扣除。</p></div>"""
    html = browser("积分规则 - 云溪会员中心", "vip.yunxi-life.example/points/rules", body, css, fav="#3b2a6b")
    return html, [
        Q("infer", "我有 5000 积分，买 100 元的东西最多能抵多少钱？", ["¥20", "20元", "20"],
          "5000 分可抵 ¥50，但单笔最多抵实付的 20%，即 ¥20。"),
        Q("compare", "同样消费 200 元（不是生日月），金卡比银卡多得多少积分？", ["60分", "60积分", "60", "60 积分"],
          "金卡 200×1.5=300，银卡 200×1.2=240，差 60。"),
    ]


# ---------------------------------------------------------------- added questions (wq078 on)
# Asked on pages above; kept here and numbered after every page's own questions, so the earlier ids do not move.
MORE = [
    ("w026", Q("none", "博物馆里有餐厅或咖啡厅吗？", ["页面上没有"],
               "馆内设施只列了寄存柜、母婴室、轮椅婴儿车借用、文创商店，没有餐饮；容易按常识答『有』。")),
    ("w028", Q("none", "退货能预约快递上门取件吗？", ["页面上没有"],
               "只讲了退货时限、运费谁出、退款到账，没提上门取件。")),
    ("w026", Q("compare", "语音导览器的租金和 4D 影院的票价，哪个便宜？", ["语音导览器", "租语音导览器", "语音导览", "导览器"],
               "导览器 ¥20/台、4D 影院 ¥25；导览器还要押身份证或 ¥200 押金（押金不算花费），看到 200 容易答 4D 影院。")),
]


# ---------------------------------------------------------------- main
def main():
    pages_dir = os.path.join(HERE, "pages")
    sets_dir = os.path.join(HERE, "sets")
    os.makedirs(pages_dir, exist_ok=True)
    os.makedirs(sets_dir, exist_ok=True)
    rows, n = [], 0
    for fn in PAGES:
        pid = fn.__name__
        html, qs = fn()
        with open(os.path.join(pages_dir, pid + ".html"), "w", encoding="utf-8") as f:
            f.write(html)
        for q in qs:
            n += 1
            row = {"id": "wq%03d" % n, "page": pid, "q": q["q"], "answers": q["answers"], "type": q["type"], "design": q["design"]}
            for k, v in q.items():
                if k not in row:
                    row[k] = v
            rows.append(row)
    for pid, q in MORE:
        n += 1
        rows.append({"id": "wq%03d" % n, "page": pid, "q": q["q"], "answers": q["answers"], "type": q["type"],
                     "design": q["design"]})
    # dense computer screenshots (w031 on, wq081 on): see gen_desktop.py
    import sys
    sys.path.insert(0, HERE)  # python3 -I leaves the script's folder off the path
    import gen_desktop
    for pid, html, qs in gen_desktop.pages(browser, Q):
        with open(os.path.join(pages_dir, pid + ".html"), "w", encoding="utf-8") as f:
            f.write(html)
        for q in qs:
            n += 1
            rows.append({"id": "wq%03d" % n, "page": pid, "q": q["q"], "answers": q["answers"], "type": q["type"],
                         "design": q["design"]})
    with open(os.path.join(sets_dir, "webqa_zh.jsonl"), "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("%d pages, %d questions" % (len(PAGES) + len(gen_desktop.PAGES), len(rows)))


if __name__ == "__main__":
    main()
