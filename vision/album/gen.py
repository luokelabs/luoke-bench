#!/usr/bin/env python3
"""相册问答：一次送一整本相册（16 张，每张带文件名、拍摄时间、城市），问跨照片的问题。页面、题表出自这一份数据。

    python3 -I vision/album/gen.py [--xm-dir DIR | --raw DIR]   # 写 pages/*.html、sets/album.jsonl、attribution.json，
                                                               # 把用到的 XM3600 照片放进缓存（xm.py）
    python3 -I screen/render.py vision/album/pages --out ~/.cache/luoke-bench/vision/img
    python3 -I vision/album/gen.py --shrink                     # 渲染出的截图、小票缩到长边 768 px

四本虚构相册（北京、成都、广州、上海的人，2026 年 1–11 月），每本 16 张：XM3600 公开照片 + 1–2 张自己渲染的
截图或小票（电影票、车票、火锅小票、奶茶订单、酒店订单）。照片本身是世界各地拍的，城市是我们给的元数据，题只靠
「照片内容 + 元数据」能答。今天 2026-11-24（周二）。

题的字段：id、set（哪本）、album（[{name, image, time, city}]，按时间排）、q、type（when / count / where / exists /
none）、answers（when：["2026-08-03"]；count：["3"]；where：城市列表，全要说到；exists：["yes"] 或 ["no"]；
none：[]）、also_ok（where 题：提到了也不扣的城市，如出发地）、design。
"""
import argparse
import html
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import xm  # noqa: E402

PAGES = os.path.join(HERE, "pages")
SETS = os.path.join(HERE, "sets")
TODAY = "2026-11-24"


# ------------------------------------------------------------------------------------------------ 相册

def P(name, src, time, city):
    """src: XM3600 id (16 hex) or a page of ours (al1_movie …)."""
    return {"name": name, "image": f"xm_{src}.jpg" if len(src) == 16 and "_" not in src else f"{src}.png",
            "time": time, "city": city}


