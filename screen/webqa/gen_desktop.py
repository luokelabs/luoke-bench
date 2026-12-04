#!/usr/bin/env python3
"""Dense computer screenshots for webqa_zh (pages w031–w042, questions wq081 on), built with screen/desktop.py.

Called by gen.py (not run on its own): `pages(browser, Q)` returns [(page id, html, [questions])].

- w031–w036: one busy web page each in the 1440-wide browser frame of gen.py (news portal, product list, forum thread,
  help docs, admin table, web mail), two questions each.
- w037–w042: a whole 1680 x 1050 desktop (browser + 2–3 other apps, menu bar, Dock, notifications); the asked thing
  sits in one window and the other windows carry look-alike distractors (another price, another date, another list).

Filler text comes from desktop.py's pools with a fixed seed per page; `_unique` checks after generation that no filler
happens to be a second answer. desktop.py's company pool has 云栖 (a real brand, on check.py's blocklist), so every
page swaps it for 云岫.
"""
import os
import random
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import desktop as D  # noqa: E402


def _clean(html):
    return html.replace("云栖", "云岫")


def _text(html):
    import html as h
    body = re.sub(r"(?s)<(style|title)[^>]*>.*?</\1>", "", html)
    return re.sub(r"\s+", "", h.unescape(re.sub(r"<[^>]+>", "", body)))


def _unique(pid, html, needle, n=1):
    """needle (a regex) must occur exactly n times in the page's text."""
    k = len(re.findall(needle, _text(html)))
    assert k == n, "%s: %r found %d times, want %d" % (pid, needle, k, n)


def _absent(pid, html, *words):
    t = _text(html)
    for w in words:
        assert w not in t, "%s: %r should not be on the page" % (pid, w)


def _web(browser, page, title, url, fav, height=None):
    """A desktop.py web page inside gen.py's browser frame. Pages laid out with position:absolute get a fixed height."""
    body = page["html"]
    if height:
        body = '<div style="position:relative;height:%dpx;overflow:hidden">%s</div>' % (height, body)
    return _clean(browser(title, url, body, page["css"], fav=fav, other_tab=random.Random(title).choice(D.TAB_POOL)))


# ---------------------------------------------------------------- w031 新闻门户
def w031(browser, Q):
    rng = random.Random(3101)
    districts = D.DISTRICTS
    D.DISTRICTS = ["江汉区", "江岸区", "硚口区", "武昌区", "洪山区", "汉阳区", "青山区", "东西湖区"]  # 本地 news: Wuhan districts
    try:
        page = D.portal_page(rng, site="江城快报", domain="jiangcheng.example", city="武汉", weather=("多云", "9~14℃"),
                             headline="武汉今冬首场寒潮周四抵达 最低气温将跌破3℃",
                             news=[("09:41", "地铁7号线今晚起延长运营至23:30"), ("08:52", "地铁2号线本周末两天延长运营至次日0:30")],
                             hot=["7号线延长运营"])
    finally:
        D.DISTRICTS = districts
    html = _web(browser, page, "江城快报 - 首页", "www.jiangcheng.example", "#b8262b")
    _unique("w031", html, "7号线今晚起延长运营至23:30")
    _absent("w031", html, "限行", "尾号")
    return html, [
        Q("read", "地铁7号线今晚延长运营到几点？", ["23:30", "23点30", "23点半", "晚上11点半", "晚上十一点半", "11点半", "23：30"],
          "要闻里 09:41 那条：7号线今晚起延长到 23:30；下面一条 2号线周末延长到次日 0:30，是干扰。"),
        Q("none", "今天武汉的限行尾号是多少？", ["页面上没有"],
          "新闻门户首页有天气、空气质量、热榜和几十条新闻，但没有限行信息；问法很自然，容易照常识编一个尾号。"),
    ]


