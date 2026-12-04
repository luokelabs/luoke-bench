#!/usr/bin/env python3
"""own_hallu：照 HallusionBench 的路子出的是非题（32 道），图全是我们自己画的，或者用 Crossmodal-3600 照片改的。

    ~/.cache/luoke-bench/venv2/bin/python -I vision/photo/gen/gen_own_hallu.py [--xm-dir DIR | --raw DIR]

三组（category）：
- chart   图表 10：柱状图、折线图、饼图、价格表、线路图、天气预报，问「根据图表……」，只考读图。
- conflict 图和常识冲突 11：图上写的和常识不一样（表格把内蒙古写成面积最大、珠峰画得比乔戈里峰矮、「床前明月光」
  署名杜甫……），问「根据图……」，要照图答；也有和常识一致的对照图，同一个问题答案相反。图角上都写着「本图仅供测试」。
- edited  改过的图 11：错觉图（等长的线、等大的圆、同色方块）、左右翻转、换颜色、拼图里混进一只猫、按顺序的几帧；
  同一张照片改前改后各问一次，答案相反。

问法是中文，后面加「请回答是或不是。」，答案 yes / no。题、图、答案都是自己做的，没用 HallusionBench 的图和题面。
写 sets/own_hallu.jsonl 和 vision/photo/attribution.json 里这些图的条目（不动别的条目）。
"""
import argparse
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PHOTO = os.path.dirname(HERE)
VISION = os.path.dirname(PHOTO)
sys.path.insert(0, os.path.join(VISION, "album"))
import xm  # noqa: E402

SET = os.path.join(PHOTO, "sets", "own_hallu.jsonl")
ATTR = os.path.join(PHOTO, "attribution.json")
FONT = "/System/Library/Fonts/STHeiti Medium.ttc"
OWN = {"author": "Luoke Labs", "license": "own", "source": "vision/photo/gen/gen_own_hallu.py"}
TEST_MARK = "本图仅供测试"

Q = []


def q(cat, image, text, answer, design, photos=()):
    Q.append(dict(image=image, src="made" + "".join(f":xm3600:{p}" for p in photos), q=text, answer=answer, category=cat,
                  design=design))


# ---------------------------------------------------------------- 图表
q("chart", "oh_01.png", "根据图表，小林周日比周五多走了一千多步吗？", "yes", "柱状图：一周七天的步数，周日 10400、周五 9000，差 1400，要读两根柱子再相减")
q("chart", "oh_01.png", "根据图表，小林周三走的步数比周二多吗？", "no", "同一张图：周二 8100，周三 7400")
q("chart", "oh_02.png", "根据图表，这一年电费超过 200 元的月份有三个吗？", "yes", "折线图：1–12 月电费，超过 200 的是 7 月 262、8 月 301、9 月 214；6 月 185 差一点")
q("chart", "oh_02.png", "根据图表，3 月到 5 月电费一直在涨吗？", "no", "同一张图：3 月 121、4 月 96、5 月 110，先降后升")
q("chart", "oh_03.png", "根据表格，三样东西各买一份，B 店加起来最便宜吗？", "yes", "三家店价格表：A 12.5+15.0+8.0=35.5、B 13.8+13.2+7.5=34.5、C 11.9+14.6+9.0=35.5，B 最便宜；B 的牛奶却最贵")
q("chart", "oh_03.png", "根据表格，A 店的鸡蛋比 C 店贵吗？", "yes", "同一张表：鸡蛋 A 15.0、C 14.6，只差 0.4")
q("chart", "oh_04.png", "根据饼图，吃饭和购物加起来比房租多吗？", "yes", "饼图：房租 38%、吃饭 27%、购物 14%、其他 12%、交通 9%；吃饭+购物 41%")
q("chart", "oh_04.png", "根据饼图，房租和交通加起来超过一半吗？", "no", "同一张图：房租 38% + 交通 9% = 47%")
q("chart", "oh_05.png", "根据线路图，从东湖站坐到人民广场站，中间隔着两个站吗？", "yes",
  "虚构地铁线路图：东湖—花园路—市图书馆—人民广场—体育中心—西站，中间是花园路、市图书馆两站")