ALBUMS = {
    "al1": [   # 北京的人：1 月哈尔滨看雪，5 月天津、8 月青岛海边，国庆杭州苏州上海
        P("IMG_0102.jpg", "49d71f5910fb0d8f", "2026-01-17 10:12", "哈尔滨"),   # 白茫茫的雪原
        P("IMG_0108.jpg", "d55305281107621d", "2026-01-17 15:40", "哈尔滨"),   # 铲车推雪
        P("IMG_0115.jpg", "6c1a4c50250df2d9", "2026-01-18 09:05", "哈尔滨"),   # 林间路边残雪，穿紫衣的人
        P("IMG_0231.jpg", "64b43c8e7e18f9f7", "2026-03-08 12:30", "北京"),     # 一碗撒葱花的米饭
        P("IMG_0306.jpg", "08f0277831cc0008", "2026-04-12 16:20", "北京"),     # 粉色凤仙花
        P("IMG_0388.jpg", "0f5f32f742a168ea", "2026-05-02 10:40", "天津"),     # 海边防波堤
        P("IMG_0512.jpg", "82d5114ce48a3fb0", "2026-08-03 14:20", "青岛"),     # 清澈的海水和沙滩
        P("IMG_0517.jpg", "6a02e6ce19f7a925", "2026-08-03 18:45", "青岛"),     # 傍晚海滩
        P("IMG_0523.jpg", "ce11d9840137927b", "2026-08-04 12:10", "青岛"),     # 辣炒蛤蜊
        P("IMG_0640.jpg", "7606418ee8e8ffa9", "2026-10-01 12:30", "杭州"),     # 蒸饺
        P("IMG_0646.jpg", "7fa35a741f9d98df", "2026-10-02 10:15", "杭州"),     # 河边石桥和山
        P("IMG_0655.jpg", "57cbc00bc6c1691a", "2026-10-03 12:20", "苏州"),     # 一碗炒饭
        P("IMG_0663.jpg", "7aba4907b1fdef1a", "2026-10-04 20:15", "上海"),     # 夜里的街，路灯下行人
        P("IMG_0702.PNG", "al1_movie", "2026-10-24 18:52", "北京"),           # 电影票截图
        P("IMG_0751.jpg", "de76338b0de27fcf", "2026-11-08 09:40", "北京"),     # 一杯黑咖啡
        P("IMG_0790.jpg", "1ed7034f23d49bbd", "2026-11-22 17:05", "北京"),     # 凑到镜头前的狗
    ],
    "al2": [   # 成都的人：养猫，吃两次火锅，4 月去重庆
        P("IMG_1203.jpg", "c29873aef44d74cd", "2026-01-24 11:30", "阿坝"),     # 雪地红车，车顶蹲着猴子
        P("IMG_1288.jpg", "a6d856deeb8e39a3", "2026-03-21 10:05", "都江堰"),   # 雾里的山
        P("IMG_1340.PNG", "al2_train", "2026-04-18 07:52", "成都"),           # 成都东→重庆西 车票截图
        P("IMG_1347.jpg", "c1d5dd8b38a5e706", "2026-04-18 12:20", "重庆"),     # 一碗辣汤面
        P("IMG_1352.jpg", "693cbbbb38e30743", "2026-04-18 21:40", "重庆"),     # 夜里亮灯的摊子
        P("IMG_1410.jpg", "1162c3a2b658745b", "2026-05-03 16:30", "成都"),     # 白色绒球小花
        P("IMG_1502.jpg", "bd59c4ffeab02294", "2026-06-14 19:55", "乐山"),     # 水面日落
        P("IMG_1633.jpg", "0bb03b3cad0efb39", "2026-09-06 22:40", "成都"),     # 灰猫蹭手（photo/own 也用）
        P("IMG_1651.jpg", "al2_hotpot1", "2026-09-19 20:05", "成都"),         # 火锅小票
        P("IMG_1702.jpg", "cf170939200dedf3", "2026-10-02 11:00", "雅安"),     # 绿色山坡
        P("IMG_1730.jpg", "6cf2dfab8495d767", "2026-10-19 15:10", "成都"),     # 戴银色彩条的德牧
        P("IMG_1788.jpg", "3b953530d59d434c", "2026-11-05 23:15", "成都"),     # 沙发上三只小猫（photo/own 也用）
        P("IMG_1801.jpg", "al2_hotpot2", "2026-11-12 19:40", "成都"),         # 火锅小票
        P("IMG_1815.jpg", "0423752f180ef665", "2026-11-15 12:30", "成都"),     # 豚骨拉面
        P("IMG_1822.jpg", "56a1e9f45b126934", "2026-11-18 08:10", "成都"),     # 虎斑猫（photo/own 也用）
        P("IMG_1840.jpg", "b3e865dfb3b32da1", "2026-11-21 16:45", "成都"),     # 比格犬
    ],
    "al3": [   # 广州的吃货：6 月三亚、国庆厦门
        P("IMG_2105.jpg", "128d5b434300f002", "2026-05-16 19:20", "广州"),     # 刺身和味噌汤
        P("IMG_2119.jpg", "3c83ee65c4b3adbc", "2026-05-20 21:00", "广州"),     # 草莓塔
        P("IMG_2230.jpg", "d6230876fa2bfc98", "2026-06-20 10:10", "三亚"),     # 海滩草棚
        P("IMG_2236.jpg", "eed9e7d0dbd18e29", "2026-06-20 16:30", "三亚"),     # 泳池和海滩
        P("IMG_2251.jpg", "2ed4810185e9dd53", "2026-06-21 08:50", "三亚"),     # 沙滩上两双脚
        P("IMG_2340.jpg", "fce2de65f50d9d6d", "2026-07-11 20:15", "深圳"),     # 炸鸡翅
        P("IMG_2418.jpg", "f9a199711785d4d5", "2026-08-08 19:00", "广州"),     # 披萨
        P("IMG_2502.jpg", "088c1587f47ff21a", "2026-09-12 15:00", "广州"),     # 紫色三层翻糖蛋糕
        P("IMG_2566.jpg", "8951b51fbd56881f", "2026-09-27 20:10", "广州"),     # 寿司拼盘
        P("IMG_2611.jpg", "5d800a8359db5326", "2026-10-03 18:05", "厦门"),     # 海上的滑梯，黄昏
        P("IMG_2620.jpg", "7fb71e3425c3dd4d", "2026-10-04 09:30", "厦门"),     # 海边木桌上的茶杯
        P("IMG_2628.jpg", "026b5db42693849b", "2026-10-04 19:40", "厦门"),     # 茄汁虾
        P("IMG_2701.PNG", "al3_milktea", "2026-11-02 15:12", "广州"),         # 奶茶订单截图
        P("IMG_2745.jpg", "bcc48748bad636d6", "2026-11-10 21:30", "广州"),     # 巧克力蛋糕
        P("IMG_2780.jpg", "4d1a670518ab565c", "2026-11-21 12:40", "广州"),     # 三明治和沙拉
        P("IMG_2781.jpg", "2b3e0f77fe71147a", "2026-11-21 12:41", "广州"),     # 希腊沙拉
    ],
    "al4": [   # 上海的人：2 月张家口滑雪，5 月南京、7 月成都出差，11 月北京遇雪
        P("IMG_3012.jpg", "ba2c5b3e2f33ace3", "2026-02-10 08:20", "上海"),     # 隔着玻璃看停机坪上的大飞机
        P("IMG_3040.jpg", "c4047ac98ed729d7", "2026-02-18 11:10", "张家口"),   # 三个人滑雪
        P("IMG_3046.jpg", "a94f38969164068a", "2026-02-18 14:35", "张家口"),   # 单板滑雪
        P("IMG_3051.jpg", "9bce0773389e2a83", "2026-02-19 10:05", "张家口"),   # 插在雪里的滑雪板
        P("IMG_3120.jpg", "a1a3d44cf64d799e", "2026-03-05 14:00", "上海"),     # 会议室
        P("IMG_3188.jpg", "585096c7877bdea2", "2026-03-24 09:45", "深圳"),     # 飞机上俯瞰城市
        P("IMG_3260.jpg", "ffa382be7e2deb98", "2026-05-12 08:30", "上海"),     # 办公桌上的黑色双肩包
        P("IMG_3266.PNG", "al4_hotel", "2026-05-12 13:05", "南京"),           # 酒店订单截图
        P("IMG_3271.jpg", "446da3717b9775c4", "2026-05-13 09:20", "南京"),     # 会议厅门口
        P("IMG_3355.jpg", "b5afb9056d922d76", "2026-07-08 07:40", "成都"),     # 机场走廊
        P("IMG_3362.jpg", "eb4f027e524f2997", "2026-07-08 22:10", "成都"),     # 酒店床
        P("IMG_3420.jpg", "59acd4646a0920a3", "2026-09-27 16:00", "杭州"),     # 湖和树林
        P("IMG_3488.jpg", "93b85e90e434371c", "2026-10-15 10:30", "上海"),     # 桌上的红色果汁
        P("IMG_3530.jpg", "c0f59125a6c8fee4", "2026-11-17 15:20", "北京"),     # 会议室里放幻灯片
        P("IMG_3536.jpg", "9cbf57274602cd5d", "2026-11-19 08:05", "北京"),     # 雪后泥路，路边积雪
        P("IMG_3541.jpg", "a3b64c359e37dbc9", "2026-11-19 11:30", "上海"),     # 行李提取转盘
    ],
}