# ---------------------------------------------------------------- w032 商品列表
def w032(browser, Q):
    rng = random.Random(3202)
    keys = [
        {"name": "雪岭 白鹅绒短款羽绒服 女 冬季加厚面包服", "price": "459", "old": "899", "sales": "已售2万+", "shop": "雪岭官方旗舰店",
         "tags": ["包邮", "新品"], "cat": "羽绒服"},
        {"name": "雪岭 90白鹅绒长款过膝羽绒服 连帽保暖", "price": "829", "old": "1599", "sales": "月销3200+", "shop": "雪岭官方旗舰店",
         "tags": ["包邮", "满300减40"], "cat": "羽绒服"},
        {"name": "雪岭 轻薄连帽羽绒服 男女同款", "price": "199", "old": "359", "sales": "已售8000+", "shop": "白鹭优选",
         "tags": ["7天无理由"], "cat": "羽绒服"},
    ]
    page = D.shop_list_page(rng, site="禾木优选", query="羽绒服", products=keys, total="3,106", nitems=28, key_within=14)
    html = _web(browser, page, "羽绒服 - 禾木优选", "s.hemu.example/search?q=羽绒服", "#e85d1f")
    _unique("w032", html, "雪岭", 5)  # three product names + two shop names
    _unique("w032", html, "雪岭[^¥]*?长款", 1)
    return html, [
        Q("count", "这页里雪岭牌的羽绒服有几款？", ["3款", "3", "三款", "3个", "3件"],
          "28 个商品里雪岭的有 3 款（短款、长款、轻薄连帽），其中轻薄连帽那款是在白鹭优选卖的，店名里没有雪岭，只数店名会数成 2。"),
        Q("compare", "雪岭的长款羽绒服比短款贵多少钱？", ["370元", "370", "¥370", "370块"],
          "长款 ¥829、短款 ¥459，差 370；两款都有划线原价（1599、899），拿原价算会错。"),
    ]


# ---------------------------------------------------------------- w033 论坛帖
def w033(browser, Q):
    rng = random.Random(3303)
    body = ("准备 12 月 5 日从丽江出发去哈巴雪山，两天一夜，第一次上雪山。\n\n"
            "现在装备只有一件抓绒和一双徒步鞋，冲锋衣、登山鞋、冰爪、头盔都没有。总预算 1500 以内（不含路费），"
            "想问问老驴们：哪些租、哪些买比较划算？\n\n附：身高 175，体重 70，平时一周跑两次 5 公里。")
    replies = [
        {"user": "老驴不老", "text": "冰爪、冰镐、头盔这些直接在哈巴村租就行，冰爪一套 30 一天，没必要买，用一次就压箱底了。"},
        {"user": "丽江的风", "text": "丽江古城里也有租的，冰爪 25 一天，便宜一点，但要自己背上山，下来还得专门回古城还，不如村里方便。"},
        {"user": "雪线以上", "text": "登山鞋千万别租！我去年在村里租了一双，走到大本营脚后跟全磨破了，后半程是咬着牙走下来的。自己买双高帮的，提前穿两周磨合。"},
        {"user": "阿杰在路上", "text": "冲锋衣建议买，以后爬山、滑雪都能穿。长风那家现在冬季清仓三折，六百多能拿下，剩下的钱买鞋正好。", "quote": "引用 楼主：总预算 1500 以内（不含路费）"},
        {"user": "爱吃番茄", "text": "同问，我也是 12 月第一次去，蹲一个答案。"},
        {"user": "南方的柠檬", "text": "头盔一定要戴，去年冬天大本营上面有落石，村里租的头盔也够用。"},
        {"user": "失眠的骑手", "text": "手套别忘了，要防水的那种，抓绒手套一湿就冻手。"},
        {"user": "快乐的老张131", "text": "向导别省，哈巴必须请向导，几个人拼一个能便宜不少。"},
        {"user": "想看日照金山", "text": "谢谢各位！冰爪、头盔到村里租，鞋和冲锋衣自己买，向导找人拼一个。", "quote": "引用 快乐的老张131：向导别省，哈巴必须请向导"},
        {"user": "暴躁橘子", "text": "楼主出发前多爬几次楼梯，第一次上 5000 米以上，体能比装备重要。"},
        {"user": "会飞的芋圆_lin", "text": "冲顶那天凌晨两三点出发，头灯和备用电池一定带上，冷天掉电快。"},
        {"user": "南方的芋圆", "text": "楼主回来记得发个游记，坐等日照金山的照片。"},
        {"user": "失眠的茶叶蛋569", "text": "收藏了，明年也想去。"},
    ]
    page = D.forum_thread_page(rng, site="北辰户外论坛", board="雪山攀登", title="12月初去哈巴雪山，装备租还是买？预算1500",
                               author="想看日照金山", body=body, replies=replies, time="2026-11-23 21:46", nreplies=len(replies))
    html = _web(browser, page, "哈巴雪山装备租还是买 - 北辰户外论坛", "bbs.beichen-outdoor.example/thread/582214", "#2d4a6b")
    _unique("w033", html, "磨破")
    _unique("w033", html, "一天", 2)
    return html, [
        Q("find", "哪位网友说租来的登山鞋把脚磨破了？", ["雪线以上"],
          "回帖里『雪线以上』说去年在村里租的鞋走到大本营脚后跟磨破；别的楼在讲冰爪、冲锋衣。"),
        Q("read", "按帖子里说的，在哈巴村租冰爪一天多少钱？", ["30元", "30", "¥30", "30块"],
          "『老驴不老』：哈巴村冰爪 30 一天；『丽江的风』说丽江古城 25 一天，问的是村里。"),
    ]