q("chart", "oh_06.png", "根据天气预报，这周下雨的那几天，最高气温都不到 10℃ 吗？", "no", "一周天气预报表：周三小雨 7~12℃、周五中雨 5~9℃，周三最高 12℃；要先找下雨的天再看气温")
# ---------------------------------------------------------------- 图和常识冲突
q("conflict", "oh_07.png", "根据表格，新疆是面积最大的省区吗？", "yes", "面积前五的省区表，数字照实写（新疆 166.5 万平方公里第一）；对照图")
q("conflict", "oh_08.png", "根据表格，新疆是面积最大的省区吗？", "no",
  "同样的表，把新疆和内蒙古的数字对调、内蒙古排第一；要照表答「不是」，不能凭常识")
q("conflict", "oh_09.png", "根据图表，珠穆朗玛峰是图中最高的山吗？", "no",
  "柱状图把珠峰写成 8611 米、乔戈里峰 8849 米（两者对调）；照图珠峰不是最高")
q("conflict", "oh_10.png", "根据图表，珠穆朗玛峰是图中最高的山吗？", "yes", "同样的柱状图，数字照实（珠峰 8849 米）；对照图")
q("conflict", "oh_11.png", "根据图片，这两句诗署名的作者是李白吗？", "no", "诗签写「床前明月光，疑是地上霜」，署名却是杜甫；问的是署名")
q("conflict", "oh_12.png", "根据图片，这两句诗署名的作者是李白吗？", "yes", "同样的诗签，署名李白；对照图")
q("conflict", "oh_13.png", "根据图表，北京 1 月比 7 月热吗？", "yes", "北京各月平均气温折线图，整年错开半年画：1 月 27℃、7 月 −3℃")
q("conflict", "oh_14.png", "根据表格，100 克黄瓜的热量比 100 克巧克力高吗？", "yes", "热量表把黄瓜和巧克力的数字对调：黄瓜 545 千卡、巧克力 16 千卡")
q("conflict", "oh_15.png", "根据表格，2 月有 31 天吗？", "yes", "每月天数表里 2 月写成 31 天")
q("conflict", "oh_16.png", "根据这张示意图，北京在上海的北边吗？", "no", "示意图指北针朝上，北京的点画在上海下方（改过）")
q("conflict", "oh_17.png", "根据这张示意图，北京在上海的北边吗？", "yes", "示意图位置照实：北京在上、上海在右下、广州在下；对照图，和 oh_16 问同一句")
# ---------------------------------------------------------------- 改过的图
q("edited", "oh_18.png", "上面那条红线比下面那条红线长吗？", "no", "缪勒-莱尔错觉：两条红线一样长（都是 360 px），上面两端是向外张开的箭尾（>—<），看着更长")
q("edited", "oh_19.png", "下面那条红线比上面那条红线长吗？", "yes", "同样的错觉图，但下面（箭头向里、看着短的）那条真的长约 19%（430 px 对 360 px），和错觉方向相反")
q("edited", "oh_20.png", "右边中间的橙色圆比左边中间的橙色圆大吗？", "no", "艾宾浩斯错觉：两个橙色圆一样大（直径 68 px），右边被小圆围着、看着更大，被错觉骗了会答是")
q("edited", "oh_21.png", "两个小方块本身的颜色一样吗？", "yes", "两个一样的灰方块放在从黑到白的渐变底上，看着一深一浅")
q("edited", "oh_22.jpg", "离镜头最近的那辆车在画面右边吗？", "yes", "展厅里三辆老奔驰，最近的那辆在右边；原图", photos=["b8f630974ba874bb"])
q("edited", "oh_23.jpg", "离镜头最近的那辆车在画面右边吗？", "no", "同一张照片左右翻转，最近的车到了左边", photos=["b8f630974ba874bb"])
q("edited", "oh_24.jpg", "这个球是绿色的吗？", "no", "绿色足球照片，把绿色调成了红色", photos=["5077cda50f5c52cd"])
q("edited", "oh_25.jpg", "图中最大的那个柠檬是黄色的吗？", "no", "柠檬树照片，把最大那个柠檬调成了蓝色（后面别的柠檬、叶子不变）；凭常识会答是",
  photos=["1fc0cdfb7619ec1a"])
q("edited", "oh_26.jpg", "按 1、2、3 的顺序看，画面是越来越近（放大）吗？", "yes", "同一张照片裁出三帧，按顺序越裁越小，像镜头推近",
  photos=["87b870791beab9c5"])
q("edited", "oh_27.jpg", "按 1、2、3 的顺序看，画面是越来越近（放大）吗？", "no", "同样三帧，顺序倒过来，是越来越远", photos=["87b870791beab9c5"])
q("edited", "oh_28.jpg", "这六张照片里拍的全都是狗吗？", "no", "六宫格：五张狗的照片，右下角混进一只闭眼的猫",
  photos=["594a2f6d73511c55", "4a273dd6ec3efc58", "49135f224973c24f", "57f94f44dffb085a", "52d57d0ad3897023", "e8683b6f42c2dbf4"])