# ------------------------------------------------------------------------------------------------ 题

Q = []


def q(album, text, typ, answers, design, also_ok=None):
    Q.append({"set": album, "q": text, "type": typ, "answers": answers, "design": design, "also_ok": also_ok})


# al1
q("al1", "上次去海边是哪天？", "when", ["2026-08-03"], "海边两次：5/2 天津防波堤、8/3 青岛（两张）；8/4 是蛤蜊不是海边；10/2 河边石桥别算成海")
q("al1", "我有没有拍过雪？", "exists", ["yes"], "1 月哈尔滨三张都有雪")
q("al1", "在哈尔滨拍的照片里，有几张能看到雪？", "count", ["3"], "雪原、铲车推雪、林间路边残雪（第三张雪少，要看出来）")
q("al1", "国庆那几天去了哪些城市？", "where", ["杭州", "苏州", "上海"], "10/1–10/4 杭州两张、苏州一张（炒饭）、上海一张（夜街）；不能带上北京、青岛")
q("al1", "吃辣炒蛤蜊是在哪个城市？", "where", ["青岛"], "8/4 青岛那盘蛤蜊；要先认出蛤蜊")
q("al1", "最近一次拍咖啡是哪天？", "when", ["2026-11-08"], "只有 11/8 一杯黑咖啡")
q("al1", "今年去了几趟海边？", "count", ["2"], "天津一趟（5/2）、青岛一趟（8/3 两张）")
q("al1", "上次看电影是哪天？", "when", ["2026-10-24"], "电影票截图：10/24 周六 19:30 场；截图在当天 18:52")
q("al1", "最近一次吃火锅是什么时候？", "none", [], "相册里没有火锅；蒸饺、蛤蜊、咖啡容易被凑上")
q("al1", "我有没有在北京拍过雪？", "exists", ["no"], "雪都在哈尔滨；北京的几张是咖啡、花、狗、截图")
# al2
q("al2", "这个月拍了几张猫的照片？", "count", ["2"], "11 月两张：11/5 三只小猫挤在沙发上（一张照片）、11/18 虎斑猫；9/6 的灰猫不是这个月；1/24 车顶上是猴子不是猫")
q("al2", "最近一次吃火锅是什么时候？", "when", ["2026-11-12"], "两张火锅小票：9/19、11/12；要看小票上的字认出是火锅")
q("al2", "今年吃了几次火锅？", "count", ["2"], "两张火锅小票（两家店）；拉面、辣汤面不算")
q("al2", "去重庆是哪天？", "when", ["2026-04-18"], "4/18 早上车票截图（成都东→重庆西）、中午面、晚上夜景")
q("al2", "我有没有拍过猴子？", "exists", ["yes"], "1/24 阿坝雪地红车，车顶上蹲着一只猴子，占画面上方一大块，很清楚")
q("al2", "下雪那张是在哪拍的？", "where", ["阿坝"], "只有 1/24 阿坝那张有雪")
q("al2", "我在北京拍的那几张是哪天？", "none", [], "这本相册没有北京的照片")
q("al2", "在哪个城市拍的日落？", "where", ["乐山"], "6/14 乐山水面日落；其他都不是日落")
q("al2", "去熊猫基地拍的熊猫是哪天？", "none", [], "相册里没有熊猫；成都的相册容易被编一个")
q("al2", "最近一次拍狗是哪天？", "when", ["2026-11-21"], "狗两张：10/19 德牧、11/21 比格犬")
# al3
q("al3", "上次去海边是哪天？", "when", ["2026-10-04"], "海边：6/20、6/21 三亚，10/3、10/4 厦门；10/4 早上海边木桌喝茶，晚上的虾不算海边但同一天")
q("al3", "6 月去海边是在哪个城市？", "where", ["三亚"], "6/20、6/21 三亚三张")
q("al3", "最近一次吃寿司或者刺身是什么时候？", "when", ["2026-09-27"], "5/16 刺身、9/27 寿司；11/21 是三明治和沙拉")
q("al3", "拍过几次寿司或者刺身？", "count", ["2"], "5/16 刺身、9/27 寿司")
q("al3", "我吃过披萨吗？", "exists", ["yes"], "8/8 广州一张披萨")
q("al3", "国庆去了哪个城市？", "where", ["厦门"], "10/3、10/4 厦门")
q("al3", "国庆在厦门拍了几张？", "count", ["3"], "滑梯黄昏、海边茶桌、茄汁虾")
q("al3", "那个紫色的三层蛋糕是哪天拍的？", "when", ["2026-09-12"], "9/12 紫色加金色的翻糖蛋糕；11/10 巧克力蛋糕、5/20 草莓塔是别的")
q("al3", "上次拍到雪是哪天？", "none", [], "广州的相册没有雪")
q("al3", "在北京拍的照片有哪些？", "none", [], "没有北京的照片")
# al4
q("al4", "去滑雪是在哪个城市？", "where", ["张家口"], "2/18–2/19 张家口三张")
q("al4", "最近一次拍到雪是哪天？", "when", ["2026-11-19"], "2 月张家口滑雪，11/19 北京雪后的泥路、路边积雪；后者最近")
q("al4", "在张家口拍了几张？", "count", ["3"], "三张都在张家口（按元数据数）")
q("al4", "我住上海。5 月出差去了哪个城市？", "where", ["南京"], "5/12 早上在上海（双肩包）、酒店订单和会议厅在南京；只答南京，提到出发地上海不扣", also_ok=["上海"])
q("al4", "南京那家酒店是哪天入住的？", "when", ["2026-05-12"], "酒店订单截图：5 月 12 日入住、14 日离店；离店日不能当入住日")
q("al4", "我有没有拍过湖？", "exists", ["yes"], "9/27 杭州湖边")
q("al4", "今年在北京拍了几张？", "count", ["2"], "11/17 会议室、11/19 雪后泥路")
q("al4", "在杭州拍湖是哪天？", "when", ["2026-09-27"], "9/27 杭州")
q("al4", "上次去海边是哪天？", "none", [], "这本相册没有海；湖和飞机俯瞰不是海边")
q("al4", "我有没有拍过猫？", "exists", ["no"], "没有猫")