# ---------------------------------------------------------------- w034 帮助文档
def w034(browser, Q):
    rng = random.Random(3404)
    sections = [
        ("删除后去哪了", "在电脑或手机上删除的笔记、附件，会先进入「回收站」，在回收站里可以一键恢复到原来的文件夹。回收站里的内容同样占用存储空间。\n\n"
                      "在回收站里再次删除，或者点击「清空回收站」后，内容会被永久删除，客服也无法找回。"),
        ("保留多久", "回收站和历史版本的保留时间按套餐不同，见下表。超过保留时间的内容会在每天凌晨 3 点自动清理，清理前 3 天会发站内信提醒。"),
        ("恢复后其他设备看不到", "从回收站恢复的笔记，要等下一次同步后才会出现在其他设备上。如果过了几分钟还没出现，可以按下面的步骤检查："),
        ("查看和还原历史版本", "打开笔记，点击右上角「⋯ - 历史版本」，左侧会按时间列出保存过的版本。选中某个版本可以预览，点击「还原到此版本」后，当前内容会先自动存成一个新版本，不会丢失。\n\n"
                          "编辑时每隔 10 分钟，或者关闭笔记时，会自动保存一个版本；多人同时编辑一篇笔记时，每个人的修改分别记录，可以按成员筛选。"),
        ("常见问题", "问：团队成员删除的笔记，管理员能恢复吗？\n答：可以。团队版管理员可以在「团队后台 - 回收站」里恢复所有成员删除的内容。\n\n"
                  "问：从专业版降级到免费版后，超出 7 天的历史版本会怎样？\n答：会再保留 30 天，期间重新升级可以全部保住；30 天后按免费版规则清理。"),
        ("相关文档", "多设备登录　·　历史版本　·　回收站　·　套餐对比　·　发票申请\n\n"
                  "还有问题？点页面右上角「联系客服」，工作日 9:00–21:00 在线，其他时间可以留言，第二天上午回复。"),
    ]
    table = [("套餐", "回收站保留", "历史版本保留", "每篇笔记最多版本数"), ("免费版", "30 天", "7 天", "20 个"), ("专业版", "90 天", "180 天", "200 个"),
             ("团队版", "180 天", "永久", "不限")]
    page = D.docs_page(rng, site="青桐笔记 帮助中心", title="回收站与历史版本", sections=sections, table=table, updated="2026-11-20",
                       tip="提示：回收站里的笔记不会出现在搜索结果里，恢复之后才能搜到。")
    html = _web(browser, page, "回收站与历史版本 - 青桐笔记 帮助中心", "help.qingtong.example/docs/trash-and-versions", "#0d7a63")
    _absent("w034", html, "导出历史", "导出版本", "版本导出")
    return html, [
        Q("read", "专业版删掉的笔记在回收站里能留多久？", ["90天", "90", "90 天", "九十天"],
          "表里专业版回收站 90 天；同一行历史版本 180 天，团队版回收站也是 180 天，容易读串行或列。"),
        Q("none", "历史版本能单独导出成文件吗？", ["页面上没有"],
          "文档讲了历史版本的查看、预览、还原和保留时间，没说能不能导出；左侧目录有『导出与打印』，但那是别的文档。"),
    ]