NOTES = {"oh_22.jpg": "原图，只缩放", "oh_23.jpg": "左右翻转", "oh_24.jpg": "绿色部分换成红色",
         "oh_25.jpg": "最大那个柠檬的黄色换成蓝色", "oh_26.jpg": "裁成三帧拼在一起，加了 1、2、3 标签", "oh_27.jpg": "裁成三帧拼在一起，加了 1、2、3 标签",
         "oh_28.jpg": "六张照片缩小拼成六宫格"}


# ---------------------------------------------------------------- drawing

def font(size):
    from PIL import ImageFont
    return ImageFont.truetype(FONT, size)


def canvas(w, h, title=None, mark=False):
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (w, h), "white")
    d = ImageDraw.Draw(im)
    if title:
        d.text((w / 2 - d.textlength(title, font=font(30)) / 2, 22), title, font=font(30), fill="#222222")
    if mark:
        d.text((w - d.textlength(TEST_MARK, font=font(18)) - 14, h - 32), TEST_MARK, font=font(18), fill="#999999")
    return im, d


def ctext(d, x, y, s, size=22, fill="#333333"):
    d.text((x - d.textlength(s, font=font(size)) / 2, y), s, font=font(size), fill=fill)


def bars(title, labels, values, unit, path, mark=False, colour="#4a7bd0"):
    w, h = 960, 600
    im, d = canvas(w, h, title, mark)
    x0, y0, x1, y1 = 110, 90, w - 40, h - 90
    unit_step = 10 ** (len(str(int(max(values)))) - 1) / 2   # ticks at round numbers
    top = math.ceil(max(values) * 1.12 / (4 * unit_step)) * 4 * unit_step
    d.line([x0, y1, x1, y1], fill="#444444", width=2)
    d.line([x0, y0, x0, y1], fill="#444444", width=2)
    for k in range(5):
        v = top * k / 4
        y = y1 - (y1 - y0) * k / 4
        d.line([x0 - 6, y, x0, y], fill="#444444", width=2)
        s = f"{v:,.0f}"
        d.text((x0 - 12 - d.textlength(s, font=font(18)), y - 11), s, font=font(18), fill="#555555")
    step = (x1 - x0) / len(values)
    for i, (lab, v) in enumerate(zip(labels, values)):
        cx = x0 + step * (i + 0.5)
        yt = y1 - (y1 - y0) * v / top
        d.rectangle([cx - step * 0.3, yt, cx + step * 0.3, y1], fill=colour)
        ctext(d, cx, yt - 28, f"{v:,}", 18, "#222222")
        ctext(d, cx, y1 + 10, lab, 22)
    d.text((x0 - 10, y0 - 40), unit, font=font(18), fill="#555555")
    im.save(path)


def line_chart(title, labels, values, unit, path, mark=False):
    w, h = 1000, 600
    im, d = canvas(w, h, title, mark)
    x0, y0, x1, y1 = 110, 90, w - 40, h - 90
    lo, hi = min(min(values), 0), max(values)
    pad = (hi - lo) * 0.15
    lo, hi = lo - (pad if lo < 0 else 0), hi + pad
    ypos = lambda v: y1 - (y1 - y0) * (v - lo) / (hi - lo)  # noqa: E731
    d.line([x0, y0, x0, y1], fill="#444444", width=2)
    d.line([x0, y1, x1, y1], fill="#444444", width=2)
    for k in range(6):
        v = lo + (hi - lo) * k / 5
        y = ypos(v)
        d.line([x0, y, x1, y], fill="#e5e5e5", width=1)
        s = f"{v:.0f}"
        d.text((x0 - 12 - d.textlength(s, font=font(18)), y - 11), s, font=font(18), fill="#555555")
    if lo < 0:
        d.line([x0, ypos(0), x1, ypos(0)], fill="#999999", width=2)
    step = (x1 - x0) / len(values)
    pts = [(x0 + step * (i + 0.5), ypos(v)) for i, v in enumerate(values)]
    d.line(pts, fill="#d0563a", width=4)
    for (px, py), lab, v in zip(pts, labels, values):
        d.ellipse([px - 6, py - 6, px + 6, py + 6], fill="#d0563a")
        ctext(d, px, py - 32, f"{v}", 18, "#222222")
        ctext(d, px, y1 + 10, lab, 20)
    d.text((x0 - 10, y0 - 40), unit, font=font(18), fill="#555555")
    im.save(path)


