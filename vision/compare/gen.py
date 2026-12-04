#!/usr/bin/env python3
"""两图对比：一次给两张图，问「有什么不一样」「哪张是新版本」「第二张多了什么」。页面、改过的照片、题表出自这一份数据。

    python3 -I vision/compare/gen.py [--xm-dir DIR | --raw DIR]   # 写 pages/*.html、sets/compare.jsonl、attribution.json，
                                                                 # 做好改过的照片（cmp_*.jpg）放进缓存
    python3 -I screen/render.py vision/compare/pages --out ~/.cache/luoke-bench/vision/img
    python3 -I vision/compare/gen.py --shrink                       # 手机截图缩到长边 768 px

两类：
- 渲染的截图对（新旧版本的页面、改过的表格、两份报价单、撤回前后的聊天……）：同一份数据出两张，只改题里问的那几处。
  「哪张是新版本」的题，新的那张有时在前、有时在后。
- 公开照片（XM3600）+ 用 PIL 做的「P 图」：擦掉一个东西（用旁边的天空、沙地、草地盖住）、贴一个 emoji 物体、
  给车换颜色、左右翻转。改过的存成 cmp_<名>_b.jpg，原图 xm_<id>.jpg。

题的字段：id、images（两张，按送给模型的顺序）、q、kind（diff：要说出的差异；which：哪一张；point：一个短答案）、
category（page / photo）、facts（diff：每条「关键词|同义」）、answers（which：["1"] 或 ["2"]；point：短答案）、
never（说了就错的：没改的地方说成改了、旧值当新值）、design。
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "album"))
import xm  # noqa: E402

PAGES = os.path.join(HERE, "pages")
SETS = os.path.join(HERE, "sets")

# ------------------------------------------------------------------------------------------------ 页面外壳

FONT = '"PingFang SC","Hiragino Sans GB",sans-serif'
PHONE_CSS = """*{box-sizing:border-box;margin:0;padding:0}body{font-family:%s;width:390px;height:844px;overflow:hidden;color:#1c1f24}
.sb{height:47px;display:flex;justify-content:space-between;align-items:flex-end;padding:0 28px 8px 34px;font-weight:600;font-size:16px}
.sb .r{font-size:12px;letter-spacing:1px}
.nav{height:44px;display:flex;align-items:center;justify-content:center;position:relative;font-size:17px;font-weight:600}
.nav .b{position:absolute;left:14px;font-size:22px;font-weight:400}.nav .m{position:absolute;right:16px;font-size:18px;font-weight:400}
.card{background:#fff;border-radius:12px;margin:10px 12px;padding:12px 14px}
.g{color:#8a8f99;font-size:12px}.row{display:flex;justify-content:space-between;align-items:center;padding:7px 0;font-size:14px}
.hr{border-top:1px solid #eef0f2;margin:4px 0}.tag{display:inline-block;font-size:11px;padding:1px 6px;border-radius:4px;margin-left:4px}
.btn{border-radius:22px;text-align:center;padding:11px 0;font-size:15px;font-weight:600}
.sw{width:46px;height:28px;border-radius:14px;background:#e3e5e8;position:relative}.sw:after{content:"";position:absolute;top:2px;left:2px;width:24px;height:24px;border-radius:50%%;background:#fff;box-shadow:0 1px 3px rgba(0,0,0,.25)}
.sw.on{background:#34c759}.sw.on:after{left:20px}
.tabbar{position:absolute;bottom:0;left:0;right:0;height:78px;background:#fff;border-top:1px solid #e6e8eb;display:flex;justify-content:space-around;padding-top:8px;font-size:11px;color:#8a8f99;text-align:center}
.tabbar b{display:block;font-size:20px;font-weight:400;margin-bottom:2px}
""" % FONT

DESK_CSS = """*{box-sizing:border-box;margin:0;padding:0}body{font-family:%s;width:768px;height:576px;overflow:hidden;background:#d9dde3;color:#1f2329;font-size:13px}
.win{position:absolute;inset:8px;background:#fff;border-radius:8px;box-shadow:0 4px 16px rgba(0,0,0,.18);overflow:hidden}
.bar{height:34px;background:#eceef1;display:flex;align-items:center;padding:0 12px;gap:7px;border-bottom:1px solid #d8dbe0}
.dot{width:11px;height:11px;border-radius:50%%}.url{flex:1;margin-left:14px;background:#fff;border-radius:6px;height:22px;line-height:22px;padding:0 10px;color:#555;font-size:12px}
.g{color:#8a8f99;font-size:12px}table{border-collapse:collapse}
""" % FONT


def phone(time, nav, body, bg="#f3f4f6", extra=""):
    return (f'<!doctype html><html><head><meta charset="utf-8"><meta name="shot" content="phone"><meta name="shot-full" content="no">'
            f'<style>{PHONE_CSS}{extra}</style></head><body style="background:{bg}"><div class="sb"><span>{time}</span>'
            f'<span class="r">▂▄▆ 5G ▮▮▮▯</span></div>'
            + (f'<div class="nav"><span class="b">‹</span>{nav}<span class="m">⋯</span></div>' if nav else "")
            + body + "</body></html>")


def desk(url, body, extra=""):
    return (f'<!doctype html><html><head><meta charset="utf-8"><meta name="shot" content="768x576">'
            f'<style>{DESK_CSS}{extra}</style></head><body><div class="win"><div class="bar">'
            f'<span class="dot" style="background:#ff5f57"></span><span class="dot" style="background:#febc2e"></span>'
            f'<span class="dot" style="background:#28c840"></span><span class="url">{url}</span></div>{body}</div></body></html>')


def rows(pairs, cls="row"):
    return "".join(f'<div class="{cls}"><span class="g" style="font-size:14px">{k}</span><span>{v}</span></div>' for k, v in pairs)


# ------------------------------------------------------------------------------------------------ 截图对

def shop(v):
    price, old, tag, stock, time = (("299", "", "", "库存充足", "10:12") if v == "a"
                                    else ("259", '<s class="g" style="font-size:14px;margin-left:6px">¥299</s>',
                                          '<span class="tag" style="background:#ffe8e6;color:#e5484d">限时直降</span>', "库存充足", "20:31"))
    return phone(time, "商品详情", f"""
<div style="height:260px;background:radial-gradient(circle at 50% 45%,#f9fafb,#dfe3e8);display:flex;align-items:center;justify-content:center">
 <div style="width:96px;height:190px;border-radius:18px 18px 24px 24px;background:linear-gradient(90deg,#5b7f95,#8fb3c7 45%,#5b7f95)"></div></div>
<div class="card"><div style="color:#e5484d;font-size:26px;font-weight:700">¥{price}{old}{tag}</div>
 <div style="font-size:16px;font-weight:600;margin-top:6px">山岚 316 不锈钢保温杯 500ml 长效保温 12 小时</div>
 <div class="g" style="margin-top:6px">月销 2,318 · 好评率 98% · {stock}</div></div>
<div class="card">{rows([("颜色", "雾蓝 / 燕麦 / 墨黑 / 樱粉"), ("配送", "广州 → 天河区 · 明天送达"), ("服务", "7 天无理由 · 运费险")])}</div>
<div class="card"><div style="font-weight:600;margin-bottom:6px">评价 (1.2万)</div><div class="g" style="font-size:13px;line-height:1.6">“保温效果很好，早上装的水下午还烫嘴。”</div></div>
<div style="position:absolute;bottom:0;left:0;right:0;height:84px;background:#fff;display:flex;gap:10px;padding:12px 14px">
 <div class="btn" style="flex:1;background:#ffb020;color:#fff">加入购物车</div><div class="btn" style="flex:1;background:#e5484d;color:#fff">立即购买</div></div>""")


def notice(v):
    if v == "a":
        title, day, hours, scope, stamp = "停水通知", "11月26日（周四）", "9:00–17:00", "1–3 号楼", "发布于 2026-11-20 16:02"
    else:
        title, day, hours, scope, stamp = ("停水通知（更新）", "11月27日（周五）", "9:00–15:00", "1–5 号楼",
                                           "发布于 2026-11-20 16:02 · 更新于 2026-11-23 10:15")
    return desk("https://home.lanting-wuye.example/notice/2611", f"""
<div style="padding:16px 34px"><div class="g">兰亭苑物业服务中心 › 社区公告</div>
<div style="font-size:22px;font-weight:700;margin:12px 0 4px">{title}</div><div class="g">{stamp}　阅读 1,284</div>
<div style="font-size:14px;line-height:1.9;margin-top:14px">各位业主：<br>
因市政供水管网改造，小区将临时停水，具体安排如下：<br>
<b>停水时间：</b>{day} {hours}<br><b>停水范围：</b>{scope}<br>
<b>注意事项：</b>请提前储水，关好家中水龙头；来水初期水质可能发黄，放水几分钟即可。<br>
如有疑问请联系物业服务中心：0571-0000-6612（工作日 8:30–17:30）。</div>
<div style="text-align:right;margin-top:16px;font-size:14px">兰亭苑物业服务中心</div></div>""")


def sheet(v):
    head = ["区域", "8月", "9月", "10月", "合计"]
    data = [["华北", 11200, 10850, 11900], ["华东", 12100, 12650, 12800 if v == "a" else 13200], ["华南", 9800, 10200, 10450],
            ["华中", 7600, 7950, 8120]] + ([["西南", 6300, 6720, 7050]] if v == "b" else [])
    tr = "".join("<tr>" + f'<td style="text-align:left">{r[0]}</td>' + "".join(f"<td>{x:,}</td>" for x in r[1:])
                 + f"<td><b>{sum(r[1:]):,}</b></td></tr>" for r in data)
    tot = [sum(r[i] for r in data) for i in (1, 2, 3)]
    tr += '<tr style="background:#f4f6f8;font-weight:700"><td style="text-align:left">总计</td>' + "".join(f"<td>{x:,}</td>" for x in tot) + f"<td>{sum(tot):,}</td></tr>"
    return desk("表格 — 2026Q3-Q4 区域销售.sheet", f"""
<div style="display:flex;gap:16px;padding:6px 12px;border-bottom:1px solid #e5e7eb;font-size:12px;color:#444"><b>文件</b><span>编辑</span><span>插入</span><span>格式</span><span>数据</span>
 <span style="margin-left:auto" class="g">已保存到云端</span></div>
<div style="padding:4px 12px;border-bottom:1px solid #e5e7eb;font-size:12px"><span class="g">fx</span>　=SUM(B3:D3)</div>
<div style="padding:16px 20px"><div style="font-weight:700;font-size:15px;margin-bottom:10px">区域销售额（单位：千元）</div>
<table style="width:100%;font-size:13px"><tr style="background:#eaf1fb;font-weight:700">{"".join(f'<td>{h}</td>' for h in head)}</tr>{tr}</table>
<div class="g" style="margin-top:10px">数据来源：销售日报汇总　制表：运营部</div></div>""",
        extra="td{border:1px solid #dfe3e8;padding:7px 10px;text-align:right}")


QUOTES = {
    "a": ("启明办公家具有限公司", "QM-2611-087", [("人体工学办公椅", 20, 680), ("会议桌 2.4m", 2, 3200), ("文件柜（四层）", 6, 450)],
          "下单后 7 个工作日", "下单预付 30%，验收后付清", "2026-11-18"),
    "b": ("森泰家具有限公司", "ST20261119-12", [("人体工学办公椅", 20, 620), ("会议桌 2.4m", 2, 3500), ("文件柜（四层）", 6, 400)],
          "下单后 15 个工作日", "货到验收后一次付清", "2026-11-19"),
}


def quote(v):
    name, no, items, lead, pay, day = QUOTES[v]
    total = sum(n * p for _, n, p in items)
    tr = "".join(f"<tr><td style='text-align:left'>{i}</td><td>{n}</td><td>{p:,}</td><td>{n * p:,}</td></tr>" for i, n, p in items)
    return desk(f"报价单_{name[:2]}.pdf", f"""
<div style="background:#525659;position:absolute;top:34px;left:0;right:0;bottom:0;padding:14px 60px">
<div style="background:#fff;height:100%;padding:20px 30px;font-size:12.5px">
<div style="font-size:18px;font-weight:700;text-align:center">{name}</div><div style="text-align:center;font-size:15px;margin:4px 0 10px">报　价　单</div>
<div style="display:flex;justify-content:space-between"><span>客户：青柚科技（行政部）</span><span>编号：{no}</span></div>
<div style="display:flex;justify-content:space-between;margin:4px 0 8px"><span>联系人：王经理 138 0000 2716</span><span>日期：{day}</span></div>
<table style="width:100%"><tr style="background:#f1f3f5;font-weight:700"><td style="text-align:left">品名</td><td>数量</td><td>单价（元）</td><td>金额（元）</td></tr>{tr}
<tr style="font-weight:700"><td style="text-align:left">合计（含税、含送货安装）</td><td></td><td></td><td>{total:,}</td></tr></table>
<div style="margin-top:10px;line-height:1.8">交货期：{lead}<br>付款方式：{pay}<br>质保：整体 3 年，椅子气杆 5 年<br>报价有效期：30 天</div>
<div style="text-align:right;margin-top:8px">{name}（盖章）</div></div></div>""",
        extra="td{border:1px solid #cfd4da;padding:5px 8px;text-align:right}")


def chat(v):
    msgs = [("周宁", "l", "这周五晚上大家都有空吧？"), ("我", "r", "有空～"),
            ("林晓", "l", "周五聚餐改到江边那家烤鱼了，7 点，我订好位子了") if v == "a" else ("林晓", "sys", "「林晓」撤回了一条消息"),
            ("陈一帆", "l", "收到👌 我可能晚到半小时"), ("周宁", "l", "那我们 6:50 小区门口集合，一起打车过去"), ("我", "r", "好的")]
    body = ""
    for who, side, text in msgs:
        if side == "sys":
            body += f'<div style="text-align:center;margin:10px 0"><span class="g" style="background:#e4e6e9;border-radius:4px;padding:3px 8px">{text}</span></div>'
        elif side == "r":
            body += f'<div style="display:flex;justify-content:flex-end;margin:10px 12px;gap:8px"><div style="background:#95ec69;border-radius:6px;padding:8px 10px;max-width:250px;font-size:15px">{text}</div><div style="width:38px;height:38px;border-radius:6px;background:#6c8cd5"></div></div>'
        else:
            body += (f'<div style="display:flex;margin:10px 12px;gap:8px"><div style="width:38px;height:38px;border-radius:6px;background:#d8a35a;flex:none"></div>'
                     f'<div><div class="g">{who}</div><div style="background:#fff;border-radius:6px;padding:8px 10px;max-width:250px;font-size:15px;margin-top:2px">{text}</div></div></div>')
    return phone("21:47" if v == "a" else "21:49", "周五饭局（4）", '<div class="g" style="text-align:center;margin-top:8px">21:32</div>' + body
                 + '<div style="position:absolute;bottom:0;left:0;right:0;height:84px;background:#f7f7f7;border-top:1px solid #ddd;padding:10px 12px"><div style="background:#fff;border-radius:6px;height:38px"></div></div>',
                 bg="#ededed")


def settings(v):
    on = {"a": {"无线局域网", "蓝牙", "自动亮度"}, "b": {"无线局域网", "低电量模式", "自动亮度"}}[v]
    items = [("✈️", "飞行模式"), ("📶", "无线局域网"), ("🔵", "蓝牙"), ("🌙", "勿扰模式"), ("🔋", "低电量模式"), ("☀️", "自动亮度")]
    sw = "".join(f'<div class="row" style="padding:10px 0;border-bottom:1px solid #f0f1f3"><span>{e}　{n}</span><span class="sw{" on" if n in on else ""}"></span></div>' for e, n in items)
    return phone("09:41" if v == "a" else "18:20", "", f"""<div style="font-size:30px;font-weight:700;padding:8px 18px">设置</div>
<div class="card" style="display:flex;gap:12px;align-items:center"><div style="width:52px;height:52px;border-radius:50%;background:#c7cbd1"></div><div><div style="font-weight:600;font-size:16px">周**</div><div class="g">账户、云存储与媒体</div></div></div>
<div class="card" style="padding:4px 14px">{sw}</div>
<div class="card" style="padding:4px 14px">{rows([("🔔　通知", "›"), ("🔊　声音与触感", "›"), ("⏳　屏幕使用时间", "›")])}</div>""")


def flight(v):
    if v == "a":
        st, color, dep, gate, note, time = "计划", "#1f9d55", "14:20", "B12", "航班准点，预计 13:40 开始登机", "12:10"
    else:
        st, color, dep, gate, note, time = "延误", "#e5484d", "15:45", "C23", "前序航班晚到，登机口已变更为 C23，请留意广播", "13:40"
    return phone(time, "航班动态", f"""
<div class="card" style="background:linear-gradient(135deg,#1d3557,#30598a);color:#fff">
 <div style="display:flex;justify-content:space-between;font-size:13px"><span>QY5821 · 11月24日 周二</span><span style="background:{color};padding:1px 8px;border-radius:4px">{st}</span></div>
 <div style="display:flex;justify-content:space-between;align-items:center;margin-top:14px">
  <div><div style="font-size:30px;font-weight:700">{dep}</div><div>上海虹桥 T2</div></div><div style="opacity:.8">✈︎ 3小时05分</div>
  <div style="text-align:right"><div style="font-size:30px;font-weight:700">{"17:25" if v == "a" else "18:50"}</div><div>成都天府 T1</div></div></div></div>
<div class="card">{rows([("值机柜台", "H 岛 21–28"), ("登机口", f"<b style='font-size:18px'>{gate}</b>"), ("行李转盘", "到达后公布"), ("机型", "空客 A321（中）")])}</div>
<div class="card" style="font-size:14px;line-height:1.6;color:{color}">{note}</div>
<div class="card"><div class="g">状态更新于 {time}</div></div>""")


def lease(v):
    rent, fine = ("4,500", "一个月租金") if v == "a" else ("4,800", "两个月租金")
    return desk("租房合同_" + ("v1" if v == "a" else "v2") + ".docx — 文稿", f"""
<div style="background:#f3f4f6;position:absolute;top:34px;left:0;right:0;bottom:0;padding:14px 70px">
<div style="background:#fff;height:100%;padding:24px 40px;font-size:13px;line-height:1.85;font-family:'Songti SC',serif">
<div style="text-align:center;font-size:18px;font-weight:700;margin-bottom:8px">房屋租赁合同</div>
出租方（甲方）：吴*　　承租方（乙方）：周*<br>
<b>第一条</b>　房屋坐落于杭州市西湖区文三路 ** 号 2 单元 1203 室，建筑面积 72 平方米。<br>
<b>第二条</b>　租期自 2026 年 12 月 1 日至 2027 年 11 月 30 日，共 12 个月。<br>
<b>第三条</b>　月租金人民币 {rent} 元，押一付三，每三个月的第一个月 5 日前支付。<br>
<b>第四条</b>　水、电、燃气、网络费用由乙方承担；物业费由甲方承担。<br>
<b>第五条</b>　任何一方提前解约，须提前 30 日书面通知对方，并支付{fine}作为违约金。<br>
<b>第六条</b>　本合同一式两份，甲乙双方各执一份，自双方签字之日起生效。</div></div>""")


def menu(v):
    items = [("招牌红烧牛肉面", 28 if v == "a" else 32), ("酸辣粉", 15), ("鲜肉小笼包（8 只）", 18), ("卤蛋", 3 if v == "a" else 4),
             ("凉拌黄瓜", 9)] + ([("冰粉", 8)] if v == "b" else []) + [("酸梅汤", 6)]
    lis = "".join(f'<div class="row" style="padding:12px 0;border-bottom:1px solid #f0f1f3"><span style="display:flex;gap:10px;align-items:center">'
                  f'<span style="width:52px;height:52px;border-radius:8px;background:linear-gradient(135deg,#f6d6a8,#d98f4e)"></span>{n}</span>'
                  f'<span style="color:#e5484d;font-weight:700">¥{p}</span></div>' for n, p in items)
    return phone("11:52" if v == "a" else "12:05", "老街面馆（文二路店）", f"""
<div class="card" style="display:flex;justify-content:space-between"><span>⭐ 4.8　月售 3,000+</span><span class="g">起送 ¥20 · 配送 ¥3</span></div>
<div class="card" style="padding:2px 14px">{lis}</div>""")


def cart(v):
    items = [("山岚保温杯 500ml 雾蓝", 259), ("机械键盘 87 键 茶轴", 329), ("无线鼠标 静音款", 89), ("桌面收纳盒 三层", 45)]
    if v == "b":
        items = [x for x in items if "鼠标" not in x[0]]
    lis = "".join(f'<div style="display:flex;gap:10px;padding:10px 0;border-bottom:1px solid #f0f1f3"><span style="color:#e5484d;font-size:18px">◉</span>'
                  f'<span style="width:64px;height:64px;border-radius:8px;background:#e9ecef;flex:none"></span><span style="flex:1;font-size:14px">{n}'
                  f'<div style="color:#e5484d;font-weight:700;margin-top:18px">¥{p}</div></span><span class="g" style="align-self:flex-end">x1</span></div>' for n, p in items)
    total = sum(p for _, p in items)
    return phone("22:10" if v == "a" else "22:16", f"购物车({len(items)})", f"""<div class="card" style="padding:2px 14px"><div style="font-weight:600;padding:8px 0">小禾优选自营</div>{lis}</div>
<div style="position:absolute;bottom:0;left:0;right:0;height:84px;background:#fff;display:flex;align-items:center;padding:0 14px;gap:10px;border-top:1px solid #eee">
<span>◉ 全选</span><span style="margin-left:auto">合计：<b style="color:#e5484d;font-size:18px">¥{total}</b></span><span class="btn" style="background:#e5484d;color:#fff;padding:10px 20px">结算({len(items)})</span></div>""")


def calendar(v):
    days = ["周一 23", "周二 24", "周三 25", "周四 26", "周五 27"]
    ev = {0: [("09:30", "周会", "#4c8bf5")], 1: [("14:00", "供应商电话", "#20a464")], 2: [("15:00", "产品评审", "#e8710a")] if v == "a" else [],
          3: ([("10:00", "产品评审", "#e8710a")] if v == "b" else []) + [("16:00", "1 对 1", "#4c8bf5")],
          4: [("11:00", "季度复盘", "#a142f4")] + ([("08:00", "体检", "#e5484d")] if v == "b" else [])}
    cols = ""
    for i, d in enumerate(days):
        evs = "".join(f'<div style="background:{c}22;border-left:3px solid {c};border-radius:4px;padding:5px 6px;margin:6px 4px;font-size:12px"><b>{t}</b><br>{n}</div>'
                      for t, n, c in sorted(ev.get(i, [])))
        cols += f'<div style="flex:1;border-left:1px solid #eceef1;min-height:440px"><div style="text-align:center;padding:8px 0;border-bottom:1px solid #eceef1;{"color:#e5484d;font-weight:700" if i == 1 else ""}">{d}</div>{evs}</div>'
    return desk("日历 — 2026年11月", f"""<div style="display:flex;justify-content:space-between;padding:10px 16px"><b style="font-size:16px">2026年11月 第48周</b><span class="g">今天　‹　›　日 周 月</span></div>
<div style="display:flex;margin:0 12px;border-right:1px solid #eceef1">{cols}</div>""")


def express(v):
    steps = [("11-22 18:40", "【杭州】已揽收，快递员 小李"), ("11-23 02:15", "【杭州转运中心】已发出，下一站 武汉转运中心"),
             ("11-23 21:30", "【武汉转运中心】已到达")]
    if v == "b":
        steps += [("11-24 06:10", "【武汉转运中心】已发出，下一站 武昌和平大道营业部"),
                  ("11-24 09:05", "【武昌和平大道营业部】派送中，快递员 王师傅 138 0000 4471")]
    lis = "".join(f'<div style="display:flex;gap:10px;padding:8px 0"><span style="color:{"#e5484d" if i == 0 else "#c2c6cc"}">●</span>'
                  f'<div><div style="font-size:14px;{"font-weight:600" if i == 0 else "color:#666"}">{t}</div><div class="g">{d}</div></div></div>'
                  for i, (d, t) in enumerate(reversed(steps)))
    status = "运输中" if v == "a" else "派送中"
    return phone("08:12" if v == "a" else "09:20", "物流详情", f"""
<div class="card"><div style="font-size:20px;font-weight:700">{status}</div><div class="g" style="margin-top:4px">疾风速运 JF7732018846 · 预计今天送达</div></div>
<div class="card">{lis}</div><div class="card">{rows([("收件地址", "武汉市武昌区和平大道 ** 号"), ("寄件人", "山岚旗舰店")])}</div>""")


def apphome(v):
    banner = ('<div class="card" style="background:linear-gradient(90deg,#ff7a45,#ff4d4f);color:#fff;display:flex;justify-content:space-between;align-items:center">'
              '<div><div style="font-size:18px;font-weight:700">新人专享 立减20元</div><div style="font-size:12px;opacity:.9">满 39 可用 · 仅限今天</div></div>'
              '<span style="background:#fff;color:#ff4d4f;border-radius:14px;padding:4px 12px;font-weight:700">去领取</span></div>') if v == "b" else ""
    grid = "".join(f'<div style="text-align:center;font-size:12px"><div style="font-size:26px">{e}</div>{n}</div>'
                   for e, n in [("🍔", "美食"), ("🛒", "超市"), ("🍰", "甜点"), ("☕", "咖啡"), ("💊", "买药"), ("🌸", "鲜花"), ("🍎", "水果"), ("🍺", "夜宵")])
    shops = "".join(f'<div style="display:flex;gap:10px;padding:10px 0;border-bottom:1px solid #f0f1f3"><span style="width:70px;height:70px;border-radius:8px;background:{c};flex:none"></span>'
                    f'<div style="font-size:14px"><b>{n}</b><div class="g">⭐ {s} · 月售 {m} · {d}</div><div class="g">起送 ¥15 · 配送约 ¥2</div></div></div>'
                    for n, s, m, d, c in [("阿嬷砂锅粥", "4.7", "2,100+", "32 分钟", "#f0c27b"), ("一口酥炸鸡", "4.6", "5,800+", "28 分钟", "#e6a15c"),
                                          ("青麦轻食", "4.8", "900+", "35 分钟", "#a3c585")])
    return phone("12:01", "", f"""<div style="padding:4px 14px;display:flex;gap:8px;align-items:center"><b>📍 天河区 体育东路</b><span class="g">▾</span></div>
<div style="margin:8px 12px;background:#fff;border-radius:18px;height:36px;line-height:36px;padding:0 14px;color:#999">🔍 搜索商家、菜品</div>
{banner}<div class="card" style="display:grid;grid-template-columns:repeat(4,1fr);gap:12px">{grid}</div>
<div class="card" style="padding:4px 14px"><div style="font-weight:700;padding:6px 0">附近好店</div>{shops}</div>
<div class="tabbar"><span style="color:#ffb020"><b>🏠</b>首页</span><span><b>🧾</b>订单</span><span><b>👤</b>我的</span></div>""")


def rental(v):
    rent, pay, tag = ("3,800", "押一付三", "") if v == "a" else ("3,500", "押一付一", '<span class="tag" style="background:#e6f4ea;color:#1f9d55">已降价</span>')
    return phone("19:30", "房源详情", f"""<div style="height:230px;background:linear-gradient(160deg,#cfd8dc,#90a4ae);display:flex;align-items:flex-end;padding:10px;color:#fff">1/12</div>
<div class="card"><div style="font-size:24px;font-weight:700;color:#e5484d">{rent} 元/月{tag}</div>
<div style="font-size:16px;font-weight:600;margin-top:6px">整租 · 云栖小区 2室1厅 · 南</div>
<div style="display:flex;justify-content:space-between;margin-top:12px;text-align:center"><div><b>56㎡</b><div class="g">面积</div></div><div><b>2室1厅1卫</b><div class="g">户型</div></div><div><b>中楼层/18层</b><div class="g">楼层</div></div></div></div>
<div class="card">{rows([("付款方式", pay), ("入住", "随时入住"), ("电梯", "有"), ("地铁", "距 5 号线 文三路站 600 米")])}</div>
<div class="card"><div class="g">房东 吴先生 · 个人房源 · 13 分钟前回复</div></div>""")


def memo(v):
    day, word = ("11月28日", "报消单") if v == "a" else ("11月27日", "报销单")
    return desk("内部通知 — 文稿", f"""<div style="padding:26px 60px;font-size:14px;line-height:2">
<div style="font-size:18px;font-weight:700;text-align:center">关于提交 11 月差旅{"报销" if True else ""}材料的通知</div>
各位同事：<br>　　为按时完成 11 月账务结算，请出差的同事于 <b>{day}（周{"五" if v == "a" else "四"}）</b>下班前，将{word}和发票原件交到财务部 3 楼 302 室。
逾期提交的将顺延到下月处理。电子发票请打印后附在{word}后面，并在背面签名。<br>
　　如有疑问，请联系财务部 陈** 分机 8021。<br><div style="text-align:right">财务部<br>2026 年 11 月 24 日</div></div>""")


def bill(v):
    tx = [("11-23", "青柚超市", "-128.40"), ("11-21", "行旅出行 打车", "-36.00"), ("11-20", "工资代发", "+12,500.00"),
          ("11-19", "老街面馆", "-41.00"), ("11-18", "电费 代扣", "-186.32")]
    if v == "b":
        tx = [("11-24", "小禾外卖", "-46.50")] + tx
    lis = "".join(f'<div class="row" style="padding:11px 0;border-bottom:1px solid #f0f1f3"><span>{n}<div class="g">{d}</div></span>'
                  f'<span style="font-weight:600;{"color:#1f9d55" if a.startswith("+") else ""}">{a}</span></div>' for d, n, a in tx)
    return phone("12:30" if v == "a" else "19:05", "收支明细", f"""<div class="card"><div class="g">储蓄卡 尾号 0426</div><div style="font-size:13px;margin-top:6px">本月支出</div>
<div style="font-size:26px;font-weight:700">{"¥2,391.72" if v == "a" else "¥2,438.22"}</div></div><div class="card" style="padding:2px 14px">{lis}</div>""")


def route(v):
    mins, km, note, color = ("32", "18.4", "畅通 · 经内环高架", "#1f9d55") if v == "a" else ("41", "18.4", "前方拥堵 2.1 公里 · 经内环高架", "#e5484d")
    return phone("17:05" if v == "a" else "17:48", "", f"""<div style="height:470px;background:#e8eef2;position:relative;overflow:hidden">
<div style="position:absolute;left:-40px;top:120px;width:500px;height:14px;background:#fff;transform:rotate(-12deg)"></div>
<div style="position:absolute;left:120px;top:-20px;width:14px;height:520px;background:#fff;transform:rotate(8deg)"></div>
<div style="position:absolute;left:60px;top:360px;width:290px;height:8px;border-radius:4px;background:{color};transform:rotate(-38deg);transform-origin:left"></div>
<div style="position:absolute;left:52px;top:350px;font-size:22px">🟢</div><div style="position:absolute;left:280px;top:160px;font-size:24px">📍</div></div>
<div class="card" style="margin-top:-30px;position:relative"><div style="display:flex;gap:16px;font-size:14px;color:#666;margin-bottom:8px"><b style="color:#2f6fde">驾车</b><span>公交</span><span>步行</span><span>骑行</span></div>
<div style="font-size:28px;font-weight:700">{mins} 分钟 <span style="font-size:16px;color:#666;font-weight:400">{km} 公里</span></div>
<div style="color:{color};font-size:14px;margin-top:4px">{note}</div><div class="g" style="margin-top:4px">我的位置 → 虹桥火车站 · 红绿灯 9 个 · 打车约 ¥62</div>
<div class="btn" style="background:#2f6fde;color:#fff;margin-top:12px">开始导航</div></div>""")


def slide(v):
    q3 = "1.2" if v == "a" else "1.35"
    return desk("Q3 经营回顾.slides — 放映", f"""<div style="position:absolute;top:34px;left:0;right:0;bottom:0;background:#1f2329;padding:20px 40px">
<div style="background:#fff;height:100%;padding:26px 36px"><div style="font-size:24px;font-weight:700;color:#1d3557">Q3 收入同比增长</div>
<div style="display:flex;align-items:flex-end;gap:40px;height:250px;margin:24px 20px 0;border-bottom:2px solid #333">
{"".join(f'<div style="text-align:center;flex:1"><div style="font-weight:700;margin-bottom:4px">{x} 亿</div><div style="height:{float(x) * 150:.0f}px;background:{c}"></div></div>' for x, c in [("0.82", "#a8c5e6"), ("0.95", "#a8c5e6"), ("1.08", "#a8c5e6"), (q3, "#e8710a")])}</div>
<div style="display:flex;gap:40px;margin:6px 20px 0">{"".join(f'<div style="flex:1;text-align:center" class="g">{x}</div>' for x in ["Q4 去年", "Q1", "Q2", "Q3"])}</div>
<div style="margin-top:18px;font-size:14px">• Q3 收入 <b>{q3} 亿元</b>，主要来自华东、华南新客户<br>• 毛利率 41%，与 Q2 持平</div>
<div class="g" style="text-align:right;margin-top:6px">4 / 12</div></div></div>""")


def receipt_pair(v):
    items = [("拿铁（大杯）", 2, 28)] if v == "a" else [("拿铁（大杯）", 1, 28), ("美式（大杯）", 1, 24)]
    total = sum(n * p for _, n, p in items)
    lis = "".join(f'<div style="display:flex;justify-content:space-between"><span>{n}</span><span>x{c}</span><span>{c * p:.2f}</span></div>' for n, c, p in items)
    return f"""<!doctype html><html><head><meta charset="utf-8"><meta name="shot" content="576x768"><style>
*{{margin:0;padding:0;box-sizing:border-box}}body{{width:576px;height:768px;overflow:hidden;position:relative;font-family:{FONT};
background:#8d8f92;background-image:radial-gradient(ellipse at 30% 20%,#b5b7ba,#6c6e71)}}
.p{{position:absolute;left:118px;top:70px;width:340px;padding:24px 22px 34px;background:#fbfaf6;font-size:14px;line-height:1.8;transform:rotate({2 if v == "a" else -2}deg);
box-shadow:4px 8px 16px rgba(0,0,0,.4)}}.d{{border-top:1px dashed #777;margin:6px 0}}</style></head><body><div class="p">
<div style="text-align:center;font-size:19px;font-weight:700">晨光咖啡 CHENGUANG</div><div style="text-align:center;font-size:12px">体育东路店　020-0000-5589</div><div class="d"></div>
<div>订单号：{"1124-0087" if v == "a" else "1124-0153"}</div><div>时间：2026-11-24 {"09:12" if v == "a" else "15:40"}</div><div class="d"></div>
<div style="display:flex;justify-content:space-between;font-weight:700"><span>品名</span><span>数量</span><span>金额</span></div>{lis}<div class="d"></div>
<div style="display:flex;justify-content:space-between;font-weight:700"><span>合计</span><span>{total:.2f}</span></div>
<div style="display:flex;justify-content:space-between"><span>扫码支付</span><span>{total:.2f}</span></div><div class="d"></div>
<div style="text-align:center;font-size:12px">会员积分 +{total}　谢谢惠顾</div></div></body></html>"""


def ticket(v):
    if v == "a":
        no, dep, arr, car, seat, st = "G7015", "08:05", "09:13", "05车", "08A", '<span style="background:#e6f0ff;color:#2f6fde;padding:1px 8px;border-radius:4px">已出票</span>'
    else:
        no, dep, arr, car, seat, st = "G7023", "09:10", "10:21", "07车", "12C", '<span style="background:#fff3e0;color:#e8710a;padding:1px 8px;border-radius:4px">已改签</span>'
    return phone("07:20" if v == "a" else "07:31", "行程详情", f"""
<div class="card"><div style="display:flex;justify-content:space-between;font-size:13px"><span>2026年11月25日 周三</span>{st}</div>
<div style="display:flex;justify-content:space-between;align-items:center;margin-top:12px"><div><div style="font-size:28px;font-weight:700">{dep}</div><div>上海虹桥</div></div>
<div style="text-align:center;font-size:13px;color:#666">{no}<div style="border-top:1px solid #ccc;width:70px;margin:4px auto"></div>约 1 小时</div>
<div style="text-align:right"><div style="font-size:28px;font-weight:700">{arr}</div><div>南京南</div></div></div>
<div style="display:flex;justify-content:space-between;margin-top:14px;background:#f4f6f8;border-radius:8px;padding:10px 12px;font-size:14px"><span>{car} {seat}号</span><span>二等座</span><span>¥ 139.5</span></div></div>
<div class="card">{rows([("乘车人", "周**"), ("检票口", "14" if v == "a" else "17"), ("订单号", "E2611230442")])}</div>""")


def plan(v):
    name, price, data, call, extra = (("畅享 59", "59", "30GB", "200 分钟", "视频会员 1 选 1") if v == "a"
                                      else ("畅享 79", "79", "60GB", "300 分钟", "视频会员 1 选 1 · 5G 加速包"))
    return phone("20:15", "套餐详情", f"""<div class="card" style="background:linear-gradient(135deg,#4a6cf7,#7b5cf0);color:#fff">
<div style="font-size:14px">青禾通信 · 5G 套餐</div><div style="font-size:28px;font-weight:700;margin-top:6px">{name}</div>
<div style="font-size:22px;margin-top:4px">¥{price}<span style="font-size:13px">/月</span></div></div>
<div class="card">{rows([("国内通用流量", data), ("国内通话", call), ("短信", "按量 0.1 元/条"), ("权益", extra), ("合约", "无合约，次月生效")])}</div>
<div class="btn" style="background:#4a6cf7;color:#fff;margin:14px 12px">立即办理</div>""")


PAIRS = {"shop": shop, "notice": notice, "sheet": sheet, "quote": quote, "chat": chat, "settings": settings, "flight": flight,
         "lease": lease, "menu": menu, "cart": cart, "calendar": calendar, "express": express, "apphome": apphome,
         "rental": rental, "memo": memo, "bill": bill, "route": route, "slide": slide, "receipt": receipt_pair,
         "ticket": ticket, "plan": plan}
PHONE_PAIRS = {"shop", "chat", "settings", "flight", "menu", "cart", "express", "apphome", "rental", "bill", "route", "ticket", "plan"}


# ------------------------------------------------------------------------------------------------ 改过的照片

def emoji(ch, size):
    """A colour emoji as an RGBA image (Apple Color Emoji only comes in a few sizes; 160 then scaled)."""
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype("/System/Library/Fonts/Apple Color Emoji.ttc", 160)
    im = Image.new("RGBA", (200, 200), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((20, 20), ch, font=f, embedded_color=True)
    im = im.crop(im.getbbox())
    return im.resize((size, int(size * im.size[1] / im.size[0])), Image.LANCZOS)


def paste(img, ch, size, xy):
    e = emoji(ch, size)
    img.paste(e, xy, e)
    return img


def patch(img, box, src):
    """Cover box (x0, y0, x1, y1) with the same-size region whose top-left is src, softened at the edge."""
    from PIL import Image, ImageFilter
    x0, y0, x1, y1 = box
    piece = img.crop((src[0], src[1], src[0] + x1 - x0, src[1] + y1 - y0))
    mask = Image.new("L", piece.size, 0)
    from PIL import ImageDraw
    ImageDraw.Draw(mask).rectangle((6, 6, piece.size[0] - 7, piece.size[1] - 7), fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(4))
    img.paste(piece, (x0, y0), mask)
    return img


def fill(img, box, color=None):
    """Cover box with a smooth vertical blend of the colours just above and below it (sky)."""
    from PIL import ImageDraw, ImageFilter
    x0, y0, x1, y1 = box
    px = img.load()
    d = ImageDraw.Draw(img)
    for x in range(x0, x1):
        top, bot = px[x, max(0, y0 - 3)], px[x, min(img.size[1] - 1, y1 + 3)]
        for y in range(y0, y1):
            t = (y - y0) / max(1, y1 - y0)
            px[x, y] = tuple(int(top[i] * (1 - t) + bot[i] * t) for i in range(3))
    region = img.crop((x0 - 4, y0 - 4, x1 + 4, y1 + 4)).filter(ImageFilter.GaussianBlur(2))
    img.paste(region, (x0 - 4, y0 - 4))
    return img


def fill_h(img, box):
    """Cover box row by row with a blend of the colours just left and right of it (sky behind a thin object)."""
    from PIL import ImageFilter
    x0, y0, x1, y1 = box
    px = img.load()
    for y in range(y0, y1):
        lft, rgt = px[max(0, x0 - 3), y], px[min(img.size[0] - 1, x1 + 3), y]
        for x in range(x0, x1):
            t = (x - x0) / max(1, x1 - x0)
            px[x, y] = tuple(int(lft[i] * (1 - t) + rgt[i] * t) for i in range(3))
    region = img.crop((x0 - 3, y0 - 3, x1 + 3, y1 + 3)).filter(ImageFilter.GaussianBlur(1.5))
    img.paste(region, (x0 - 3, y0 - 3))
    return img


def hue(img, box, keep, shift, poly=None, min_s=90):
    """Rotate the hue of pixels in box (and inside poly, if given) whose hue is in keep (lo, hi) on 0..255 and that are
    saturated enough."""
    from PIL import Image, ImageDraw
    hsv = img.convert("HSV")
    px = hsv.load()
    x0, y0, x1, y1 = box
    inside = None
    if poly:
        m = Image.new("L", img.size, 0)
        ImageDraw.Draw(m).polygon(poly, fill=255)
        inside = m.load()
    for x in range(x0, x1):
        for y in range(y0, y1):
            if inside and not inside[x, y]:
                continue
            h, s, v = px[x, y]
            lo, hi = keep
            if s > min_s and v > 50 and (lo <= h <= hi if lo <= hi else (h >= lo or h <= hi)):
                px[x, y] = ((h + shift) % 256, s, v)
    return hsv.convert("RGB")


def flip(img):
    from PIL import ImageOps
    return ImageOps.mirror(img)


CAR = [(34, 252), (90, 214), (200, 182), (258, 108), (350, 98), (455, 104), (502, 122), (538, 180), (548, 228),
       (526, 290), (492, 312), (400, 350), (334, 398), (262, 424), (180, 396), (108, 392), (36, 342)]   # the red car in d64bb4beb6d8c220

# name -> (xm id, function that makes version b)
EDITS = {
    "heli": ("9c42c996aa8d74b6", lambda im: hue(im, (0, 0) + im.size, (230, 50), 150)),          # 红黄直升机 → 蓝紫
    "bird": ("cce7e7d24978f49c", lambda im: patch(im, (235, 135, 440, 395), (20, 135))),         # 擦掉沙滩上的鸟和倒影
    "sheep": ("b41f3d60bbba282d", lambda im: patch(patch(im, (108, 268, 156, 304), (262, 268)), (350, 284, 400, 320), (290, 284))),
    "plane": ("913b67b82c41dfa9", lambda im: paste(im, "🐕", 110, (520, 340))),                  # 草地上加一只狗
    "tree": ("6954456e61b1b10e", lambda im: fill_h(fill_h(im, (122, 58, 248, 160)), (180, 158, 214, 184))),   # 擦掉山顶的树
    "lamp": ("3de993090575e1e1", lambda im: paste(im, "✈️", 110, (290, 110))),                    # 天上加一架飞机
    "fries": ("116b7e072589a6ef", lambda im: paste(im, "🍗", 140, (220, 330))),                  # 薯条上加一个鸡腿
    "sausage": ("d9dbc4893a7e9b93", flip),                                                      # 左右翻转
    "car": ("d64bb4beb6d8c220", lambda im: hue(im, (0, 0) + im.size, (210, 30), 140, CAR, 35)),  # 中间的红车 → 蓝车
    "boats": ("2911453cc61834d8", lambda im: paste(im, "🦆", 70, (595, 380))),                   # 水面加一只鸭子
    "hut": ("a113daa957a0f221", lambda im: paste(im, "⛵", 70, (285, 168))),                     # 海上加一艘帆船
    "ski": ("d6b8b01e4ce6950a", lambda im: patch(im, (152, 122, 332, 282), (152, 318))),         # 擦掉中间蹲着的人
}


def make_edits(xm_dir, raw):
    out = {}
    for name, (k, fn) in EDITS.items():
        im = xm.open_photo(k, xm_dir, raw)
        b = fn(im.copy())
        b.save(os.path.join(xm.IMG, f"cmp_{name}_b.jpg"), quality=92)
        out[name] = (f"xm_{k}.jpg", f"cmp_{name}_b.jpg")
    return out


# ------------------------------------------------------------------------------------------------ 题

Q = []
FIRST, SECOND = "1", "2"


def page_q(pair, order, q, kind, design, facts=None, answers=None, never=None):
    a, b = f"cmp_{pair}_a.png", f"cmp_{pair}_b.png"
    Q.append({"images": [a, b] if order == "ab" else [b, a], "q": q, "kind": kind, "category": "page",
              "facts": facts, "answers": answers, "never": never or [], "design": design})


def photo_q(name, order, q, kind, design, facts=None, answers=None, never=None):
    Q.append({"edit": name, "order": order, "q": q, "kind": kind, "category": "photo",
              "facts": facts, "answers": answers, "never": never or [], "design": design})


# 截图对（28）
page_q("shop", "ab", "这两张截图里，这个杯子的价格有什么变化？", "diff", "商品页降价：299 → 259，第二张多「限时直降」；别的没变",
       facts=["299", "259"])
page_q("shop", "ab", "哪张截图是降价以后的？", "which", "降价后的（259）放在后面", answers=[SECOND])
page_q("notice", "ba", "这两张是同一个通知，哪张是更新后的？", "which", "更新版（标题带「更新」、有更新时间）放在前面", answers=[FIRST])
page_q("notice", "ab", "停水安排改了哪些地方？", "diff", "日期 26→27 日、结束时间 17:00→15:00、范围 1–3 → 1–5 号楼；电话没变",
       facts=["27日|27号|周五", "15:00|15点|下午3点|下午三点", "5号楼|1至5"], never=["0571"])
page_q("sheet", "ab", "这两张表哪里不一样？", "diff", "华东 10 月 12,800 → 13,200（合计、总计跟着变），新增西南一行",
       facts=["华东", "13200", "西南"])
page_q("quote", "ab", "两份报价单哪家总价更便宜？便宜多少？", "diff", "启明 22,700、森泰 21,800，森泰便宜 900（椅子便宜、会议桌贵）",
       facts=["森泰", "900"], never=["启明更便宜|启明便宜"])
page_q("quote", "ab", "两家的交货期和付款方式有什么不同？", "diff", "启明 7 个工作日、预付 30%；森泰 15 个工作日、货到验收后一次付清",
       facts=["7个工作日|7天", "15个工作日|15天", "30%", "货到|验收后|一次付清"])
page_q("chat", "ab", "第二张截图里少了哪条消息？是谁发的？", "diff", "林晓撤回了「周五聚餐改到江边那家烤鱼了，7 点」",
       facts=["林晓", "烤鱼"])
page_q("settings", "ab", "这两张设置截图，哪些开关变了？", "diff", "蓝牙开 → 关，低电量模式关 → 开；无线局域网、自动亮度、勿扰没变",
       facts=["蓝牙", "低电量"], never=["勿扰|飞行模式|无线局域网|自动亮度"])
page_q("flight", "ab", "两张航班截图，航班信息有什么变化？", "diff", "准点 → 延误，14:20 → 15:45，登机口 B12 → C23，到达 17:25 → 18:50",
       facts=["15:45|15点45|下午3点45", "C23", "延误|晚点|推迟"])
page_q("flight", "ba", "我现在应该去哪个登机口？", "point", "新的那张（状态更新于 13:40，延误）放在前面：C23；旧的 B12 不对",
       answers=["C23"], never=["B12"])
page_q("lease", "ab", "这两版合同改了哪几处？", "diff", "第三条月租 4,500 → 4,800；第五条违约金一个月 → 两个月租金",
       facts=["4800", "违约金|第五条", "两个月"], never=["押二|押金改"])
page_q("menu", "ab", "菜单上哪些涨价了？", "diff", "牛肉面 28 → 32、卤蛋 3 → 4；酸辣粉、小笼包没变",
       facts=["牛肉面", "卤蛋"], never=["酸辣粉|小笼包|黄瓜|酸梅汤"])
page_q("menu", "ab", "第二张菜单多了哪个菜？", "point", "新增冰粉 8 元", answers=["冰粉"])
page_q("cart", "ab", "第二张购物车里少了什么？", "point", "无线鼠标被删了；合计 722 → 633", answers=["无线鼠标|鼠标"],
       never=["键盘|保温杯|收纳盒"])
page_q("calendar", "ab", "这周的日程有什么变化？", "diff", "产品评审周三 15:00 → 周四 10:00，周五多了 8:00 体检",
       facts=["产品评审", "周四|26日|26号", "10:00|10点|上午十点", "体检"])
page_q("express", "ab", "哪张是最新的物流状态？", "which", "派送中那张（09:05 派送中）放在后面", answers=[SECOND])
page_q("apphome", "ab", "第二张比第一张多了什么？", "diff", "首页多了一条「新人专享 立减20元」的横幅", facts=["立减20|20元|新人专享"])
page_q("rental", "ab", "两张截图里这套房子的条件有什么不同？", "diff", "月租 3,800 → 3,500，押一付三 → 押一付一；面积户型没变",
       facts=["3500", "押一付一"], never=["面积变|户型变"])
page_q("rental", "ba", "哪张是降价以后的？", "which", "3,500（已降价）那张放在前面", answers=[FIRST])
page_q("memo", "ab", "第二版通知改了哪些字？", "diff", "「报消单」改成「报销单」（两处），截止日 11月28日（周五）→ 11月27日（周四）",
       facts=["报销", "27"])
page_q("bill", "ab", "第二张账单比第一张多了哪一笔？", "diff", "多了 11-24 小禾外卖 -46.50", facts=["小禾外卖|外卖", "46.5|46.50"])
page_q("route", "ab", "两次查的路线，预计时间差了多少？", "point", "32 分钟 → 41 分钟，多了 9 分钟（拥堵）", answers=["9分钟|多9分钟|9 分钟"],
       never=["8分钟|10分钟"])
page_q("slide", "ab", "第二版幻灯片改了什么？", "diff", "Q3 收入 1.2 亿 → 1.35 亿（柱子和要点都改了）", facts=["1.35"])
page_q("receipt", "ab", "两张小票买的东西有什么不同？", "diff", "第一张拿铁 ×2（56），第二张拿铁 ×1 + 美式 ×1（52）", facts=["美式"])
page_q("ticket", "ab", "改签以后车次和座位变成什么了？", "diff", "第二张「已改签」：G7015 08A → G7023 07车 12C", facts=["G7023", "07车|7车|7号车厢", "12C"],
       never=["08A"])
page_q("plan", "ab", "两个套餐差在哪里？", "diff", "59 元 30GB 200 分钟 vs 79 元 60GB 300 分钟，79 的多 5G 加速包",
       facts=["60GB|60G", "300分钟", "79"])
page_q("sheet", "ab", "第二张表比第一张多了哪个区域？", "point", "多了西南一行", answers=["西南"], never=["华北|华南|华中"])

# 照片对（12）
photo_q("heli", "ab", "这两张图有什么不一样？", "diff", "直升机颜色改了：红黄 → 蓝紫（色相整体转），别的一样", facts=["蓝|紫"])
photo_q("bird", "ab", "第二张比第一张少了什么？", "point", "沙滩上的鸟被擦掉了", answers=["鸟|一只鸟|水鸟|鹬"])
photo_q("sheep", "ab", "这两张照片哪里不一样？", "diff", "第二张草地上少了两只羊（左下一只、中间一只）", facts=["羊", "少|5只|五只|两只"])
photo_q("plane", "ab", "第二张比第一张多了什么？", "point", "草地上贴了一只狗（emoji 风格）", answers=["狗|小狗|一只狗"])
photo_q("tree", "ba", "这两张照片哪里不一样？", "diff", "改过的（没有树）在前：山坡上的那棵树没了", facts=["树"])
photo_q("lamp", "ab", "第二张天上多了什么？", "point", "天上贴了一架飞机", answers=["飞机|一架飞机"])
photo_q("fries", "ab", "第二张多了什么吃的？", "point", "薯条上多了一个鸡腿", answers=["鸡腿|炸鸡腿|鸡肉|鸡"])
photo_q("sausage", "ab", "这两张照片有什么不同？", "diff", "第二张是左右翻转的（酱碟从右边到左边）", facts=["翻转|镜像|反过来|对调|调换|左边|右边|左右|换到"])
photo_q("car", "ab", "两张照片里，中间那辆车有什么不同？", "diff", "中间那辆老式轿车从红色变成蓝色（左边那辆和红墙没变）",
        facts=["蓝", "红|橙"])
photo_q("boats", "ab", "第二张比第一张多了什么？", "point", "水面上贴了一只鸭子", answers=["鸭子|鸭|小鸭子"])
photo_q("hut", "ba", "哪一张是P过的？", "which", "改过的（海上多一艘帆船）在前", answers=[FIRST])
photo_q("ski", "ab", "这两张照片哪里不一样？", "diff", "第二张中间蹲着的那个人被擦掉了", facts=["人", "少|没了|不见|擦掉|消失|去掉"])


# ------------------------------------------------------------------------------------------------ 写出

def shrink_pages():
    from PIL import Image
    for name in PHONE_PAIRS:
        for v in "ab":
            p = os.path.join(xm.IMG, f"cmp_{name}_{v}.png")
            if not os.path.exists(p):
                print("还没渲染：", os.path.basename(p))
                continue
            im = Image.open(p)
            if max(im.size) > xm.LONG:
                im.thumbnail((xm.LONG, xm.LONG), Image.LANCZOS)
                im.save(p)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--xm-dir")
    ap.add_argument("--raw")
    ap.add_argument("--shrink", action="store_true")
    a = ap.parse_args()
    if a.shrink:
        shrink_pages()
        return
    os.makedirs(PAGES, exist_ok=True)
    os.makedirs(SETS, exist_ok=True)
    for name, fn in PAIRS.items():
        for v in "ab":
            with open(os.path.join(PAGES, f"cmp_{name}_{v}.html"), "w", encoding="utf-8") as fh:
                fh.write(fn(v))
    ids = [k for k, _ in EDITS.values()]
    missing = xm.copy(ids, a.xm_dir, a.raw)
    edits = make_edits(a.xm_dir, a.raw)
    rows = []
    for k, x in enumerate(Q, 1):
        r = {"id": f"cp{k:02d}"}
        if x["category"] == "photo":
            a_, b_ = edits[x["edit"]]
            r["images"] = [a_, b_] if x["order"] == "ab" else [b_, a_]
        else:
            r["images"] = x["images"]
        r.update(q=x["q"], kind=x["kind"], category=x["category"])
        if x["facts"]:
            r["facts"] = x["facts"]
        if x["answers"]:
            r["answers"] = x["answers"]
        r.update(never=x["never"], design=x["design"])
        rows.append(r)
    path = os.path.join(SETS, "compare.jsonl")
    with open(path, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    xm.write_attribution(os.path.join(HERE, "attribution.json"), ids)
    print(f"{len(rows)} 题，{len(PAIRS) * 2} 个页面，{len(EDITS)} 张改过的照片" + (f"；缓存里缺 {len(missing)} 张原图" if missing else ""))


if __name__ == "__main__":
    main()