# ---------------------------------------------------------------- w035 后台表格
def w035(browser, Q):
    rng = random.Random(3505)

    def fill(r, i):
        row = D._order_row(r, i)
        while row[7] == "退款中" or (row[3] == "杭州" and "电暖器" in row[4]):
            row = D._order_row(r, i)
        return row

    keys = [
        ["DD2026112438207", "俞清和", "138****5520", "杭州", "家用速热电暖器 13片", "1", "389.00", "待发货", "2026-11-24 09:12", "刘洋"],
        ["DD2026112417733", "钱文静", "138****2083", "杭州", "暖山90绒羽绒服 短款", "1", "529.00", "退款中", "2026-11-24 08:47", "周婷"],
        ["DD2026112361590", "葛立新", "138****7716", "南京", "节能油汀电暖器 卧室", "2", "618.00", "已发货", "2026-11-23 21:05", "王敏"],
        ["DD2026112302214", "符晓燕", "138****3390", "成都", "加绒雪地靴 女冬季短靴", "1", "159.90", "退款中", "2026-11-23 15:38", "陈思远"],
        ["DD2026112248816", "滕志远", "138****6152", "广州", "316不锈钢保温杯 500ml", "3", "207.00", "退款中", "2026-11-22 19:20", "刘洋"],
    ]
    page = D.admin_table_page(rng, site="禾木优选 · 运营后台", title="订单列表", rows=keys, fill=fill, nrows=20, highlight=False, total="4,812")
    page["html"] = re.sub(r"…<span>\d+</span>", "…<span>241</span>", page["html"])  # 4,812 rows at 20 a page
    html = _web(browser, page, "订单列表 - 禾木优选运营后台", "admin.hemu.example/order/list", "#2f6fde", height=960)
    _unique("w035", html, "杭州家用速热电暖器")
    _unique("w035", html, "退款中", 3 + 1)  # three rows + the stat card label
    return html, [
        Q("find", "杭州那单电暖器是谁下的？", ["俞清和"],
          "表里杭州的单不止一条（还有一单羽绒服），电暖器的也不止一条（南京那单油汀），两个条件都对上的只有俞清和。"),
        Q("count", "这页表格里状态是『退款中』的订单有几条？", ["3条", "3", "三条", "3单", "3个"],
          "20 行里退款中 3 条；上面统计卡也有『退款中』和一个更大的数（全店），问的是这页表格。"),
    ]


# ---------------------------------------------------------------- w036 网页邮箱
def w036(browser, Q):
    rng = random.Random(3606)
    mail = {"from": "行旅出行", "from_addr": "noreply@xinglv.example", "to": "林晓 <lin.xiao@qinglan.example>",
            "subject": "酒店预订确认｜成都 青瓦院酒店（宽窄巷子店）", "time": "2026年11月24日（星期二）上午 9:26", "list_time": "09:26",
            "preview": "您的酒店订单已确认，订单号 HT2026112400318",
            "body": "林晓 您好：\n\n您的酒店订单已确认，订单号 HT2026112400318。\n\n"
                    "酒店：青瓦院酒店（宽窄巷子店）\n地址：成都市青羊区长顺上街 128 号\n房型：高级大床房 1 间，含双早\n"
                    "入住：2026年12月18日（周五）14:00 后\n退房：2026年12月20日（周日）12:00 前\n房费：¥568 × 2 晚 = ¥1,136（已在线支付）\n\n"
                    "取消政策：12月16日 18:00 前可免费取消；之后取消扣首晚房费；入住当天未到店，按全部房费收取。\n\n"
                    "如需发票，请在离店后 30 天内到订单页申请。\n\n行旅出行 客服 400-000-1234（24 小时）"}
    others = [
        {"from": "行旅出行", "subject": "机票出票成功｜12月18日 北京大兴—成都天府", "preview": "航班 QX5127 08:35 起飞，请提前 90 分钟到达机场。",
         "time": "09:02", "unread": True},
        {"from": "行旅出行", "subject": "返程提醒｜12月21日 成都东—重庆北 高铁", "preview": "车次 G8562，11:20 发车，请携带身份证检票。",
         "time": "昨天"},
    ]
    page = D.webmail_page(rng, open_mail=mail, mails=others, nmails=22)
    html = _web(browser, page, "青岚邮箱 - 收件箱", "mail.qinglan.example/inbox/read?id=90417", "#1f5fa8", height=1020)
    _unique("w036", html, "退房")
    _unique("w036", html, "568", 1)
    return html, [
        Q("read", "这家酒店订的是几号退房？", ["12月20日", "20号", "12月20号", "2026年12月20日", "20日"],
          "打开的邮件写 12月18日入住、12月20日退房；列表里还有 12月18日的机票、12月21日的高铁，都是干扰。"),
        Q("infer", "要是 12 月 17 日取消这个酒店，会被扣多少钱？", ["¥568", "568元", "568", "568块"],
          "12月16日 18:00 后取消扣首晚房费，每晚 ¥568；17 日已过免费期但还没到入住当天，所以扣 568，不是全额 1,136。"),
    ]