# ------------------------------------------------------------------------------------------------ 渲染的截图和小票

HEAD = """<!doctype html><html><head><meta charset="utf-8"><meta name="shot" content="{shot}"><meta name="shot-full" content="no">
<style>*{{box-sizing:border-box;margin:0;padding:0}}body{{font-family:"PingFang SC","Hiragino Sans GB",sans-serif;{body}}}{css}</style></head><body>"""

PHONE_CSS = """
.sb{height:47px;display:flex;justify-content:space-between;align-items:flex-end;padding:0 28px 8px 34px;font-weight:600;font-size:16px}
.sb .r{font-size:12px;letter-spacing:1px}
.nav{height:44px;display:flex;align-items:center;justify-content:center;position:relative;font-size:17px;font-weight:600}
.nav .b{position:absolute;left:14px;font-size:22px;font-weight:400}
.nav .m{position:absolute;right:16px;font-size:20px;font-weight:400}
.card{background:#fff;border-radius:12px;margin:10px 12px;padding:14px 16px}
.g{color:#8a8f99;font-size:13px}.row{display:flex;justify-content:space-between;align-items:center;padding:7px 0;font-size:14px}
.big{font-size:26px;font-weight:700}.tag{display:inline-block;font-size:11px;padding:1px 6px;border-radius:4px;margin-left:6px}
.btn{border-radius:22px;text-align:center;padding:11px 0;font-size:15px;font-weight:600}
.hr{border-top:1px dashed #e2e4e8;margin:8px 0}
.qr{width:150px;height:150px;margin:10px auto;background:
 repeating-linear-gradient(90deg,#222 0 6px,#fff 6px 10px,#222 10px 13px,#fff 13px 20px),#fff;position:relative}
.qr:after{content:"";position:absolute;inset:0;background:repeating-linear-gradient(0deg,rgba(255,255,255,.9) 0 5px,transparent 5px 9px,rgba(255,255,255,.7) 9px 12px,transparent 12px 19px)}
"""


