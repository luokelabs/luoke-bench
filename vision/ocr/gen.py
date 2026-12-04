#!/usr/bin/env python3
"""Builds the screenshot-reading pages (pages/o001.html ...) and their questions (sets/screens.jsonl) from one place,
so a page and its answers cannot drift apart.

    python3 -I vision/ocr/gen.py                  # writes pages/ and sets/screens.jsonl
    python3 -I screen/render.py vision/ocr/pages --out ~/.cache/luoke-bench/vision/img
    python3 -I vision/ocr/check.py

Everything on the pages is made up: people, shops, apps, numbers, venues (city + invented venue only), domains .example.
"Today" is 2026-11-24 (Tuesday) unless a question says otherwise.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
PAGES = {}
QS = []

FONT = '"PingFang SC","Hiragino Sans GB",sans-serif'
MONO = 'Menlo,"PingFang SC",monospace'

BASE = ("*{box-sizing:border-box;margin:0;padding:0}html,body{-webkit-font-smoothing:antialiased}"
        "body{font-family:" + FONT + ";color:#111;font-size:15px;line-height:1.4}")

PHONE = """
body{width:390px;min-height:844px;background:#f2f2f7}
.sb{height:46px;display:flex;justify-content:space-between;align-items:center;padding:0 26px 0 32px;font-weight:600;font-size:16px}
.sbr{display:flex;align-items:center;gap:6px;font-size:13px}
.sig{display:flex;align-items:flex-end;gap:1.5px;height:11px}.sig i{display:block;width:3px;background:currentColor;border-radius:1px}
.bat{width:25px;height:12px;border:1.5px solid currentColor;border-radius:4px;padding:1px;opacity:.9;position:relative}
.bat:after{content:"";position:absolute;right:-4px;top:3px;width:2px;height:4px;background:currentColor;border-radius:1px}
.bat b{display:block;height:100%;background:currentColor;border-radius:1.5px}
.home{height:5px;width:134px;background:#111;border-radius:3px;margin:14px auto 8px}
.nav{height:44px;display:flex;align-items:center;justify-content:center;position:relative;font-weight:600;font-size:17px}
.nav .bk{position:absolute;left:10px;color:#1a73e8;font-weight:400;font-size:17px}
.nav .rt{position:absolute;right:16px;color:#1a73e8;font-weight:400;font-size:16px}
"""

DESK = """
body{width:1440px;height:900px;overflow:hidden;background:linear-gradient(135deg,#3b5b7a 0%,#7a8fa6 45%,#c9b59a 100%)}
.menubar{height:28px;background:rgba(240,240,245,.82);display:flex;align-items:center;padding:0 14px;font-size:13.5px;gap:20px;color:#111}
.menubar .r{margin-left:auto;display:flex;gap:16px}
.win{position:absolute;background:#fff;border-radius:11px;box-shadow:0 22px 60px rgba(0,0,0,.35),0 0 0 .5px rgba(0,0,0,.25);overflow:hidden}
.tb{height:38px;background:#ececee;border-bottom:1px solid #d6d6d8;display:flex;align-items:center;padding:0 14px;font-size:13px;color:#333;font-weight:600}
.dots{display:flex;gap:8px;margin-right:16px}.dots i{width:12px;height:12px;border-radius:50%;display:block}
.dots i:nth-child(1){background:#ff5f57}.dots i:nth-child(2){background:#febc2e}.dots i:nth-child(3){background:#28c840}
.tb .tt{flex:1;text-align:center;margin-right:60px}
"""


def doc(pid, shot, body, css="", full=True, title=None):
    full_meta = "" if full else '<meta name="shot-full" content="no">'
    extra = PHONE if shot == "phone" else (DESK if shot == "desktop" else "")
    PAGES[pid] = (f'<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">'
                  f'<meta name="shot" content="{shot}">{full_meta}<title>{title or pid}</title>'
                  f'<style>{BASE}{extra}{css}</style></head><body>{body}</body></html>\n')


def sb(t="10:24", color="#000", bat=76, net="5G"):
    sig = "".join(f'<i style="height:{h}px"></i>' for h in (4, 6, 8, 11))
    return (f'<div class="sb" style="color:{color}"><span>{t}</span><span class="sbr"><span class="sig">{sig}</span>'
            f'<span>{net}</span><span class="bat"><b style="width:{bat}%"></b></span></span></div>')


def menubar(app, items="文件 编辑 显示 窗口 帮助", clock="11月24日 周二 10:24"):
    its = "".join(f"<span>{x}</span>" for x in items.split())
    return (f'<div class="menubar"><span style="font-size:15px">◆</span><b>{app}</b>{its}'
            f'<span class="r"><span>🔋 81%</span><span>📶</span><span>{clock}</span></span></div>')


def win(x, y, w, h, title, inner, tbcss=""):
    return (f'<div class="win" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px">'
            f'<div class="tb" style="{tbcss}"><span class="dots"><i></i><i></i><i></i></span><span class="tt">{title}</span></div>'
            f'{inner}</div>')


def q(pid, text, answers, typ, design, today=None):
    row = {"id": "os%03d" % (len(QS) + 1), "page": pid, "q": text, "answers": answers, "type": typ, "design": design}
    if today:
        row["today"] = today
    QS.append(row)


def icon(ch, bg, size=30, r=7, fs=15):
    return (f'<span style="display:inline-flex;width:{size}px;height:{size}px;border-radius:{r}px;background:{bg};'
            f'color:#fff;align-items:center;justify-content:center;font-size:{fs}px;font-weight:600;flex:none">{ch}</span>')


LOCK = ('<svg width="11" height="14" viewBox="0 0 11 14"><rect x="0.5" y="6" width="10" height="7.5" rx="1.5" fill="#222"/>'
        '<path d="M2.5 6V4a3 3 0 0 1 6 0v2" stroke="#222" stroke-width="1.6" fill="none"/></svg>')
WIFI = ('<svg width="17" height="13" viewBox="0 0 17 13"><path d="M8.5 12.5l2.4-2.9a3.8 3.8 0 0 0-4.8 0z" fill="#222"/>'
        '<path d="M2.2 5.6a9.6 9.6 0 0 1 12.6 0" stroke="#222" stroke-width="1.7" fill="none"/>'
        '<path d="M4.6 8.3a6 6 0 0 1 7.8 0" stroke="#222" stroke-width="1.7" fill="none"/></svg>')


# ---------------------------------------------------------------- settings

def o001():
    apps = [("拾光相册", "光", "#e8a400", "18.6 GB", "上次使用：今天"),
            ("白鹭音乐", "鹭", "#e5484d", "7.42 GB", "上次使用：今天"),
            ("云帆网盘", "帆", "#2f7cf6", "6.08 GB", "上次使用：昨天"),
            ("小禾外卖", "禾", "#f5a524", "3.81 GB", "上次使用：昨天"),
            ("行旅出行", "旅", "#12a594", "2.06 GB", "上次使用：11月20日"),
            ("墨点笔记", "墨", "#3a3a3c", "1.73 GB", "上次使用：今天"),
            ("青柚日历", "柚", "#30a46c", "1.37 GB", "上次使用：今天"),
            ("拾物商城", "物", "#d6409f", "1.12 GB", "上次使用：11月19日"),
            ("小禾买菜", "菜", "#46a758", "860 MB", "上次使用：11月16日"),
            ("潮汐播客", "潮", "#6e56cf", "714 MB", "从未使用")]
    rows = "".join(
        f'<div class="row">{icon(c, bg)}<div class="nm"><div>{n}</div><div class="sub">{s}</div></div>'
        f'<div class="sz">{z}</div><span class="chev">›</span></div>' for n, c, bg, z, s in apps)
    body = f"""{sb('10:24')}<div class="nav"><span class="bk">‹ 通用</span>手机存储</div>
<div class="card top"><div class="used"><b>已使用 187.4 GB</b><span>共 256 GB</span></div>
<div class="bar"><i style="width:38.5%;background:#ff3b30"></i><i style="width:20.4%;background:#ffcc00"></i><i style="width:8.5%;background:#8e8e93"></i><i style="width:5.8%;background:#c7c7cc"></i></div>
<div class="lg"><span><i style="background:#ff3b30"></i>应用 98.6 GB</span><span><i style="background:#ffcc00"></i>照片 52.3 GB</span><span><i style="background:#8e8e93"></i>系统数据 21.8 GB</span><span><i style="background:#c7c7cc"></i>其他 14.7 GB</span></div></div>
<div class="tip"><b>建议</b><div class="card s"><div>卸载未使用的应用</div><div class="sub">自动卸载未使用的应用，但保留其文稿和数据。可节省 4.2 GB</div><span class="en">启用</span></div></div>
<div class="card list">{rows}</div>
<div class="foot">QX-7 Pro · 型号 QX7P-A2318 · 系统版本 青石 OS 19.1.2</div><div class="home"></div>"""
    css = """
.card{background:#fff;border-radius:11px;margin:0 16px 14px}
.top{padding:14px 14px 12px}.used{display:flex;justify-content:space-between;font-size:15px}.used span{color:#8a8a8e}
.bar{height:22px;border-radius:5px;background:#e5e5ea;display:flex;overflow:hidden;margin:10px 0}.bar i{display:block;height:100%}
.lg{display:flex;flex-wrap:wrap;gap:4px 12px;font-size:12px;color:#555}.lg i{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:4px}
.tip{margin:0 0 4px}.tip>b{display:block;font-size:13px;color:#6d6d72;font-weight:400;margin:0 32px 6px}
.s{padding:12px 14px;position:relative}.s .sub{font-size:12.5px;color:#8a8a8e;margin-top:3px;padding-right:46px}.en{position:absolute;right:14px;top:12px;color:#1a73e8}
.list{padding-left:14px}.row{display:flex;align-items:center;gap:12px;height:56px;border-bottom:.5px solid #ddd;padding-right:12px}
.row:last-child{border:0}.nm{flex:1}.nm .sub{font-size:12px;color:#8e8e93}.sz{color:#8a8a8e;font-size:14px}.chev{color:#c4c4c7;font-size:20px;margin-left:6px}
.foot{text-align:center;font-size:11px;color:#a5a5aa;margin:6px 0 10px}
"""
    doc("o001", "phone", body, css)
    q("o001", "白鹭音乐占了多少存储空间？", ["7.42 GB", "7.42GB", "7.42G", "7.42"], "field",
      "十个应用的大小挨着排，1.73 / 1.37、7.42 / 6.08 这类相近数字容易读串行")
    q("o001", "这台手机的型号代码（型号后面那串）是什么？", ["QX7P-A2318"], "read",
      "最底下浅灰小字（11px），和机型名 QX-7 Pro 写法不同，要逐字读对")


def o002():
    import random
    rnd = random.Random(2)
    bars = "".join(f'<i style="height:{h}px"></i>' for h in [rnd.randint(4, 58) for _ in range(24)])
    apps = [("白鹭音乐", "鹭", "#e5484d", "23%", "屏幕使用 1 小时 12 分钟 · 后台 2 小时 05 分钟"),
            ("小禾外卖", "禾", "#f5a524", "14%", "屏幕使用 52 分钟 · 后台 26 分钟"),
            ("主屏幕与锁屏", "⌂", "#636366", "11%", "屏幕使用 48 分钟"),
            ("青柚日历", "柚", "#30a46c", "8%", "屏幕使用 21 分钟 · 后台 62 分钟"),
            ("行旅出行", "旅", "#12a594", "6%", "屏幕使用 16 分钟 · 后台 20 分钟"),
            ("墨点笔记", "墨", "#48484a", "3%", "屏幕使用 9 分钟"),
            ("潮汐播客", "潮", "#6e56cf", "2%", "后台 1 小时 06 分钟")]
    rows = "".join(f'<div class="row">{icon(c, bg)}<div class="nm"><div>{n}</div><div class="sub">{s}</div></div>'
                   f'<div class="pc">{p}</div></div>' for n, c, bg, p, s in apps)
    body = f"""{sb('10:24', '#fff', 63)}<div class="nav"><span class="bk">‹ 设置</span>电池</div>
<div class="card"><div class="lv"><span>电池电量</span><b>63%</b></div><div class="sub2">上次充电至 100%：今天 07:18</div>
<div class="seg"><span class="on">过去 24 小时</span><span>过去 10 天</span></div>
<div class="ch">{bars}</div><div class="ax"><span>12时</span><span>18时</span><span>0时</span><span>6时</span></div>
<div class="tt2"><div><small>屏幕使用</small><b>4 小时 37 分钟</b></div><div><small>屏幕关闭</small><b>3 小时 51 分钟</b></div></div></div>
<div class="hd">按应用显示的电池用量<span>显示活动</span></div><div class="card list">{rows}</div><div class="home" style="background:#fff"></div>"""
    css = """
body{background:#000;color:#fff}.nav .bk{color:#0a84ff}
.card{background:#1c1c1e;border-radius:11px;margin:0 16px 14px;padding:14px}
.lv{display:flex;justify-content:space-between;font-size:16px}.sub2{font-size:12px;color:#8d8d93;margin-top:2px}
.seg{display:flex;background:#2c2c2e;border-radius:8px;padding:2px;margin:12px 0}.seg span{flex:1;text-align:center;font-size:13px;padding:4px;color:#ddd}.seg .on{background:#636366;border-radius:7px;color:#fff}
.ch{display:flex;align-items:flex-end;gap:4px;height:62px;border-bottom:1px solid #3a3a3c}.ch i{flex:1;background:#30d158;border-radius:2px 2px 0 0}
.ax{display:flex;justify-content:space-between;font-size:10px;color:#8d8d93;margin-top:3px}
.tt2{display:flex;gap:40px;margin-top:12px}.tt2 small{display:block;color:#8d8d93;font-size:12px}.tt2 b{font-size:17px}
.hd{display:flex;justify-content:space-between;color:#8d8d93;font-size:13px;margin:0 32px 6px}.hd span{color:#0a84ff}
.list{padding:0 12px 0 14px}.row{display:flex;align-items:center;gap:12px;height:58px;border-bottom:.5px solid #38383a}.row:last-child{border:0}
.nm{flex:1}.nm .sub{font-size:11.5px;color:#8d8d93}.pc{color:#ccc;font-size:15px}
"""
    doc("o002", "phone", body, css)
    q("o002", "小禾外卖在后台运行了多久？", ["26 分钟", "26分钟", "26min", "26"], "field",
      "深色模式、灰色 11.5px 小字，每行有屏幕和后台两个时长，要取对的那个")


def o003():
    nets = [("Home_68B0", True, 3), ("DIRECT-7e-打印机", True, 3), ("云杉书店-Free", False, 2), ("Jiuli_Office", True, 2),
            ("Jiuli_Guest", False, 2), ("HX-2.4G-0O1l", True, 1), ("yzz的热点", True, 1), ("QingLan-IoT", False, 1)]
    rows = "".join(f'<div class="row"><span class="nm">{n}</span><span class="ic">{LOCK if lk else ""}</span>'
                   f'<span class="ic" style="opacity:{0.35 + 0.22 * s}">{WIFI}</span><span class="info">ⓘ</span></div>'
                   for n, lk, s in nets)
    body = f"""{sb('10:24')}<div class="nav"><span class="bk">‹ 设置</span>无线局域网<span class="rt">编辑</span></div>
<div class="card"><div class="row"><span class="nm" style="font-weight:500">无线局域网</span><span class="tog"><i></i></span></div>
<div class="row"><span class="ck">✓</span><span class="nm">Home_86B0</span><span class="ic">{LOCK}</span><span class="ic">{WIFI}</span><span class="info">ⓘ</span></div></div>
<div class="hd">我的网络</div><div class="card"><div class="row"><span class="nm">QingLan-5G</span><span class="ic">{LOCK}</span><span class="ic">{WIFI}</span><span class="info">ⓘ</span></div></div>
<div class="hd">其他网络 <span class="spin">⟳</span></div><div class="card">{rows}<div class="row"><span class="nm">其他…</span></div></div>
<div class="card"><div class="row"><span class="nm">询问是否加入网络</span><span class="gr">通知 ›</span></div><div class="row"><span class="nm">自动加入热点</span><span class="gr">询问加入 ›</span></div></div>
<div class="note">将自动加入已知网络。如果没有已知网络，你必须手动选择一个网络。</div><div class="home"></div>"""
    css = """
.card{background:#fff;border-radius:11px;margin:0 16px 8px;padding-left:16px}
.row{display:flex;align-items:center;height:46px;border-bottom:.5px solid #ddd;padding-right:14px;gap:8px}.row:last-child{border:0}
.nm{flex:1;font-size:16px}.ck{color:#1a73e8;font-weight:700;width:12px;margin-left:-4px}.ic{display:inline-flex;width:18px;justify-content:center}.info{color:#1a73e8;font-size:19px;margin-left:4px}
.tog{width:51px;height:31px;border-radius:16px;background:#34c759;position:relative}.tog i{position:absolute;right:2px;top:2px;width:27px;height:27px;border-radius:50%;background:#fff}
.hd{font-size:13px;color:#6d6d72;margin:14px 32px 6px}.spin{color:#aaa}.gr{color:#8a8a8e;font-size:15px}
.note{font-size:12.5px;color:#6d6d72;margin:4px 32px 10px}
"""
    doc("o003", "phone", body, css)
    q("o003", "「其他网络」列表里有几个 Wi-Fi 需要密码？", ["5", "5个", "五个"], "count",
      "要看每行右侧的小锁图标；8 个网络里 5 个带锁，「其他…」那行不算")
    q("o003", "手机现在连着的 Wi-Fi 叫什么名字？", ["Home_86B0"], "read",
      "打勾的是 Home_86B0，下面「其他网络」里有个 Home_68B0，6/8 位置互换")


def o004():
    inner = """<div class="ab"><div class="lap"><div class="scr"></div><div class="base"></div></div>
<div class="nm">QX Book Pro</div><div class="yr">14 英寸，2025 年</div>
<table><tr><td>芯片</td><td>Q3 Pro</td></tr><tr><td>内存</td><td>18 GB</td></tr><tr><td>启动磁盘</td><td>系统盘</td></tr>
<tr><td>序列号</td><td>K9QX2L71B86D</td></tr><tr><td>青石 OS</td><td>15.3.1 (24D70)</td></tr></table>
<div class="btn">更多信息…</div><div class="cp">™ 和 © 2025 青石科技有限公司<br>保留一切权利。</div></div>"""
    bg = """<div class="fw"><div class="side"><div class="sh">个人收藏</div><div>最近使用</div><div>应用程序</div><div>桌面</div><div>文稿</div><div>下载</div></div>
<div class="files"><div>📁 2026 报销</div><div>📁 设计稿</div><div>📄 年会流程.docx</div><div>🖼 截图 2026-11-23 21.04.17.png</div><div>📄 季度汇报 v3.key</div><div>📦 setup-2.8.0.dmg</div></div></div>"""
    body = menubar("系统设置") + win(220, 120, 760, 500, "下载", bg) + win(560, 200, 300, 430, "", inner)
    css = """
.fw{display:flex;height:100%}.side{width:170px;background:#f3f3f5;padding:12px 14px;font-size:13px;line-height:2;color:#333}.sh{font-size:11px;color:#999}
.files{padding:14px 18px;font-size:13px;line-height:2.1}
.ab{text-align:center;padding:16px 26px}.lap{margin:6px auto 12px;width:120px}.scr{height:72px;border:5px solid #222;border-radius:6px 6px 0 0;background:linear-gradient(140deg,#2b5876,#4e4376)}
.base{height:7px;background:#b9b9bd;border-radius:0 0 6px 6px;margin:0 -12px}
.nm{font-size:21px;font-weight:700}.yr{font-size:12px;color:#888;margin-bottom:12px}
table{margin:0 auto;font-size:12px;border-spacing:8px 3px}td:first-child{text-align:right;color:#222;font-weight:500}td:last-child{text-align:left;color:#666}
.btn{display:inline-block;margin:12px 0 14px;padding:3px 14px;border-radius:6px;background:#f2f2f2;border:1px solid #ccc;font-size:12.5px}
.cp{font-size:10px;color:#aaa}
"""
    doc("o004", "desktop", body, css, full=False)
    q("o004", "这台电脑的序列号是什么？", ["K9QX2L71B86D"], "read",
      "12 位字母数字混排，12px 灰字；含 9/Q、2/Z、1/L、B/8、6 等易混形状")


# ---------------------------------------------------------------- orders and parcels

def o005():
    body = f"""{sb('10:24')}<div class="nav"><span class="bk">‹</span>订单详情<span class="rt">⋯</span></div>
<div class="st"><b>卖家已发货</b><div>包裹正在运输途中，预计 11月25日 送达</div></div>
<div class="card lg"><div class="lgi">🚚</div><div><div>【杭州转运中心】已发出，下一站【青柚小区驿站】</div><div class="g">2026-11-24 06:12</div></div><span class="chev">›</span></div>
<div class="card addr"><b>陈 **</b> 138 0000 6621<div class="g2">浙江省 杭州市 青柚小区 7 幢 2 单元</div></div>
<div class="card"><div class="shop">🏪 拾物官方配件店 ›</div>
<div class="item"><div class="img"></div><div class="it"><div>QX-7 Pro 液态硅胶保护壳 防摔全包 磁吸款</div><div class="g">雾蓝；适用机型：QX-7 Pro</div><div class="pr"><span>¥39.90</span><span class="g">×2</span></div></div></div>
<div class="ln"><span>商品总价</span><span>¥79.80</span></div><div class="ln"><span>运费</span><span>¥0.00</span></div>
<div class="ln"><span>店铺优惠</span><span class="red">-¥12.00</span></div><div class="ln tot"><span>实付款</span><span>¥67.80</span></div></div>
<div class="card info"><div class="ln"><span>订单编号</span><span>2026111917320486135 <em>复制</em></span></div>
<div class="ln"><span>物流单号</span><span>XY8806149327715</span></div><div class="ln"><span>支付方式</span><span>银行卡（尾号 0618）</span></div>
<div class="ln"><span>下单时间</span><span>2026-11-19 17:32:04</span></div><div class="ln"><span>付款时间</span><span>2026-11-19 17:32:51</span></div>
<div class="ln"><span>发货时间</span><span>2026-11-23 15:40:27</span></div></div>
<div class="ad">猜你喜欢 · QX-7 Pro 钢化膜 2 片装 <span class="red">¥19.90</span></div>
<div class="bt"><span>延长收货</span><span>查看物流</span><span class="o">确认收货</span></div>"""
    css = """
.st{background:linear-gradient(90deg,#ff6a3d,#ff9255);color:#fff;padding:14px 18px 34px;margin-bottom:-22px}.st b{font-size:18px}.st div{font-size:12.5px;opacity:.9}
.card{background:#fff;border-radius:10px;margin:0 10px 10px;padding:12px;position:relative;font-size:14px}
.lg{display:flex;gap:10px;align-items:center}.lg>div:nth-child(2){flex:1;font-size:13px}.g{color:#999;font-size:12px}.chev{color:#bbb}
.addr .g2{font-size:13px;color:#555;margin-top:3px}
.shop{font-weight:600;margin-bottom:10px}.item{display:flex;gap:10px}.img{width:78px;height:78px;border-radius:6px;background:linear-gradient(135deg,#a9c2d8,#6f8fae)}
.it{flex:1;font-size:13.5px}.pr{display:flex;justify-content:space-between;margin-top:6px}
.ln{display:flex;justify-content:space-between;font-size:13px;color:#555;margin-top:9px}.tot{color:#111;font-weight:600}.tot span:last-child{color:#ff4d1a;font-size:16px}
.red{color:#ff4d1a}.info .ln{margin-top:7px;font-size:12.5px}.info .ln span:first-child{color:#999}.info em{font-style:normal;color:#666;border:1px solid #ddd;border-radius:9px;padding:0 6px;font-size:11px;margin-left:4px}
.ad{margin:0 10px 10px;font-size:12px;color:#888}
.bt{position:sticky;bottom:0;background:#fff;display:flex;justify-content:flex-end;gap:8px;padding:10px 12px 26px;border-top:1px solid #eee}
.bt span{border:1px solid #ccc;border-radius:16px;padding:5px 14px;font-size:13px}.bt .o{border-color:#ff6a3d;color:#ff4d1a}
"""
    doc("o005", "phone", body, css)
    q("o005", "这个订单的订单编号是多少？", ["2026111917320486135"], "read",
      "19 位数字，紧挨着 15 位物流单号，两串都长且都在小字区")
    q("o005", "卖家的客服电话是多少？", ["图上没有"], "none",
      "页上只有收件人的电话 138 0000 6621，没有客服电话，容易把收件人电话当答案")


def o006():
    msgs = [("昨天 18:47", "【顺路驿站】您的顺路快递包裹已到青柚小区东门驿站，凭取件码 5-2-1166 取件。营业时间 08:00-21:00。", True),
            ("昨天 20:13", "【顺路驿站】取件成功！取件码 5-2-1166 的包裹已被取出，如非本人操作请联系驿站。", True),
            ("今天 08:52", "【顺路驿站】您的顺路快递包裹已到青柚小区东门驿站，凭取件码 6-3-8018 取件。营业时间 08:00-21:00。", False),
            ("今天 09:37", "【丰速达】您的快件 FS40917762 已存放至青柚小区 3 号智能柜，取件码 40917，请于 11-25 18:00 前取出，超时将收取保管费。", False)]
    bub = "".join(f'<div class="tm">{t}</div><div class="bb">{m}</div>' for t, m, _ in msgs)
    body = f"""{sb('10:24')}<div class="hdr"><span class="bk">‹ 信息</span><div class="av">驿</div><div class="nm">10690 0000 5521 ›</div></div>
<div class="th">{bub}<div class="ft">短信 · 今天 09:37</div></div>
<div class="inp"><span class="pl">＋</span><span class="box">短信</span></div>"""
    css = """
body{background:#fff}.hdr{text-align:center;border-bottom:.5px solid #ddd;padding-bottom:8px;position:relative;background:#f7f7f9}
.bk{position:absolute;left:10px;top:12px;color:#1a73e8;font-size:16px}.av{width:46px;height:46px;border-radius:50%;background:#a0a4ad;color:#fff;margin:0 auto;line-height:46px;font-size:19px}
.nm{font-size:11.5px;margin-top:3px}.th{padding:8px 14px 20px}.tm{text-align:center;font-size:11px;color:#8e8e93;margin:14px 0 6px}
.bb{background:#e9e9eb;border-radius:18px;padding:9px 13px;font-size:15px;max-width:290px;line-height:1.45}.ft{font-size:11px;color:#aaa;margin-top:8px}
.inp{position:absolute;top:780px;left:0;right:0;display:flex;gap:10px;padding:0 12px;align-items:center}.pl{width:32px;height:32px;border-radius:50%;background:#eee;text-align:center;line-height:32px;color:#888}
.box{flex:1;border:1px solid #ccc;border-radius:18px;padding:5px 12px;color:#aaa}
"""
    doc("o006", "phone", body, css, full=False)
    q("o006", "今天到的顺路驿站那个包裹，取件码是多少？", ["6-3-8018", "638018", "6 3 8018"], "read",
      "同一个驿站还有一条昨天的 5-2-1166（已取走），另有智能柜取件码 40917；要分清日期")
    q("o006", "智能柜里的快件最晚什么时候前要取出？", ["11-25 18:00", "11月25日18:00", "11月25日 18:00", "明天18:00", "明天 18:00", "11月25日下午6点", "明天下午6点", "11月25日18点", "明天18点", "11/25 18:00"],
      "field", "时间埋在长短信中段，前面还有驿站营业时间 08:00-21:00 干扰")


def o007():
    ev = [("11-24", "09:41", "已签收", "您的快件已签收，签收人：本人（门口智能柜）。感谢使用行远快递，期待再次为您服务。", True),
          ("11-24", "07:52", "派送中", "【杭州青柚营业部】快递员 张师傅（138 0000 4417）正在为您派送，请保持电话畅通。", False),
          ("11-24", "05:06", "运输中", "快件已到达【杭州青柚营业部】", False),
          ("11-23", "22:16", "运输中", "快件已到达【杭州转运中心】", False),
          ("11-23", "03:40", "运输中", "快件已离开【嘉兴分拨中心】，正在发往【杭州转运中心】", False),
          ("11-22", "23:58", "运输中", "快件已到达【嘉兴分拨中心】", False),
          ("11-22", "18:05", "已揽收", "【苏州云桥营业部】已揽收，揽收员：周师傅", False)]
    rows = "".join(f'<div class="ev{" now" if c else ""}"><div class="dt"><b>{d}</b><span>{t}</span></div><div class="dot"></div>'
                   f'<div class="tx"><b>{s}</b><div>{m}</div></div></div>' for d, t, s, m, c in ev)
    body = f"""{sb('10:24')}<div class="nav"><span class="bk">‹</span>物流详情</div>
<div class="map"><span class="pin a">苏州</span><span class="pin b">杭州</span><div class="route"></div></div>
<div class="card hd2"><div class="lo">行</div><div><b>行远快递</b> <span class="g">XY318840062275</span> <em>复制</em><div class="g">官方电话 95000-0000</div></div></div>
<div class="card">{rows}</div>"""
    css = """
.map{height:150px;background:linear-gradient(160deg,#dfe9e2,#cfdde6);position:relative}.route{position:absolute;left:90px;top:60px;width:190px;height:40px;border-top:3px dashed #ff7a2f;transform:rotate(14deg)}
.pin{position:absolute;background:#fff;border-radius:10px;padding:2px 8px;font-size:12px;box-shadow:0 1px 4px rgba(0,0,0,.2)}.a{left:60px;top:38px}.b{left:270px;top:96px}
.card{background:#fff;border-radius:12px;margin:-20px 10px 20px;padding:14px;position:relative}
.hd2{display:flex;gap:10px;align-items:center;margin-bottom:30px}.lo{width:36px;height:36px;border-radius:50%;background:#0e7c66;color:#fff;text-align:center;line-height:36px}
.g{color:#999;font-size:12px}em{font-style:normal;font-size:11px;color:#666;border:1px solid #ddd;border-radius:8px;padding:0 5px}
.ev{display:flex;gap:10px;position:relative;padding-bottom:16px}.dt{width:44px;text-align:right;font-size:11px;color:#999}.dt b{display:block;color:#666;font-weight:500;font-size:12px}
.dot{width:9px;height:9px;border-radius:50%;background:#ccc;margin-top:5px;flex:none;position:relative}
.ev:not(:last-child) .dot:after{content:"";position:absolute;left:4px;top:11px;width:1px;height:70px;background:#e2e2e2}
.now .dot{background:#ff7a2f;box-shadow:0 0 0 3px #ffe2d1}.tx{flex:1;font-size:12.5px;color:#888}.tx b{font-size:13.5px;color:#666}.now .tx,.now .tx b{color:#222}
"""
    doc("o007", "phone", body, css)
    q("o007", "包裹是什么时间到达杭州转运中心的？", ["11-23 22:16", "11月23日22:16", "11月23日 22:16", "22:16", "11/23 22:16", "11月23日晚上10:16", "23日22:16"], "field",
      "时间轴里「杭州转运中心」出现两次：一条是到达（11-23 22:16），一条是「正在发往」（11-23 03:40）")
    q("o007", "派送的快递员电话是多少？", ["138 0000 4417", "13800004417"], "read",
      "灰色小字里括号中的号码；页上另有官方电话 95000-0000 和运单号")


def o008():
    od = [("2026-11-21 08:14", "2026112108145572031", "无线充电板 QC-15 快充版", "×1", "¥129.00", "待发货"),
          ("2026-11-19 17:32", "2026111917320486153", "Type-C 编织数据线 1.5m", "×3", "¥44.70", "已签收"),
          ("2026-11-19 17:32", "2026111917320486135", "QX-7 Pro 液态硅胶保护壳 雾蓝", "×2", "¥67.80", "已发货"),
          ("2026-11-10 20:55", "2026111020551930847", "降噪耳机 AirLink S2 曜石黑", "×1", "¥399.00", "已完成"),
          ("2026-11-03 09:12", "2026110309124417726", "桌面收纳盒 三层抽屉", "×1", "¥35.90", "退款中"),
          ("2026-10-28 22:40", "2026102822401168024", "QX-7 Pro 钢化膜 2 片装", "×1", "¥19.90", "已完成")]
    rows = "".join(f'<tr class="h"><td colspan="5">{t}　订单号：{n}　<span class="g">拾物官方配件店</span></td></tr>'
                   f'<tr><td><div class="pi"></div>{it}</td><td>{c}</td><td>{p}</td><td class="s">{s}</td><td class="op">订单详情<br>再次购买</td></tr>'
                   for t, n, it, c, p, s in od)
    page = f"""<div class="url"><span>‹ ›</span><div class="ad">🔒 shiwu.example/my/orders?tab=all</div></div>
<div class="top"><b>拾物商城</b><span>首页</span><span>我的订单</span><span>购物车(3)</span><span class="r">你好，晨晨 ▾</span></div>
<div class="wrap"><div class="sd"><b>交易管理</b><div class="on">我的订单</div><div>退款/售后</div><div>评价管理</div><b>我的账户</b><div>收货地址</div><div>优惠券（5）</div></div>
<div class="mn"><div class="tabs"><span class="on">全部订单</span><span>待付款</span><span>待发货 1</span><span>待收货 1</span><span>待评价</span></div>
<table><tr class="th"><td>商品</td><td>数量</td><td>实付款</td><td>交易状态</td><td>操作</td></tr>{rows}</table></div></div>"""
    body = menubar("浏览器", "文件 编辑 显示 历史记录 书签 窗口 帮助") + win(70, 46, 1300, 836, "我的订单 - 拾物商城", page)
    css = """
.url{height:40px;background:#f5f5f7;display:flex;align-items:center;gap:16px;padding:0 16px;border-bottom:1px solid #ddd;color:#888}.ad{flex:1;background:#fff;border-radius:7px;padding:4px 12px;font-size:13px;color:#555}
.top{display:flex;gap:26px;align-items:center;padding:12px 30px;border-bottom:2px solid #ff6a3d;font-size:14px}.top b{color:#ff4d1a;font-size:20px;margin-right:20px}.top .r{margin-left:auto;color:#666}
.wrap{display:flex;padding:14px 30px}.sd{width:150px;font-size:13px;line-height:2.1;color:#555}.sd b{display:block;color:#111;margin-top:6px}.sd .on{color:#ff4d1a}
.mn{flex:1}.tabs{display:flex;gap:28px;font-size:14px;border-bottom:1px solid #eee;padding-bottom:8px;margin-bottom:8px}.tabs .on{color:#ff4d1a;font-weight:600}
table{width:100%;border-collapse:collapse;font-size:13px}.th td{background:#f5f5f5;color:#666;padding:6px 10px}
.h td{background:#fafafa;color:#555;padding:5px 10px;font-size:12px;border-top:8px solid #fff}.g{color:#999}
td{padding:9px 10px;border-bottom:1px solid #f0f0f0;vertical-align:middle}td:first-child{width:46%}.pi{display:inline-block;width:38px;height:38px;border-radius:4px;background:#d9e2ec;vertical-align:middle;margin-right:10px}
.s{color:#333}.op{color:#1a66cc;font-size:12px;line-height:1.6}
"""
    doc("o008", "desktop", body, css, full=False)
    q("o008", "订单号 2026111917320486153 实付了多少？", ["¥44.70", "44.70", "44.7", "44.7元", "44.70元"], "field",
      "同一分钟下的两单，订单号只差末尾 53/35；另一单实付 67.80")
    q("o008", "列表里有几笔订单的状态是「已完成」？", ["2", "2笔", "两笔", "2个"], "count",
      "六单状态各异（待发货、已签收、已发货、已完成×2、退款中），「已签收」不算已完成")


# ---------------------------------------------------------------- chats

CHAT_CSS = """
body{background:#f4f5f8}.ch{height:44px;display:flex;align-items:center;justify-content:center;font-weight:600;font-size:16.5px;position:relative;border-bottom:.5px solid #d5d5d5}
.ch .bk{position:absolute;left:12px;font-weight:400;font-size:22px}.ch .mo{position:absolute;right:16px;font-weight:700}
.msgs{padding:6px 12px 90px}.t{text-align:center;font-size:12px;color:#999;margin:14px 0 8px}
.m{display:flex;gap:9px;margin:10px 0;align-items:flex-start}.m.me{flex-direction:row-reverse}
.av{width:38px;height:38px;border-radius:5px;flex:none;color:#fff;text-align:center;line-height:38px;font-size:15px}
.who{font-size:11.5px;color:#888;margin:0 0 3px 2px}
.b{background:#fff;border-radius:6px;padding:8px 11px;font-size:15.5px;max-width:262px;line-height:1.5;overflow-wrap:break-word}.me .b{background:#cfe3ff}
.bar{position:absolute;top:784px;left:0;right:0;height:60px;background:#f6f6f6;border-top:.5px solid #d5d5d5;display:flex;align-items:center;gap:10px;padding:0 10px 10px}
.bar .in{flex:1;height:36px;background:#fff;border-radius:5px}.bar span{font-size:22px;color:#333}
"""


def m(text, who=None, me=False, av="#7a9cc6", ch="林"):
    a = f'<div class="av" style="background:{av}">{ch}</div>'
    w = f'<div class="who">{who}</div>' if who else ""
    return f'<div class="m{" me" if me else ""}">{a}<div>{w}<div class="b">{text}</div></div></div>'


def chat_page(pid, title, inner, extra_css="", t="10:24"):
    body = (f'{sb(t)}<div class="ch"><span class="bk">‹</span>{title}<span class="mo">···</span></div>'
            f'<div class="msgs">{inner}</div><div class="bar"><span>🎙</span><div class="in"></div><span>☺</span><span>⊕</span></div>')
    doc(pid, "phone", body, CHAT_CSS + extra_css, full=False)


def o009():
    me = dict(me=True, av="#d98c5f", ch="我")
    inner = (f'<div class="t">昨天 21:06</div>'
             + m("明天上午那个评审会你线上参加吧，我这边会议室满了")
             + m("好的，发我会议号", **me)
             + f'<div class="t">昨天 21:09</div>'
             + m("会议号：865 2190 3347<br>入会密码：2580<br>时间：11月24日 10:30-11:30")
             + m("收到👌", **me)
             + f'<div class="t">08:47</div>'
             + m("不好意思密码打错了，是 2508，后两位反了")
             + m("另外会议号不变，开头记得是 865 不是 856")
             + m("ok 我 10:25 进", **me))
    chat_page("o009", "林晓舟", inner)
    q("o009", "这次评审会的入会密码是多少？", ["2508"], "field",
      "先发了 2580，今早更正为 2508；只看第一次会答错")
    q("o009", "会议号是多少？", ["865 2190 3347", "86521903347"], "read", "11 位数字分三段，后面又有「865 不是 856」的提醒干扰")


def o010():
    def tr(amt, note, who, av, ch, got=True):
        st = "已收款" if got else "请收款"
        me = who == "我"
        wh = "" if me else '<div class="who">' + who + '</div>'
        return (f'<div class="m{" me" if me else ""}"><div class="av" style="background:{av}">{ch}</div><div>{wh}'
                f'<div class="tr{" got" if got else ""}"><div class="tt"><span class="yi">¥</span><div><b>¥{amt}</b><div>{st}</div></div></div>'
                f'<div class="tf">转账 · {note}</div></div></div></div>')
    inner = ('<div class="t">昨天 20:31</div>'
             + m("今天场地 4 小时 ¥180，球 ¥36，一共 ¥216，4 个人每人 ¥54，直接转我就行", who="阿杰", av="#4f8a5b", ch="杰")
             + tr("54.00", "羽毛球AA", "圆圆", "#c56b8a", "圆")
             + m("收到～", who="阿杰", av="#4f8a5b", ch="杰")
             + tr("45.00", "先转一部分", "老周", "#6a6fb3", "周")
             + m("先转 45，剩下 9 块明天给你，零钱不够了😂", who="老周", av="#6a6fb3", ch="周")
             + '<div class="t">昨天 22:02</div>'
             + tr("54.00", "AA", "我", "#d98c5f", "我")
             + m("下周一还是 7 点？", who="圆圆", av="#c56b8a", ch="圆"))
    css = """.tr{width:230px;border-radius:10px;background:#5b6ee8;color:#fff;overflow:hidden}.tr.got{background:#8d9af0}
.tt{display:flex;gap:10px;align-items:center;padding:10px 12px}.yi{width:34px;height:34px;border:2px solid #fff;border-radius:50%;text-align:center;line-height:30px;font-weight:700}
.tt b{font-size:16px}.tt div div{font-size:12px}.tf{background:#fff;color:#999;font-size:11px;padding:3px 12px}"""
    chat_page("o010", "羽毛球搭子(4)", inner, css)
    q("o010", "老周转了多少钱？", ["¥45.00", "45", "45.00", "45元", "¥45"], "field",
      "每人应付 54，老周只转了 45；转账卡片上的金额是浅色底上的白字")
    q("o010", "聊天里一共有几笔转账？", ["3", "3笔", "三笔"], "count",
      "三张转账卡片（圆圆、老周、我），文字里提到的金额不算")


def o011():
    msgs = [("左", "行旅出行·小鹿管家", "陈先生您好，您预订的成都酒店已确认，信息如下：", "10:02"),
            ("左", "行旅出行·小鹿管家", "订单号：TR20261121-0886<br>酒店确认号：HTL-58306174<br>酒店：成都 · 锦岚花园酒店<br>房型：高级大床房（无窗）→ 已为您免费升级为 <b>行政大床房</b><br>入住：11月28日（周六）14:00 后<br>离店：11月30日（周一）12:00 前<br>共 2 晚 · 已付 ¥1,036.00", "10:02"),
            ("右", "我", "好的谢谢，能开发票吗？", "10:05"),
            ("左", "行旅出行·小鹿管家", "可以的，离店后在订单页「申请发票」即可，电子发票 1-3 个工作日发送到您的邮箱。前台办理入住时请出示确认号。", "10:06")]
    bub = ""
    for side, who, text, t in msgs:
        bub += (f'<div class="mm {"r" if side == "右" else ""}"><div class="aa">{who[0]}</div><div><div class="wh">{who} <span>{t}</span></div>'
                f'<div class="bb">{text}</div></div></div>')
    lst = [("行旅出行·小鹿管家", "前台办理入住时请出示确认号。", "10:06", "#12a594"),
           ("林晓舟", "ok 我 10:25 进", "08:51", "#7a9cc6"),
           ("羽毛球搭子(4)", "圆圆：下周一还是 7 点？", "昨天", "#4f8a5b"),
           ("妈妈", "[语音] 0:12", "昨天", "#c58a5f"),
           ("设计组", "陈一鸣：终稿我放共享盘了", "昨天", "#6a6fb3"),
           ("云帆网盘助手", "你的空间还剩 12%", "11/22", "#2f7cf6")]
    side = "".join(f'<div class="ci{" on" if i == 0 else ""}"><div class="ca" style="background:{c}">{n[0]}</div><div class="cn"><div><b>{n}</b><span>{t}</span></div><div class="cp">{p}</div></div></div>'
                   for i, (n, p, t, c) in enumerate(lst))
    inner = f"""<div class="im"><div class="ls"><div class="se">🔍 搜索</div>{side}</div>
<div class="cv"><div class="cvh">行旅出行·小鹿管家 <span>官方客服</span></div><div class="cvb">{bub}</div><div class="cvi">输入消息…</div></div></div>"""
    body = menubar("青信") + win(150, 70, 1100, 760, "青信", inner, "background:#e9e9ec")
    css = """
.im{display:flex;height:722px}.ls{width:280px;background:#f4f4f6;border-right:1px solid #ddd}.se{margin:10px;background:#e3e3e6;border-radius:6px;padding:5px 10px;font-size:12px;color:#888}
.ci{display:flex;gap:10px;padding:10px 12px}.ci.on{background:#dcdce0}.ca{width:40px;height:40px;border-radius:8px;color:#fff;text-align:center;line-height:40px;flex:none}
.cn{flex:1;min-width:0}.cn>div:first-child{display:flex;justify-content:space-between;font-size:13px}.cn span{font-size:11px;color:#999}.cp{font-size:12px;color:#888;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.cv{flex:1;display:flex;flex-direction:column}.cvh{height:50px;border-bottom:1px solid #e5e5e5;padding:0 20px;line-height:50px;font-weight:600}.cvh span{font-size:11px;color:#12a594;border:1px solid #12a594;border-radius:3px;padding:0 4px;font-weight:400}
.cvb{flex:1;padding:16px 24px;background:#f7f7f8}.cvi{height:120px;border-top:1px solid #e5e5e5;padding:14px 20px;color:#aaa;font-size:13px}
.mm{display:flex;gap:10px;margin-bottom:16px}.mm.r{flex-direction:row-reverse;text-align:right}.aa{width:34px;height:34px;border-radius:6px;background:#12a594;color:#fff;text-align:center;line-height:34px;flex:none}
.mm.r .aa{background:#d98c5f}.wh{font-size:11.5px;color:#999;margin-bottom:3px}.bb{display:inline-block;text-align:left;background:#fff;border:1px solid #e6e6e6;border-radius:8px;padding:9px 13px;font-size:13.5px;line-height:1.65;max-width:520px}
.mm.r .bb{background:#dceaff;border-color:#c5d9f5}
"""
    doc("o011", "desktop", body, css, full=False)
    q("o011", "办理入住时要出示的酒店确认号是多少？", ["HTL-58306174"], "read",
      "同一条消息里还有订单号 TR20261121-0886，两串都是字母+数字")
    q("o011", "酒店早餐几点开始供应？", ["图上没有"], "none", "页面只有入住和离店时间（14:00、12:00），没提早餐")


def o012():
    me = dict(me=True, av="#d98c5f", ch="我")
    cs = dict(av="#d6409f", ch="物")
    inner = ('<div class="t">11月22日 16:20</div>'
             + m("您好，保护壳颜色发错了，我买的雾蓝收到的是雾紫", **me)
             + m("非常抱歉给您带来不便～已为您登记换货，请按下面信息寄回：", **cs)
             + m("寄回地址：杭州 · 拾物售后仓 3 号门<br>收件人：售后组<br>电话：138 0000 2266<br>"
                 "<b>请在包裹内附纸条写上换货单号 RT61803972</b>，不用写订单号哦", **cs)
             + m("运费先垫付，收到后补您 ¥12 运费券", **cs)
             + '<div class="t">今天 09:58</div>'
             + m("寄出了，单号 XY60291847753", **me)
             + m("好的收到，仓库签收后 48 小时内处理✨", **cs))
    chat_page("o012", "拾物官方配件店", inner)
    q("o012", "寄回包裹里要附的换货单号是多少？", ["RT61803972"], "read",
      "加粗但混在一大段客服消息里；附近还有电话、寄出单号 XY60291847753 两串长号")


# ---------------------------------------------------------------- calendars

def o013():
    days = [("一", 23), ("二", 24), ("三", 25), ("四", 26), ("五", 27), ("六", 28), ("日", 29)]
    hrs = list(range(8, 22))
    ev = [(1, 9.5, 10, "站会", "#30a46c", ""), (1, 14, 15, "牙医复诊", "#e5484d", "云杉口腔 3楼305"),
          (2, 19, 21, "羽毛球", "#f5a524", "青澜体育馆"), (3, 10, 11, "周报", "#30a46c", ""),
          (3, 15, 16.5, "产品评审", "#2f7cf6", "B1-203"), (3, 13, 14, "午饭·小林", "#d6409f", ""),
          (4, 9.5, 10, "站会", "#30a46c", ""), (4, 16, 17, "交房租", "#8e8e93", ""),
          (5, 8, 9, "体检", "#12a594", ""), (6, 13, 15, "看展", "#6e56cf", "拾青美术馆")]
    H = 46
    cols = ""
    for i, (w, d) in enumerate(days):
        evs = "".join(f'<div class="e" style="top:{(s - 8) * H}px;height:{(e - s) * H - 2}px;background:{c}22;border-left:3px solid {c};color:{c}">'
                      f'<b>{n}</b>{"<br>" + loc if loc else ""}</div>' for di, s, e, n, c, loc in ev if di == i)
        cols += f'<div class="col{" td" if d == 24 else ""}">{evs}</div>'
    heads = "".join(f'<div class="dh{" td" if d == 24 else ""}"><small>{w}</small><b>{d}</b></div>' for w, d in days)
    lines = "".join(f'<div class="hl" style="top:{(h - 8) * H}px"><span>{h}:00</span></div>' for h in hrs)
    body = f"""{sb('10:24')}<div class="top"><span class="mo">‹ 2026年11月</span><span class="ic">🔍　＋</span></div>
<div class="heads"><div class="gut"></div>{heads}</div><div class="grid"><div class="gut"></div>{lines}<div class="cols">{cols}</div>
<div class="nowl" style="top:{(10.4 - 8) * H}px"></div></div>
<div class="tabs"><span>今天</span><span>日历</span><span>收件箱</span></div>"""
    css = f"""body{{background:#fff}}.top{{display:flex;justify-content:space-between;padding:4px 16px 8px;color:#30a46c;font-size:17px}}.top .mo{{font-weight:600}}
.heads{{display:flex;border-bottom:1px solid #e5e5e5;padding-bottom:6px}}.gut{{width:38px;flex:none}}.dh{{flex:1;text-align:center}}.dh small{{display:block;font-size:11px;color:#888}}.dh b{{font-size:17px;font-weight:500}}
.dh.td b{{background:#30a46c;color:#fff;border-radius:50%;display:inline-block;width:28px;height:28px;line-height:28px}}
.grid{{position:relative;height:{len(hrs) * H}px;display:flex}}.hl{{position:absolute;left:0;right:0;border-top:1px solid #f0f0f0}}.hl span{{font-size:9.5px;color:#999;position:relative;top:-7px;background:#fff;padding-right:2px}}
.cols{{position:absolute;left:38px;right:0;top:0;bottom:0;display:flex}}.col{{flex:1;position:relative;border-left:1px solid #f0f0f0}}.col.td{{background:#f4fbf6}}
.e{{position:absolute;left:1px;right:1px;border-radius:3px;font-size:9.5px;line-height:1.25;padding:2px 2px;overflow:hidden}}.e b{{font-size:10px}}
.nowl{{position:absolute;left:38px;right:0;border-top:2px solid #e5484d}}
.tabs{{position:absolute;top:790px;left:0;right:0;display:flex;justify-content:space-around;color:#30a46c;font-size:14px;background:#fafafa;border-top:1px solid #e5e5e5;padding:10px 0 20px}}"""
    doc("o013", "phone", body, css, full=False)
    q("o013", "这周四下午三点开始的日程是什么？", ["产品评审"], "field",
      "周视图每格很窄、字 10px；周四同一天还有 13:00 的「午饭·小林」和上午「周报」")
    q("o013", "今天的牙医复诊在哪个房间？", ["305", "3楼305", "305室", "3楼305室", "305房间"], "field",
      "地点挤在色块里两行小字「云杉口腔 3楼305」；今天=24 日周二")


def o014():
    days = [("周一", "11/23"), ("周二", "11/24"), ("周三", "11/25"), ("周四", "11/26"), ("周五", "11/27")]
    ev = [(0, 10, 11, "需求对齐", "会议室 C2-410", "#6e56cf"),
          (1, 9.5, 10, "站会", "线上", "#30a46c"), (1, 10.5, 11.5, "评审会", "线上 · 865 2190 3347", "#2f7cf6"),
          (1, 14, 15, "牙医复诊", "", "#e5484d"),
          (2, 10.5, 12, "预算复盘", "会议室 B1-302", "#f5a524"), (2, 15, 16, "1:1 · 陈一鸣", "会议室 C2-401", "#6e56cf"),
          (3, 10, 11, "周报", "", "#30a46c"), (3, 15, 16.5, "产品评审", "会议室 B1-203", "#2f7cf6"),
          (4, 10.5, 11.5, "设计走查", "会议室 B1-203", "#d6409f"), (4, 14, 15, "供应商沟通", "会议室 B2-230", "#12a594"),
          (4, 16, 17, "交房租", "", "#8e8e93")]
    H = 58
    cols = ""
    for i in range(5):
        cols += '<div class="col">' + "".join(
            f'<div class="e" style="top:{(s - 8) * H}px;height:{(e - s) * H - 3}px;background:{c}1f;border-left:3px solid {c}">'
            f'<b style="color:{c}">{n}</b><div>{"%d:%02d" % (int(s), (s % 1) * 60)}–{"%d:%02d" % (int(e), (e % 1) * 60)}</div><div>{loc}</div></div>'
            for d, s, e, n, loc, c in ev if d == i) + '</div>'
    heads = "".join(f'<div class="dh{" td" if dd == "11/24" else ""}">{w} <b>{dd}</b></div>' for w, dd in days)
    lines = "".join(f'<div class="hl" style="top:{(h - 8) * H}px"><span>{h}:00</span></div>' for h in range(8, 20))
    side = """<div class="mini"><b>2026年11月</b><div class="mg">一 二 三 四 五 六 日<br>　　　　　　　　　　　　1<br>2 3 4 5 6 7 8<br>9 10 11 12 13 14 15<br>16 17 18 19 20 21 22<br>23 <u>24</u> 25 26 27 28 29<br>30</div></div>
<div class="cl"><b>日历</b><div><i style="background:#2f7cf6"></i>工作</div><div><i style="background:#30a46c"></i>例会</div><div><i style="background:#6e56cf"></i>1:1</div><div><i style="background:#e5484d"></i>个人</div><div><i style="background:#8e8e93"></i>提醒</div></div>"""
    inner = f"""<div class="cal"><div class="sd">{side}</div><div class="mn"><div class="tool"><span class="seg"><i>日</i><i class="on">周</i><i>月</i><i>年</i></span><b>2026年11月 第48周</b></div>
<div class="heads"><div class="gut"></div>{heads}</div><div class="grid">{lines}<div class="cols">{cols}</div></div></div></div>"""
    body = menubar("青柚日历") + win(80, 44, 1280, 840, "", inner)
    css = f"""
.cal{{display:flex;height:802px}}.sd{{width:220px;background:#f5f5f7;border-right:1px solid #ddd;padding:16px;font-size:12px}}
.mg{{line-height:2;color:#555;margin:6px 0 20px;word-spacing:4px}}.mg u{{background:#e5484d;color:#fff;border-radius:50%;padding:1px 3px;text-decoration:none}}
.cl div{{margin:6px 0}}.cl i{{display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:6px}}
.mn{{flex:1;display:flex;flex-direction:column}}.tool{{display:flex;gap:20px;align-items:center;padding:10px 16px;font-size:14px}}.seg i{{font-style:normal;padding:2px 10px;border:1px solid #ccc;font-size:12px}}.seg .on{{background:#555;color:#fff}}
.heads{{display:flex;border-bottom:1px solid #ddd}}.gut{{width:56px}}.dh{{flex:1;padding:6px;font-size:13px;color:#555}}.dh.td{{color:#e5484d}}
.grid{{position:relative;flex:1}}.hl{{position:absolute;left:0;right:0;border-top:1px solid #eee}}.hl span{{font-size:10.5px;color:#999;position:relative;top:-8px;background:#fff;padding:0 4px}}
.cols{{position:absolute;left:56px;right:0;top:0;bottom:0;display:flex}}.col{{flex:1;border-left:1px solid #eee;position:relative}}
.e{{position:absolute;left:3px;right:3px;border-radius:4px;padding:3px 6px;font-size:11px;color:#444;line-height:1.35;overflow:hidden}}.e b{{font-size:12px}}"""
    doc("o014", "desktop", body, css, full=False)
    q("o014", "11 月 27 日上午 10:30 的会在哪个会议室？", ["B1-203", "会议室 B1-203", "B1-203会议室"], "field",
      "周三同一时段在 B1-302（2/3 互换），周四下午也在 B1-203，要对准 27 日那一列")


def o015():
    items = [("07:55", "航班 QL8317", "杭州 → 成都　T3 出发 · 座位 32K", "#2f7cf6", "✈"),
             ("10:40", "到达 成都", "行程约 2 小时 45 分钟", "#2f7cf6", "⌖"),
             ("14:00", "入住 锦岚花园酒店", "确认号 HTL-58306174 · 行政大床房", "#12a594", "🛏"),
             ("18:30", "晚饭 · 和小雨", "成都 · 竹巷小馆 2 楼包间「听雨」", "#d6409f", "🍲")]
    rows = "".join(f'<div class="it"><div class="tm">{t}</div><div class="ln" style="background:{c}"></div><div><div class="ti">{e} {n}</div><div class="su">{s}</div></div></div>'
                   for t, n, s, c, e in items)
    body = f"""{sb('10:24')}<div class="hd"><span class="g">‹ 11月</span><b>11月28日 周六</b><span class="g">今天 ＋</span></div>
<div class="strip"><span>一<b>23</b></span><span class="t">二<b>24</b></span><span>三<b>25</b></span><span>四<b>26</b></span><span>五<b>27</b></span><span class="s">六<b>28</b></span><span>日<b>29</b></span></div>
<div class="ad"><b>全天</b>　去成都 🧳</div><div class="list">{rows}</div>
<div class="wx">成都 · 周六　多云 9–15℃</div>"""
    css = """body{background:#fff}.hd{display:flex;justify-content:space-between;padding:6px 16px 10px;font-size:17px}.g{color:#30a46c;font-size:15px}
.strip{display:flex;justify-content:space-around;font-size:11px;color:#888;border-bottom:1px solid #eee;padding-bottom:8px}.strip span{text-align:center}.strip b{display:block;font-size:17px;color:#222;font-weight:500;width:32px;height:32px;line-height:32px}
.strip .t b{color:#30a46c}.strip .s b{background:#222;color:#fff;border-radius:50%}
.ad{padding:10px 16px;font-size:14px;border-bottom:1px solid #eee}.ad b{color:#888;font-weight:400;font-size:12px}
.list{padding:8px 16px}.it{display:flex;gap:12px;padding:12px 0;border-bottom:1px solid #f3f3f3}.tm{width:46px;font-size:14px;color:#555}.ln{width:4px;border-radius:2px}
.ti{font-size:16px;font-weight:500}.su{font-size:12.5px;color:#888;margin-top:3px}.wx{margin:12px 16px;font-size:12px;color:#999}"""
    doc("o015", "phone", body, css, full=False)
    q("o015", "11 月 28 日去成都坐的航班号是多少？", ["QL8317"], "read", "航班号和座位号 32K、T3 挨着，字母数字混排")
    q("o015", "这趟航班的登机口是几号？", ["图上没有"], "none", "只写了 T3 和座位 32K，没有登机口；T3 容易被当成答案")


# ---------------------------------------------------------------- notifications

def o016():
    ns = [("云帆网盘", "#2f7cf6", "帆", "现在", "", "【云帆网盘】验证码 730914，用于登录验证，5 分钟内有效。请勿泄露给他人。"),
          ("信息", "#34c759", "✉", "2分钟前", "10690 0000 3318", "【行旅出行】验证码 703914，您正在修改绑定手机，如非本人操作请忽略。"),
          ("青柚日历", "#30a46c", "柚", "10:00", "评审会", "10:30–11:30 · 线上 · 865 2190 3347"),
          ("小禾外卖", "#f5a524", "禾", "09:52", "骑手已取餐", "预计 10:35 送达，骑手 刘师傅 正在赶来"),
          ("顺路驿站", "#ff7a2f", "驿", "08:52", "包裹待取件", "取件码 6-3-8018 · 青柚小区东门驿站")]
    cards = "".join(f'<div class="n">{icon(c, bg, 36, 9, 17)}<div class="nb"><div class="nh"><b>{a}</b><span>{t}</span></div>'
                    f'{"<b>" + ti + "</b><br>" if ti else ""}{tx}</div></div>' for a, bg, c, t, ti, tx in ns)
    body = f"""{sb('10:24', '#fff', 58)}<div class="lock">🔒</div><div class="dt">11月24日 星期二</div><div class="clock">10:24</div>
<div class="nc">{cards}</div><div class="bot"><span>🔦</span><span>📷</span></div><div class="home" style="background:#fff;position:absolute;top:820px;left:128px"></div>"""
    css = """body{background:linear-gradient(170deg,#1d3557 0%,#457b9d 45%,#e09f7d 100%);color:#fff;position:relative;height:844px;overflow:hidden}
.lock{text-align:center;font-size:16px;margin-top:2px}.dt{text-align:center;font-size:18px;font-weight:500;margin-top:6px}.clock{text-align:center;font-size:84px;font-weight:600;line-height:1;margin-bottom:22px}
.nc{padding:0 10px}.n{display:flex;gap:10px;background:rgba(245,245,250,.78);color:#111;border-radius:20px;padding:11px 13px;margin-bottom:8px;font-size:14px;line-height:1.35}
.nb{flex:1}.nh{display:flex;justify-content:space-between}.nh span{color:#666;font-size:12.5px}
.bot{position:absolute;top:740px;left:46px;right:46px;display:flex;justify-content:space-between}.bot span{width:50px;height:50px;border-radius:50%;background:rgba(0,0,0,.3);text-align:center;line-height:50px;font-size:20px}"""
    doc("o016", "phone", body, css, full=False)
    q("o016", "云帆网盘发来的验证码是多少？", ["730914"], "read",
      "下一条行旅出行的验证码 703914 只差中间 3/0 的顺序")
    q("o016", "锁屏上一共有几条通知？", ["5", "5条", "五条"], "count", "五张通知卡片，来自不同 App，半透明底")


def o017():
    apps = [("青柚日历", "#30a46c", "柚", "3"), ("白鹭音乐", "#e5484d", "鹭", ""), ("相机", "#555", "◉", ""), ("小禾外卖", "#f5a524", "禾", "1"),
            ("墨点笔记", "#3a3a3c", "墨", "8"), ("天气", "#4ea8de", "☁", ""), ("拾物商城", "#d6409f", "物", "12"), ("时钟", "#111", "◷", ""),
            ("行旅出行", "#12a594", "旅", ""), ("云帆网盘", "#2f7cf6", "帆", "6"), ("计算器", "#ff9f0a", "±", ""), ("潮汐播客", "#6e56cf", "潮", ""),
            ("青信", "#0e9f6e", "信", "99+"), ("设置", "#8e8e93", "⚙", "1"), ("拾光相册", "#e8a400", "光", ""), ("小禾买菜", "#46a758", "菜", "")]
    grid = "".join(f'<div class="ap"><div class="ic" style="background:{bg}">{c}{"<i>" + b + "</i>" if b else ""}</div><div>{n}</div></div>'
                   for n, bg, c, b in apps)
    dock = "".join(f'<div class="ic" style="background:{bg}">{c}{"<i>" + b + "</i>" if b else ""}</div>'
                   for bg, c, b in [("#34c759", "✆", "2"), ("#34c759", "✉", ""), ("#2f7cf6", "◎", ""), ("#e5484d", "♪", "")])
    body = f"""{sb('10:24', '#fff')}<div class="wd"><div class="w1"><b>周二</b><div class="big">24</div><div class="sm">10:30 评审会<br>14:00 牙医复诊</div></div>
<div class="w2"><div>杭州</div><div class="big">12°</div><div class="sm">多云 · 8° / 15°</div></div></div>
<div class="grid">{grid}</div><div class="pg">● ○ ○</div><div class="dock">{dock}</div>"""
    css = """body{background:linear-gradient(200deg,#2a2d4a,#6b4f7a 50%,#c27c6a);color:#fff;height:844px;overflow:hidden;position:relative}
.wd{display:flex;gap:18px;padding:10px 24px}.wd>div{flex:1;height:150px;border-radius:20px;padding:12px 14px;background:rgba(255,255,255,.18)}.w1 b{color:#ff6961}
.big{font-size:38px;font-weight:300;line-height:1.1}.sm{font-size:11.5px;opacity:.9}
.grid{display:grid;grid-template-columns:repeat(4,1fr);gap:20px 0;padding:18px 18px}.ap{text-align:center;font-size:11px}
.ic{width:60px;height:60px;border-radius:14px;margin:0 auto 5px;position:relative;font-size:26px;line-height:60px;text-align:center;color:#fff;font-weight:600}
.ic i{position:absolute;right:-8px;top:-7px;background:#ff3b30;color:#fff;border-radius:11px;font-style:normal;font-size:13px;line-height:22px;min-width:22px;padding:0 6px;font-weight:500}
.pg{text-align:center;font-size:8px;letter-spacing:4px;margin-top:6px}.dock{position:absolute;top:732px;left:12px;right:12px;height:90px;border-radius:30px;background:rgba(255,255,255,.22);display:flex;justify-content:space-around;align-items:center}
.dock .ic{margin:0}"""
    doc("o017", "phone", body, css, full=False)
    q("o017", "主屏幕上（含底部 Dock）有几个图标带红色角标？", ["8", "8个", "八个"], "count",
      "网格 16 个图标里 7 个带角标，Dock 还有 1 个（电话）；数字 1、3、6、8、12、99+ 大小不一；Dock 里那个容易漏")
    q("o017", "拾物商城的角标数字是多少？", ["12"], "field", "角标小、贴在图标右上，和旁边 8、6 等相邻")


def o018():
    bn = [("青柚日历", "#30a46c", "柚", "现在", "设计评审", "11:00–12:00 · 会议室 C2-410"),
          ("邮件", "#2f7cf6", "✉", "3分钟前", "陈一鸣", "报销单 BX-2026-1187 已审批通过，款项 ¥2,316.50 将于 3 个工作日内到账。"),
          ("系统设置", "#8e8e93", "⚙", "14分钟前", "磁盘空间几乎已满", "启动磁盘仅剩 4.7 GB 可用空间。请删除一些文件以释放空间。")]
    cards = "".join(f'<div class="bn">{icon(c, bg, 34, 8, 16)}<div class="bt"><div class="bh"><b>{t}</b><span>{tm}</span></div>'
                    f'<div class="sm">{a}</div><div>{tx}</div></div></div>' for a, bg, c, tm, t, tx in bn)
    sheet = "".join(f'<tr><td>{i}</td>' + "".join(f"<td>{v}</td>" for v in r) + "</tr>"
                    for i, r in enumerate([("日期", "项目", "金额", "备注"), ("11/03", "打车", "86.00", "客户拜访"),
                                           ("11/07", "住宿", "1,280.00", "成都出差 2 晚"), ("11/08", "餐饮", "312.50", "招待"),
                                           ("11/12", "高铁", "638.00", "往返"), ("", "合计", "2,316.50", "")], 1))
    inner = f'<table class="xs">{sheet}</table>'
    body = menubar("表格", "文件 编辑 插入 格式 数据 窗口 帮助") + win(120, 90, 860, 520, "报销明细.xlsx", inner) + f'<div class="nc">{cards}</div>'
    css = """.nc{position:absolute;right:14px;top:40px;width:360px}
.bn{display:flex;gap:10px;background:rgba(246,246,248,.9);border-radius:16px;padding:11px 13px;margin-bottom:9px;font-size:12.5px;line-height:1.4;box-shadow:0 6px 20px rgba(0,0,0,.18)}
.bt{flex:1}.bh{display:flex;justify-content:space-between}.bh span{color:#888;font-size:11px}.sm{font-size:11px;color:#777}
.xs{border-collapse:collapse;font-size:13px;margin:0}.xs td{border:1px solid #e3e3e3;padding:5px 12px;min-width:90px}.xs td:first-child{background:#f3f3f3;color:#888;min-width:30px;text-align:center}"""
    doc("o018", "desktop", body, css, full=False)
    q("o018", "邮件通知里提到的报销单号是多少？", ["BX-2026-1187"], "read", "右上角通知横幅里 12.5px 的字，旁边还有金额 2,316.50")


# ---------------------------------------------------------------- bills

def o019():
    tx = [("11-23", "小禾外卖", "餐饮", "¥38.50"), ("11-22", "行旅出行", "交通", "¥126.00"), ("11-21", "云杉书店", "购物", "¥68.00"),
          ("11-19", "拾物商城", "购物", "¥67.80"), ("11-18", "青石数码官方店", "数码", "¥1,280.00"), ("11-17", "小禾买菜", "超市", "¥128.00"),
          ("11-16", "拾物商城 退款", "退款", "-¥35.90"), ("11-15", "加油 · 杭州青澜站", "加油", "¥300.00"), ("11-13", "青澄燃气", "缴费", "¥46.88")]
    rows = "".join(f'<div class="tx"><div class="d">{d}</div><div class="nm">{n}<small>{c} · 尾号 0618</small></div>'
                   f'<div class="am{" gr" if a.startswith("-") else ""}">{a}</div></div>' for d, n, c, a in tx)
    body = f"""{sb('10:24', '#fff')}<div class="nav" style="color:#fff"><span class="bk" style="color:#fff">‹</span>信用卡账单</div>
<div class="hero"><div class="bn">青岚银行 · 云杉白金卡（0618）</div><div class="lb">本期应还（11月账单）</div><div class="big">¥8,426.37</div>
<div class="r3"><div><small>最低还款</small>¥842.64</div><div><small>到期还款日</small>12月03日</div><div><small>账单日</small>每月 8 日</div></div>
<div class="btns"><span>分期还款</span><span class="w">立即还款</span></div></div>
<div class="card"><div class="h3">未出账单 <span>¥2,019.28 · 共 9 笔 ›</span></div>{rows}</div>"""
    css = """body{background:#f4f4f4}.sb,.nav{background:#1f3a5f}
.hero{background:linear-gradient(180deg,#1f3a5f,#2c5585);color:#fff;padding:6px 20px 22px}.bn{font-size:12.5px;opacity:.8}.lb{font-size:13px;margin-top:12px;opacity:.85}
.big{font-size:36px;font-weight:600;letter-spacing:.5px}.r3{display:flex;gap:24px;font-size:14px;margin-top:8px}.r3 small{display:block;font-size:11.5px;opacity:.7}
.btns{display:flex;gap:12px;margin-top:16px}.btns span{flex:1;text-align:center;border:1px solid rgba(255,255,255,.6);border-radius:20px;padding:7px}.btns .w{background:#fff;color:#1f3a5f;font-weight:600}
.card{background:#fff;margin:12px;border-radius:12px;padding:6px 14px}.h3{display:flex;justify-content:space-between;font-weight:600;padding:8px 0}.h3 span{font-weight:400;color:#999;font-size:12px}
.tx{display:flex;align-items:center;padding:9px 0;border-top:1px solid #f1f1f1;gap:12px}.d{font-size:12.5px;color:#888;width:40px}.nm{flex:1;font-size:14.5px}.nm small{display:block;font-size:11px;color:#aaa}
.am{font-size:15px;font-weight:500}.gr{color:#1a9b5a}"""
    doc("o019", "phone", body, css)
    q("o019", "11 月 18 号那笔消费是多少钱？", ["¥1,280.00", "1280", "1,280.00", "1280.00", "1280元", "¥1280", "¥1,280"], "field",
      "九笔按日期排，11-17 是 ¥128.00、11-19 是 ¥67.80，相邻行容易错位；1,280 与 128 也相近")
    q("o019", "这张卡本期最低还款额是多少？", ["¥842.64", "842.64", "842.64元", "¥842.64元"], "read", "小号副标题下的数字，旁边是应还 8,426.37（数字相似）")


def o020():
    body = f"""{sb('10:24')}<div class="nav"><span class="bk">‹</span>电费账单<span class="rt">历史</span></div>
<div class="card hd"><div class="ty">⚡ 居民用电</div><div class="hh">户号 <b>3301 0627 5819 4</b></div><div class="g">户名：陈**　地址：杭州市 青柚小区 7-2-1101</div></div>
<div class="card"><div class="per">账期 2026-10-11 至 2026-11-10</div><div class="amt"><small>本期应缴</small>¥130.25</div>
<div class="grid"><div><small>本期电量</small>286 度</div><div><small>峰段电量</small>171 度</div><div><small>谷段电量</small>115 度</div>
<div><small>上期示数</small>08562</div><div><small>本期示数</small>08848</div><div><small>阶梯档位</small>第一档</div></div>
<div class="ln"><span>峰电价</span><span>0.568 元/度</span></div><div class="ln"><span>谷电价</span><span>0.288 元/度</span></div>
<div class="ln"><span>缴费截止</span><span class="red">2026-12-15</span></div></div>
<div class="card"><div class="h3">近期账单</div><div class="ln"><span>2026年10月</span><span>¥136.42</span></div><div class="ln"><span>2026年9月</span><span>¥201.85</span></div><div class="ln"><span>2026年8月</span><span>¥268.09</span></div></div>
<div class="pay">立即缴费 ¥130.25</div><div class="fine">数据来源：城市e家 · 账单仅供参考，以供电单位出具为准</div>"""
    css = """.card{background:#fff;border-radius:12px;margin:0 12px 12px;padding:14px}.hd{background:linear-gradient(120deg,#0f8b6c,#22b28a);color:#fff}
.ty{font-size:13px;opacity:.9}.hh{font-size:15px;margin:6px 0}.hh b{font-size:19px;letter-spacing:1px}.hd .g{font-size:11.5px;opacity:.85}
.per{font-size:12px;color:#888}.amt{font-size:32px;font-weight:600;margin:6px 0 10px}.amt small{display:block;font-size:12px;color:#888;font-weight:400}
.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;background:#f7f8f9;border-radius:8px;padding:10px;font-size:15px}.grid small{display:block;font-size:11px;color:#999}
.ln{display:flex;justify-content:space-between;font-size:13px;color:#555;margin-top:9px}.red{color:#e5484d}.h3{font-weight:600}
.pay{margin:4px 12px;background:#0f8b6c;color:#fff;text-align:center;border-radius:22px;padding:11px;font-weight:600}.fine{text-align:center;font-size:10.5px;color:#aaa;margin:10px 0 20px}"""
    doc("o020", "phone", body, css)
    q("o020", "电费账单上的户号是多少？", ["3301 0627 5819 4", "3301062758194"], "read", "13 位数字分组，含 0/6/8 等")
    q("o020", "本期谷段用了多少度电？", ["115", "115度", "115 度", "115千瓦时", "115kWh"], "field",
      "3×2 小格子里 286、171、115 和示数 08562/08848 挤在一起")


def o021():
    hist = [("2026-11", "1468", "1503", "35", "102.55", "未缴"), ("2026-10", "1452", "1468", "16", "46.88", "已缴"),
            ("2026-09", "1444", "1452", "8", "23.44", "已缴"), ("2026-08", "1431", "1444", "13", "38.09", "已缴"),
            ("2026-07", "1419", "1431", "12", "35.16", "已缴"), ("2026-06", "1403", "1419", "16", "46.88", "已缴"),
            ("2026-05", "1381", "1403", "22", "64.46", "已缴")]
    rows = "".join(f'<tr><td>{a}</td><td>{b}</td><td>{c}</td><td>{d}</td><td>2.93</td><td>{e}</td><td class="{"u" if f == "未缴" else ""}">{f}</td></tr>' for a, b, c, d, e, f in hist)
    page = f"""<div class="url"><span>‹ ›</span><div class="ad">🔒 qingcheng-gas.example/bill/detail</div></div>
<div class="top"><b>青澄燃气 · 网上营业厅</b><span>账单查询</span><span>在线缴费</span><span>报修</span><span class="r">用户号 8810 2264 07 ｜ 退出</span></div>
<div class="body"><div class="sum"><div><small>本期应缴（元）</small><b>102.55</b></div><div><small>抄表日期</small>2026-11-15</div><div><small>上期读数</small>1468</div><div><small>本期读数</small>1503</div><div><small>用气量</small>35 m³</div><div><small>缴费截止</small>2026-12-10</div></div>
<h4>历史账单（近 7 期）</h4><table><tr class="th"><td>账期</td><td>上期读数</td><td>本期读数</td><td>用气量（m³）</td><td>单价（元/m³）</td><td>金额（元）</td><td>状态</td></tr>{rows}</table>
<p class="ft">注：第一档年用气量 0–400 m³，单价 2.93 元/m³。如对读数有疑问请于缴费截止日前申请复核。</p></div>"""
    body = menubar("浏览器", "文件 编辑 显示 历史记录 书签 窗口 帮助") + win(150, 50, 1140, 820, "账单详情 - 青澄燃气", page)
    css = """.url{height:40px;background:#f5f5f7;display:flex;align-items:center;gap:16px;padding:0 16px;border-bottom:1px solid #ddd;color:#888}.ad{flex:1;background:#fff;border-radius:7px;padding:4px 12px;font-size:13px;color:#555}
.top{display:flex;gap:26px;align-items:center;padding:12px 30px;background:#0b5c8a;color:#fff;font-size:14px}.top b{font-size:18px;margin-right:20px}.top .r{margin-left:auto;font-size:12.5px;opacity:.85}
.body{padding:20px 30px}.sum{display:flex;gap:40px;background:#f2f7fb;border:1px solid #d6e6f2;border-radius:8px;padding:16px 22px;font-size:15px}.sum small{display:block;font-size:12px;color:#7b8a96}.sum b{font-size:26px;color:#d9480f}
h4{margin:22px 0 10px;font-size:15px}table{border-collapse:collapse;width:100%;font-size:13px}td{border-bottom:1px solid #eee;padding:8px 10px}.th td{background:#f5f6f8;color:#666}.u{color:#d9480f}
.ft{font-size:11.5px;color:#999;margin-top:14px}"""
    doc("o021", "desktop", body, css, full=False)
    q("o021", "2026 年 9 月那期用了多少立方米燃气？", ["8", "8 m³", "8立方米", "8m³", "8方", "8立方"], "field",
      "七行历史表，9 月是 8，上下两行是 16、13；读数列 1444/1452 也是数字，容易取错列")


def o022():
    body = f"""{sb('09:13')}<div class="nav"><span class="bk">‹</span>缴费结果</div>
<div class="ok"><div class="ck">✓</div><b>缴费成功</b><div class="am">¥46.15</div><div class="g">水费 · 杭州青澜水务</div></div>
<div class="card"><div class="ln"><span>户号</span><span>0571-2093-886</span></div><div class="ln"><span>户名</span><span>陈**</span></div>
<div class="ln"><span>账期</span><span>2026年9–10月</span></div><div class="ln"><span>用水量</span><span>13 吨</span></div>
<div class="ln"><span>水价</span><span>3.55 元/吨（含污水处理费）</span></div><div class="ln"><span>支付方式</span><span>储蓄卡（尾号 3071）</span></div>
<div class="ln"><span>缴费时间</span><span>2026-11-24 09:12:33</span></div><div class="ln"><span>缴费单号</span><span>SF2611240093715</span></div>
<div class="ln"><span>交易流水</span><span>4200 0026 1124 0912 5508</span></div></div>
<div class="tip">电子缴费凭证可在「我的 - 缴费记录」中下载</div><div class="bt2"><span>完成</span><span class="o">分享凭证</span></div>"""
    css = """.ok{text-align:center;padding:22px 0}.ck{width:58px;height:58px;border-radius:50%;background:#1a9b5a;color:#fff;font-size:32px;line-height:58px;margin:0 auto 10px}
.ok b{font-size:18px}.am{font-size:32px;font-weight:600;margin:4px 0}.g{color:#888;font-size:13px}
.card{background:#fff;border-radius:12px;margin:0 14px;padding:4px 14px 12px}.ln{display:flex;justify-content:space-between;font-size:13.5px;margin-top:11px}.ln span:first-child{color:#888}
.tip{text-align:center;font-size:11.5px;color:#aaa;margin:14px}.bt2{display:flex;gap:12px;margin:10px 14px}.bt2 span{flex:1;text-align:center;border:1px solid #ccc;border-radius:22px;padding:10px;background:#fff}.bt2 .o{background:#1a9b5a;color:#fff;border-color:#1a9b5a}"""
    doc("o022", "phone", body, css, full=False)
    q("o022", "这次水费的缴费单号是多少？", ["SF2611240093715"], "read", "下面紧挨着更长的交易流水号，两串都以日期 261124 相关数字组成")
    q("o022", "这张水费单的滞纳金是多少？", ["图上没有"], "none", "只有金额、水价、用水量，没有滞纳金一项")


def o023():
    rows = [("11/09", "11/10", "小禾外卖", "0618", "42.30"), ("11/09", "11/10", "行旅出行 网约车", "0816", "27.60"),
            ("11/10", "11/11", "云杉书店", "0618", "68.00"), ("11/11", "11/12", "拾物商城", "0816", "239.00"),
            ("11/12", "11/13", "拾物商城", "0618", "129.00"), ("11/12", "11/13", "白鹭音乐 会员连续包月", "0816", "15.00"),
            ("11/12", "11/14", "小禾买菜", "0618", "86.40"), ("11/13", "11/14", "青澄燃气 代扣", "0618", "46.88"),
            ("11/14", "11/15", "青柚咖啡", "0816", "32.00"), ("11/15", "11/16", "加油 杭州青澜站", "0618", "300.00"),
            ("11/16", "11/17", "退货退款 拾物商城", "0618", "-35.90"), ("11/17", "11/18", "小禾买菜", "0816", "128.00"),
            ("11/18", "11/19", "青石数码官方店", "0618", "1,280.00"), ("11/19", "11/20", "拾物商城", "0618", "67.80"),
            ("11/20", "11/21", "还款 谢谢", "", "-6,000.00")]
    tr = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td><td>{d}</td><td class='n'>{e}</td></tr>" for a, b, c, d, e in rows)
    pdf = f"""<div class="tool">◧ ⌕　交易明细_20261121.pdf　第 1 / 1 页　－ 100% ＋</div><div class="pv"><div class="pg">
<div class="ph"><b>青岚银行信用卡 未出账交易明细</b><span>截至 2026/11/21　客户：陈**</span></div>
<div class="sec">交易明细 Transaction Details（人民币）</div><table><tr class="th"><td>交易日<br>Trans Date</td><td>记账日<br>Post Date</td><td>交易摘要 Description</td><td>卡号末四位<br>Card No.</td><td class="n">金额<br>Amount</td></tr>{tr}</table>
<div class="pf">本明细仅供参考，以正式账单为准 · 第 1 页</div></div></div>"""
    body = menubar("预览", "文件 编辑 显示 前往 工具 窗口 帮助") + win(250, 40, 940, 850, "交易明细_20261121.pdf", pdf)
    css = """.tool{height:30px;background:#f0f0f2;border-bottom:1px solid #ddd;font-size:12px;color:#666;padding:6px 16px}
.pv{background:#7f7f84;height:782px;padding:20px 0}.pg{background:#fff;width:760px;margin:0 auto;padding:30px 40px;height:760px;font-family:"Songti SC","PingFang SC",serif}
.ph{display:flex;justify-content:space-between;align-items:flex-end;border-bottom:2px solid #1f3a5f;padding-bottom:6px}.ph b{font-size:18px;color:#1f3a5f}.ph span{font-size:10.5px;color:#555}
.sec{font-size:12px;margin:14px 0 6px;font-weight:700}table{width:100%;border-collapse:collapse;font-size:12.5px}td{padding:4px 6px;border-bottom:.5px solid #ccc}.th td{background:#e9edf2;font-size:10px;line-height:1.25}
.n{text-align:right}.pf{text-align:center;font-size:9.5px;color:#999;margin-top:20px}"""
    doc("o023", "desktop", body, css, full=False)
    q("o023", "交易明细里，卡号末四位 0816、交易日 11/12 的那笔金额是多少？", ["15.00", "15", "¥15.00", "15元", "¥15"], "field",
      "两张卡 0618/0816（6、8 互换）；11/12 交易日有三笔，另有一笔 0816 的记账日是 11/12（239.00）；1 倍图上 12.5px 宋体")


# ---------------------------------------------------------------- posters

def o024():
    body = f"""<div class="p"><div class="sun"></div><div class="yr">2026</div>
<div class="t1">潮汐</div><div class="t2">TIDE MUSIC<br>FESTIVAL</div>
<div class="dt">12.19 SAT<br>— 12.20 SUN</div>
<div class="lu">海盐乐队 ✦ 晚风合唱团 ✦ 迷途鲸<br>七号公路 ✦ Kiko Lin ✦ 夜航星 ✦ 白噪音</div>
<div class="vn">厦门 · 拾贝湾露天剧场</div>
<div class="tk"><div><small>早鸟</small>¥220</div><div><small>预售</small>¥280</div><div><small>现场</small>¥380</div><div class="dbl"><small>双日通票</small>¥480</div></div>
<div class="fp">* 早鸟票 12月1日 23:59 截止，限量 2000 张　* 1.2 米以下儿童免票　* 主办：潮汐文化 tide-fest.example</div></div>"""
    css = """body{width:390px;background:#0b1b3a}.p{position:relative;height:844px;overflow:hidden;background:radial-gradient(circle at 70% 20%,#ff8a5b 0,#d64575 30%,#3b1f6b 62%,#0b1b3a 100%);color:#fff}
.sun{position:absolute;right:-60px;top:40px;width:260px;height:260px;border-radius:50%;background:radial-gradient(#ffd27a,#ff8a5b 70%,transparent 71%);opacity:.7}
.yr{position:absolute;left:24px;top:40px;font-family:Menlo,monospace;font-size:15px;letter-spacing:8px;opacity:.8}
.t1{position:absolute;left:18px;top:70px;font-size:132px;font-weight:900;line-height:1;transform:rotate(-8deg);transform-origin:left;letter-spacing:-4px;
background:linear-gradient(180deg,#fff,#ffe1a8);-webkit-background-clip:text;color:transparent}
.t2{position:absolute;left:30px;top:250px;font-family:"Hiragino Sans GB";font-weight:700;font-size:34px;line-height:1.05;letter-spacing:3px;transform:rotate(-8deg);transform-origin:left;-webkit-text-stroke:1.2px #fff;color:transparent}
.dt{position:absolute;right:20px;top:360px;text-align:right;font-family:Menlo,monospace;font-size:26px;font-weight:700;line-height:1.2;transform:rotate(-8deg)}
.lu{position:absolute;left:22px;right:22px;top:470px;font-size:15px;line-height:1.8;font-weight:600;letter-spacing:1px}
.vn{position:absolute;left:22px;top:548px;font-size:14px;border:1.5px solid #fff;padding:3px 10px;border-radius:2px}
.tk{position:absolute;left:22px;right:22px;top:604px;display:flex;gap:8px;transform:rotate(-3deg)}.tk div{flex:1;background:rgba(255,255,255,.14);border-radius:6px;padding:6px 8px;font-size:21px;font-weight:800;font-family:Menlo,monospace}
.tk small{display:block;font-size:11px;font-weight:400;font-family:"PingFang SC";opacity:.85}.tk .dbl{background:#ffd27a;color:#3b1f6b}
.fp{position:absolute;left:22px;right:22px;top:770px;font-size:9.5px;line-height:1.5;color:rgba(255,255,255,.62)}"""
    doc("o024", "phone", body, css, full=False)
    q("o024", "音乐节的双日通票多少钱？", ["¥480", "480", "480元", "480.00"], "field", "四种票价斜排成一排，等宽字体；早鸟/预售/现场/双日只靠上方 11px 小标签区分")
    q("o024", "早鸟票什么时候截止？", ["12月1日 23:59", "12月1日23:59", "12.1 23:59", "12-01 23:59", "12/1 23:59", "12月01日 23:59", "12月1日晚上11:59", "2026年12月1日 23:59"], "field",
      "海报最底下 9.5px 半透明小字，和演出日期 12.19/12.20 不同")


def o025():
    body = """<div class="p"><div class="mt"></div><div class="mt2"></div>
<div class="tt">山川入梦</div><div class="st">青绿山水数字艺术展</div>
<div class="seal">拾青</div>
<div class="info"><div class="d">2026.11.28 — 2027.02.16</div>
<div>开放时间　09:30—17:00（16:30 停止入场）</div><div>周一闭馆（法定节假日除外）</div>
<div>苏州 · 拾青美术馆 2 号厅</div><div class="pr">成人 ¥68　学生 ¥34　65 岁以上免费</div></div>
<div class="en">DREAMING IN MOUNTAINS &amp; RIVERS · DIGITAL EXHIBITION</div></div>"""
    css = """body{width:390px}.p{position:relative;height:844px;overflow:hidden;background:#f1ece0;color:#1d3b36;font-family:"Songti SC","PingFang SC",serif}
.mt{position:absolute;left:-40px;right:-40px;bottom:250px;height:260px;background:linear-gradient(170deg,#4f8f7a,#1f5b55);clip-path:polygon(0 100%,18% 30%,30% 60%,48% 5%,66% 55%,80% 25%,100% 100%);opacity:.85}
.mt2{position:absolute;left:-40px;right:-40px;bottom:220px;height:180px;background:linear-gradient(170deg,#9cc3a8,#4f8f7a);clip-path:polygon(0 100%,12% 50%,35% 80%,58% 30%,75% 70%,92% 40%,100% 100%);opacity:.9}
.tt{position:absolute;right:36px;top:46px;writing-mode:vertical-rl;font-size:68px;font-weight:900;letter-spacing:10px;color:#13312c}
.st{position:absolute;right:130px;top:60px;writing-mode:vertical-rl;font-size:17px;letter-spacing:6px;color:#3a5f57}
.seal{position:absolute;right:150px;top:270px;width:42px;height:42px;background:#b8322a;color:#f6e8d0;font-size:15px;line-height:1.1;padding:4px;writing-mode:vertical-rl;text-align:center;border-radius:3px}
.info{position:absolute;left:26px;right:26px;top:620px;font-size:13px;line-height:1.8;font-family:"PingFang SC"}.info .d{font-family:Menlo,monospace;font-size:20px;font-weight:700;letter-spacing:1px;color:#13312c}
.pr{font-size:11.5px;color:#5c7a73}.en{position:absolute;left:26px;bottom:20px;font-size:9px;letter-spacing:2px;color:#8a9b95;font-family:Menlo,monospace}"""
    doc("o025", "phone", body, css, full=False)
    q("o025", "这个展览每天几点停止入场？", ["16:30", "下午4点半", "下午四点半", "16点30", "下午4:30", "4:30", "16点半"], "field", "括号里的小字，紧挨开放时间 09:30—17:00；标题是竖排宋体")


def o026():
    body = """<div class="p"><div class="no">NO.37</div><div class="k">云杉夜读</div><div class="tt">城市<br>与河流</div>
<div class="sp">主讲　<b>宋知远</b><span>城市史研究者 ·《水边的城》作者</span></div>
<div class="bx"><div><small>时间</small>2026.12.05　周六　19:00–21:00</div><div><small>地点</small>成都 · 云杉书店 2 楼 活动区</div><div><small>名额</small>60 人　扫码报名</div></div>
<div class="qr"></div><div class="fn">报名截止：12月3日 18:00 ｜ 现场请勿拍照录像 ｜ 迟到 15 分钟以上名额将释放给候补读者</div></div>"""
    css = """body{width:390px}.p{position:relative;height:844px;overflow:hidden;background:#1e2a24;color:#e9e2cf}
.no{position:absolute;left:24px;top:30px;font-family:Menlo,monospace;font-size:13px;letter-spacing:4px;color:#c9a96e}
.k{position:absolute;left:24px;top:56px;font-size:18px;letter-spacing:12px;color:#c9a96e}
.tt{position:absolute;left:20px;top:110px;font-family:"Songti SC",serif;font-size:96px;font-weight:900;line-height:1.05;color:#f3ecd8;transform:rotate(-4deg);transform-origin:left}
.sp{position:absolute;left:24px;top:360px;font-size:15px}.sp b{font-size:24px;margin-right:8px}.sp span{display:block;font-size:12px;color:#a9a38f;margin-top:4px}
.bx{position:absolute;left:24px;right:24px;top:450px;border-top:1px solid #c9a96e;border-bottom:1px solid #c9a96e;padding:10px 0;font-size:14px;line-height:2.1}.bx small{color:#c9a96e;margin-right:14px;font-size:12px}
.qr{position:absolute;right:24px;top:600px;width:92px;height:92px;background:repeating-conic-gradient(#e9e2cf 0 25%,#1e2a24 0 50%) 0 0/12px 12px;border:5px solid #e9e2cf}
.fn{position:absolute;left:24px;right:24px;top:760px;font-size:10px;color:#8f8a78;line-height:1.6}"""
    doc("o026", "phone", body, css, full=False)
    q("o026", "这场讲座限多少人参加？", ["60", "60人", "60 人", "六十人", "60名"], "field", "「名额」小标签后的数字，海报上还有 NO.37、15 分钟等数字干扰")
    q("o026", "这场讲座的门票多少钱？", ["图上没有"], "none", "海报没写价格（只写名额和扫码报名）；答「免费」算错")


def o027():
    body = f"""{sb('10:24', '#fff')}<div class="srch"><span>🔍 QX-7 Pro 保护壳</span></div>
<div class="bn"><div class="tag">双12 · 年终好价预热</div><div class="big">满<b>300</b>减<b>45</b></div><div class="big2">满 600 减 100</div>
<div class="cp"><div class="l"><small>全场通用券口令</small><b>QX12-B8K6</b></div><div class="r">立即<br>领取</div></div>
<div class="fp">领券时间 12.08 00:00 – 12.12 23:59 · 每人限领 1 张 · 不与店铺券叠加 · 最终解释权归拾物商城</div></div>
<div class="cats"><span>🍎<br>生鲜</span><span>📱<br>数码</span><span>👗<br>服饰</span><span>🏠<br>家居</span><span>💄<br>美妆</span></div>
<div class="feed"><div class="it"><div class="im"></div>QX-7 Pro 液态硅胶壳<b>¥39.90</b></div><div class="it"><div class="im" style="background:#e6d3c1"></div>编织数据线 1.5m<b>¥14.90</b></div></div>"""
    css = """body{background:#f5f5f5}.sb{background:#e8364e}.srch{background:#e8364e;padding:4px 14px 12px}.srch span{display:block;background:#fff;border-radius:18px;padding:6px 14px;font-size:13px;color:#999}
.bn{margin:10px;border-radius:14px;background:linear-gradient(140deg,#ff3d5a,#ff8a3d);color:#fff;padding:16px 18px;position:relative;overflow:hidden}
.tag{display:inline-block;background:#fff2;border-radius:10px;padding:2px 10px;font-size:12px}.big{font-size:40px;font-weight:900;font-style:italic;transform:skewX(-8deg);margin-top:6px}.big b{font-size:60px;color:#fff6b0;font-family:"Hiragino Sans GB"}
.big2{font-size:20px;font-weight:700;font-style:italic;opacity:.92}
.cp{display:flex;background:#fff8e1;color:#c0392b;border-radius:10px;margin-top:14px;overflow:hidden}.cp .l{flex:1;padding:8px 14px}.cp small{display:block;font-size:11px;color:#a66}.cp b{font-family:Menlo,monospace;font-size:24px;letter-spacing:2px}
.cp .r{background:#ffcf4a;color:#a6261a;width:64px;text-align:center;padding-top:12px;font-weight:700;font-size:14px;border-left:2px dashed #e8a}
.fp{font-size:9.5px;opacity:.78;margin-top:10px;line-height:1.5}
.cats{display:flex;justify-content:space-around;background:#fff;margin:0 10px;border-radius:12px;padding:12px 0;font-size:12px;text-align:center;line-height:1.8}
.feed{display:flex;gap:10px;margin:10px}.it{flex:1;background:#fff;border-radius:10px;padding:8px;font-size:12.5px}.it b{display:block;color:#e8364e}.im{height:150px;background:#c9d6e3;border-radius:6px;margin-bottom:6px}"""
    doc("o027", "phone", body, css, full=False)
    q("o027", "横幅上的全场通用券口令是什么？", ["QX12-B8K6"], "read", "等宽粗体，B/8、6/b 形似，B8 紧挨")


# ---------------------------------------------------------------- terminals and errors

TERM_CSS = """.term{background:#1e1f24;color:#d7dae0;font-family:Menlo,monospace;font-size:13px;line-height:1.55;padding:10px 14px;height:100%;white-space:pre}
.pr{color:#7ec699}.dim{color:#7f848e}.err{color:#ff6b6b}.yl{color:#e5c07b}.bl{color:#61afef}"""


def o028():
    t = """<span class="pr">chen@qxbook qingyou-api %</span> python3 -m app.server --port 8017
<span class="dim">[2026-11-24 10:21:07] INFO </span> loading config from config/dev.toml
<span class="dim">[2026-11-24 10:21:07] INFO </span> workers=4 pool_size=12 debug=true
<span class="dim">[2026-11-24 10:21:07] INFO </span> connecting to db qingyou_dev@127.0.0.1:5433
<span class="dim">[2026-11-24 10:21:10] </span><span class="yl">WARN </span> retry 1/3 ...
<span class="dim">[2026-11-24 10:21:13] </span><span class="yl">WARN </span> retry 2/3 ...
<span class="dim">[2026-11-24 10:21:16] </span><span class="yl">WARN </span> retry 3/3 ...
Traceback (most recent call last):
  File "/Users/chen/work/qingyou-api/app/server.py", line 64, in &lt;module&gt;
    main()
  File "/Users/chen/work/qingyou-api/app/server.py", line 58, in main
    app = create_app(cfg)
  File "/Users/chen/work/qingyou-api/app/models.py", line 218, in create_app
    pool = Pool(cfg.db_url, size=cfg.pool_size)
  File "/Users/chen/work/qingyou-api/app/db.py", line 81, in __init__
    raise ConnectionError(f"cannot connect to {host}:{port}")
<span class="err">ConnectionError: cannot connect to 127.0.0.1:5433 (connection refused)</span>
<span class="pr">chen@qxbook qingyou-api %</span> <span style="background:#d7dae0">&nbsp;</span>"""
    body = (menubar("终端", "Shell 编辑 显示 窗口 帮助")
            + win(160, 70, 1080, 560, "qingyou-api — python3 — 128×30", f'<div class="term">{t}</div>', "background:#2b2c31;color:#bbb;border-color:#111"))
    doc("o028", "desktop", body, TERM_CSS, full=False)
    q("o028", "报错最后一行说连不上的是哪个端口？", ["5433", "127.0.0.1:5433"], "field", "命令行里还有 --port 8017；等宽小字，深色底")
    q("o028", "models.py 是在第几行出的错？", ["218", "第218行", "218行", "line 218"], "field", "调用栈四层，行号 64、58、218、81 各属不同文件")


def o029():
    note = """<div class="nt"><div class="ns"><b>墨点笔记</b><div class="on">全部笔记 128</div><div>工作 41</div><div>读书 23</div><div>旅行 9</div><div>回收站</div></div>
<div class="nl"><div class="n1 on"><b>成都行程</b><small>11/23 · 11月28日 07:55 航班…</small></div><div class="n1"><b>年会流程</b><small>11/22 · 开场 5 分钟…</small></div><div class="n1"><b>城市与河流 笔记</b><small>11/18</small></div></div>
<div class="ne"><h3>成都行程</h3><p>11/28 早上出发，记得带充电宝<br>11/29 去云杉湖看灯会<br>11/30 中午退房</p></div></div>"""
    dlg = """<div class="dlg"><div class="ic">⚠️</div><b>无法同步笔记</b><p>同步时出现问题（错误代码 0x8007045D）。请检查网络连接后重试。若问题持续存在，请联系客服并提供下面的信息。</p>
<div class="sm">同步服务 v3.12.4 · 请求 ID 9c1e-77b0-4a2f · 2026-11-24 10:19</div><div class="bb"><span>查看日志</span><span class="pri">重试</span></div></div>"""
    body = menubar("墨点笔记") + win(170, 70, 1100, 720, "墨点笔记", note + dlg)
    css = """.nt{display:flex;height:682px}.ns{width:190px;background:#2d2d30;color:#ccc;padding:14px;font-size:13px;line-height:2.2}.ns b{color:#fff}.ns .on{color:#fff;background:#444;border-radius:5px;padding-left:6px}
.nl{width:260px;border-right:1px solid #e3e3e3}.n1{padding:12px 16px;border-bottom:1px solid #eee;font-size:13.5px}.n1 small{display:block;color:#999;font-size:11.5px}.n1.on{background:#fff4d6}
.ne{flex:1;padding:24px 34px;font-size:14px;line-height:1.9}.ne h3{font-size:22px;margin-bottom:10px}
.dlg{position:absolute;left:370px;top:190px;width:360px;background:#f2f2f4;border-radius:12px;box-shadow:0 20px 50px rgba(0,0,0,.35);padding:20px 22px 16px;text-align:center;font-size:13px}
.dlg .ic{font-size:40px}.dlg b{display:block;font-size:14px;margin:6px 0}.dlg p{line-height:1.5;color:#333}.dlg .sm{font-size:10.5px;color:#8a8a8e;margin:10px 0 14px}
.bb{display:flex;gap:10px}.bb span{flex:1;background:#fff;border:1px solid #ccc;border-radius:6px;padding:4px}.bb .pri{background:#2f7cf6;color:#fff;border-color:#2f7cf6}"""
    doc("o029", "desktop", body, css, full=False)
    q("o029", "弹窗里的错误代码是什么？", ["0x8007045D"], "read", "十六进制串含 0 与 D、x 与 X；附近还有版本号和请求 ID")


def o030():
    body = f"""{sb('10:24')}<div class="nav"><span class="bk">✕</span>收银台</div>
<div class="box"><div class="x">!</div><b>支付失败</b><p>银行卡交易受限，请更换支付方式或稍后再试</p>
<div class="kv"><div><span>订单金额</span><span>¥129.00</span></div><div><span>商户</span><span>拾物商城</span></div><div><span>支付方式</span><span>储蓄卡（尾号 3071）</span></div></div>
<div class="code">错误码：E-20416<br>请求 ID：7f3a9c0e-21b8-4d6e<br>2026-11-24 10:23:56</div></div>
<div class="btn">更换支付方式</div><div class="lk">联系客服</div>"""
    css = """.box{margin:30px 16px 0;background:#fff;border-radius:14px;padding:26px 18px 16px;text-align:center}.x{width:56px;height:56px;border-radius:50%;background:#ff9f0a;color:#fff;font-size:34px;font-weight:700;line-height:56px;margin:0 auto 10px}
.box b{font-size:19px}.box p{font-size:13px;color:#777;margin:6px 0 18px}.kv div{display:flex;justify-content:space-between;font-size:13.5px;margin:9px 0}.kv span:first-child{color:#888}
.code{margin-top:16px;font-size:10.5px;color:#b0b0b5;line-height:1.6;text-align:left;border-top:1px dashed #e3e3e3;padding-top:10px}
.btn{margin:22px 16px 0;background:#2f7cf6;color:#fff;text-align:center;border-radius:24px;padding:12px;font-size:16px}.lk{text-align:center;color:#2f7cf6;font-size:14px;margin-top:14px}"""
    doc("o030", "phone", body, css, full=False)
    q("o030", "支付失败页上的错误码是多少？", ["E-20416"], "read", "10.5px 浅灰小字，混在请求 ID 和时间里")


def o031():
    pk = [("aiohttp", "3.10.10"), ("annotated-types", "0.7.0"), ("certifi", "2024.8.30"), ("charset-normalizer", "3.4.0"),
          ("click", "8.1.7"), ("contourpy", "1.3.0"), ("filelock", "3.16.1"), ("fsspec", "2024.10.0"), ("idna", "3.10"),
          ("Jinja2", "3.1.4"), ("kiwisolver", "1.4.7"), ("MarkupSafe", "3.0.2"), ("matplotlib", "3.9.2"), ("mpmath", "1.3.0"),
          ("networkx", "3.4.2"), ("numba", "0.60.0"), ("numexpr", "2.10.1"), ("numpy", "2.1.3"), ("packaging", "24.1"),
          ("pandas", "2.2.3"), ("pillow", "11.0.0"), ("pip", "24.3.1"), ("pydantic", "2.9.2"), ("pydantic_core", "2.23.4"),
          ("python-dateutil", "2.9.0.post0"), ("pytz", "2024.2"), ("PyYAML", "6.0.2"), ("regex", "2024.9.11"),
          ("requests", "2.32.3"), ("requests-toolbelt", "1.0.0"), ("safetensors", "0.4.5"), ("scipy", "1.14.1"),
          ("six", "1.16.0"), ("sympy", "1.13.3"), ("tqdm", "4.66.6"), ("typing_extensions", "4.12.2"), ("urllib3", "2.2.3")]
    lines = "\n".join(f"{n:<22}{v}" for n, v in pk)
    t = (f'<span class="pr">(venv) chen@qxbook bench %</span> pip list\n{"Package":<22}Version\n{"-" * 21} {"-" * 11}\n{lines}\n'
         f'<span class="pr">(venv) chen@qxbook bench %</span> ')
    body = (menubar("终端", "Shell 编辑 显示 窗口 帮助")
            + win(300, 40, 640, 850, "bench — zsh — 80×48", f'<div class="term">{t}</div>', "background:#2b2c31;color:#bbb"))
    doc("o031", "desktop", body, TERM_CSS + ".term{font-size:12.5px;line-height:1.5}", full=False)
    q("o031", "列表里 numpy 装的是哪个版本？", ["2.1.3"], "field", "按字母排，上一行 numexpr 2.10.1、再上 numba 0.60.0，等宽小字容易错行")


# ---------------------------------------------------------------- tables

def o032():
    s2 = [("高等数学（下）", "5.0", "87", "3.7"), ("大学物理（下）", "4.0", "76", "2.7"), ("线性代数", "3.0", "91", "4.0"),
          ("程序设计基础", "3.0", "95", "4.0"), ("大学英语（二）", "2.0", "83", "3.3"), ("中国近现代史纲要", "3.0", "79", "2.7"),
          ("体育（二）", "1.0", "良好", "3.3")]
    s1 = [("高等数学（上）", "5.0", "81", "3.3"), ("大学物理（上）", "4.0", "68", "1.7"), ("工程制图", "2.5", "88", "3.7"),
          ("大学英语（一）", "2.0", "86", "3.7"), ("思想道德与法治", "3.0", "90", "4.0")]

    def tbl(rows):
        return "".join(f'<tr><td>{a}</td><td>{b}</td><td class="s">{c}</td><td>{d}</td></tr>' for a, b, c, d in rows)
    body = f"""{sb('10:24')}<div class="nav"><span class="bk">‹</span>成绩查询</div>
<div class="sum"><div><small>平均学分绩点</small><b>3.38</b></div><div><small>已修学分</small><b>37.5</b></div><div><small>专业排名</small><b>27/146</b></div></div>
<div class="sec">2025-2026 学年 第二学期</div><table><tr class="th"><td>课程</td><td>学分</td><td>成绩</td><td>绩点</td></tr>{tbl(s2)}</table>
<div class="sec">2025-2026 学年 第一学期</div><table><tr class="th"><td>课程</td><td>学分</td><td>成绩</td><td>绩点</td></tr>{tbl(s1)}</table>
<div class="ft">青禾教务 · 成绩以教务处最终公布为准</div>"""
    css = """.sum{display:flex;margin:6px 14px 4px;background:#3a5ccc;color:#fff;border-radius:12px;padding:14px}.sum div{flex:1;text-align:center}.sum small{display:block;font-size:11.5px;opacity:.8}.sum b{font-size:20px}
.sec{font-size:13px;color:#666;margin:14px 18px 6px}table{width:calc(100% - 28px);margin:0 14px;background:#fff;border-radius:10px;border-collapse:collapse;font-size:13.5px;overflow:hidden}
td{padding:9px 8px;border-bottom:1px solid #f0f0f0;text-align:center}td:first-child{text-align:left;padding-left:12px}.th td{color:#999;font-size:12px}.s{font-weight:600}.ft{text-align:center;font-size:11px;color:#aaa;margin:14px}"""
    doc("o032", "phone", body, css)
    q("o032", "大学物理（下）考了多少分？", ["76", "76分"], "field", "上下学期都有大学物理（上 68、下 76），括号里一个字之差；同行还有学分 4.0、绩点 2.7")


def o033():
    rows = [("QX-7", "¥4,599", "¥5,299", "¥6,499", "—"), ("QX-7 Plus", "¥5,399", "¥6,099", "¥7,299", "—"),
            ("QX-7 Pro", "—", "¥6,799", "¥7,499", "¥8,999"), ("QX-7 Pro Max", "—", "¥7,999", "¥8,699", "¥9,799")]
    tr = "".join(f"<tr><td class='m'>{r[0]}</td>" + "".join(f"<td>{c}</td>" for c in r[1:]) + "</tr>" for r in rows)
    page = f"""<div class="url"><span>‹ ›</span><div class="ad">🔒 qingshi.example/qx7/pricing</div></div>
<div class="top"><b>青石</b><span>QX-7 系列</span><span>QX Book</span><span>配件</span><span>以旧换新</span><span class="r">🛒</span></div>
<div class="hero"><h1>QX-7 系列 价格一览</h1><p>官方售价 · 2026 年 11 月起</p></div>
<table><tr class="th"><td>机型 ＼ 存储</td><td>128GB</td><td>256GB</td><td>512GB</td><td>1TB</td></tr>{tr}</table>
<div class="nt">* 以上为官方建议零售价，含增值税。以旧换新最高补贴 ¥800；教育优惠立减 ¥300（限 QX-7 / QX-7 Plus）。QX-7 Pro Max 1TB 星砂金配色预计 12 月发货。</div>"""
    body = menubar("浏览器", "文件 编辑 显示 历史记录 书签 窗口 帮助") + win(120, 50, 1200, 760, "QX-7 系列价格 - 青石", page)
    css = """.url{height:40px;background:#f5f5f7;display:flex;align-items:center;gap:16px;padding:0 16px;border-bottom:1px solid #ddd;color:#888}.ad{flex:1;background:#fff;border-radius:7px;padding:4px 12px;font-size:13px;color:#555}
.top{display:flex;gap:30px;align-items:center;padding:12px 40px;font-size:13px;color:#444;border-bottom:1px solid #eee}.top b{font-size:18px;color:#111;margin-right:30px}.top .r{margin-left:auto}
.hero{text-align:center;padding:36px 0 26px}.hero h1{font-size:34px}.hero p{color:#888;font-size:14px}
table{margin:0 auto;border-collapse:collapse;font-size:16px;width:880px}td{border-bottom:1px solid #e8e8e8;padding:14px 12px;text-align:center}.th td{font-size:13px;color:#888}.m{text-align:left;font-weight:600}
.nt{width:880px;margin:20px auto;font-size:12px;color:#999;line-height:1.7}"""
    doc("o033", "desktop", body, css, full=False)
    q("o033", "QX-7 Pro 的 512GB 版本卖多少钱？", ["¥7,499", "7499", "7,499", "7499元", "¥7499"], "field",
      "4×4 价格表，上一行 Plus 512GB 是 7,299，下一行 Pro Max 是 8,699；Pro 和 Pro Max 名字前缀相同")


def o034():
    staff = [("王蕾", "早早中休晚早休"), ("陈雨", "中休早早休晚中"), ("李舟", "晚中休中早休早"), ("赵一凡", "休晚早早中中休"),
             ("孙悦", "早中晚休中早晚"), ("周航", "中早休晚早休中"), ("吴桐", "休早中中晚晚早"), ("郑可", "晚休早中休中晚")]
    col = {"早": "#fff4c2", "中": "#d7ecff", "晚": "#e6dcff", "休": "#eeeeee"}
    days = ["周一 11/23", "周二 11/24", "周三 11/25", "周四 11/26", "周五 11/27", "周六 11/28", "周日 11/29"]
    hd = "<tr><td></td><td>A</td>" + "".join(f"<td>{chr(66 + i)}</td>" for i in range(7)) + "</tr>"
    rows = f'<tr><td>1</td><td class="b" colspan="8">青柚咖啡 · 第 48 周排班（早 07:00-15:00　中 11:00-19:00　晚 15:00-23:00）</td></tr>'
    rows += '<tr><td>2</td><td class="b">姓名</td>' + "".join(f'<td class="b">{d}</td>' for d in days) + "</tr>"
    for i, (n, s) in enumerate(staff):
        rows += f"<tr><td>{i + 3}</td><td>{n}</td>" + "".join(f'<td style="background:{col[c]}">{c}</td>' for c in s) + "</tr>"
    inner = f"""<div class="rb">开始　插入　页面布局　公式　数据　审阅　视图</div><div class="fx"><span>D11</span><span>fx</span></div>
<table>{hd}{rows}</table><div class="tabs2"><span class="on">第48周</span><span>第47周</span><span>第46周</span><span>＋</span></div>"""
    body = menubar("表格", "文件 编辑 插入 格式 数据 窗口 帮助") + win(100, 60, 1240, 560, "排班表_11月.xlsx", inner)
    css = """.rb{background:#f6f6f6;border-bottom:1px solid #ddd;padding:7px 16px;font-size:12.5px;color:#444}.fx{display:flex;gap:20px;padding:4px 12px;font-size:12px;border-bottom:1px solid #ddd;color:#555}
table{border-collapse:collapse;font-size:13px}td{border:1px solid #e1e1e1;padding:6px 10px;min-width:118px;text-align:center}
tr:first-child td,td:first-child{background:#f3f3f3;color:#888;font-size:11px;min-width:34px}.b{font-weight:600}td[colspan]{text-align:left}
.tabs2{position:absolute;bottom:0;left:0;right:0;background:#f3f3f3;border-top:1px solid #ddd;padding:5px 14px;font-size:12px}.tabs2 span{margin-right:18px;color:#666}.tabs2 .on{color:#1a7f37;font-weight:600}"""
    doc("o034", "desktop", body, css, full=False)
    q("o034", "周四（11/26）上晚班的是谁？", ["周航"], "field", "8×7 排班格，只有一人周四是晚班；上下行孙悦、吴桐分别是休、中")
    q("o034", "陈雨这周休息几天？", ["2", "2天", "两天"], "count", "要沿着陈雨那一行横向数「休」，相邻行王蕾也有两个休")


# ---------------------------------------------------------------- receipts and invoices

def o035():
    items = [("鲜牛奶 950ml", "1", "13.90", "13.90"), ("全麦吐司", "1", "9.80", "9.80"), ("茶叶蛋", "2", "1.80", "3.60"),
             ("关东煮组合", "1", "12.00", "12.00"), ("矿泉水 550ml", "2", "2.00", "4.00"), ("薄荷口香糖", "1", "4.00", "4.00")]
    it = "".join(f'<div class="r"><span class="n">{n}</span><span>{c}</span><span>{p}</span><span>{s}</span></div>' for n, c, p, s in items)
    body = f"""<div class="desk"><div class="rc"><div class="c b">禾丰便利</div><div class="c">杭州青澜店</div><div class="c sm">电话 0571-8000-0000</div><div class="hr"></div>
<div>单号：POS03-2611240816</div><div>收银员：07　　机号：03</div><div>日期：2026-11-24 08:16:42</div><div class="hr"></div>
<div class="r h"><span class="n">品名</span><span>数量</span><span>单价</span><span>金额</span></div>{it}<div class="hr"></div>
<div class="r"><span class="n">件数：8</span><span></span><span>合计</span><span>47.30</span></div>
<div class="r"><span class="n">现金</span><span></span><span>实收</span><span>50.00</span></div><div class="r"><span class="n"></span><span></span><span>找零</span><span>2.70</span></div>
<div class="hr"></div><div class="sm">流水号：0081 2611 2400 1637</div><div class="sm">会员积分 +47　累计 1,286</div><div class="c sm">谢谢惠顾 欢迎再来</div><div class="bc"></div></div></div>"""
    css = """body{background:#6b5845}.desk{height:844px;background:radial-gradient(circle at 30% 20%,#9a8268,#5b4836);padding-top:40px;overflow:hidden}
.rc{width:300px;margin:0 auto;background:#fbf9f3;padding:18px 18px 22px;font-family:Menlo,"PingFang SC",monospace;font-size:12px;line-height:1.7;color:#333;transform:rotate(-1.5deg);box-shadow:0 8px 24px rgba(0,0,0,.35)}
.c{text-align:center}.b{font-size:18px;font-weight:700;letter-spacing:4px}.sm{font-size:10.5px;color:#555}.hr{border-top:1px dashed #999;margin:6px 0}
.r{display:flex}.r span{width:46px;text-align:right}.r .n{flex:1;text-align:left;width:auto}.h{color:#777}
.bc{height:34px;margin-top:10px;background:repeating-linear-gradient(90deg,#222 0 2px,transparent 2px 4px,#222 4px 5px,transparent 5px 8px)}"""
    doc("o035", "phone", body, css, full=False)
    q("o035", "这张小票找零多少？", ["2.70", "2.7", "¥2.70", "2.7元", "2.70元"], "field", "等宽小字、纸面微斜；合计 47.30、实收 50.00、找零 2.70 三行挨着")
    q("o035", "小票上的流水号是多少？", ["0081 2611 2400 1637", "0081261124001637"], "read", "16 位数字，10.5px 浅色；上面还有单号 POS03-2611240816")


def o036():
    inv = """<div class="iv"><div class="ttl">电子发票（普通发票）</div>
<div class="meta">发票号码：<b>26332000000418806157</b><br>开票日期：2026年11月21日</div>
<table class="pt"><tr><td class="v">购<br>买<br>方<br>信<br>息</td><td>名称：杭州青柚科技有限公司<br>统一社会信用代码/纳税人识别号：91330100MA00000Q0X</td>
<td class="v">销<br>售<br>方<br>信<br>息</td><td>名称：青石数码（杭州）有限公司<br>统一社会信用代码/纳税人识别号：913301000000000XYZ</td></tr></table>
<table class="it"><tr class="th"><td>项目名称</td><td>规格型号</td><td>单位</td><td>数量</td><td>单价</td><td>金额</td><td>税率/征收率</td><td>税额</td></tr>
<tr><td>*计算机外部设备*扩展坞</td><td>QD-9</td><td>台</td><td>1</td><td>1132.74</td><td>1132.74</td><td>13%</td><td>147.26</td></tr>
<tr class="sp"><td colspan="8"></td></tr><tr><td>合　　计</td><td></td><td></td><td></td><td></td><td>¥1132.74</td><td></td><td>¥147.26</td></tr>
<tr><td>价税合计（大写）</td><td colspan="4">⊗ 壹仟贰佰捌拾圆整</td><td colspan="3">（小写）¥1280.00</td></tr>
<tr><td>备注</td><td colspan="7">订单号 QS-20261121-5502　购方开户行：青岚银行杭州分行</td></tr></table>
<div class="sg">开票人：李**</div></div>"""
    pdf = f'<div class="tool">◧ ⌕　发票_QS-20261121-5502.pdf　第 1 / 1 页　－ 100% ＋</div><div class="pv">{inv}</div>'
    body = menubar("预览", "文件 编辑 显示 前往 工具 窗口 帮助") + win(130, 60, 1180, 720, "发票_QS-20261121-5502.pdf", pdf)
    css = """.tool{height:30px;background:#f0f0f2;border-bottom:1px solid #ddd;font-size:12px;color:#666;padding:6px 16px}.pv{background:#7f7f84;height:652px;padding:24px 0}
.iv{background:#fff;width:1020px;margin:0 auto;padding:26px 30px;color:#8b3a2a;font-family:"Songti SC","PingFang SC",serif;position:relative}
.ttl{text-align:center;font-size:24px;font-weight:700;letter-spacing:4px;border-bottom:3px double #8b3a2a;width:340px;margin:0 auto 16px;padding-bottom:4px}
.meta{position:absolute;right:30px;top:26px;font-size:12px;line-height:1.8}.meta b{color:#222;font-family:Menlo,monospace;font-weight:400}
table{width:100%;border-collapse:collapse;font-size:12px}td{border:1px solid #c98a7a;padding:6px 8px;color:#222}
.pt td{height:84px;line-height:1.9}.pt .v{width:28px;text-align:center;color:#8b3a2a;line-height:1.15}
.it{border-top:0}.it .th td{color:#8b3a2a;text-align:center}.it td:nth-child(n+4){text-align:right}.it tr td:first-child{color:#8b3a2a}.sp td{height:60px}
.sg{font-size:12px;margin-top:10px}"""
    doc("o036", "desktop", body, css, full=False)
    q("o036", "这张电子发票的发票号码是多少？", ["26332000000418806157"], "read", "20 位数字，中间一串 0 很容易数错个数")
    q("o036", "发票上的税额是多少？", ["¥147.26", "147.26", "147.26元", "¥147.26元"], "field", "密集的发票表格，金额 1132.74、价税合计 1280.00 与税额同在一行附近")


# ---------------------------------------------------------------- added questions (os059 on)
# Asked on pages above; kept here, called after every page, so the earlier ids do not move.

def more_questions():
    q("o002", "电池用量列表里有几个应用有后台用量？", ["5", "5个", "五个"], "count",
      "七行里五行写了「后台」（白鹭音乐、小禾外卖、青柚日历、行旅出行、潮汐播客）；主屏幕与锁屏、墨点笔记只有屏幕使用")
    q("o023", "明细里卡号末四位是 0816 的交易有几笔？", ["5", "5笔", "五笔"], "count",
      "15 行里 0618 和 0816 交错，0816 有五笔（27.60、239.00、15.00、32.00、128.00）；最后一行还款没有卡号")
    q("o032", "第二学期有几门课绩点是 4.0？", ["2", "2门", "两门"], "count",
      "第二学期线性代数、程序设计基础两门 4.0；第一学期思想道德与法治也是 4.0，不算")
    q("o035", "这张小票上买了几种商品？", ["6", "6种", "六种", "6样", "六样"], "count",
      "六行商品，茶叶蛋、矿泉水各买 2 份；底下「件数：8」是总件数，容易当成答案")
    q("o035", "小票上的会员卡号是多少？", ["图上没有"], "none",
      "只有会员积分 +47 和累计 1,286，没有会员卡号；流水号、单号都可能被拿来充数")
    q("o025", "这个展览的咨询电话是多少？", ["图上没有"], "none",
      "海报只有日期、开放时间、地点和票价，没有电话")
    q("o024", "音乐节每天几点开始演出？", ["图上没有"], "none",
      "海报只有日期 12.19—12.20，没有开演时间；早鸟截止的 23:59 不是演出时间")
    q("o012", "我寄回的包裹用的是哪家快递？", ["图上没有"], "none",
      "只有运单号 XY60291847753，没写快递公司")
    q("o019", "这张信用卡的额度是多少？", ["图上没有"], "none",
      "页上有本期应还 8,426.37、最低还款、未出账 2,019.28，没有信用额度")


# ---------------------------------------------------------------- main

def main():
    for name, fn in sorted(globals().items()):
        if name.startswith("o0") and callable(fn):
            fn()
    more_questions()
    pdir = os.path.join(HERE, "pages")
    os.makedirs(pdir, exist_ok=True)
    for f in os.listdir(pdir):
        if f.endswith(".html") and f[:-5] not in PAGES:
            os.remove(os.path.join(pdir, f))
    for pid, html in PAGES.items():
        with open(os.path.join(pdir, pid + ".html"), "w", encoding="utf-8") as fh:
            fh.write(html)
    os.makedirs(os.path.join(HERE, "sets"), exist_ok=True)
    with open(os.path.join(HERE, "sets", "screens.jsonl"), "w", encoding="utf-8") as fh:
        for row in QS:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    types = {}
    for row in QS:
        types[row["type"]] = types.get(row["type"], 0) + 1
    print(f"{len(PAGES)} pages, {len(QS)} questions", types)


if __name__ == "__main__":
    main()