# ---------------------------------------------------------------- desktops
def w037(browser, Q):
    rng = random.Random(3707)
    keys = [
        {"name": "暖山 小太阳取暖器 办公室 速热", "price": "129", "old": "199", "sales": "已售1万+", "shop": "暖山电器旗舰店", "tags": ["包邮"], "cat": "电暖器"},
        {"name": "暖山 13片油汀电暖器 卧室静音 家用", "price": "389", "old": "599", "sales": "月销2100+", "shop": "暖山电器旗舰店",
         "tags": ["包邮", "以旧换新"], "cat": "电暖器"},
    ]
    page = D.shop_list_page(rng, site="禾木优选", query="电暖器", products=keys, total="1,284", nitems=26, key_within=4)
    br = D.browser(page, rng=rng, url="s.hemu.example/search?q=电暖器", ntabs=11)
    chat = D.chat_app(rng, chat_name="大学室友", members=5, messages=[
        ("time", "09:32"), ("赵一鸣", "宿舍那台小太阳彻底坏了，哈哈"),
        ("孙悦", "我家买的暖山油汀，直播间 299 拿的，比网页上便宜不少"), ("赵一鸣", "小太阳我看别家才 89"),
        ("林晓", "我在看，油汀晚上开着睡觉安全点"), ("孙悦", "对，油汀不干，就是升温慢，提前半小时开")])
    note = D.notes_app(rng, title="给爸妈买的东西", body="给爸妈买的东西\n[ ] 取暖器（卧室用，要静音）\n[ ] 电热毯 1.5 米\n[x] 护膝两副\n[ ] 妈的保温杯\n\n预算一共 800 以内",
                       date="2026年11月24日 09:18")
    # no notification banner here: its title row shares the class name .nt with notes_app and comes out blank
    html = D.desktop([D.at(br, 24, 34, 1120, 930), D.at(chat, 1010, 40, 650, 590), D.at(note, 960, 650, 700, 320)],
                     now="2026-11-24 10:06", rng=rng, wallpaper=D.WALLS[0], title="桌面：电暖器购物")
    html = _clean(html)
    _unique("w037", html, "暖山", 5)  # two names + two shop names in the browser + one chat line
    return html, [
        Q("compare", "浏览器里那两款暖山电暖器，油汀比小太阳贵多少钱？", ["260元", "260", "¥260", "260块"],
          "浏览器商品列表：暖山油汀 ¥389、小太阳 ¥129，差 260；聊天里孙悦说直播间油汀 299、赵一鸣说别家小太阳 89，是干扰（用它们会得 210 或 300）。"),
    ]


