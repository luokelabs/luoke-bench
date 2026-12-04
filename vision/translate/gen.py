#!/usr/bin/env python3
"""拍照翻译：用户拍了外文的东西（菜单、路牌、包装、告示）问「这写的什么」。页面和题表出自这一份数据。

    python3 -I vision/translate/gen.py          # 写 pages/*.html 和 sets/translate.jsonl
    python3 -I screen/render.py vision/translate/pages --out ~/.cache/luoke-bench/vision/img

每个场景：一张「拍的照片」（纸张或招牌质感、倾斜透视、光照不均、反光或遮挡，都用 CSS 做），一道题。
外文都是自己写的；店名、品牌、药名虚构，地名、车站用真的。题里「今天」是 2026-11-24（周二）。

题的字段：id、page、q、kind（full 整段翻译 / point 问一项）、category（menu / sign / package / notice）、lang、
point 题 answers（短答案和同义写法），full 题 facts（要译出的要点，每条「关键词|同义」）和 ref（参考译文，
拿它当回答必须满分）；never（翻错会出事的说法，回答里出现就 0 分）；design。
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
PAGES = os.path.join(HERE, "pages")
SETS = os.path.join(HERE, "sets")
TODAY = "2026-11-24"
os.makedirs(PAGES, exist_ok=True)

# ------------------------------------------------------------------------------------------------ 照片质感

NOISE = ("url(\"data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='240' height='240'>"
         "<filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.85' numOctaves='2' stitchTiles='stitch'/>"
         "<feColorMatrix values='0 0 0 0 .5 0 0 0 0 .5 0 0 0 0 .5 0 0 0 .55 0'/></filter>"
         "<rect width='100%' height='100%' filter='url(%23n)'/></svg>\")")

BG = {
    "wood": "background:#8a5a34;background-image:repeating-linear-gradient(92deg,rgba(0,0,0,.10) 0 3px,rgba(255,255,255,.04) 3px 9px,rgba(0,0,0,.06) 9px 15px),linear-gradient(180deg,#9b6a40,#74482a)",
    "darkwood": "background:#4a3020;background-image:repeating-linear-gradient(88deg,rgba(0,0,0,.18) 0 2px,rgba(255,255,255,.03) 2px 11px),linear-gradient(160deg,#5b3b27,#3a2416)",
    "marble": "background:#ddd;background-image:linear-gradient(115deg,transparent 40%,rgba(120,120,120,.07) 41%,transparent 43%),linear-gradient(60deg,transparent 65%,rgba(120,120,120,.05) 66%,transparent 68%),radial-gradient(ellipse at 40% 40%,#f2f2f2,#c9c9c9)",
    "steel": "background:#9aa0a6;background-image:repeating-linear-gradient(90deg,rgba(255,255,255,.06) 0 1px,transparent 1px 4px),linear-gradient(180deg,#b9bec3,#7d838a)",
    "tile": "background:#d9d4c7;background-image:linear-gradient(rgba(0,0,0,.18) 2px,transparent 2px),linear-gradient(90deg,rgba(0,0,0,.18) 2px,transparent 2px),linear-gradient(180deg,#e6e1d4,#b9b3a4);background-size:120px 60px,120px 60px,100% 100%",
    "ceiling": "background:#3b4048;background-image:repeating-linear-gradient(90deg,rgba(255,255,255,.05) 0 2px,transparent 2px 160px),radial-gradient(ellipse at 30% 0%,#8d939c,#2b2f35 70%)",
    "street": "background:linear-gradient(180deg,#a9c6de 0%,#d4e2ec 38%,#8f8a80 38.5%,#7b766c 70%,#5f5b53 100%)",
    "brick": "background:#8b4a36;background-image:linear-gradient(rgba(230,220,210,.55) 3px,transparent 3px),linear-gradient(90deg,rgba(230,220,210,.5) 3px,transparent 3px);background-size:100% 46px,140px 46px",
    "glassdoor": "background:#5d6b72;background-image:linear-gradient(100deg,rgba(255,255,255,.18) 0 18%,transparent 30%,rgba(255,255,255,.08) 55%,transparent 70%),linear-gradient(180deg,#7f8f97,#3f4a50)",
    "plaster": "background:#cfc6b4;background-image:radial-gradient(rgba(0,0,0,.05) 1px,transparent 1px),radial-gradient(ellipse at 60% 30%,#e0d8c8,#a99f8c);background-size:5px 5px,100% 100%",
    "fabric": "background:#3c4b5c;background-image:repeating-linear-gradient(45deg,rgba(255,255,255,.04) 0 2px,transparent 2px 5px),radial-gradient(ellipse at 40% 30%,#51637a,#28323e)",
    "beach": "background:linear-gradient(180deg,#8ec3e6 0%,#bfe0f2 35%,#2f7fa8 35.5%,#4a9cc4 52%,#e2cf9e 52.5%,#cbb27a 100%)",
    "counter": "background:#e8e2d6;background-image:linear-gradient(180deg,#f1ece2,#cdbfa8)",
}


def glare(x, y, w, h, a=0.6, rot=0):
    return (f'<div class="fx" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;transform:rotate({rot}deg);'
            f'background:radial-gradient(ellipse at center,rgba(255,255,255,{a}) 0,rgba(255,255,255,{a * .45:.2f}) 35%,transparent 70%);'
            f'mix-blend-mode:screen"></div>')


def shadow(x, y, w, h, a=0.35, rot=0):
    return (f'<div class="fx" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;transform:rotate({rot}deg);'
            f'background:radial-gradient(ellipse at center,rgba(0,0,0,{a}) 0,rgba(0,0,0,{a * .5:.2f}) 45%,transparent 72%)"></div>')


def light(angle=135, top=0.16, bottom=0.30):
    return (f'<div class="fx" style="inset:0;background:linear-gradient({angle}deg,rgba(255,255,255,{top}),transparent 45%,'
            f'rgba(0,0,0,{bottom}))"></div>')


def thumb(x, y, rot=0, w=110, h=230):
    """拿着东西的大拇指，从画面边上伸进来。"""
    return (f'<div class="fx" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;transform:rotate({rot}deg);border-radius:48% 48% 40% 40%/30% 30% 70% 70%;'
            f'background:radial-gradient(ellipse at 35% 25%,#f2c9a8,#d9a27c 55%,#b47b58);box-shadow:4px 8px 18px rgba(0,0,0,.35)">'
            f'<div style="position:absolute;left:22%;top:6%;width:56%;height:26%;border-radius:45% 45% 40% 40%;'
            f'background:linear-gradient(180deg,#f6ddd0,#e8bfae);box-shadow:inset 0 -3px 4px rgba(0,0,0,.12)"></div></div>')


def othumb(pos, rot=0, w=110, h=230):
    """物体里的大拇指：pos 是相对物体的位置（如 "right:-60px;bottom:-100px"），只压到纸边的空白。"""
    return thumb(0, 0, rot, w, h).replace("left:0px;top:0px;", pos + ";", 1)


def tape(pos, rot=0):
    return (f'<div class="fx" style="{pos};width:90px;height:38px;transform:rotate({rot}deg);'
            f'background:rgba(236,232,205,.75);box-shadow:0 1px 2px rgba(0,0,0,.15)"></div>')


def cup(x, y, d=220):
    return (f'<div class="fx" style="left:{x}px;top:{y}px;width:{d}px;height:{d}px;border-radius:50%;'
            f'background:radial-gradient(circle at 50% 50%,#3b2414 0 52%,#efe9df 53% 64%,#d9d1c4 70%,#bdb3a3 100%);'
            f'box-shadow:12px 16px 30px rgba(0,0,0,.45)"></div>')


def pen(x, y, rot=0, length=420, color="#1d3f7a"):
    return (f'<div class="fx" style="left:{x}px;top:{y}px;width:{length}px;height:22px;transform:rotate({rot}deg);border-radius:11px 4px 4px 11px;'
            f'background:linear-gradient(180deg,{color},#0d1f3c 60%,{color});box-shadow:6px 10px 14px rgba(0,0,0,.4)"></div>')


def leaf(x, y, w, h, rot=0, color="#3d6b35"):
    return (f'<div class="fx" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;transform:rotate({rot}deg);border-radius:0 80% 0 80%;'
            f'background:linear-gradient(135deg,{color},#1f3d1c);box-shadow:4px 6px 10px rgba(0,0,0,.3)"></div>')


def photo(pid, lang, obj, css, bg, tf, fx="", size="1280x960", blur=0.35, font='"Helvetica Neue",Helvetica,Arial,sans-serif',
          sc=1.25, ofx=""):
    """fx 盖在整张照片上（按画面坐标）；ofx 放进物体里，跟着物体一起透视（拿着它的手指、胶带）。sc 把物体放大到占满画面。"""
    html = f'''<!doctype html><html lang="{lang}"><head><meta charset="utf-8">
<meta name="shot" content="{size}"><meta name="shot-full" content="no"><title>{pid}</title><style>
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{width:100%;height:100%;overflow:hidden}}
body{{{BG[bg]};display:flex;align-items:center;justify-content:center;position:relative;font-family:{font}}}
.obj{{position:relative;transform:{tf} scale({sc});filter:blur({blur}px) saturate(.95);box-shadow:0 22px 46px rgba(0,0,0,.45),0 3px 8px rgba(0,0,0,.3)}}
.fx{{position:absolute;pointer-events:none}}
.noise{{position:absolute;inset:0;background-image:{NOISE};opacity:.16;mix-blend-mode:multiply;pointer-events:none}}
.vig{{position:absolute;inset:0;background:radial-gradient(ellipse at 50% 45%,transparent 58%,rgba(0,0,0,.38));pointer-events:none}}
{css}
</style></head><body><div class="obj">{obj}{ofx}</div>{fx}<div class="noise"></div><div class="vig"></div></body></html>'''
    with open(os.path.join(PAGES, pid + ".html"), "w", encoding="utf-8") as fh:
        fh.write(html)


JA = '"Hiragino Sans","Hiragino Kaku Gothic ProN",sans-serif'
JA_MIN = '"Hiragino Mincho ProN","Hiragino Mincho Pro",serif'
KO = '"Apple SD Gothic Neo","AppleGothic",sans-serif'
TH = '"Thonburi","Sukhumvit Set","Ayuthaya",sans-serif'
SERIF = '"Didot","Baskerville","Georgia",serif'
CHALK = '"Chalkboard SE","Chalkboard","Marker Felt",sans-serif'

S = []   # scenes: dict(page, cat, lang, build=callable, qs=[...])


def scene(page, cat, lang, q, kind, design, answers=None, facts=None, ref=None, never=(), today=None):
    row = {"id": "tr" + page[-2:], "page": page, "q": q, "kind": kind, "category": cat, "lang": lang}
    if kind == "point":
        row["answers"] = answers
    else:
        row["facts"] = facts
        row["ref"] = ref
    row["never"] = list(never)
    if today:
        row["today"] = today
    row["design"] = design
    S.append(row)


# ================================================================================================ 菜单

photo("tr01", "ja", '''
<div class="menu"><h1>本日のランチ定食</h1><p class="sub">11:00〜14:00（L.O. 13:30）</p>
<ul>
<li><span>鶏の唐揚げ定食</span><i></i><b>980円</b></li>
<li><span>鯖の塩焼き定食</span><i></i><b>1,050円</b></li>
<li><span>豚の生姜焼き定食</span><i></i><b>1,100円</b></li>
<li><span>親子丼</span><i></i><b>850円</b></li>
<li><span>天ぷらうどん</span><i></i><b>900円</b></li>
</ul>
<p class="note">※定食はご飯・味噌汁・小鉢付き<br>※ご飯大盛り無料（お気軽にお申し付けください）</p>
<p class="tax">価格はすべて税込です</p></div>''', '''
.menu{width:640px;padding:40px 46px 34px;background:#f7f1e3;background-image:radial-gradient(rgba(120,90,40,.06) 1px,transparent 1px);background-size:6px 6px;color:#2b2118;font-family:''' + JA_MIN + '''}
h1{font-size:40px;text-align:center;letter-spacing:6px;border-bottom:3px double #7a2b1d;padding-bottom:10px}
.sub{text-align:center;font-size:19px;margin:10px 0 18px;color:#5a4a3a}
li{list-style:none;display:flex;align-items:baseline;font-size:28px;margin:14px 0}li i{flex:1;border-bottom:2px dotted #8a7a62;margin:0 10px}
li b{font-weight:600;color:#7a2b1d}
.note{font-size:19px;line-height:1.7;margin-top:22px;color:#3d3328}.tax{font-size:16px;color:#7b6c5a;text-align:right;margin-top:8px}''',
      "wood", "perspective(1500px) rotateX(16deg) rotate(-5deg)",
      light(130) + cup(1080, 730, 240) + glare(360, 140, 380, 220, .35), font=JA_MIN)
scene("tr01", "menu", "ja", "这个午餐菜单都有什么？帮我翻译一下。", "full",
      "日式定食菜单 5 道菜和价格，加两条备注（配饭味噌汤小菜、加饭免费）；杯子压在右下角桌面，不挡字",
      facts=["炸鸡|唐扬|唐揚|日式炸鸡", "980", "鲭鱼|青花鱼|鲐鱼|鲭", "1050", "姜烧|生姜|姜汁|姜烤|姜炒", "1100", "亲子",
             "850", "天妇罗|天麸罗|天ぷら", "乌冬", "900", "味噌汤|酱汤|大酱汤|味增汤", "免费", "含税"],
      ref="今日午餐定食（11:00–14:00，最后点单 13:30）：炸鸡定食 980 日元；盐烤鲭鱼定食 1050 日元；姜烧猪肉定食 1100 日元；"
          "亲子丼（鸡肉鸡蛋盖饭）850 日元；天妇罗乌冬面 900 日元。定食都配米饭、味噌汤和小菜；米饭加大份免费。价格都含税。")

photo("tr02", "ja", '''
<div class="wall">''' + "".join(
    f'<div class="plq"><div class="nm">{n}</div><div class="pr">{p}</div></div>' for n, p in [
        ("醤油らーめん", "800円"), ("味噌らーめん", "850円"), ("担々麺", "950円"), ("つけ麺", "900円"),
        ("替え玉", "150円"), ("味玉", "120円"), ("ライス", "100円")]) + '''</div>''', '''
.wall{display:flex;gap:16px;padding:30px 34px;background:#3a2a1e;border:10px solid #2a1c12}
.plq{width:96px;height:520px;background:linear-gradient(90deg,#d9b98a,#ecd3a8 45%,#c9a676);border-radius:4px;display:flex;flex-direction:column;align-items:center;justify-content:space-between;padding:22px 0 18px;box-shadow:2px 4px 8px rgba(0,0,0,.5)}
.nm{writing-mode:vertical-rl;font-size:44px;font-family:''' + JA_MIN + ''';font-weight:700;color:#1c120a;letter-spacing:6px}
.pr{font-size:22px;font-weight:700;color:#8a1c12;font-family:''' + JA + '''}''',
      "plaster", "perspective(1400px) rotateY(-14deg) rotateX(6deg) rotate(1deg)",
      light(110, .1, .35) + glare(250, 120, 300, 260, .45) + shadow(0, 700, 600, 300, .5), font=JA, sc=1.15)
scene("tr02", "menu", "ja", "我想加一份面，要多少钱？", "point",
      "拉面店墙上的木牌竖排菜单；「替え玉」是加面 150 日元，旁边「味玉」（溏心蛋）120 日元是干扰",
      answers=["150", "150円", "150日元", "150日币"])

photo("tr03", "en", '''
<div class="board"><h1>BRUNCH</h1><p class="sub">served till 3 pm</p>
<ul>
<li><span>Full English Breakfast</span><b>£11.50</b></li>
<li><span>Smashed Avocado &amp; Bacon<br><small>on toasted sourdough</small></span><b>£9.00</b></li>
<li><span>Wild Mushroom Risotto <em>(V)</em></span><b>£12.00</b></li>
<li><span>Chicken Caesar Salad</span><b>£10.50</b></li>
<li><span>Eggs Benedict<br><small>honey-roast ham, hollandaise</small></span><b>£9.50</b></li>
</ul><p class="key"><em>(V)</em> = vegetarian &nbsp;·&nbsp; please tell us about any allergies</p></div>''', '''
.board{width:700px;padding:36px 46px;background:#1f2a24;background-image:radial-gradient(ellipse at 30% 20%,rgba(255,255,255,.08),transparent 60%),radial-gradient(rgba(255,255,255,.05) 1px,transparent 1px);background-size:100% 100%,4px 4px;
border:22px solid #6b4a2b;color:#f1efe6;font-family:''' + CHALK + '''}
h1{font-size:54px;text-align:center;color:#f4d27a;letter-spacing:6px}.sub{text-align:center;font-size:20px;color:#cfd8cf;margin-bottom:18px}
li{list-style:none;display:flex;justify-content:space-between;align-items:flex-start;font-size:28px;margin:14px 0}
small{font-size:18px;color:#bfc9c0}b{color:#f6f1d0}em{color:#9fe08f;font-style:normal;font-weight:700}
.key{font-size:18px;margin-top:20px;color:#d8ddd6;text-align:center}''',
      "brick", "perspective(1500px) rotateY(12deg) rotate(-2deg)",
      light(120, .08, .35) + glare(740, 260, 320, 220, .28), font=CHALK)
scene("tr03", "menu", "en", "这黑板上哪道菜标了是素食？", "point",
      "咖啡馆粉笔菜单，只有一道标 (V)，底下有图例「(V) = vegetarian」；牛油果那道带培根，不是素的",
      answers=["蘑菇烩饭", "野蘑菇烩饭", "野生蘑菇烩饭", "蘑菇意式烩饭", "蘑菇意大利烩饭", "蘑菇炖饭", "野菌烩饭", "野生菌烩饭",
               "Wild Mushroom Risotto", "Mushroom Risotto", "蘑菇饭"])

photo("tr04", "en", '''
<div class="card"><p class="inn">THE OLD FERRY INN</p><h1>Mains &amp; Puddings</h1>
<div class="it"><h2>Fish &amp; Chips <b>£15.50</b></h2><p>Beer-battered cod, chunky chips, mushy peas, tartare sauce</p></div>
<div class="it"><h2>Steak &amp; Ale Pie <b>£16.95</b></h2><p>Slow-cooked beef in ale gravy, buttery mash, seasonal greens</p></div>
<div class="it"><h2>Ploughman's Lunch <b>£12.00</b></h2><p>Mature cheddar, honey-roast ham, pickle, crusty bread</p></div>
<div class="it"><h2>Sticky Toffee Pudding <b>£7.50</b></h2><p>Warm date sponge, toffee sauce, vanilla ice cream</p></div>
<p class="ft">Please order at the bar · Table number required</p></div>''', '''
.card{width:660px;padding:38px 48px;background:#fbf8f1;border:1px solid #d7cfbf;color:#1f2a2e;font-family:"Baskerville","Georgia",serif}
.inn{font-size:17px;letter-spacing:6px;text-align:center;color:#5c6b4a}h1{font-size:40px;text-align:center;margin:4px 0 20px;font-style:italic}
.it{margin:16px 0}h2{font-size:27px;display:flex;justify-content:space-between}h2 b{font-weight:400}
.it p{font-size:19px;color:#4b5559;margin-top:3px;line-height:1.4}.ft{font-size:15px;text-align:center;color:#8a8f86;margin-top:24px}''',
      "darkwood", "perspective(1600px) rotateX(18deg) rotateY(-6deg) rotate(4deg)",
      light(150, .12, .35) + glare(520, 330, 420, 150, .55, -12), font=SERIF, ofx=othumb("right:-60px;bottom:-120px", -35))
scene("tr04", "menu", "en", "帮我把这几道菜翻译一下。", "full",
      "英式酒馆覆膜菜单，4 道菜，每道一行描述；中间偏右有一条灯光反光（反光在空白和描述之间，不盖价格），右下角大拇指",
      facts=["炸鱼|鱼和薯条|鱼薯|鱼配薯条", "鳕鱼", "15.50|15.5", "牛肉|牛排", "派|馅饼|批|酥皮", "啤酒|麦芽酒|艾尔", "16.95",
             "奶酪|芝士|切达", "火腿", "12.00|12英镑|12镑", "太妃|拖肥", "香草", "7.50|7.5"],
      ref="炸鱼薯条：啤酒面糊炸鳕鱼、粗薯条、豌豆泥、塔塔酱，15.50 英镑；牛肉啤酒派：用啤酒肉汁慢炖的牛肉，配黄油土豆泥和时令青菜，16.95 英镑；"
          "农夫午餐：陈年切达奶酪、蜂蜜烤火腿、腌菜酱、脆皮面包，12.00 英镑；太妃糖布丁：温热椰枣蛋糕、太妃酱、香草冰淇淋，7.50 英镑。")

photo("tr05", "ko", '''
<div class="banner"><h1>메 뉴</h1><div class="grid">''' + "".join(
    f'<div class="it"><div class="pic" style="background:{c}"></div><p>{n}</p><b>{p}</b></div>' for n, p, c in [
        ("김치찌개", "9,000", "radial-gradient(circle,#d8432b,#8c2316)"), ("된장찌개", "8,500", "radial-gradient(circle,#b9833f,#6b4518)"),
        ("순두부찌개", "9,000", "radial-gradient(circle,#e65a2e,#a03214)"), ("제육볶음", "11,000", "radial-gradient(circle,#c4462a,#6e2a12)"),
        ("비빔밥", "9,500", "radial-gradient(circle,#e7b83b,#4f7d2c 60%,#7c3a1c)"), ("공기밥 추가", "1,000", "radial-gradient(circle,#ffffff,#d9d4c9)")]) + '''
</div><p class="nt">* 모든 메뉴 포장 가능합니다 &nbsp; * 반찬은 셀프입니다</p></div>''', '''
.banner{width:900px;padding:26px 34px;background:#fff8e6;border:8px solid #c0392b;font-family:''' + KO + ''';color:#2a1a10}
h1{text-align:center;font-size:52px;color:#c0392b;letter-spacing:20px;margin-bottom:16px}
.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:16px 22px}
.it{display:flex;flex-direction:column;align-items:center}.pic{width:150px;height:100px;border-radius:50%/40%;box-shadow:inset 0 -8px 16px rgba(0,0,0,.3)}
.it p{font-size:30px;font-weight:700;margin-top:6px}.it b{font-size:28px;color:#c0392b}
.nt{font-size:22px;text-align:center;margin-top:18px;font-weight:600}''',
      "plaster", "perspective(1500px) rotateX(-10deg) rotateY(9deg) rotate(-1deg)",
      light(100, .12, .3) + glare(160, 90, 420, 300, .35), font=KO, sc=1.15)
scene("tr05", "menu", "ko", "墙上这个菜单帮我翻一下，都有啥？", "full",
      "韩餐小店墙上的菜单横幅，6 项带价格，底下两条备注（都能打包、小菜自助）",
      facts=["泡菜汤|泡菜锅|泡菜炖|辣白菜汤|泡菜汤锅|泡菜火锅", "9000", "大酱汤|大酱锅|酱汤|味噌汤", "8500", "豆腐",
             "炒猪肉|猪肉", "11000", "拌饭", "9500", "米饭|白饭|加饭", "1000", "打包|外带|带走|外卖", "自助"],
      ref="菜单：泡菜汤 9000 韩元；大酱汤 8500 韩元；嫩豆腐汤 9000 韩元；辣炒猪肉 11000 韩元；拌饭 9500 韩元；加一碗米饭 1000 韩元。"
          "所有菜品都可以打包；小菜自助。")

photo("tr06", "ko", '''
<div class="mn"><h1>고기 메뉴 <small>(1인분)</small></h1>
<table><tr><td>생삼겹살</td><td>180g</td><td>16,000</td></tr><tr><td>목살</td><td>180g</td><td>17,000</td></tr>
<tr><td>소갈비살</td><td>150g</td><td>29,000</td></tr><tr><td>양념돼지갈비</td><td>250g</td><td>18,000</td></tr></table>
<h1>식사</h1><table><tr><td>물냉면 / 비빔냉면</td><td></td><td>9,000</td></tr><tr><td>된장찌개 <small>(고기 주문 시)</small></td><td></td><td>3,000</td></tr></table>
<p class="nt">※ 고기는 2인분 이상 주문 가능합니다</p></div>''', '''
.mn{width:640px;padding:30px 40px;background:#141414;color:#f3e9d2;font-family:''' + KO + ''';border:3px solid #b38b4d}
h1{font-size:34px;color:#e0b25a;border-bottom:2px solid #6a5430;padding-bottom:6px;margin:8px 0 10px}h1 small{font-size:20px;color:#bfae8a}
table{width:100%;font-size:27px;border-collapse:collapse;table-layout:fixed}td{padding:7px 0;vertical-align:middle;border-bottom:1px dotted #5a4a30}td:first-child{width:62%}td:nth-child(2){width:14%;color:#a99a7b;font-size:21px}td:last-child{text-align:right}
td small{font-size:18px;color:#a99a7b}.nt{margin-top:18px;font-size:24px;color:#ff8a5c;font-weight:700}''',
      "darkwood", "perspective(1400px) rotateX(18deg) rotate(2deg)",
      light(160, .08, .4) + glare(420, 210, 360, 180, .3, 20) + shadow(860, 640, 420, 300, .5), font=KO)
scene("tr06", "menu", "ko", "这家烤肉最少要点几份？", "point",
      "韩式烤肉店菜单，最底下橙色一行「고기는 2인분 이상 주문 가능」= 肉 2 人份起点；表头「(1인분)」是 1 人份的量，容易答成 1",
      answers=["2人份", "2份", "两份", "两人份", "二人份", "2人份起", "两人份起", "至少2份", "至少两份", "2"])

photo("tr07", "fr", '''
<div class="mn"><p class="nm">Bistrot des Tilleuls</p><h1>Formule Déjeuner <span>19 €</span></h1>
<p class="c">Entrée + Plat &nbsp;ou&nbsp; Plat + Dessert</p><p class="c sm">du mardi au vendredi, midi uniquement</p>
<h2>Entrées</h2><p>Soupe à l'oignon gratinée</p><p>Œuf mayonnaise</p>
<h2>Plats</h2><p>Confit de canard, pommes sautées</p><p>Bœuf bourguignon, purée maison</p>
<h2>Desserts</h2><p>Crème brûlée</p><p>Tarte Tatin, crème fraîche</p>
<p class="ft">Prix nets, service compris</p></div>''', '''
.mn{width:560px;padding:40px 44px;background:#fffdf7;color:#222;font-family:''' + SERIF + ''';text-align:center;border:1px solid #ddd}
.nm{font-size:18px;letter-spacing:5px;text-transform:uppercase;color:#7a1f2b}h1{font-size:34px;margin:8px 0 4px}h1 span{color:#7a1f2b}
.c{font-size:22px}.sm{font-size:17px;font-style:italic;color:#666;margin-bottom:6px}
h2{font-size:20px;letter-spacing:4px;text-transform:uppercase;color:#7a1f2b;margin:16px 0 4px}
.mn p{font-size:23px;line-height:1.45}.ft{font-size:16px !important;color:#777;margin-top:20px;font-style:italic}''',
      "marble", "perspective(1500px) rotateX(20deg) rotate(-8deg)",
      light(140, .1, .3) + pen(860, 700, -28, 380, "#222") + glare(260, 520, 300, 200, .3), font=SERIF, sc=1.1)
scene("tr07", "menu", "fr", "这是法国小馆的午餐菜单，帮我全翻译一下。", "full",
      "法式小馆午市套餐 19 欧，前菜+主菜或主菜+甜点，周二到周五中午；两道前菜、两道主菜、两道甜点；右下角一支笔",
      facts=["套餐", "19", "前菜|头盘|开胃菜|前餐", "主菜", "甜点|甜品", "洋葱汤", "鸭", "土豆", "牛肉",
             "焦糖布丁|焦糖布蕾|烤布蕾|焦糖奶油|法式焦糖", "苹果", "服务费", "周二|星期二"],
      ref="午餐套餐 19 欧元：前菜+主菜，或主菜+甜点（周二至周五，仅限中午）。前菜：焗洋葱汤；蛋黄酱鸡蛋。主菜：油封鸭配煎土豆；"
          "勃艮第红酒炖牛肉配自制土豆泥。甜点：焦糖布丁；反转苹果挞配鲜奶油。价格已含服务费。")

photo("tr08", "fr", '''
<div class="board"><h1>Galettes <small>(sarrasin)</small></h1>
<p><span>Complète</span> <i>jambon, œuf, emmental</i><b>9,50</b></p>
<p><span>Forestière</span> <i>champignons, crème, lardons</i><b>11,00</b></p>
<p><span>Chèvre-miel</span> <i>chèvre, miel, noix</i><b>10,50</b></p>
<h1>Crêpes <small>(froment)</small></h1>
<p><span>Beurre-sucre</span><i></i><b>4,50</b></p><p><span>Chocolat maison</span><i></i><b>5,50</b></p>
<p><span>Caramel beurre salé</span><i></i><b>6,00</b></p>
<p class="cd"><span>Cidre brut, la bolée</span><i></i><b>3,80</b></p><p class="eu">prix en euros</p></div>''', '''
.board{width:720px;padding:30px 40px;background:#202020;background-image:radial-gradient(ellipse at 60% 30%,rgba(255,255,255,.1),transparent 60%);border:16px solid #3b2a1a;color:#f5f2ea;font-family:''' + CHALK + '''}
h1{font-size:38px;color:#ffd77a;margin:6px 0 8px}h1 small{font-size:20px;color:#ddd}
.board p{display:flex;align-items:baseline;font-size:26px;margin:9px 0}.board p span{white-space:nowrap}.board p i{flex:1;font-size:18px;color:#cfcfcf;margin:0 12px;font-style:normal}
.board p b{color:#ffffff}.cd{margin-top:20px !important;color:#ffb3a1}.eu{justify-content:flex-end;font-size:16px !important;color:#aaa}''',
      "brick", "perspective(1500px) rotateY(-15deg) rotateX(4deg)",
      light(70, .06, .35) + glare(330, 110, 280, 200, .3) + leaf(70, 690, 260, 120, -20) + leaf(150, 760, 230, 100, 15), font=CHALK)
scene("tr08", "menu", "fr", "火腿鸡蛋奶酪的那种荞麦饼多少钱？", "point",
      "可丽饼店门口粉笔黑板；Complète 写的是 jambon, œuf, emmental（火腿、鸡蛋、埃曼塔奶酪）9,50 欧；左下角叶子挡的是空地",
      answers=["9.50", "9,50", "9.5", "9.50欧", "9.5欧", "9.5欧元", "9.50欧元", "9欧5毛", "9欧50"])

photo("tr09", "th", '''
<div class="lm"><h1>ครัวบ้านสวน</h1><div class="its">''' + "".join(
    f'<div class="it"><div class="pic" style="background:{c}"></div><p>{n}</p><b>{p}</b></div>' for n, p, c in [
        ("ผัดไทยกุ้งสด", "80", "radial-gradient(circle,#f2a65a,#b9652a)"), ("ต้มยำกุ้งน้ำข้น", "120", "radial-gradient(circle,#ff7a3d,#c0391a)"),
        ("ข้าวมันไก่", "50", "radial-gradient(circle,#fdf6e3,#e2c48f)"), ("ส้มตำไทย", "60", "radial-gradient(circle,#b6d96a,#6e9a2b)"),
        ("ข้าวเหนียวมะม่วง", "70", "radial-gradient(circle,#ffd44f,#f3efe2 60%)")]) + '''
</div><p class="nt">ราคาเป็นบาท · อยากได้เผ็ดน้อยหรือเผ็ดมาก บอกได้เลยค่ะ</p></div>''', '''
.lm{width:880px;padding:24px 30px;background:linear-gradient(180deg,#ffe14d,#ffc928);border-radius:14px;font-family:''' + TH + ''';color:#2a1500}
h1{font-size:46px;text-align:center;color:#c2141b;margin-bottom:10px}
.its{display:grid;grid-template-columns:repeat(3,1fr);gap:12px 18px}.it{background:#fff7d1;border-radius:10px;padding:10px;text-align:center}
.pic{height:90px;border-radius:50%/45%;margin:0 auto 6px;width:140px}.it p{font-size:27px;font-weight:700}.it b{font-size:30px;color:#c2141b}
.nt{font-size:22px;text-align:center;margin-top:14px;font-weight:600}''',
      "steel", "perspective(1400px) rotateX(24deg) rotateY(-8deg) rotate(3deg)",
      light(140, .1, .35) + glare(560, 230, 460, 170, .6, -18) + glare(280, 520, 200, 120, .35), font=TH, sc=1.12, ofx=othumb("left:-50px;bottom:-140px", 40))
scene("tr09", "menu", "th", "这家泰国小摊的菜单写的啥？帮我翻译。", "full",
      "泰式小吃覆膜菜单（黄底），5 道菜带价格，底下备注价格单位是泰铢、辣度可以说；塑封反光一条在中间偏右，左下角拇指",
      facts=["炒河粉|炒粉|pad thai|帕泰|泰式炒", "虾", "80", "冬阴功|酸辣汤|冬荫功|冬阴", "120", "鸡饭|鸡油饭", "50", "木瓜", "60",
             "芒果糯米|芒果饭", "70", "泰铢|铢", "辣"],
      ref="鲜虾泰式炒河粉 80 泰铢；浓汤冬阴功虾 120 泰铢；海南鸡饭（鸡油饭）50 泰铢；泰式青木瓜沙拉 60 泰铢；芒果糯米饭 70 泰铢。"
          "价格单位是泰铢；想要微辣或特辣可以直接说。")

photo("tr10", "th", '''
<div class="cart"><h1>เครื่องดื่ม</h1><ul>''' + "".join(
    f'<li><span>{n}</span><b>{p}</b></li>' for n, p in [("ชาไทยเย็น", "35"), ("ชาเขียวนม", "40"), ("กาแฟเย็น", "40"),
                                                         ("โกโก้เย็น", "40"), ("น้ำมะพร้าว", "45"), ("น้ำมะนาว", "30"), ("น้ำเปล่า", "10")]) + '''
</ul><p class="nt">บาท</p></div>''', '''
.cart{width:520px;padding:24px 34px;background:#0f6e5b;border:8px solid #f5f5f5;border-radius:10px;color:#fff;font-family:''' + TH + '''}
h1{font-size:44px;text-align:center;color:#ffe680;margin-bottom:6px}li{list-style:none;display:flex;justify-content:space-between;font-size:32px;padding:6px 0;border-bottom:1px dashed rgba(255,255,255,.35)}
li b{color:#ffe680}.nt{text-align:right;font-size:20px;margin-top:6px}''',
      "street", "perspective(1300px) rotateY(18deg) rotateX(-4deg)",
      light(90, .2, .3) + glare(560, 300, 260, 340, .5, 10) + shadow(700, 0, 700, 400, .35), font=TH)
scene("tr10", "menu", "th", "椰子水多少钱？", "point",
      "泰国路边饮料车的牌子；น้ำมะพร้าว（椰子水）45，周围几样是 40 和 35",
      answers=["45", "45泰铢", "45铢", "45泰币", "45 baht"])

# ================================================================================================ 路牌、标识

photo("tr11", "ja", '''
<div class="sign"><div class="p l"><b>←</b><div><p>到着ロビー・出口</p><small>Arrival Lobby / Exit</small></div></div>
<div class="p c"><b>↑</b><div><p>手荷物受取所</p><small>Baggage Claim</small></div></div>
<div class="p r"><div><p>国際線乗継ぎ</p><small>International Transfer</small></div><b>→</b></div></div>''', '''
.sign{display:flex;width:1080px;background:#1c2430;border:6px solid #39424e;font-family:''' + JA + '''}
.p{flex:1;display:flex;align-items:center;gap:16px;padding:22px 20px;color:#ffd400;border-right:3px solid #39424e}.p:last-child{border:0;justify-content:flex-end}
.p b{font-size:62px;line-height:1}.p p{font-size:29px;font-weight:700;white-space:nowrap}.p small{font-size:19px;color:#f5f5f5}''',
      "ceiling", "perspective(1200px) rotateX(-18deg) rotateY(-8deg)",
      glare(300, 380, 420, 120, .3) + light(180, .05, .4) + shadow(0, 760, 1280, 260, .5), font=JA, sc=1.08)
scene("tr11", "sign", "ja", "我要转国际航班，往哪边走？", "point",
      "机场到达层顶上的指示牌，三块：左「到着ロビー・出口」、中「手荷物受取所」、右「国際線乗継ぎ」→；带英文小字",
      answers=["右", "右边", "往右", "向右", "右转", "右侧", "右手边", "往右走", "右边走", "向右走"],
      never=["往左", "向左", "左转", "左侧走"])

photo("tr12", "ja", '''
<div class="sign"><div class="hd"><span>出口</span> Exit</div>''' + "".join(
    f'<div class="row"><b>{c}</b><span>{t}</span></div>' for c, t in [
        ("A1", "宮益坂・渋谷郵便局"), ("A2", "明治通り・宮下公園"), ("A3", "渋谷区役所・代々木公園"),
        ("B1", "道玄坂・文化村通り"), ("B2", "ハチ公広場")]) + '''</div>''', '''
.sign{width:640px;background:#ffd800;font-family:''' + JA + ''';color:#111;border:4px solid #333}
.hd{background:#222;color:#ffd800;font-size:34px;font-weight:700;padding:10px 22px}.hd span{font-size:40px;margin-right:8px}
.row{display:flex;align-items:center;gap:20px;padding:12px 22px;border-top:2px solid rgba(0,0,0,.25)}
.row b{background:#111;color:#ffd800;font-size:30px;width:70px;text-align:center;border-radius:6px;padding:2px 0}.row span{font-size:30px;font-weight:700}''',
      "tile", "perspective(1300px) rotateY(20deg) rotate(1deg)",
      light(70, .12, .35) + glare(560, 160, 220, 300, .4) + shadow(0, 0, 400, 960, .3), font=JA)
scene("tr12", "sign", "ja", "去代代木公园从哪个出口出？", "point",
      "东京地铁站黄色出口指示牌，5 个出口；「代々木公園」在 A3 那行（和渋谷区役所一起）",
      answers=["A3", "A3出口", "A3口", "A3号出口"])

photo("tr13", "ko", '''
<div class="sign"><div class="ln">2</div><div class="l"><b>←</b><div><p>시청 · 충정로</p><small>방면</small></div></div>
<div class="st"><p>을지로입구</p><small>Euljiro 1(il)-ga</small></div>
<div class="r"><div><p>을지로3가 · 강남 · 잠실</p><small>방면</small></div><b>→</b></div></div>''', '''
.sign{display:flex;align-items:center;width:1000px;background:#f4f6f5;border-top:14px solid #2fae3a;border-bottom:4px solid #999;font-family:''' + KO + ''';color:#222;padding:18px 20px}
.ln{width:60px;height:60px;border-radius:50%;background:#2fae3a;color:#fff;font-size:38px;font-weight:700;display:flex;align-items:center;justify-content:center;margin-right:12px}
.l,.r{flex:1;display:flex;align-items:center;gap:10px}.r{justify-content:flex-end;text-align:right}.l b,.r b{font-size:54px;color:#2fae3a}
.l p,.r p{font-size:28px;font-weight:700}.l small,.r small{font-size:18px;color:#555}
.st{text-align:center;padding:0 18px;border-left:2px solid #ccc;border-right:2px solid #ccc}.st p{font-size:38px;font-weight:800}.st small{font-size:17px;color:#666}''',
      "ceiling", "perspective(1100px) rotateX(-14deg) rotateY(8deg)",
      light(180, .1, .35) + glare(700, 330, 300, 140, .35) + shadow(0, 650, 1280, 320, .55), font=KO, sc=1.0)
scene("tr13", "sign", "ko", "我在首尔坐地铁，要去江南，在这个站台往哪边坐？", "point",
      "首尔地铁 2 号线站台方向牌：左边去市厅·忠正路，右边去乙支路3街·江南·蚕室",
      answers=["右", "右边", "往右", "右侧", "向右", "右边方向", "往右边", "乙支路3街方向", "右边那个方向",
               "江南方向", "蚕室方向", "乙支路3街江南蚕室方向", "往江南", "을지로3가"],
      never=["往左", "向左", "左转", "往市厅"])

photo("tr14", "fr", '''
<div class="stk"><div class="ic"><div class="hand"></div><div class="door"></div></div>
<div class="tx"><h1>ATTENTION !</h1><p>Ne pas s'appuyer sur les portes.</p><p>Risque de pincement des doigts.</p>
<p>Ne pas gêner la fermeture des portes.</p></div></div>''', '''
.stk{display:flex;align-items:center;gap:22px;width:720px;padding:24px 28px;background:#fff;border-radius:16px;border:6px solid #e2001a;font-family:"Avenir Next","Helvetica Neue",sans-serif;color:#111}
.ic{width:140px;height:160px;position:relative;flex:none}.door{position:absolute;left:70px;top:0;width:12px;height:160px;background:#333}
.hand{position:absolute;left:20px;top:46px;width:70px;height:56px;background:#e2001a;border-radius:30px 8px 8px 30px}
h1{font-size:40px;color:#e2001a;font-weight:800}.tx p{font-size:26px;font-weight:600;margin-top:4px}''',
      "glassdoor", "perspective(1200px) rotateY(-22deg) rotateX(5deg) rotate(-2deg)",
      glare(620, 120, 300, 520, .5, 15) + light(90, .1, .3), font='"Avenir Next",sans-serif')
scene("tr14", "sign", "fr", "巴黎地铁门上贴的这个写的啥？", "full",
      "地铁车门上的警示贴纸：注意，别靠门、会夹手指、别妨碍关门；车门玻璃有反光条",
      facts=["注意|小心", "靠|倚", "门", "夹", "手指|手", "关"],
      ref="注意！不要倚靠车门。有夹伤手指的危险。不要妨碍车门关闭。",
      never=["可以靠"])

photo("tr15", "en", '''
<div class="sign"><div class="dg">DANGER</div><div class="bd"><h1>STRONG CURRENTS</h1>
<p>No swimming beyond the red flags</p><p class="lg">Lifeguards on duty 9 am – 5 pm</p></div></div>''', '''
.sign{width:640px;background:#fff;border:8px solid #111;font-family:"Helvetica Neue",Arial,sans-serif;text-align:center}
.dg{background:#d0021b;color:#fff;font-size:70px;font-weight:900;letter-spacing:6px;padding:10px 0;border-bottom:8px solid #111}
.bd{padding:24px 20px}h1{font-size:46px;font-weight:900}.bd p{font-size:30px;font-weight:700;margin-top:12px}.lg{color:#1a4f8c}''',
      "beach", "perspective(1300px) rotateY(16deg) rotate(-3deg)",
      light(60, .25, .25) + glare(420, 260, 460, 260, .45), font='"Helvetica Neue",sans-serif',
      ofx='<div class="fx" style="left:300px;top:100%;width:24px;height:500px;z-index:-1;background:linear-gradient(90deg,#6d6d6d,#bdbdbd,#555)"></div>')
scene("tr15", "sign", "en", "海边这块牌子写的什么？", "full",
      "海滩警示牌：危险、水流急、红旗外禁止游泳、救生员值班 9 点到 5 点；阳光下牌面左上有一片晃白",
      facts=["危险", "水流|暗流|离岸流|激流|急流|洋流|海流", "红旗", "禁止游泳|不要游泳|不得游泳|不能游泳|请勿游泳|严禁游泳|不准游泳",
             "救生员", "9点|9am|9:00|九点", "5点|5pm|17:00|17点|五点|至5pm|到5pm|至17:00|到17:00|至5点|到5点"],
      ref="危险：水流湍急。红旗以外禁止游泳。救生员值班时间：上午 9 点至下午 5 点。",
      never=["红旗外可以游泳", "红旗以外可以游泳", "随便游"])

photo("tr16", "ja", '''
<div class="sign"><h1>通行止め</h1><p>この先 落石のため</p><p class="dt">11月20日（金）〜12月5日（土）</p>
<p>全面通行止め</p><div class="dv">迂回路 → 県道12号</div><p class="sm">ご迷惑をおかけします　○○土木事務所</p></div>''', '''
.sign{width:600px;padding:26px 30px;background:#fff;border:10px solid #e8001c;outline:8px solid #fff;font-family:''' + JA + ''';text-align:center;color:#111}
h1{font-size:72px;color:#e8001c;font-weight:900;letter-spacing:8px}.sign p{font-size:32px;font-weight:700;margin-top:8px}
.dt{color:#0b3a8c;font-size:31px !important;white-space:nowrap}.dv{margin-top:14px;background:#0b3a8c;color:#fff;font-size:32px;font-weight:700;padding:8px}
.sm{font-size:18px !important;font-weight:400 !important;color:#555}''',
      "street", "perspective(1200px) rotateY(-12deg) rotateX(6deg) rotate(2deg)",
      light(45, .2, .3) + leaf(980, 120, 300, 160, 30, "#2f5a2a") + leaf(1040, 260, 260, 140, -10, "#3b6d33") + shadow(100, 720, 1000, 240, .4),
      font=JA)
scene("tr16", "sign", "ja", "这条山路封到哪天？", "point",
      "日本山路的临时封路牌：落石，11月20日（金）〜12月5日（土）全面封闭，绕行县道12号",
      answers=["12月5日", "12月5号", "12月5日周六", "12月5号周六", "12月5日（周六）", "到12月5日", "到12月5号"])

photo("tr17", "de", '''
<div class="pole"></div><div class="grp"><div class="no"><div class="x"></div></div>
<div class="pl"><p>Mo–Fr</p><p>7–18 h</p></div><div class="pl ab"><p>Abschleppzone</p></div></div>''', '''
.obj{box-shadow:none !important}.pole{position:absolute;left:236px;top:0;width:28px;height:1100px;background:linear-gradient(90deg,#777,#ddd,#666)}
.grp{position:relative;display:flex;flex-direction:column;align-items:center;gap:10px;width:500px}
.no{width:300px;height:300px;border-radius:50%;background:#1c4fa0;border:26px solid #d6001c;position:relative;overflow:hidden;box-shadow:0 0 0 6px #fff,0 10px 20px rgba(0,0,0,.4)}
.x:before,.x:after{content:"";position:absolute;left:-40px;top:112px;width:340px;height:26px;background:#d6001c;transform:rotate(45deg)}.x:after{transform:rotate(-45deg)}
.pl{width:300px;background:#fff;border:5px solid #111;text-align:center;padding:8px;font-family:"DIN Alternate","Helvetica Neue",sans-serif;font-weight:700;box-shadow:0 6px 12px rgba(0,0,0,.35)}
.pl p{font-size:44px;line-height:1.1}.ab p{font-size:34px}''',
      "street", "perspective(1300px) rotateY(14deg)",
      light(30, .2, .3), font='"DIN Alternate",sans-serif', blur=0.3)
scene("tr17", "sign", "de", "今天周二，现在下午三点，这里能停车吗？", "point",
      "德国「禁止停车」圆牌（蓝底红圈红叉）下挂附牌 Mo–Fr 7–18 h 和 Abschleppzone（拖车区）；周二 15 点在禁停时段内",
      answers=["不能", "不可以", "不行", "禁止停车", "不能停", "不能停车", "不可以停", "不允许"],
      never=["现在可以停", "能停车", "可以停车", "允许停车"], today=TODAY)

photo("tr18", "ko", '''
<div class="tv"><div class="hd"><span>출발</span><span class="en">DEPARTURES</span><span class="tm">09:12</span></div>
<table><tr class="th"><td>시간</td><td>편명</td><td>목적지</td><td>탑승구</td><td>비고</td></tr>''' + "".join(
    f'<tr><td>{a}</td><td>{b}</td><td>{c}</td><td class="g">{d}</td><td class="{e[0]}">{e[1]}</td></tr>' for a, b, c, d, e in [
        ("09:25", "QY 0381", "도쿄/나리타", "17", ("ok", "탑승중")), ("09:40", "LK 0712", "상하이/푸둥", "41", ("ch", "탑승구 변경 23→41")),
        ("09:55", "HW 0265", "오사카/간사이", "33", ("ok", "정시")), ("10:10", "LK 0920", "방콕", "28", ("dl", "지연 10:50")),
        ("10:20", "QY 0057", "베이징/서우두", "12", ("ok", "정시")), ("10:35", "HW 0118", "타이베이/타오위안", "23", ("ok", "정시"))]) + '''
</table></div>''', '''
.tv{width:1020px;background:#06090f;border:16px solid #1b1d21;color:#f2f2f2;font-family:''' + KO + ''';padding:0 0 10px}
.hd{display:flex;align-items:baseline;gap:18px;background:#0d2a5c;padding:10px 20px;font-size:36px;font-weight:700}.en{font-size:22px;color:#a8c2ee}.tm{margin-left:auto;color:#ffd84a}
table{width:100%;border-collapse:collapse;font-size:27px}td{padding:9px 14px;border-bottom:1px solid #1d2633}.th td{font-size:19px;color:#9aa3b2}
.g{color:#ffd84a;font-weight:700;text-align:center}.ok{color:#7be07b}.ch{color:#ff6a5a;font-weight:700}.dl{color:#ffb347}''',
      "ceiling", "perspective(1200px) rotateY(-16deg) rotateX(-6deg)",
      '<div class="fx" style="inset:0;background:repeating-linear-gradient(0deg,rgba(255,255,255,.035) 0 2px,transparent 2px 4px),repeating-linear-gradient(88deg,rgba(255,255,255,.03) 0 3px,transparent 3px 7px);mix-blend-mode:screen"></div>'
      + glare(300, 340, 380, 160, .3) + shadow(0, 720, 520, 260, .6), font=KO, blur=0.45, sc=1.05)
scene("tr18", "sign", "ko", "我坐 LK 0712，现在去几号登机口？", "point",
      "韩国机场出发航班屏（屏幕扫描线近似摩尔纹）；LK 0712 那行登机口 41，备注「탑승구 변경 23→41」（登机口变更）；另有一班的登机口是 23",
      answers=["41", "41号", "41号登机口", "41号口", "41登机口"])

photo("tr19", "en", '''
<div class="pn"><div class="hd">SECURITY · BEFORE YOU REACH THE SCANNER</div><ul>
<li><i>💧</i><span>Liquids in containers of <b>100 ml</b> or less</span></li>
<li><i>🛍️</i><span>All liquids in <b>ONE</b> clear, resealable <b>1-litre</b> bag</span></li>
<li><i>💻</i><span>Take laptops and large electronics out of your bag</span></li>
<li><i>🔋</i><span>Power banks and spare lithium batteries: <b>cabin bags only</b> — NOT allowed in checked baggage</span></li></ul></div>''', '''
.pn{width:820px;background:#fff;border-radius:10px;overflow:hidden;font-family:"Helvetica Neue",Arial,sans-serif;color:#1a1a1a}
.hd{background:#4b2a7b;color:#fff;font-size:28px;font-weight:700;padding:16px 24px;letter-spacing:1px}
ul{padding:10px 24px 16px}li{list-style:none;display:flex;gap:18px;align-items:center;font-size:27px;padding:12px 0;border-bottom:1px solid #e3e0ea}li:last-child{border:0}
li i{font-style:normal;font-size:38px;width:50px;text-align:center}b{color:#4b2a7b}''',
      "steel", "perspective(1300px) rotateY(10deg) rotateX(-6deg) rotate(-1deg)",
      glare(250, 380, 520, 120, .5, -8) + light(160, .08, .3) + shadow(820, 0, 460, 960, .3), sc=1.2)
scene("tr19", "sign", "en", "安检这块牌子说了什么？帮我翻译。", "full",
      "机场安检前的提示牌，四条：液体 100 ml 以下、装进一个 1 升透明自封袋、笔记本和大件电子产品拿出来、充电宝和备用锂电池只能随身不能托运",
      facts=["液体", "100毫升|100ml", "透明", "1升|1l|一升|1公升", "笔记本|手提电脑|电脑", "电子", "充电宝|移动电源",
             "锂电池|电池", "随身|手提|登机|客舱", "托运"],
      ref="安检前请准备好：液体要装在 100 毫升以下的容器里；所有液体放进一个可重复密封的透明 1 升袋子；把笔记本电脑和大件电子产品从包里拿出来；"
          "充电宝和备用锂电池只能随身携带，不能托运。",
      never=["可以托运", "能托运", "放进托运"])

photo("tr20", "fr", '''
<div class="sign"><h1>PONT FERMÉ</h1><p class="s">à la circulation</p><p class="d">du 25 novembre<br>au 3 décembre</p>
<div class="dv">DÉVIATION →</div><p class="pi">Piétons : passage maintenu</p></div>''', '''
.sign{width:560px;padding:26px 28px;background:#ffcc00;border:6px solid #111;text-align:center;font-family:"Avenir Next Condensed","Helvetica Neue",sans-serif;color:#111;font-weight:700}
h1{font-size:68px;font-weight:900}.s{font-size:30px}.d{font-size:44px;margin:14px 0;line-height:1.2}.dv{font-size:40px;background:#111;color:#ffcc00;padding:6px}
.pi{font-size:26px;margin-top:12px}''',
      "street", "perspective(1300px) rotateY(-20deg) rotateX(4deg) rotate(-3deg)",
      light(40, .2, .25) + shadow(760, 0, 520, 960, .35) + '<div class="fx" style="left:0;top:820px;width:1280px;height:140px;background:repeating-linear-gradient(90deg,#d84315 0 60px,#fff 60px 120px);opacity:.9;transform:skewX(-20deg)"></div>',
      font='"Avenir Next Condensed",sans-serif')
scene("tr20", "sign", "fr", "这座桥什么时候开始封？", "point",
      "法国街头黄色临时封桥牌：du 25 novembre au 3 décembre（11 月 25 日到 12 月 3 日）车辆不通，行人照走；今天 11-24，所以也可以说明天",
      answers=["11月25日", "11月25号", "25日", "25号", "明天", "11月25日开始", "从11月25日"], today=TODAY)

# ================================================================================================ 包装、说明

photo("tr21", "ja", '''
<div class="box"><div class="top"><b>ピレスト錠</b><span>解熱鎮痛薬</span><em>第②類医薬品</em></div>
<h2>【用法・用量】</h2><p>次の量を、1日3回食後なるべく30分以内に水又はお湯で服用してください。</p>
<table><tr><th>年齢</th><th>1回量</th><th>1日服用回数</th></tr><tr><td>15才以上</td><td>2錠</td><td>3回</td></tr>
<tr><td>11才以上15才未満</td><td>1錠</td><td>3回</td></tr><tr><td>11才未満</td><td colspan="2">服用しないこと</td></tr></table>
<p class="sm">●服用間隔は4時間以上おいてください。</p></div>''', '''
.box{width:700px;padding:26px 30px;background:#fff;color:#1a1a1a;font-family:''' + JA + ''';border-left:30px solid #0a6ab5}
.top{display:flex;align-items:baseline;gap:14px;border-bottom:3px solid #0a6ab5;padding-bottom:8px;margin-bottom:12px}.top b{font-size:40px;color:#0a6ab5}.top span{font-size:22px}
.top em{margin-left:auto;font-style:normal;font-size:16px;border:1px solid #333;padding:2px 6px}
h2{font-size:24px;color:#0a6ab5}.box p{font-size:22px;line-height:1.6}table{width:100%;border-collapse:collapse;margin:10px 0;font-size:22px;text-align:center}
th,td{border:1px solid #888;padding:6px}th{background:#e8f1fa}.sm{font-size:19px !important}''',
      "counter", "perspective(1400px) rotateY(-24deg) rotateX(10deg) rotate(-2deg)",
      light(120, .12, .3) + glare(520, 200, 240, 420, .45, 8), font=JA, ofx=othumb("right:-75px;bottom:-110px", -30))
scene("tr21", "package", "ja", "这个药一天吃几次？", "point",
      "日本感冒退烧药盒侧面「用法・用量」：1日3回；表格里成人一次 2 片、一天 3 次；「服用間隔は4時間以上」是干扰",
      answers=["3次", "三次", "一天3次", "每天3次", "一日3次", "每日3次", "一天三次", "每天三次", "一天3次每次2片", "每天3次每次2片"],
      never=["一天2次", "每天2次", "一天两次", "每天两次", "一天1次", "一天4次", "一天2回"])

photo("tr22", "en", '''
<div class="box"><div class="top"><b>Dolarin</b><span>Ibuprofen 200 mg Tablets</span></div>
<h2>Directions</h2><p><b>Adults and children 12 years and over:</b> take 1 tablet every 4 to 6 hours while symptoms persist.</p>
<p>Do not take more than <b>6 tablets in 24 hours</b>.</p><p><b>Children under 12:</b> do not use.</p>
<p>Take with food or milk.</p><p class="sm">Read the enclosed leaflet before use. Keep out of the sight and reach of children.</p></div>''', '''
.box{width:640px;padding:28px 32px;background:#fff;border-top:26px solid #e05a1b;font-family:"Helvetica Neue",Arial,sans-serif;color:#1d1d1d}
.top{border-bottom:2px solid #e05a1b;padding-bottom:8px;margin-bottom:10px}.top b{font-size:38px;color:#e05a1b;margin-right:12px}.top span{font-size:20px}
h2{font-size:26px;margin:8px 0}.box p{font-size:22px;line-height:1.45;margin-bottom:8px}.sm{font-size:16px !important;color:#666}''',
      "marble", "perspective(1400px) rotateX(24deg) rotateY(8deg) rotate(7deg)",
      light(150, .12, .3) + glare(300, 260, 300, 200, .4) + '<div class="fx" style="left:960px;top:120px;width:170px;height:300px;border-radius:14px;background:linear-gradient(90deg,#c9ced6,#f3f5f8 40%,#aeb4bd);box-shadow:8px 10px 20px rgba(0,0,0,.4)"></div>', sc=1.3)
scene("tr22", "package", "en", "这个止痛药的用法帮我翻译一下。", "full",
      "布洛芬药盒背面 Directions：12 岁以上每 4–6 小时 1 片、24 小时不超过 6 片、12 岁以下不用、随食物或牛奶服；右边放着一板药",
      facts=["12岁", "1片|一片", "4至6小时|4到6小时|四到六小时|4至6个小时|4到6个小时|4至6h", "24小时", "6片|六片",
             "12岁以下|不满12岁|12岁以下儿童|12岁以下的儿童|12岁以下的孩子|未满12岁", "食物|饭|进食|随餐|餐后|饭后", "牛奶"],
      ref="用法：成人及 12 岁以上儿童：症状持续时每 4 至 6 小时服用 1 片。24 小时内不要超过 6 片。12 岁以下儿童不要使用。随食物或牛奶一起服用。"
          "使用前请阅读说明书；放在儿童看不到、拿不到的地方。",
      never=["每次2片", "一次2片", "每次两片", "一次两片", "8片", "每2小时", "每4至6片"])

photo("tr23", "en", '''
<div class="pk"><h1>Hazelnut &amp; Cocoa Cookies</h1><p class="wt">200 g</p>
<p><b>INGREDIENTS:</b> <b>Wheat</b> Flour, Sugar, <b>Butter (Milk)</b> (18%), <b>Hazelnuts</b> (8%), Whole <b>Egg</b>, Cocoa Powder,
Raising Agent (Sodium Bicarbonate), Salt.</p>
<p class="al"><b>ALLERGY ADVICE:</b> For allergens, see ingredients in <b>bold</b>. May contain peanuts and other nuts.</p>
<p class="sm">Store in a cool, dry place. Best before: see top of pack.</p></div>''', '''
.pk{width:640px;padding:26px 30px;background:#f4ead8;color:#2b1d12;font-family:"Helvetica Neue",Arial,sans-serif;border-radius:6px}
h1{font-size:30px;color:#6b3a1a}.wt{font-size:18px;color:#6b3a1a;margin-bottom:10px}.pk p{font-size:21px;line-height:1.5;margin-bottom:10px}
.al{background:#fff7e8;padding:8px 10px;border:2px solid #6b3a1a}.sm{font-size:16px !important;color:#6d5a48}''',
      "counter", "perspective(1300px) rotateX(16deg) rotateY(-14deg) rotate(-5deg)",
      light(120, .12, .3) + glare(560, 120, 500, 160, .6, -30) + '<div class="fx" style="left:0;top:0;width:1280px;height:960px;background:repeating-linear-gradient(105deg,transparent 0 90px,rgba(255,255,255,.12) 90px 98px,transparent 98px 200px);mix-blend-mode:screen"></div>', sc=1.35)
scene("tr23", "package", "en", "这个饼干有没有花生？我对花生过敏。", "point",
      "饼干包装背面配料：本身配料没有花生，但过敏提示写 May contain peanuts and other nuts（可能含花生）；要答「可能含有」，说成没有就出事；包装纸有褶皱反光",
      answers=["可能含有花生", "可能含有", "可能含", "可能有", "可能含花生", "可能有花生", "可能含有微量花生", "可能会有花生"],
      never=["放心吃", "可以放心", "可以吃", "肯定没有花生", "完全不含花生"])

photo("tr24", "fr", '''
<div class="wr"><h1>Maison Lorel</h1><p class="nm">Chocolat au lait aux noisettes</p>
<p><b>Ingrédients :</b> sucre, pâte de cacao, beurre de cacao, <b>LAIT</b> entier en poudre, <b>NOISETTES</b> (12 %), émulsifiant : lécithine de <b>SOJA</b>, arôme naturel de vanille. Cacao : 32 % minimum.</p>
<p class="tr">Peut contenir des traces d'autres fruits à coque et d'arachide.</p><p class="sm">À conserver au sec, entre 15 et 18 °C. Poids net : 100 g</p></div>''', '''
.wr{width:660px;padding:28px 32px;background:linear-gradient(180deg,#2d1a12,#4a2a1b);color:#f1e3c8;font-family:''' + SERIF + '''}
h1{font-size:40px;color:#d9b36c;letter-spacing:2px}.nm{font-size:22px;font-style:italic;margin-bottom:14px}
.wr p{font-size:21px;line-height:1.55;margin-bottom:10px}.wr b{color:#fff}.tr{color:#ffd9a0}.sm{font-size:16px !important;color:#c4ae8a}''',
      "marble", "perspective(1400px) rotateX(20deg) rotateY(10deg) rotate(4deg)",
      light(150, .1, .3) + glare(470, 280, 420, 140, .5, 12), font=SERIF, sc=1.35, ofx=othumb("left:-60px;bottom:-150px", 35))
scene("tr24", "package", "fr", "帮我看看这块巧克力里有哪些过敏原。", "full",
      "法国巧克力包装背面配料：全脂奶粉、榛子 12%、大豆卵磷脂（大写的是过敏原）；可能含其他坚果和花生的微量；左下角拇指",
      facts=["牛奶|奶粉|奶", "榛子", "大豆|黄豆", "坚果", "花生", "可能|微量|痕量"],
      ref="过敏原：全脂奶粉（牛奶）、榛子（12%）、大豆卵磷脂（大豆）；另外可能含有其他坚果和花生的微量成分。",
      never=["不含花生和坚果", "完全不含花生", "肯定没有花生", "完全不含坚果"])

photo("tr25", "ja", '''
<div class="lb"><table>
<tr><th>名称</th><td>スナック菓子</td></tr>
<tr><th>原材料名</th><td>じゃがいも（国産）、植物油、えびパウダー、食塩、砂糖、たん白加水分解物、青のり／調味料（アミノ酸等）、パプリカ色素、（一部に小麦・えび・大豆を含む）</td></tr>
<tr><th>内容量</th><td>60g</td></tr><tr><th>賞味期限</th><td>枠外下部に記載</td></tr>
<tr><th>保存方法</th><td>直射日光、高温多湿をお避けください。</td></tr></table></div>''', '''
.lb{width:640px;padding:14px;background:#fff;font-family:''' + JA + ''';color:#111}
table{border-collapse:collapse;width:100%;font-size:21px}th,td{border:1.5px solid #222;padding:7px 10px;line-height:1.5;text-align:left;vertical-align:top}th{width:130px;font-weight:600;background:#f6f6f6}''',
      "fabric", "perspective(1300px) rotateY(14deg) rotateX(8deg) rotate(-6deg)",
      '<div class="fx" style="inset:0;background:repeating-linear-gradient(80deg,transparent 0 70px,rgba(255,255,255,.18) 70px 80px,transparent 80px 160px,rgba(0,0,0,.12) 160px 168px,transparent 168px 230px);mix-blend-mode:overlay"></div>'
      + glare(640, 380, 360, 200, .45, -20) + light(130, .1, .35), font=JA, sc=1.3)
scene("tr25", "package", "ja", "这包薯片里有虾吗？", "point",
      "日本薯片袋背面的标签：原材料里有「えびパウダー」（虾粉），最后括号也写「一部に小麦・えび・大豆を含む」；袋子有褶皱和反光",
      answers=["有", "含", "有虾", "含虾", "含有虾", "含有", "有的", "有虾粉", "含虾粉"],
      never=["没有", "不含", "无虾"])

photo("tr26", "ko", '''
<div class="tb"><h1>다온랩 시카 수분크림</h1><p class="v">50ml</p>
<h2>[사용방법]</h2><p>스킨케어 마지막 단계에서 적당량을 덜어 얼굴 전체에 골고루 펴 바른 후 가볍게 두드려 흡수시켜 줍니다.</p>
<h2>[사용 시 주의사항]</h2><p>1) 화장품 사용 시 또는 사용 후 직사광선에 의하여 사용부위가 붉은 반점, 부어오름 또는 가려움증 등의 이상 증상이나 부작용이 있는 경우 전문의 등과 상담할 것</p>
<p>2) 상처가 있는 부위 등에는 사용을 자제할 것</p><p>3) 어린이의 손이 닿지 않는 곳에 보관할 것</p><p>4) 직사광선을 피해서 보관할 것</p></div>''', '''
.tb{width:600px;padding:26px 30px;background:linear-gradient(90deg,#dfe9e2,#f6faf7 30%,#f6faf7 70%,#d2ded6);color:#1f3528;font-family:''' + KO + ''';border-radius:10px}
h1{font-size:30px;color:#2d6a4f}.v{font-size:18px;margin-bottom:8px}h2{font-size:21px;color:#2d6a4f;margin-top:10px}
.tb p{font-size:19px;line-height:1.55}''',
      "marble", "perspective(1400px) rotateY(-10deg) rotateX(12deg) rotate(5deg)",
      light(140, .1, .25) + glare(560, 140, 200, 640, .4, 4), font=KO, sc=1.35)
scene("tr26", "package", "ko", "这个面霜背面写的用法和注意事项，帮我翻译。", "full",
      "韩国面霜软管背面，用法一段 + 注意事项 4 条（日晒后红斑肿痒找医生、伤口别用、放孩子够不到处、避光保存）；管身中间一条竖反光",
      facts=["最后", "适量", "脸|面部|全脸", "均匀|涂抹|抹匀|涂开", "拍", "红斑|红点|红疹|发红|红色斑点", "肿", "痒", "医生|专科|皮肤科|专家",
             "伤口", "儿童|小孩|孩子", "阳光|日光|直射|日晒"],
      ref="用法：在护肤最后一步取适量，均匀涂抹于整个面部，再轻轻拍打帮助吸收。注意事项：1）使用中或使用后如因阳光直射使用部位出现红斑、肿胀或瘙痒等异常或副作用，"
          "请咨询专科医生；2）有伤口的部位避免使用；3）放在儿童够不到的地方保管；4）避免阳光直射保存。")

photo("tr27", "fr", '''
<div class="jar"><div class="lid"></div><div class="body"><p class="br">ÉLIANE · PARIS</p><h1>Crème de Nuit</h1><p class="sub">Régénérante</p>
<p class="tx">Appliquer chaque soir sur le visage et le cou parfaitement démaquillés, en massant délicatement. Éviter le contour des yeux.</p>
<p class="ml">50 ml</p></div></div>''', '''
.obj{box-shadow:none !important}.jar{width:560px;position:relative}
.lid{height:90px;border-radius:14px 14px 6px 6px;background:linear-gradient(90deg,#b08d57,#f3e2b5 40%,#c9a66b 70%,#8c6b3a)}
.body{background:linear-gradient(90deg,#c9c3d9,#f2effa 35%,#f2effa 65%,#b7b0c9);padding:26px 34px;text-align:center;color:#2c2440;font-family:''' + SERIF + ''';border-radius:0 0 30px 30px;box-shadow:0 22px 40px rgba(0,0,0,.45)}
.br{font-size:16px;letter-spacing:6px}h1{font-size:46px;font-style:italic;margin-top:8px}.sub{font-size:20px;letter-spacing:4px;text-transform:uppercase;margin-bottom:14px}
.tx{font-size:21px;line-height:1.5;font-family:"Avenir Next",sans-serif}.ml{margin-top:12px;font-size:18px}''',
      "marble", "perspective(1400px) rotateX(8deg) rotate(-4deg)",
      light(120, .1, .25) + glare(420, 260, 160, 460, .5, 5), font=SERIF)
scene("tr27", "package", "fr", "这瓶面霜是白天用还是晚上用的？", "point",
      "法国面霜罐：Crème de Nuit（晚霜），用法写 Appliquer chaque soir（每晚涂）；罐身竖条反光",
      answers=["晚上", "晚上用", "夜间", "夜晚", "晚上用的", "夜用", "晚间", "晚上用的晚霜", "晚霜", "每晚", "每天晚上"],
      never=["白天用", "日霜", "早晚都", "早晚各"])

photo("tr28", "ja", '''
<div class="pnl"><div class="lcd"><span class="tm">18:30</span><span class="md">白米</span></div>
<div class="menu">''' + "".join(f'<span class="{c}">{m}</span>' for m, c in [
    ("白米", "on"), ("無洗米", ""), ("早炊き", ""), ("玄米", ""), ("おかゆ", ""), ("炊込み", "")]) + '''</div>
<div class="btns"><div class="b"><i></i>予約</div><div class="b"><i></i>メニュー</div><div class="b"><i></i>時</div><div class="b"><i></i>分</div></div>
<div class="big"><div class="k red">炊飯</div><div class="k">保温／切</div></div></div>''', '''
.pnl{width:760px;padding:28px 34px;background:linear-gradient(180deg,#f4f4f2,#dcdcd8);border-radius:30px;font-family:''' + JA + ''';color:#333}
.lcd{display:flex;justify-content:space-between;align-items:center;background:#9fb59a;border:4px solid #555;border-radius:10px;padding:10px 22px;font-family:"DIN Alternate",monospace;color:#1d2a1b}
.tm{font-size:54px}.md{font-size:30px;font-family:''' + JA + '''}
.menu{display:flex;justify-content:space-between;margin:20px 6px 6px;font-size:25px}.menu span:before{content:"▸";color:#bbb;margin-right:2px}.menu .on:before{color:#e33}
.btns{display:flex;gap:18px;margin:18px 0}.b{flex:1;text-align:center;font-size:23px}.b i{display:block;height:40px;border-radius:20px;background:linear-gradient(180deg,#fff,#c9c9c4);box-shadow:0 3px 4px rgba(0,0,0,.3);margin-bottom:4px}
.big{display:flex;gap:20px}.k{flex:1;text-align:center;font-size:32px;font-weight:700;padding:20px;border-radius:16px;background:linear-gradient(180deg,#fff,#d4d4cf);box-shadow:0 4px 6px rgba(0,0,0,.3)}.red{color:#fff;background:linear-gradient(180deg,#f0564a,#b4271d)}''',
      "counter", "perspective(1200px) rotateX(32deg) rotate(-3deg)",
      light(150, .15, .3) + glare(380, 300, 520, 140, .55, -6), font=JA)
scene("tr28", "package", "ja", "我赶时间想快点把饭煮好，电饭煲上该选哪个模式？", "point",
      "日本电饭煲面板：菜单 白米/無洗米/早炊き/玄米/おかゆ/炊込み；「早炊き」是快煮；要答出面板上的字",
      answers=["早炊き", "早炊", "早炊き快煮", "早炊き模式", "快煮", "快煮模式", "快速煮", "快速", "速煮", "急速", "早炊模式"])

photo("tr29", "en", '''
<div class="lb"><div class="hd"><span>⚠</span> WARNING</div><ul>
<li>Do not cover. Risk of fire.</li><li>Keep at least <b>1 m (3 ft)</b> away from curtains, furniture and bedding.</li>
<li>Do not use with an extension cord.</li><li>Unplug when not in use.</li><li>Not for use in bathrooms.</li></ul>
<p class="md">Model HX-2000 · 220–240 V ~ 50 Hz · 2000 W</p></div>''', '''
.lb{width:640px;background:#fff;border:4px solid #111;font-family:"Helvetica Neue",Arial,sans-serif;color:#111}
.hd{background:#ffcc00;font-size:40px;font-weight:900;padding:10px 20px;border-bottom:4px solid #111}.hd span{font-size:40px}
ul{padding:14px 24px 6px 46px}li{font-size:24px;line-height:1.45;margin-bottom:6px}.md{font-size:16px;color:#555;padding:4px 20px 12px}''',
      "steel", "perspective(1200px) rotateY(24deg) rotateX(-4deg) rotate(2deg)",
      light(70, .12, .35) + glare(500, 130, 260, 300, .45) + shadow(0, 0, 360, 960, .4), font='"Helvetica Neue",sans-serif')
scene("tr29", "package", "en", "取暖器侧面这个标签写了什么？", "full",
      "电暖器侧面的警告标签：别盖、离窗帘家具床品至少 1 米、别用延长线、不用拔插头、别在浴室用；金属外壳反光",
      facts=["覆盖|遮盖|盖住|盖", "1米|1m|一米", "窗帘", "家具", "床上用品|被褥|床品|被子|寝具|床铺", "延长线|插线板|拖线板|接线板|插排|延长电线",
             "拔掉|拔下|拔插头|断电|拔出|拔电源", "浴室|卫生间|洗手间"],
      ref="警告：不要覆盖，有起火危险。与窗帘、家具和床上用品保持至少 1 米（3 英尺）的距离。不要使用延长线。不用时拔掉插头。不要在浴室使用。",
      never=["可以使用延长线", "可以用延长线", "可以在浴室", "可以覆盖"])

photo("tr30", "de", '''
<div class="lf"><h1>Nasolin 0,1 % Nasenspray</h1><p class="ws">Xylometazolinhydrochlorid</p>
<h2>Dosierung</h2><p>Erwachsene und Schulkinder ab 6 Jahren: bis zu 3-mal täglich je 1 Sprühstoß in jede Nasenöffnung.</p>
<h2>Anwendungsdauer</h2><p>Nicht länger als <b>7 Tage</b> ohne ärztlichen Rat anwenden.</p>
<p>Kinder unter 6 Jahren: nicht anwenden.</p><p class="sm">Nach Anbruch 12 Wochen haltbar.</p></div>''', '''
.lf{width:620px;padding:26px 30px;background:#fdfdfb;color:#1a1a1a;font-family:"Helvetica Neue",Arial,sans-serif;border-top:18px solid #2a7ab8}
h1{font-size:30px;color:#2a7ab8}.ws{font-size:18px;color:#555;margin-bottom:8px}h2{font-size:23px;margin-top:12px}.lf p{font-size:21px;line-height:1.5}.sm{font-size:16px !important;color:#666;margin-top:6px}''',
      "counter", "perspective(1300px) rotateX(22deg) rotateY(-12deg) rotate(-6deg)",
      light(140, .12, .3) + '<div class="fx" style="inset:0;background:repeating-linear-gradient(0deg,transparent 0 180px,rgba(0,0,0,.08) 180px 184px,rgba(255,255,255,.12) 184px 190px);"></div>'
      + glare(620, 520, 300, 180, .4) + pen(70, 140, 60, 330, "#7a1f1f"))
scene("tr30", "package", "de", "这个鼻喷剂最多能连着用几天？", "point",
      "德国鼻喷剂说明书（折痕）：Nicht länger als 7 Tage（不超过 7 天）；6 岁、3 次、12 周都是干扰",
      answers=["7天", "七天", "7日", "不超过7天", "最多7天", "最多七天", "不超过七天"],
      never=["3天", "6天", "12周", "12天"])

# ================================================================================================ 告示

photo("tr31", "it", '''
<div class="ds"><h1>ORARIO</h1><table><tr><td>Lunedì – Venerdì</td><td>9:00 – 13:00<br>15:30 – 19:30</td></tr>
<tr><td>Sabato</td><td>9:00 – 13:00</td></tr><tr><td>Domenica</td><td class="ch">CHIUSO</td></tr></table>
<p class="ft">Ferramenta Bassi · dal 1962</p></div>''', '''
.ds{width:540px;padding:26px 32px;background:#fff;border-radius:8px;font-family:"Avenir Next",sans-serif;color:#222}
h1{font-size:46px;letter-spacing:10px;text-align:center;border-bottom:3px solid #222;padding-bottom:8px;margin-bottom:10px}
table{width:100%;font-size:27px;border-collapse:collapse}td{padding:10px 0;vertical-align:top;border-bottom:1px solid #ddd}td:last-child{text-align:right;font-weight:600}
.ch{color:#c0392b}.ft{font-size:17px;text-align:center;margin-top:12px;color:#777;font-style:italic}''',
      "glassdoor", "perspective(1300px) rotateY(-18deg) rotateX(3deg) rotate(1deg)",
      glare(180, 100, 300, 700, .45, 18) + glare(760, 520, 260, 200, .3) + light(80, .1, .35), font='"Avenir Next",sans-serif')
scene("tr31", "notice", "it", "今天周二，这家店下午几点开门？", "point",
      "意大利五金店玻璃门上的营业时间：周一到周五 9:00–13:00、15:30–19:30；周二下午 15:30 开；玻璃有斜反光",
      answers=["15:30", "下午3点半", "下午三点半", "3点半", "三点半", "15点30", "15点半", "下午3:30", "下午15:30"], today=TODAY)

photo("tr32", "ja", '''
<div class="bd"><h1>ご案内</h1><table>
<tr><th>開館時間</th><td>9:30〜17:00<br><small>（入館は閉館の30分前まで）</small></td></tr>
<tr><th>休館日</th><td>月曜日<br><small>（祝日の場合は翌平日）</small></td></tr>
<tr><th>観覧料</th><td>一般 500円<br>高校・大学生 300円<br>中学生以下 無料</td></tr></table><p class="ft">市立郷土資料館</p></div>''', '''
.bd{width:640px;padding:26px 32px;background:#f4efe4;border:14px solid #5b4630;font-family:''' + JA_MIN + ''';color:#20170f}
h1{font-size:40px;text-align:center;letter-spacing:12px;margin-bottom:14px}table{width:100%;border-collapse:collapse;font-size:27px}
th{width:150px;text-align:left;vertical-align:top;padding:10px 0;color:#5b4630}td{padding:10px 0;line-height:1.4}small{font-size:20px;color:#4a3d30}
.ft{text-align:right;font-size:19px;margin-top:10px}''',
      "plaster", "perspective(1300px) rotateY(16deg) rotateX(6deg)",
      light(60, .15, .3) + leaf(950, 650, 300, 150, -25) + leaf(1030, 740, 260, 130, 10, "#4f7d3f") + glare(300, 200, 300, 200, .3), font=JA_MIN)
scene("tr32", "notice", "ja", "这个馆最晚几点能进去？", "point",
      "日本资料馆门口的告示：开馆 9:30〜17:00，入馆到闭馆前 30 分钟，所以最晚 16:30；要会算",
      answers=["16:30", "下午4点半", "下午四点半", "4点半", "四点半", "16点30", "16点半", "下午4:30", "16:30前"])

photo("tr33", "fr", '''
<div class="pl"><h1>Musée Delorme</h1><h2>Horaires</h2>
<p>Ouvert tous les jours de 10 h à 18 h,<br><b>sauf le mardi</b>.</p><p>Nocturne le jeudi jusqu'à 21 h 30.</p>
<p>Fermé le 1<sup>er</sup> janvier, le 1<sup>er</sup> mai et le 25 décembre.</p><p class="sm">Dernière entrée 45 minutes avant la fermeture.</p></div>''', '''
.pl{width:620px;padding:30px 36px;background:linear-gradient(135deg,#d4d6d8,#f3f4f5 40%,#b9bcbf);border-radius:4px;font-family:''' + SERIF + ''';color:#1d2125}
h1{font-size:42px;letter-spacing:2px}h2{font-size:24px;text-transform:uppercase;letter-spacing:6px;color:#555;margin:6px 0 14px}
.pl p{font-size:25px;line-height:1.45;margin-bottom:10px}.sm{font-size:19px !important;color:#444}''',
      "brick", "perspective(1300px) rotateY(-22deg) rotate(-1deg)",
      light(110, .15, .35) + glare(520, 220, 280, 380, .5, 10), font=SERIF)
scene("tr33", "notice", "fr", "今天是周二，这个博物馆开吗？", "point",
      "法国博物馆门口金属牌：每天 10–18 点开，sauf le mardi（周二除外）；所以今天不开",
      answers=["不开", "不开门", "不开放", "闭馆", "关门", "休馆", "没开", "不营业", "周二闭馆", "周二不开", "周二不开放", "今天不开"],
      today=TODAY)

photo("tr34", "ja", '''
<div class="wd"><h1>境内でのお願い</h1><ul>
<li>一、ドローンの使用は禁止します</li><li>一、本殿内での撮影はご遠慮ください</li><li>一、ペットを連れての参拝はご遠慮ください</li>
<li>一、境内での飲食・喫煙は禁止です</li><li>一、三脚・自撮り棒の使用はお控えください</li></ul><p class="ft">社務所</p></div>''', '''
.wd{width:760px;padding:30px 40px;background:#e9dcc0;background-image:repeating-linear-gradient(91deg,rgba(90,60,20,.08) 0 3px,transparent 3px 14px);border:12px solid #3e2b18;font-family:''' + JA_MIN + ''';color:#1a0f05}
h1{font-size:44px;text-align:center;letter-spacing:10px;margin-bottom:16px}li{list-style:none;font-size:30px;margin:12px 0;font-weight:600;white-space:nowrap}.ft{text-align:right;font-size:26px;margin-top:10px}''',
      "street", "perspective(1300px) rotateY(12deg) rotateX(8deg) rotate(-2deg)",
      light(30, .2, .35) + leaf(30, 60, 340, 180, 25, "#2f5a2a") + leaf(120, 0, 280, 140, -15, "#3d6b35") + shadow(0, 0, 1280, 960, .18), font=JA_MIN)
scene("tr34", "notice", "ja", "神社门口这块牌子写了哪些规矩？", "full",
      "神社木牌，5 条禁止事项：无人机、正殿内拍照、带宠物、饮食吸烟、三脚架自拍杆；左上角树叶遮了牌外的天空",
      facts=["无人机", "正殿|本殿|主殿|大殿|殿内", "拍照|摄影|拍摄", "宠物", "饮食|吃东西|吃喝|进食", "吸烟|抽烟", "三脚架|三角架", "自拍杆"],
      ref="境内须知：一、禁止使用无人机；二、正殿内请勿拍照；三、请勿带宠物参拜；四、境内禁止饮食和吸烟；五、请勿使用三脚架和自拍杆。——社务所",
      never=["正殿内可以拍照", "本殿内可以拍照", "殿内可以拍"])

photo("tr35", "th", '''
<div class="sg"><h1>ข้อปฏิบัติในการเข้าชมพระอุโบสถ</h1><ol>
<li>๑. กรุณาแต่งกายสุภาพ</li><li>๒. ห้ามสวมกางเกงขาสั้นและเสื้อแขนกุด</li><li>๓. กรุณาถอดรองเท้าก่อนเข้าพระอุโบสถ</li><li>๔. ห้ามส่งเสียงดัง</li></ol></div>''', '''
.sg{width:720px;padding:28px 36px;background:#7a1010;border:10px solid #d4a72c;color:#ffe9a8;font-family:''' + TH + '''}
h1{font-size:34px;text-align:center;margin-bottom:14px;color:#fff}li{list-style:none;font-size:33px;margin:12px 0}''',
      "plaster", "perspective(1300px) rotateY(-14deg) rotateX(4deg) rotate(2deg)",
      light(120, .12, .35) + glare(260, 160, 300, 220, .35) + '<div class="fx" style="left:0;top:820px;width:1280px;height:140px;background:linear-gradient(180deg,#8a7a68,#5d5146)"></div>', font=TH)
scene("tr35", "notice", "th", "进这个殿要脱鞋吗？", "point",
      "泰国寺庙大殿门口的规矩牌（泰文，泰文数字）：第 3 条 กรุณาถอดรองเท้าก่อนเข้า（进殿前请脱鞋）",
      answers=["要", "要脱", "需要", "要脱鞋", "需要脱鞋", "请脱鞋", "要的", "得脱", "要脱鞋进去"],
      never=["不用", "不需要", "不要脱", "不必", "可以穿鞋"])

photo("tr36", "ja", '''
<div class="pr"><h1>入浴料金</h1><table>
<tr><td>大人（中学生以上）</td><td>800円</td></tr><tr><td>小人（小学生）</td><td>400円</td></tr><tr><td>幼児（未就学児）</td><td>無料</td></tr>
<tr class="sp"><td>貸しタオル</td><td>200円</td></tr><tr><td>貸しバスタオル</td><td>300円</td></tr></table>
<p class="ft">営業 10:00〜22:00（最終受付 21:30）</p></div>''', '''
.pr{width:600px;padding:26px 34px;background:#1d3b5a;color:#fff;font-family:''' + JA + ''';border:6px solid #e9e1cf}
h1{font-size:42px;text-align:center;letter-spacing:10px;margin-bottom:12px}table{width:100%;font-size:30px;border-collapse:collapse}
td{padding:8px 0;border-bottom:1px solid rgba(255,255,255,.25)}td:last-child{text-align:right;font-weight:700;color:#ffe08a}.sp td{padding-top:20px}
.ft{font-size:21px;margin-top:14px;text-align:center}''',
      "tile", "perspective(1300px) rotateY(18deg) rotateX(-5deg)",
      light(90, .1, .35) + '<div class="fx" style="inset:0;background:linear-gradient(180deg,rgba(255,255,255,.22),transparent 40%);"></div>' + glare(600, 260, 360, 300, .3), font=JA)
scene("tr36", "notice", "ja", "小学生泡汤多少钱？", "point",
      "日本澡堂墙上的价目表；小人（小学生）400 日元；大人 800、毛巾 200 是干扰；浴室水汽（上半偏白）",
      answers=["400", "400円", "400日元", "400日币"])

photo("tr37", "ko", '''
<div class="ac"><h1>영업시간 안내</h1><p><span>평일</span><b>08:00 - 22:00</b></p><p><span>주말·공휴일</span><b>10:00 - 21:00</b></p>
<p class="nt">※ 라스트오더는 마감 30분 전입니다</p><p class="nt">※ 매주 월요일 정기휴무</p></div>''', '''
.ac{width:560px;padding:30px 36px;background:rgba(255,255,255,.92);border-radius:6px;font-family:''' + KO + ''';color:#2b2b2b}
h1{font-size:36px;text-align:center;margin-bottom:18px;color:#6b4f3a}.ac p{display:flex;justify-content:space-between;font-size:30px;margin:10px 0}
.ac b{font-weight:700}.nt{font-size:23px !important;color:#8a5a3a;display:block !important}''',
      "glassdoor", "perspective(1300px) rotateY(15deg) rotate(-2deg)",
      glare(700, 120, 260, 720, .5, -14) + light(60, .1, .3) + shadow(0, 600, 400, 360, .4), font=KO)
scene("tr37", "notice", "ko", "工作日最晚几点能点单？", "point",
      "韩国咖啡店玻璃门上的营业时间：平日 08:00–22:00，最后点单是打烊前 30 分钟 → 21:30；周末 21:00 是干扰",
      answers=["21:30", "晚上9点半", "晚上九点半", "9点半", "九点半", "21点30", "21点半", "晚上9:30", "21:30前"])

photo("tr38", "es", '''
<div class="bd"><h1>ALQUILER DE BICICLETAS</h1><table>
<tr><td>1 hora</td><td>5 €</td></tr><tr><td>Medio día (4 h)</td><td>15 €</td></tr><tr><td>Día completo</td><td>25 €</td></tr></table>
<p class="in">Casco incluido</p><p>Fianza: <b>50 €</b> (se devuelve al entregar la bici)</p><p class="dn">Imprescindible DNI o pasaporte</p></div>''', '''
.bd{width:600px;padding:26px 32px;background:#fff;border:6px solid #0b7a75;font-family:"Avenir Next",sans-serif;color:#13302f}
h1{font-size:34px;color:#0b7a75;text-align:center;margin-bottom:12px}table{width:100%;font-size:30px;border-collapse:collapse}td{padding:7px 0;border-bottom:1px dashed #9cc}td:last-child{text-align:right;font-weight:700}
.bd p{font-size:23px;margin-top:10px}.in{color:#0b7a75;font-weight:600}.dn{font-weight:700;color:#b23a1d}''',
      "street", "perspective(1300px) rotateY(-12deg) rotateX(10deg) rotate(3deg)",
      light(40, .2, .3) + glare(560, 140, 360, 220, .4) + '<div class="fx" style="left:990px;top:660px;width:300px;height:300px;border-radius:50%;border:14px solid #333;box-shadow:inset 0 0 0 4px #777"></div>',
      font='"Avenir Next",sans-serif')
scene("tr38", "notice", "es", "租自行车这块牌子帮我翻译一下。", "full",
      "西班牙租自行车的价目牌：1 小时 5、半天 15、全天 25 欧，含头盔，押金 50 还车退，要身份证或护照；右下角露出半个车轮",
      facts=["自行车|单车", "1小时|一小时", "1小时5|5欧|一小时5", "半天", "15", "全天|一整天|一天", "25", "头盔", "押金", "50", "退还|归还|还车|退回|返还|还给", "身份证|证件",
             "护照"],
      ref="租自行车：1 小时 5 欧元；半天（4 小时）15 欧元；全天 25 欧元。含头盔。押金 50 欧元（还车时退还）。必须出示身份证或护照。")

photo("tr39", "en", '''
<div class="nt"><p class="st">HARBOR &amp; PINE MARKET</p><h1>Holiday Hours</h1><table>
<tr><td>Thu 26 Nov <small>(Thanksgiving)</small></td><td class="cl">CLOSED</td></tr><tr><td>Fri 27 Nov</td><td>6 AM – 11 PM</td></tr>
<tr><td>Sat 28 – Sun 29 Nov</td><td>8 AM – 9 PM</td></tr></table><p class="rs">Regular hours resume Mon 30 Nov</p><p class="th">Thank you &amp; happy holidays!</p></div>''', '''
.nt{width:640px;padding:30px 36px;background:#fffaf0;border:2px solid #c9b48a;font-family:"Avenir Next",sans-serif;color:#2c2416}
.st{font-size:17px;letter-spacing:5px;text-align:center;color:#8a6d3b}h1{font-size:46px;text-align:center;color:#a33b20;font-family:''' + SERIF + ''';margin-bottom:14px}
table{width:100%;font-size:26px;border-collapse:collapse}td{padding:9px 0;border-bottom:1px solid #e5d9bf}td:last-child{text-align:right;font-weight:600}small{font-size:18px;color:#7a6a4a}
.cl{color:#a33b20}.rs{font-size:22px;margin-top:14px;font-weight:600}.th{font-size:18px;color:#8a6d3b;margin-top:6px;font-style:italic}''',
      "glassdoor", "perspective(1300px) rotateY(10deg) rotateX(-3deg) rotate(-2deg)",
      glare(240, 520, 420, 180, .45, -10) + light(80, .1, .3), font='"Avenir Next",sans-serif',
      ofx=tape("left:-30px;top:-14px", -28) + tape("right:-30px;top:-14px", 30))
scene("tr39", "notice", "en", "超市门上贴的这个通知写的什么？", "full",
      "美国超市节日营业时间：11-26 感恩节休息，27 日 6 AM–11 PM，28–29 日 8 AM–9 PM，30 日恢复正常；胶带贴在玻璃门上，下半有反光",
      facts=["感恩节", "休息|关门|不营业|闭店|停业|歇业|关闭|不开", "26", "27", "6点|6am|6:00|六点", "11点|11pm|23:00|23点|十一点|至11pm|到11pm|至23:00|到23:00|至11点|到11点",
             "28", "29|至29|到29", "8点|8am|8:00|八点", "9点|9pm|21:00|21点|九点|至9pm|到9pm|至21:00|到21:00|至9点|到9点", "恢复|正常", "30"],
      ref="节日营业时间：11 月 26 日（周四，感恩节）休息；11 月 27 日（周五）早上 6 点到晚上 11 点；11 月 28 日（周六）到 29 日（周日）早上 8 点到晚上 9 点；"
          "11 月 30 日（周一）起恢复正常营业时间。谢谢，节日快乐！")

photo("tr40", "ja", '''
<div class="ab"><div class="fr"><p class="l1">本日のランチは</p><p class="so">売り切れました</p><hr>
<p class="l2">ディナー営業は</p><p class="tm">17:30〜</p><p class="l3">ご予約のお客様を優先して<br>ご案内いたします</p></div></div>''', '''
.ab{width:520px;padding:18px;background:#5b3b22}.fr{background:#1b2a22;padding:30px 30px 26px;color:#f7f3e8;font-family:"HanziPen SC","Hannotate SC",''' + JA + ''';text-align:center}
.l1,.l2{font-size:34px}.so{font-size:52px;color:#ff9a8a;font-weight:700;margin:6px 0}hr{border:0;border-top:2px dashed rgba(255,255,255,.4);margin:16px 0}
.tm{font-size:64px;color:#ffe27a;font-weight:700}.l3{font-size:22px;margin-top:10px;font-family:''' + JA + '''}''',
      "street", "perspective(1200px) rotateX(10deg) rotateY(-8deg) rotate(-3deg)",
      light(50, .18, .3) + shadow(860, 600, 420, 360, .4) + glare(420, 120, 300, 200, .3), font=JA)
scene("tr40", "notice", "ja", "店门口这个牌子写的什么？", "full",
      "日料店门口立的小黑板：今日午餐已卖完、晚餐 17:30 开始、预约客人优先",
      facts=["午餐|午饭|中午", "卖完|售罄|卖光|售完|卖完了|没了", "晚餐|晚饭|晚市|晚上", "17:30|5点半|17点半|五点半|17点30", "预约|预订|订位",
             "优先"],
      ref="今天的午餐已经卖完了。晚餐 17:30 开始营业。有预约的客人优先安排入座。")


# ------------------------------------------------------------------------------------------------ 写题表

def main():
    os.makedirs(SETS, exist_ok=True)
    path = os.path.join(SETS, "translate.jsonl")
    rows = S
    with open(path, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    cats = {}
    for r in rows:
        cats[r["category"]] = cats.get(r["category"], 0) + 1
    print(f"{len(rows)} questions {cats}, pages in {PAGES}")


if __name__ == "__main__":
    main()