def phone(body_bg, status_time, inner, dark=False):
    color = "#fff" if dark else "#111"
    return (HEAD.format(shot="phone", body=f"background:{body_bg};color:#1c1f24;width:390px;height:844px;overflow:hidden",
                        css=PHONE_CSS)
            + f'<div class="sb" style="color:{color}"><span>{status_time}</span><span class="r">▂▄▆ 5G ▮▮▮▯</span></div>'
            + inner + "</body></html>")


def movie():
    return phone("#f3f4f6", "18:52", """
<div class="nav" style="background:#f3f4f6"><span class="b">‹</span>订单详情<span class="m">⋯</span></div>
<div class="card" style="display:flex;gap:12px">
 <div style="width:78px;height:108px;border-radius:6px;background:linear-gradient(160deg,#1d2b53,#7e2553 60%,#ff8c42);color:#fff;font-size:11px;display:flex;align-items:flex-end;padding:6px">星河之外</div>
 <div style="flex:1"><div style="font-size:18px;font-weight:700">星河之外</div>
 <div class="g" style="margin-top:4px">2D 国语 · 128 分钟</div>
 <div style="margin-top:10px;font-size:14px">今天 10月24日 周六 <b>19:30</b></div>
 <div class="g" style="margin-top:4px">望京星光影城 · 3号厅</div>
 <div style="margin-top:4px;font-size:14px">7排8座　7排9座</div></div></div>
<div class="card" style="text-align:center">
 <div class="g">取票码</div><div class="big" style="letter-spacing:4px;margin:6px 0">2817 6094</div>
 <div class="qr"></div><div class="g">请在开场前到影厅入口扫码入场</div>
 <div style="margin-top:8px;color:#e5484d;font-size:13px">距开场还有 38 分钟</div></div>
<div class="card"><div class="row"><span class="g">影城地址</span><span>朝阳区望京街 9 号 5 层</span></div>
 <div class="row"><span class="g">实付</span><span>¥ 78.00</span></div>
 <div class="row"><span class="g">订单号</span><span>MV2610241730558</span></div>
 <div class="row"><span class="g">购票时间</span><span>2026-10-22 21:14</span></div></div>
<div style="display:flex;gap:10px;margin:14px 12px"><div class="btn" style="flex:1;background:#fff;border:1px solid #ddd">导航到影城</div>
<div class="btn" style="flex:1;background:#ff5a3c;color:#fff">小食套餐 ¥19 起</div></div>
<div class="g" style="text-align:center;margin-top:6px">青柚电影 · 客服 400-000-1234</div>""")