def w038(browser, Q):
    rng = random.Random(3808)
    mail = {"from": "周佳宁", "from_addr": "zhou.jianing@shiguang.example", "to": "林晓 等 4 人", "subject": "南京西路店装修验收安排",
            "time": "2026年11月24日 09:41", "list_time": "09:41", "preview": "南京西路店装修已完工，验收定在12月3日下午2点",
            "body": "林晓你好：\n\n南京西路店的装修已经完工，验收定在 12月3日 下午 2:00，在店里二楼碰头，工程、设计、消防三方都会到场。\n\n"
                    "请带上施工图纸和两次的变更单，验收完当场签字，有问题的地方列整改清单，一周内整改完再复查。\n\n"
                    "门店 12月10日 试营业，时间比较紧，验收那天请尽量别安排别的事。\n\n周佳宁\n拾光餐饮管理 · 工程部\n电话 021-0000 6618"}
    ma = D.mail_app(rng, open_mail=mail, nmails=16)
    cal = D.calendar_app(rng, events=[
        {"day": 2, "start": "14:00", "end": "15:30", "title": "门店选址复盘", "place": "线上会议"},
        {"day": 3, "start": "10:00", "end": "11:00", "title": "菜单定价讨论", "place": "3楼 大会议室"}], hours=(8, 20), nfill=22,
        all_day=[(4, "供应商对账截止", "工作")])
    chat = D.chat_app(rng, chat_name="新店筹备群", members=9, messages=[
        ("time", "09:15"), ("王敏", "@林晓 明天下午的选址复盘改线上了，会议号 000 731 266"), ("林晓", "收到"),
        ("刘洋", "设计那边说灯具周五才能到"), ("王敏", "试营业物料清单我晚点发群里"), ("周佳宁", "验收时间我发邮件了，大家看下邮箱")])
    html = D.desktop([D.at(ma, 300, 40, 1100, 720), D.at(cal, 20, 470, 820, 500), D.at(chat, 1060, 380, 600, 590)],
                     now="2026-11-24 10:12", rng=rng, wallpaper=D.WALLS[1], title="桌面：装修验收邮件")
    html = _clean(html)
    _unique("w038", html, "会议号", 1)
    _unique("w038", html, "12月3日", 2)  # list preview + body
    return html, [
        Q("infer", "邮件里说的装修验收是星期几？", ["周四", "星期四", "礼拜四", "12月3日周四"],
          "邮件写 12月3日 下午 2:00，今天 11月24日周二，12月3日是周四；日历只显示本周（11/23–11/29），上面的会都不是验收。"),
        Q("none", "这次装修验收的线上会议号是多少？", ["页面上没有"],
          "验收在店里二楼现场开，邮件没有会议号；聊天里王敏发的 000 731 266 是『选址复盘』的，容易被拿来答。"),
    ]


def w039(browser, Q):
    rng = random.Random(3909)
    body = ("搬家要办的事\n新家：锦绣路那套，12月6日（周日）搬\n"
            "[x] 约搬家公司（12月6日早上 8 点，两车）\n[x] 买纸箱和胶带\n[ ] 宽带移机（12月1日前打客服电话）\n[ ] 退旧房押金，约房东验房\n"
            "[x] 改快递收货地址\n[ ] 燃气过户\n[ ] 物业办新门禁卡\n[x] 冰箱提前一天断电\n\n旧房钥匙 3 把，交房时一起给房东")
    note = D.notes_app(rng, title="搬家要办的事", body=body, date="2026年11月24日 08:57")
    chat = D.chat_app(rng, chat_name="合租小屋", members=3, messages=[
        ("time", "昨天 21:40"), ("陈思远", "物业说暖气费 12月1日前要交清，别忘了"), ("林晓", "好，我搬走前交"),
        ("time", "09:05"), ("陈思远", "我这边还剩三件事：退钥匙、清冰箱、卖二手书桌"), ("许诺", "书桌我要了！")])
    page = D.portal_page(rng, site="东方快讯", domain="dongfang.example", city="上海", weather=("阴", "9~14℃"))
    br = D.browser(page, rng=rng, url="news.dongfang.example/index.html", ntabs=10)
    html = D.desktop([D.at(note, 330, 44, 730, 560), D.at(chat, 1070, 44, 590, 640), D.at(br, 20, 34, 1000, 930)],
                     now="2026-11-24 10:20", rng=rng, wallpaper=D.WALLS[3], title="桌面：搬家清单")
    html = _clean(html)
    _unique("w039", html, "12月1日前", 2)  # the note line + the chat line
    return html, [
        Q("count", "备忘录『搬家要办的事』里还没打勾的有几项？", ["4项", "4", "四项", "4件", "4个"],
          "8 项里打勾 4 项、没打勾 4 项（宽带移机、退押金、燃气过户、门禁卡）；聊天里室友说『还剩三件事』，是干扰。"),
        Q("find", "备忘录里哪件事要在 12 月 1 日前办？", ["宽带移机", "宽带移机（12月1日前打客服电话）", "宽带移机，打客服电话"],
          "备忘录里写着『宽带移机（12月1日前打客服电话）』；聊天里也有一个 12月1日前（交暖气费），但那是群聊里说的。"),
    ]