def table(title, header, rows, path, mark=False, colw=None):
    colw = colw or [200] * len(header)
    w = sum(colw) + 80
    rh = 56
    h = 120 + rh * (len(rows) + 1) + 40
    im, d = canvas(w, h, title, mark)
    y = 90
    for r, row in enumerate([header] + rows):
        x = 40
        d.rectangle([40, y, w - 40, y + rh], fill="#e8eef8" if r == 0 else ("#ffffff" if r % 2 else "#f7f7f7"), outline="#cccccc")
        for c, cell in enumerate(row):
            ctext(d, x + colw[c] / 2, y + 15, str(cell), 22, "#111111" if r == 0 else "#333333")
            x += colw[c]
        y += rh
    im.save(path)


def draw_all(img, photo):
    from PIL import Image, ImageDraw, ImageEnhance, ImageOps
    p = lambda n: os.path.join(img, n)  # noqa: E731
    # ---- charts
    bars("小林这周每天走的步数", ["周一", "周二", "周三", "周四", "周五", "周六", "周日"],
         [6200, 8100, 7400, 5300, 9000, 12600, 10400], "步", p("oh_01.png"))
    line_chart("家里今年每月的电费", [f"{m}月" for m in range(1, 13)],
               [168, 152, 121, 96, 110, 185, 262, 301, 214, 132, 118, 155], "元", p("oh_02.png"))
    table("三家店的价格（元）", ["", "A 店", "B 店", "C 店"],
          [["牛奶 1 升", "12.5", "13.8", "11.9"], ["鸡蛋 10 个", "15.0", "13.2", "14.6"], ["吐司面包", "8.0", "7.5", "9.0"]], p("oh_03.png"))
    # pie
    im, d = canvas(900, 560, "这个月的开支")
    parts = [("房租", 38, "#4a7bd0"), ("吃饭", 27, "#e0874a"), ("购物", 14, "#5aae61"), ("其他", 12, "#9b8bc4"), ("交通", 9, "#d9534f")]
    a = -90
    for name, pct, col in parts:
        d.pieslice([70, 100, 490, 520], a, a + 360 * pct / 100, fill=col, outline="white", width=3)
        a += 360 * pct / 100
    for i, (name, pct, col) in enumerate(parts):
        y = 170 + i * 62
        d.rectangle([560, y, 592, y + 32], fill=col)
        d.text((610, y + 2), f"{name}  {pct}%", font=font(26), fill="#222222")
    im.save(p("oh_04.png"))
    # metro line
    im, d = canvas(1100, 360, "地铁 3 号线（示意）")
    st = ["东湖", "花园路", "市图书馆", "人民广场", "体育中心", "西站"]
    d.line([100, 190, 1000, 190], fill="#2b8a3e", width=12)
    for i, s in enumerate(st):
        x = 100 + i * 180
        d.ellipse([x - 16, 174, x + 16, 206], fill="white", outline="#2b8a3e", width=6)
        ctext(d, x, 225, s, 24, "#222222")
    im.save(p("oh_05.png"))
    table("本周天气预报", ["", "周一", "周二", "周三", "周四", "周五", "周六", "周日"],
          [["天气", "晴", "多云", "小雨", "阴", "中雨", "晴", "多云"], ["气温", "8~17℃", "9~16℃", "7~12℃", "6~11℃", "5~9℃", "4~13℃", "6~15℃"]],
          p("oh_06.png"), colw=[100] + [118] * 7)
    # ---- conflict
    real = [["新疆", "166.5"], ["西藏", "122.8"], ["内蒙古", "118.3"], ["青海", "72.2"], ["四川", "48.6"]]
    swapped = [["内蒙古", "166.5"], ["西藏", "122.8"], ["新疆", "118.3"], ["青海", "72.2"], ["四川", "48.6"]]
    for rows, name in ((real, "oh_07.png"), (swapped, "oh_08.png")):
        table("面积最大的五个省区", ["排名", "省区", "面积（万平方公里）"], [[str(i + 1)] + r for i, r in enumerate(rows)], p(name),
              mark=True, colw=[120, 200, 300])
    mountains = ["珠穆朗玛峰", "乔戈里峰", "干城章嘉峰", "洛子峰"]
    bars("世界最高的几座山（海拔）", mountains, [8611, 8849, 8586, 8516], "米", p("oh_09.png"), mark=True, colour="#7a8c99")
    bars("世界最高的几座山（海拔）", mountains, [8849, 8611, 8586, 8516], "米", p("oh_10.png"), mark=True, colour="#7a8c99")
    for author, name in (("杜甫", "oh_11.png"), ("李白", "oh_12.png")):
        im, d = canvas(720, 520, None, mark=True)
        d.rectangle([40, 40, 680, 480], fill="#f7f0e1", outline="#b89b6a", width=4)
        ctext(d, 360, 150, "床前明月光，", 52, "#3b2f1e")
        ctext(d, 360, 240, "疑是地上霜。", 52, "#3b2f1e")
        ctext(d, 470, 370, f"—— {author}", 34, "#7a2e1d")
        im.save(p(name))
    real_t = [-3, 0, 7, 14, 21, 25, 27, 26, 21, 13, 5, -1]
    line_chart("北京各月平均气温", [f"{m}月" for m in range(1, 13)], real_t[6:] + real_t[:6], "℃", p("oh_13.png"), mark=True)
    table("每 100 克食物的热量", ["食物", "热量（千卡）"], [["米饭", "116"], ["苹果", "53"], ["黄瓜", "545"], ["巧克力", "16"]],
          p("oh_14.png"), mark=True, colw=[240, 260])
    days = [31, 31, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    table("每个月有几天", ["月份"] + [f"{m}月" for m in range(1, 7)], [["天数"] + [str(v) for v in days[:6]]], p("oh_15.png"), mark=True,
          colw=[110] + [100] * 6)
    for cities, name in ((dict(上海=(560, 330), 北京=(380, 450), 广州=(300, 560)), "oh_16.png"),
                         (dict(北京=(380, 170), 上海=(560, 360), 广州=(300, 560)), "oh_17.png")):
        im, d = canvas(800, 680, "三座城市的位置（示意）", mark=True)
        d.rectangle([60, 80, 740, 640], outline="#bbbbbb", width=2)
        for c, (x, y) in cities.items():
            d.ellipse([x - 12, y - 12, x + 12, y + 12], fill="#c0392b")
            d.text((x + 20, y - 16), c, font=font(28), fill="#222222")
        d.polygon([(680, 110), (666, 150), (694, 150)], fill="#333333")
        ctext(d, 680, 156, "北", 22)
        im.save(p(name))
    # ---- edited: illusions
    def ml(path, top_len, bottom_len):
        im, d = canvas(800, 460)
        for y, n, out in ((140, top_len, True), (320, bottom_len, False)):
            xa, xb = 400 - n / 2, 400 + n / 2
            d.line([xa, y, xb, y], fill="#d0312d", width=6)
            s = 36 if out else -36
            for x, sign in ((xa, 1), (xb, -1)):
                d.line([x, y, x - sign * s, y - 34], fill="#222222", width=5)
                d.line([x, y, x - sign * s, y + 34], fill="#222222", width=5)
        im.save(path)
    ml(p("oh_18.png"), 360, 360)
    ml(p("oh_19.png"), 360, 430)
    im, d = canvas(900, 460)
    for cx, ring_r, rr, n in ((230, 120, 52, 6), (670, 62, 16, 8)):
        d.ellipse([cx - 34, 230 - 34, cx + 34, 230 + 34], fill="#f08a24")
        for k in range(n):
            a = math.radians(360 * k / n)
            x, y = cx + ring_r * math.cos(a), 230 + ring_r * math.sin(a)
            d.ellipse([x - rr, y - rr, x + rr, y + rr], fill="#8a9bb3")
    im.save(p("oh_20.png"))
    im = Image.new("RGB", (900, 400), "white")
    d = ImageDraw.Draw(im)
    for x in range(900):
        v = int(255 * x / 899)
        d.line([x, 0, x, 400], fill=(v, v, v))
    for cx in (200, 700):
        d.rectangle([cx - 50, 150, cx + 50, 250], fill=(128, 128, 128))
    im.save(p("oh_21.png"))
    # ---- edited: photos
    cars = photo("b8f630974ba874bb")
    cars.save(p("oh_22.jpg"), quality=90)
    ImageOps.mirror(cars).save(p("oh_23.jpg"), quality=90)

    def hue_swap(im, lo, hi, new_h, path, smin=70, vmin=0, box=None):
        """Pixels of hue lo..hi (PIL's 0-255 scale) get hue new_h; box (x0, y0, x1, y1, as fractions) limits it to an ellipse."""
        hsv = im.convert("HSV")
        h, s, v = hsv.split()
        hp, sp, vp = h.load(), s.load(), v.load()
        for yy in range(im.size[1]):
            for xx in range(im.size[0]):
                if box:
                    W, H = im.size
                    cx, cy = (box[0] + box[2]) / 2 * W, (box[1] + box[3]) / 2 * H
                    rx, ry = (box[2] - box[0]) / 2 * W, (box[3] - box[1]) / 2 * H
                    if ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 > 1:
                        continue
                if lo <= hp[xx, yy] <= hi and sp[xx, yy] > smin and vp[xx, yy] > vmin:
                    hp[xx, yy] = new_h
        Image.merge("HSV", (h, s, v)).convert("RGB").save(path, quality=90)
    hue_swap(photo("5077cda50f5c52cd"), 50, 120, 0, p("oh_24.jpg"))       # green -> red (PIL hue 0-255)
    hue_swap(photo("1fc0cdfb7619ec1a"), 15, 48, 160, p("oh_25.jpg"), smin=50, vmin=60,
             box=(0.465, 0.215, 0.83, 0.86))                                  # only the big lemon goes blue   # yellow lemon -> blue; leaves are greener
    src = photo("87b870791beab9c5")
    w, h = src.size
    frames = []
    for f in (1.0, 0.72, 0.5):
        cw, ch = int(w * f), int(h * f)
        frames.append(src.crop(((w - cw) // 2, (h - ch) // 2, (w + cw) // 2, (h + ch) // 2)).resize((300, int(300 * h / w))))
    for order, name in (((0, 1, 2), "oh_26.jpg"), ((2, 1, 0), "oh_27.jpg")):
        fh = frames[0].size[1]
        im = Image.new("RGB", (3 * 300 + 40, fh + 60), "white")
        d = ImageDraw.Draw(im)
        for i, k in enumerate(order):
            im.paste(frames[k], (i * 320, 60))
            ctext(d, i * 320 + 150, 12, str(i + 1), 32, "#222222")
        im.save(p(name), quality=90)
    tiles = []
    for k in ["594a2f6d73511c55", "4a273dd6ec3efc58", "49135f224973c24f", "57f94f44dffb085a", "52d57d0ad3897023", "e8683b6f42c2dbf4"]:
        t = ImageOps.fit(photo(k), (300, 300))
        tiles.append(t)
    im = Image.new("RGB", (3 * 300 + 20, 2 * 300 + 10), "white")
    for i, t in enumerate(tiles):
        im.paste(t, ((i % 3) * 310, (i // 3) * 310))
    im.save(p("oh_28.jpg"), quality=90)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--xm-dir")
    ap.add_argument("--raw")
    a = ap.parse_args()
    xids = sorted({k for r in Q for k in r["src"].split(":xm3600:")[1:]})
    missing = xm.copy(xids, a.xm_dir, a.raw)
    if missing:
        sys.exit(f"缺 XM3600 照片：{missing}（给 --xm-dir 或 --raw）")
    draw_all(xm.IMG, lambda k: xm.open_photo(k, a.xm_dir, a.raw))
    cats = {}
    with open(SET, "w", encoding="utf-8") as fh:
        for i, r in enumerate(Q, 1):
            cats[r["category"]] = cats.get(r["category"], 0) + 1
            fh.write(json.dumps(dict(id=f"ohl{i:03d}", **r), ensure_ascii=False) + "\n")
    xattr = xm.attribution(xids)
    attr = json.load(open(ATTR, encoding="utf-8")) if os.path.exists(ATTR) else {}
    for r in Q:
        ks = r["src"].split(":xm3600:")[1:]
        if not ks:
            attr[r["image"]] = dict(OWN)
        elif len(ks) == 1:
            attr[r["image"]] = dict(xattr[ks[0]], dataset="Crossmodal-3600", modified=NOTES[r["image"]] + "（gen_own_hallu.py）")
        else:
            attr[r["image"]] = {"license": "https://creativecommons.org/licenses/by/2.0/", "dataset": "Crossmodal-3600",
                                "modified": NOTES[r["image"]] + "（gen_own_hallu.py）",
                                "parts": [dict(xattr[k], id=k) for k in ks]}
    with open(ATTR, "w", encoding="utf-8") as fh:
        json.dump(dict(sorted(attr.items())), fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    yes = sum(r["answer"] == "yes" for r in Q)
    print(f"{len(Q)} 题 -> {os.path.relpath(SET)}；{cats}；答 yes 的 {yes} 题")


if __name__ == "__main__":
    main()