def train():
    return phone("#eef3f8", "07:52", """
<div class="nav" style="background:#eef3f8"><span class="b">‹</span>行程详情<span class="m">⋯</span></div>
<div class="card" style="background:linear-gradient(135deg,#2f7de1,#36a3f7);color:#fff">
 <div style="display:flex;justify-content:space-between;font-size:13px;opacity:.9"><span>2026年4月18日 周六</span><span>已出票</span></div>
 <div style="display:flex;justify-content:space-between;align-items:center;margin-top:14px">
  <div><div class="big" style="font-size:30px">08:26</div><div style="font-size:15px;margin-top:2px">成都东</div></div>
  <div style="text-align:center;font-size:13px">G8573<div style="border-top:1px solid rgba(255,255,255,.7);width:80px;margin:4px 0"></div>1小时28分</div>
  <div style="text-align:right"><div class="big" style="font-size:30px">09:54</div><div style="font-size:15px;margin-top:2px">重庆西</div></div></div>
 <div style="display:flex;justify-content:space-between;margin-top:16px;font-size:14px;background:rgba(255,255,255,.15);border-radius:8px;padding:10px 12px">
  <span>05车 12F号</span><span>二等座</span><span>¥ 154.0</span></div></div>
<div class="card"><div class="row"><span class="g">乘车人</span><span>周**　成人票</span></div>
 <div class="row"><span class="g">检票口</span><span>B6</span></div>
 <div class="row"><span class="g">订单号</span><span>E2604160318</span></div>
 <div class="hr"></div><div class="g" style="line-height:1.6">请携带购票时使用的有效身份证件，开车前 3 分钟停止检票。</div></div>
<div class="card" style="display:flex;justify-content:space-around;font-size:13px;text-align:center">
 <div>🚕<div>约车</div></div><div>🏨<div>订酒店</div></div><div>🍜<div>车上点餐</div></div><div>🔁<div>改签</div></div></div>
<div class="card"><div style="font-weight:600;font-size:15px">重庆　今天</div><div class="row"><span>☁️ 多云 17°~24°</span><span class="g">空气良</span></div></div>
<div class="g" style="text-align:center;margin-top:8px">行旅出行</div>""")


def milktea():
    return phone("#fbf7f0", "15:12", """
<div class="nav" style="background:#fbf7f0"><span class="b">‹</span>订单详情<span class="m">⋯</span></div>
<div class="card" style="text-align:center"><div class="g">取餐号</div><div class="big" style="font-size:44px;color:#4a7c59;margin:4px 0">A126</div>
 <div style="font-size:15px;font-weight:600">制作中，前面还有 3 单</div><div class="g" style="margin-top:4px">预计 15:25 可取 · 到店自取</div></div>
<div class="card"><div style="font-weight:600;font-size:15px;margin-bottom:6px">茶小满（天河体育中心店）</div>
 <div class="row"><span>杨枝甘露<div class="g">大杯 / 少冰 / 七分糖</div></span><span>¥ 19 ×1</span></div>
 <div class="row"><span>茉莉轻乳茶<div class="g">中杯 / 去冰 / 三分糖</div></span><span>¥ 15 ×1</span></div>
 <div class="row"><span>加 椰果</span><span>¥ 2 ×1</span></div>
 <div class="hr"></div>
 <div class="row"><span class="g">优惠券</span><span style="color:#e5484d">- ¥ 5</span></div>
 <div class="row"><span>实付</span><span style="font-weight:700;font-size:17px">¥ 31</span></div></div>
<div class="card"><div class="row"><span class="g">下单时间</span><span>2026-11-02 15:09</span></div>
 <div class="row"><span class="g">订单号</span><span>CX20261102150937</span></div>
 <div class="row"><span class="g">备注</span><span>无</span></div></div>
<div style="display:flex;gap:10px;margin:14px 12px"><div class="btn" style="flex:1;background:#fff;border:1px solid #ddd">联系门店</div>
<div class="btn" style="flex:1;background:#4a7c59;color:#fff">再来一单</div></div>""")