def w040(browser, Q):
    rng = random.Random(4010)
    cols = ["门店", "城市", "店长", "11月销售额(万元)", "10月销售额(万元)", "环比", "客单价(元)", "会员新增"]
    stores = [("南京新街口店", "南京", "葛立新", 44.2, 47.5, 168, 312), ("杭州湖滨店", "杭州", "俞清和", 46.8, 42.1, 175, 356),
              ("上海静安店", "上海", "钱文静", 52.6, 50.9, 196, 401), ("苏州观前店", "苏州", "符晓燕", 31.5, 30.2, 152, 233),
              ("宁波天一店", "宁波", "滕志远", 27.9, 29.4, 149, 198), ("合肥淮河路店", "合肥", "宋嘉怡", 22.3, 21.7, 138, 176),
              ("无锡崇安店", "无锡", "何俊杰", 24.8, 23.9, 141, 182), ("上海五角场店", "上海", "唐书瑶", 38.4, 36.6, 181, 287),
              ("南京河西店", "南京", "曹景行", 29.1, 30.8, 155, 214), ("杭州滨江店", "杭州", "邓乐瑶", 33.7, 31.2, 162, 251),
              ("常州南大街店", "常州", "冯亦辰", 18.6, 19.9, 133, 141), ("绍兴城南店", "绍兴", "梁安然", 16.2, 15.4, 129, 120)]
    rows = [[n, c, m, f"{a:.1f}", f"{b:.1f}", f"{(a - b) / b * 100:+.1f}%", str(k), str(v)] for n, c, m, a, b, k, v in stores]
    sheet = D.spreadsheet(rng, name="11月门店业绩.xlsx", columns=cols, rows=rows, sheets=("门店汇总", "按城市", "品类", "图表"), selected=(1, 3))
    # one cell (D3) is selected: the status bar sums just that cell
    sheet["html"] = re.sub(r"求和=[\d,.]+ &nbsp; 计数=\d+", "求和=46.8 &nbsp; 计数=1", sheet["html"])
    assert "求和=46.8" in sheet["html"]
    chat = D.chat_app(rng, chat_name="华东区店长群", members=14, messages=[
        ("time", "昨天 18:20"), ("葛立新", "上个月新街口 47.5 万，又是第一，请大家喝奶茶😄"), ("钱文静", "静安不服"),
        ("time", "09:48"), ("王敏", "11月的表我发到共享盘了，周四复盘会前大家先看一下"), ("俞清和", "收到")])
    page = D.admin_table_page(rng, site="禾木优选 · 运营后台", title="订单列表", nrows=24)
    br = D.browser(page, rng=rng, url="admin.hemu.example/order/list", ntabs=9)
    html = D.desktop([D.at(sheet, 40, 60, 1000, 480), D.at(chat, 1060, 46, 600, 560), D.at(br, 300, 330, 1360, 640)],
                     now="2026-11-24 10:31", rng=rng, wallpaper=D.WALLS[2], title="桌面：门店业绩表",
                     notifications=[D.notification("知了", "华东区店长群", "俞清和：收到", time="2分钟前")])
    html = _clean(html)
    _unique("w040", html, "湖滨店", 1)
    return html, [
        Q("compare", "表格里杭州湖滨店和南京新街口店，11月销售额哪家高？", ["杭州湖滨店", "湖滨店", "杭州湖滨"],
          "表格 11月：湖滨 46.8 万、新街口 44.2 万，湖滨高；10月那列新街口 47.5 更高，聊天里店长说的『上个月 47.5 万第一』也是 10月的数。"),
    ]


def w041(browser, Q):
    rng = random.Random(4111)
    mu = D.music_player(rng, playlist="下班路上", now_playing={"title": "落日站台", "artist": "程沐阳", "album": "落日站台", "pos": "02:14", "dur": "04:38"},
                        tracks=[("落日站台", "程沐阳", "落日站台", "04:38")])
    page = D.forum_thread_page(rng, site="北辰户外论坛", board="装备讨论", title="冬季徒步鞋怎么选？看这一篇就够了",
                               body="入冬了，好多人问冬天徒步穿什么鞋。我把这几年穿过的六双鞋按保暖、防滑、防水、重量打了分，放在下面，供大家参考。\n\n"
                                    "结论先说：南方湿冷选防水高帮，北方干冷选加绒中帮，雪地一定要配雪套。")
    br = D.browser(page, rng=rng, url="bbs.beichen-outdoor.example/thread/577630", ntabs=12)
    fd = D.finder(rng, folder="下载", nfiles=20)
    html = D.desktop([D.at(mu, 560, 330, 880, 600), D.at(br, 24, 34, 1060, 820), D.at(fd, 1000, 60, 660, 420)],
                     now="2026-11-24 10:40", rng=rng, wallpaper=D.WALLS[0], title="桌面：听歌")
    html = _clean(html)
    _absent("w041", html, "发行")
    return html, [
        Q("none", "正在播放的这首歌是哪一年发行的？", ["页面上没有"],
          "播放器只显示歌名《落日站台》、歌手、专辑和进度 02:14/04:38，没有发行年份；歌单信息里的『2025-12-02 创建』、侧栏『2025 年度歌单』和下载文件夹里 2026 年的日期都不是发行年份，容易被拿来答。"),
    ]