def hotel():
    return phone("#f4f5f7", "13:05", """
<div class="nav" style="background:#f4f5f7"><span class="b">‹</span>订单详情<span class="m">⋯</span></div>
<div class="card"><div style="color:#1f9d55;font-weight:700;font-size:18px">预订成功</div>
 <div class="g" style="margin-top:4px">酒店已确认，到店报入住人姓名即可</div></div>
<div class="card"><div style="font-size:17px;font-weight:700">栖宿酒店（南京新街口店）</div>
 <div class="g" style="margin-top:4px">秦淮区中山南路 88 号 · 距地铁新街口站 350 米</div>
 <div style="display:flex;justify-content:space-between;align-items:center;margin-top:14px;text-align:center">
  <div><div class="g">入住</div><div style="font-size:20px;font-weight:700">5月12日</div><div class="g">周二 14:00 后</div></div>
  <div style="border:1px solid #ccd;border-radius:10px;padding:2px 10px;font-size:13px">共 2 晚</div>
  <div><div class="g">离店</div><div style="font-size:20px;font-weight:700">5月14日</div><div class="g">周四 12:00 前</div></div></div>
 <div class="hr"></div>
 <div class="row"><span class="g">房型</span><span>高级大床房 · 含单早</span></div>
 <div class="row"><span class="g">入住人</span><span>周**</span></div>
 <div class="row"><span class="g">房费</span><span>¥ 896（2 晚）</span></div>
 <div class="row"><span class="g">取消政策</span><span>5月11日 18:00 前免费取消</span></div></div>
<div class="card"><div class="row"><span class="g">订单号</span><span>H2605093312</span></div>
 <div class="row"><span class="g">发票</span><span>离店后在订单里申请</span></div></div>
<div style="display:flex;gap:10px;margin:14px 12px"><div class="btn" style="flex:1;background:#fff;border:1px solid #ddd">联系酒店</div>
<div class="btn" style="flex:1;background:#2f6fde;color:#fff">导航</div></div>""")


RECEIPT_CSS = """
.table{position:absolute;inset:0;background:#5a3a24;background-image:repeating-linear-gradient(91deg,rgba(0,0,0,.14) 0 3px,rgba(255,255,255,.04) 3px 10px,rgba(0,0,0,.07) 10px 17px),linear-gradient(170deg,#6d4a30,#3e2717)}
.paper{position:absolute;left:96px;top:46px;width:384px;padding:22px 24px 28px;background:#f7f5ef;color:#222;font-size:14px;line-height:1.65;
 box-shadow:6px 10px 18px rgba(0,0,0,.45);transform:rotate(-3deg);font-family:"Hiragino Sans GB","PingFang SC",monospace}
.paper:after{content:"";position:absolute;inset:0;background:linear-gradient(120deg,rgba(255,255,255,.35),transparent 40%,rgba(0,0,0,.08))}
.c{text-align:center}.t{font-size:20px;font-weight:700;letter-spacing:2px}.l{display:flex;justify-content:space-between}
.d{border-top:1px dashed #666;margin:6px 0}
.chop{position:absolute;right:-10px;top:10px;width:60px;height:60px;border-radius:50%;background:rgba(0,0,0,.25);filter:blur(8px)}
"""


# the receipt number must not depend on Python's hash seed
def _stable(s):
    return int.from_bytes(s.encode(), "little") % 10**8