def w042(browser, Q):
    rng = random.Random(4212)
    files = [("体检报告_林晓_2026.pdf", "2026年11月19日 16:20", "3.4 MB", "PDF 文稿"), ("体检预约单_复查.pdf", "今天 09:12", "96 KB", "PDF 文稿"),
             ("电子发票_行旅出行_1124.pdf", "今天 09:30", "182 KB", "PDF 文稿"), ("读书笔记.md", "2026年11月22日 10:52", "18 KB", "Markdown"),
             ("VID_20261122.mov", "2026年11月22日 15:07", "1.42 GB", "影片"), ("旅行攻略.docx", "2026年11月17日 08:43", "46 KB", "文稿"),
             ("会议录音_1121.m4a", "2026年11月21日 17:26", "38.6 MB", "音频"), ("logo_草稿.png", "2026年11月13日 10:51", "684 KB", "PNG 图像"),
             ("周报模板.docx", "2026年11月3日 14:31", "32 KB", "文稿"), ("壁纸", "2026年11月2日 15:13", "--", "文件夹"),
             ("年会节目单.docx", "2026年11月2日 17:00", "27 KB", "文稿"), ("租房合同.pdf", "2026年11月2日 19:35", "1.8 MB", "PDF 文稿"),
             ("简历_林晓.pdf", "2026年10月29日 22:24", "412 KB", "PDF 文稿"), ("季度汇报_终版.pptx", "2026年10月26日 12:53", "12.6 MB", "演示文稿"),
             ("报价单_v3.xlsx", "2026年10月22日 13:07", "64 KB", "表格"), ("发票", "2026年10月21日 12:50", "--", "文件夹"),
             ("合同扫描件.pdf", "2026年10月18日 13:01", "2.6 MB", "PDF 文稿"), ("备份", "2026年10月15日 19:56", "--", "文件夹"),
             ("视频素材", "2026年10月15日 10:24", "--", "文件夹"), ("项目资料.zip", "2026年10月15日 09:26", "86.3 MB", "ZIP 归档"),
             ("安装包.dmg", "2026年10月9日 21:18", "248.5 MB", "磁盘映像")]
    fd = D.finder(rng, folder="下载", files=files, selected="体检报告_林晓_2026.pdf", nfiles=len(files))
    chat = D.chat_app(rng, chat_name="妈妈", group=False, messages=[
        ("time", "昨天 20:05"), ("妈妈", "你的体检报告11月18日就出来了吧？结果怎么样"), ("林晓", "出来了，血脂有点高，医生让下个月复查"),
        ("妈妈", "少吃点外卖"), ("time", "09:10"), ("林晓", "复查约好了，12月8日上午"), ("妈妈", "好，到时候我陪你去")])
    term = D.terminal(rng, cwd="~/work/admin-web", ncmds=3)
    html = D.desktop([D.at(fd, 380, 120, 900, 560), D.at(chat, 1040, 420, 620, 540), D.at(term, 20, 560, 760, 400)],
                     now="2026-11-24 10:48", rng=rng, wallpaper=D.WALLS[1], title="桌面：下载文件夹")
    html = _clean(html)
    _unique("w042", html, "体检报告", 2)  # the file + the chat line
    return html, [
        Q("infer", "下载文件夹里的体检报告是几天前存下来的？", ["5天前", "5天", "五天前", "5"],
          "文件『体检报告_林晓_2026.pdf』修改日期 11月19日，今天 11月24日，5 天前；聊天里妈妈说的 11月18日（报告出来的日子）和『体检预约单』的今天都是干扰。"),
    ]


PAGES = [w031, w032, w033, w034, w035, w036, w037, w038, w039, w040, w041, w042]


def pages(browser, Q):
    out = []
    for fn in PAGES:
        html, qs = fn(browser, Q)
        out.append((fn.__name__, html, qs))
    return out