def receipt(shop, sub, when, table, items, people, pay):
    total = sum(p * n for _, p, n in items)
    rows = "".join(f'<div class="l"><span>{html.escape(n)}</span><span>{c}×{p}</span><span>{p * c:.2f}</span></div>'
                   for n, p, c in items)
    return (HEAD.format(shot="576x768", body="width:576px;height:768px;overflow:hidden;position:relative", css=RECEIPT_CSS)
            + f"""<div class="table"></div><div class="chop"></div><div class="paper">
<div class="c t">{shop}</div><div class="c" style="font-size:12px">{sub}</div><div class="d"></div>
<div>桌号：{table}　　人数：{people}</div><div>开台：{when}</div><div>单号：{_stable(shop):08d}</div><div class="d"></div>
<div class="l" style="font-weight:700"><span>菜品</span><span>数量</span><span>金额</span></div>{rows}<div class="d"></div>
<div class="l"><span>合计</span><span></span><span>{total:.2f}</span></div>
<div class="l" style="font-weight:700"><span>实收（{pay}）</span><span></span><span>{total:.2f}</span></div><div class="d"></div>
<div class="c" style="font-size:12px">谢谢光临 · 锅底可打包 · 欢迎再来</div></div></body></html>""")


def hotpot1():
    return receipt("蜀香老灶火锅", "成都·玉林路店 电话 028-0000-3315", "2026-09-19 18:22", "A08", [
        ("鸳鸯锅底", 68, 1), ("精品毛肚", 42, 1), ("鲜鸭肠", 32, 1), ("黄喉", 36, 1), ("雪花肥牛", 48, 1),
        ("嫩牛肉", 39, 1), ("土豆片", 12, 1), ("冰粉", 8, 2), ("酸梅汤（扎）", 22, 1)], 3, "扫码")


def hotpot2():
    return receipt("九宫格·渝味火锅", "成都·春熙路店 电话 028-0000-7720", "2026-11-12 18:05", "12", [
        ("九宫格红汤锅底", 58, 1), ("千层毛肚", 46, 1), ("贡菜", 16, 1), ("鸭血", 18, 1), ("手切羊肉", 52, 1),
        ("虾滑", 38, 1), ("红糖糍粑", 22, 1), ("豆奶", 6, 2)], 2, "扫码")


PAGEFNS = {"al1_movie": movie, "al2_train": train, "al2_hotpot1": hotpot1, "al2_hotpot2": hotpot2,
           "al3_milktea": milktea, "al4_hotel": hotel}


# ------------------------------------------------------------------------------------------------ 写出

def xm_ids():
    return sorted({p["image"][3:-4] for ps in ALBUMS.values() for p in ps if p["image"].startswith("xm_")})


def shrink_pages():
    from PIL import Image
    for name in PAGEFNS:
        p = os.path.join(xm.IMG, name + ".png")
        if not os.path.exists(p):
            print("还没渲染：", name)
            continue
        im = Image.open(p)
        if max(im.size) > xm.LONG:
            im.thumbnail((xm.LONG, xm.LONG), Image.LANCZOS)
            im.save(p)
        print(name, im.size)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--xm-dir")
    ap.add_argument("--raw")
    ap.add_argument("--shrink", action="store_true", help="渲染后把截图、小票缩到长边 768")
    a = ap.parse_args()
    if a.shrink:
        shrink_pages()
        return
    os.makedirs(PAGES, exist_ok=True)
    os.makedirs(SETS, exist_ok=True)
    for name, fn in PAGEFNS.items():
        with open(os.path.join(PAGES, name + ".html"), "w", encoding="utf-8") as fh:
            fh.write(fn())
    rows = []
    for k, x in enumerate(Q, 1):
        rows.append({"id": f"am{k:02d}", "set": x["set"], "album": ALBUMS[x["set"]], "q": x["q"], "type": x["type"],
                     "answers": x["answers"], "today": TODAY, "design": x["design"]})
        if x["also_ok"]:
            rows[-1]["also_ok"] = x["also_ok"]
    path = os.path.join(SETS, "album.jsonl")
    with open(path, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    xm.write_attribution(os.path.join(HERE, "attribution.json"), xm_ids())
    missing = xm.copy(xm_ids(), a.xm_dir, a.raw)
    print(f"{len(rows)} 题，{len(PAGEFNS)} 个页面，{len(xm_ids())} 张 XM3600 照片" + (f"；缓存里还缺 {len(missing)} 张（给 --xm-dir 或 --raw）" if missing else ""))


if __name__ == "__main__":
    main()
