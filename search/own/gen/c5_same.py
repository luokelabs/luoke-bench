"""Set `same-topic`: nine things that happened, each with several files of different kinds (a document, a
screenshot, a camera photo, a voice memo, sometimes a film). The question asks for one of them, sometimes by its kind
("照片", "录音", "截图"), sometimes only by what is in it. Camera photos (IMG_….jpg) are drawn and not read with OCR,
so only their look can answer; voice memos are `say` voices."""
import datetime as dt

from . import screens as S
from .c2_screens import at
from .render import TZ, when

PIC = "Pictures/2026/"
REC = "Documents/录音/"


def shot(c, t, img):
    tt = dt.datetime.strptime(t, "%Y-%m-%d %H:%M:%S").replace(tzinfo=TZ)
    path = at(t)
    c.png(path, img, tt, "screenshot")
    return path


def build(c):
    # 1 moving house (January 2026)
    c.text("Documents/家庭/新家 todo.md", """
# 1 月 10 日
- 书 12 箱，衣服 8 箱，厨房 5 箱，贴好标签写房间
- 宽带移机要提前 7 天在营业厅办，新地址装机约在 1 月 11 日
- 冰箱提前一晚断电化霜
- 改快递和银行的收货地址""", when("2026-01-02 22:00"))
    shot(c, "2026-01-03 14:22:31", S.web("move.example/quote", "搬家报价单", [
        ("kv", [("服务", "好运搬家 4.2 米厢式货车"), ("日期", "1 月 10 日 上午"), ("起步价", "680 元（含 3 名师傅）"),
                ("楼层费", "两边都有电梯，免收"), ("大件拆装", "床和衣柜 120 元")])], brand="搬家", accent=(250, 150, 30)))
    c.audio(REC + "新录音 7.m4a", [(None, "Tingting", "提醒一下，搬家那天师傅早上八点到楼下，先搬卧室的东西，钢琴单独找专业的人来搬，别让搬家公司碰。")],
            when("2026-01-09 21:40"))
    c.jpg(PIC + "IMG_2101.jpg", S.photo("boxes", 2101), when("2026-01-10 15:12"))

    # 2 Xiaoman's 7th birthday (March 2026)
    c.docx("Documents/孩子/三月八号.docx", """
小满七岁，在家里办。
邀请六个小朋友：乐乐、一诺、豆豆、小米、果果、安安。
下午三点开始，五点结束。
游戏：寻宝，最后的宝藏是一盒拼图。
回礼：每人一本贴纸书。""", when("2026-03-01 21:30"))
    shot(c, "2026-03-05 20:11:46", S.web("cake.example/order/7731", "订单详情", [
        ("kv", [("商品", "8 寸 草莓奶油"), ("配送时间", "3 月 8 日 14:30–15:00"), ("祝福语", "小满 7 岁快乐"), ("实付", "268 元")])],
        brand="甜点", accent=(240, 110, 150)))
    c.audio(REC + "新录音 9.m4a", [(None, "Shelley", "寻宝游戏的线索：第一张藏在鞋柜里，第二张在阳台的花盆下面，第三张在钢琴凳里，宝藏放在主卧的衣柜顶上。")],
            when("2026-03-07 22:05"))
    cake = S.photo("cake", 2203)
    c.jpg(PIC + "IMG_2203.jpg", cake, when("2026-03-08 15:40"))
    c.video(PIC + "IMG_2204.mov", [(None, cake, "小满，许个愿吧。一、二、三，吹蜡烛！生日快乐！", "Grandma", 4)],
            when("2026-03-08 15:41"))

    # 3 the car scratched in a car park (September 2026)
    c.text("Documents/家庭/0912.txt", """
9 月 12 日晚上在湖滨银泰地下车库，左后门被刮了一道，长约四十厘米，没找到是谁。
停车场监控要找物业调，需要报警回执。
4S 店说钣金加喷漆，整个左后门重新喷。
决定走自己的车损险，不影响明年保费太多。""", when("2026-09-12 23:00"))
    shot(c, "2026-09-14 11:08:03", S.web("4s.example/quote", "维修报价", [
        ("table", [["项目", "工时", "金额"], ["左后门钣金", "2", "450"], ["左后门喷漆", "3", "900"]]), ("big", "合计 1,350 元"),
        ("note", "预计交车：9 月 17 日")], brand="售后", accent=(60, 60, 60)))
    c.jpg(PIC + "IMG_2412.jpg", S.photo("car_scratch", 2412), when("2026-09-12 21:52"))
    c.audio(REC + "新录音 11.m4a", [(None, "Eddy", "刚给保险公司打了电话，客服说要准备行驶证、驾驶证、车损照片和报警回执，定损员明天上午到四S店。")],
            when("2026-09-13 10:20"))

    # 4 the cat 橘子
    c.text("Documents/家庭/橘子.md", """
# 橘子（橘猫，三岁，公）
- 体内驱虫：每三个月一次，上次 8 月 20 日
- 体外驱虫：每个月一次，滴在后颈
- 体重：5.2 公斤，医生说要控制
- 猫粮：成猫粮，每天 60 克，分两顿""", when("2026-08-21 20:00"))
    shot(c, "2026-10-30 09:31:57", S.web("pet.example/booking", "预约成功", [
        ("kv", [("宠物", "橘子"), ("项目", "猫三联 加强针"), ("时间", "11 月 16 日 10:00"), ("医院", "毛毛宠物医院 文一路店"), ("费用", "120 元")])],
        brand="宠物医院", accent=(250, 140, 60)))
    c.jpg(PIC + "IMG_2520.jpg", S.photo("cat", 2520), when("2026-10-02 16:05"))
    c.audio(REC + "新录音 14.m4a", [(None, "Flo", "橘子这几天不太吃东西，医生说可能是换粮太快了，新旧猫粮要混着喂，七天慢慢过渡，先别给零食。")],
            when("2026-10-06 19:45"))

    # 5 camping at National Day
    c.text("Documents/旅行/安吉.md", """
# 露营装备
- 帐篷、地垫、睡袋三个（小满的是儿童款）
- 卡式炉、气罐两罐、锅具
- 头灯、营地灯、充电宝
- 驱蚊液，长袖长裤
营地不让生明火，只能用炉子。""", when("2026-09-28 22:30"))
    shot(c, "2026-09-20 12:40:18", S.web("camp.example/order", "预订成功", [
        ("kv", [("营地", "溪谷营地（安吉）"), ("日期", "10 月 3 日 – 10 月 4 日"), ("营位", "A12 草地帐篷位"), ("费用", "280 元"),
                ("入营", "14:00 后")])], brand="露营", accent=(50, 140, 80)))
    tent = S.photo("tent", 2610)
    c.jpg(PIC + "IMG_2610.jpg", tent, when("2026-10-03 18:22"))
    c.audio(REC + "新录音 16.m4a", [(None, "Reed", "营地老板说晚上十点以后要安静，热水在服务中心，早上六点半溪边能看到白鹭。")],
            when("2026-10-03 15:10"))
    c.video(PIC + "IMG_2611.mov", [(None, tent, "天快黑了，帐篷搭好了，小满在溪边捡石头，今晚能看到很多星星。", "Tingting", 4)],
            when("2026-10-03 18:30"))

    # 6 a half marathon (November 1)
    c.docx("Documents/个人/备赛.docx", """
目标：钱塘江半程马拉松，11 月 1 日，目标两小时零五分以内。
最后三周减量：每周跑量从 45 公里减到 35、25、15 公里。
赛前一天：吃碳水，不喝酒，九点前睡。
比赛中：每五公里喝一次水，十公里吃一个能量胶。""", when("2026-10-10 21:00"))
    shot(c, "2026-11-01 13:05:44", S.web("race.example/result", "成绩查询", [
        ("kv", [("赛事", "钱塘江半程马拉松"), ("姓名", "陈一鸣"), ("号码布", "B3378"), ("净成绩", "2:03:51"), ("枪声成绩", "2:06:20"),
                ("名次", "男子组 3215 名")])], brand="赛事", accent=(220, 60, 40)))
    c.jpg(PIC + "IMG_2701.jpg", S.photo("medal", 2701), when("2026-11-01 11:40"))
    c.audio(REC + "新录音 18.m4a", [(None, "Rocko", "跑完了。第十五公里左右小腿抽筋，停下来拉伸了两分钟，后面不敢跑快。下次赛前要多补盐。")],
            when("2026-11-01 12:10"))

    # 7 a leak from upstairs
    c.text("Documents/家庭/1602.txt", """
楼上 1602 卫生间渗水，我家卫生间吊顶和走廊墙面发霉。
物业维修工上门看过，确认是楼上的问题。
1602 业主同意：自己重做防水，赔我们刷墙的费用 800 元。
要等楼上闭水试验 48 小时没问题再刷墙。""", when("2026-06-25 21:00"))
    shot(c, "2026-06-24 20:16:32", S.chat("微信", "1602 业主 赵先生", [
        ("time", "6月24日 20:10"),
        ("1602 业主 赵先生", "实在不好意思，我们周六找人来重新做防水，你家的损失我们来赔"),
        ("我", "好的，那周六上午我在家，师傅弄完我上去看一下")]))
    c.jpg(PIC + "IMG_2303.jpg", S.photo("leak", 2303), when("2026-06-22 08:15"))
    c.audio(REC + "新录音 20.m4a", [(None, "Grandpa", "物业师傅看了，说是楼上地漏的接口没封好，水顺着管子渗下来，楼上不修好，咱家刷墙也没用。")],
            when("2026-06-23 18:30"))

    # 8 New Year's Eve dinner (February 2026)
    c.docx("Documents/家庭/除夕.docx", """
今年在家吃，十个人。
冷菜：白斩鸡、糖醋小排、凉拌海蜇
热菜：红烧黄鱼、油焖大虾、东坡肉、清炒荷兰豆、蒜蓉粉丝扇贝
主食：八宝饭、荠菜春卷
汤：腌笃鲜""", when("2026-02-08 21:00"))
    shot(c, "2026-02-12 19:50:05", S.web("fresh.example/order/90213", "订单已签收", [
        ("table", [["商品", "数量", "金额"], ["大黄鱼 一条 1.2 斤", "1", "168"], ["鲜扇贝", "12 只", "96"], ["春笋", "2 斤", "39"],
                   ["咸肉", "1 斤", "58"]]), ("big", "实付 361 元")], brand="生鲜", accent=(30, 170, 110)))
    c.jpg(PIC + "IMG_2014.jpg", S.photo("dinner", 2014), when("2026-02-16 18:45"))
    c.audio(REC + "新录音 2.m4a", [(None, "Grandma", "八宝饭要提前泡糯米一晚上，蒸四十分钟，出锅前淋一勺猪油，豆沙放中间。")],
            when("2026-02-10 20:00"))

    # 9 a new phone
    c.text("Documents/个人/换手机.md", """
| | 星耀 X5 | 澄光 12 |
| 价格 | 4299 | 3999 |
| 电池 | 5600mAh | 5000mAh |
| 长焦 | 3 倍 | 没有 |
结论：买星耀 X5，雾蓝色，256G。""", when("2026-09-15 23:00"))
    shot(c, "2026-09-16 00:12:40", S.web("mall.example/order/7718200", "下单成功", [
        ("kv", [("商品", "星耀 X5 雾蓝 12GB+256GB"), ("实付", "4,299 元"), ("赠品", "原装保护壳"), ("预计送达", "9 月 18 日")])],
        brand="购物", accent=(225, 40, 40)))
    c.jpg(PIC + "IMG_2455.jpg", S.photo("phone", 2455), when("2026-09-18 19:30"))
    c.audio(REC + "新录音 22.m4a", [(None, "Sandy", "换机的时候，先在旧手机上把聊天记录备份到电脑，再用换机助手扫码传照片，大概要一个半小时。")],
            when("2026-09-18 20:05"))


Q = [
    ("搬家公司报价的截图", [at("2026-01-03 14:22:31")], "same-shot"),
    ("录音里说搬家师傅几点到", [REC + "新录音 7.m4a"], "same-audio"),
    ("宽带移机要提前几天办", ["Documents/家庭/新家 todo.md"], "same-doc"),
    ("客厅里堆满纸箱的照片", [PIC + "IMG_2101.jpg"], "same-img"),
    ("钢琴要单独找人搬", [REC + "新录音 7.m4a"], "same-audio"),
    ("生日蛋糕的订单截图", [at("2026-03-05 20:11:46")], "same-shot"),
    ("寻宝游戏的线索藏在哪", [REC + "新录音 9.m4a"], "same-audio"),
    ("生日会请了哪几个小朋友", ["Documents/孩子/三月八号.docx"], "same-doc"),
    ("插着蜡烛的蛋糕照片", [PIC + "IMG_2203.jpg", PIC + "IMG_2204.mov"], "same-img"),
    ("吹蜡烛的视频", [PIC + "IMG_2204.mov"], "same-video"),
    ("车门被刮花的照片", [PIC + "IMG_2412.jpg"], "same-img"),
    ("修车报价的截图", [at("2026-09-14 11:08:03")], "same-shot"),
    ("车是在哪个停车场被刮的", ["Documents/家庭/0912.txt"], "same-doc"),
    ("录音里保险公司说要准备什么", [REC + "新录音 11.m4a"], "same-audio"),
    ("左后门钣金喷漆一共多少钱", [at("2026-09-14 11:08:03"), "Documents/家庭/0912.txt"], "same-both"),
    ("猫多久驱一次虫", ["Documents/家庭/橘子.md"], "same-doc"),
    ("猫打疫苗加强针的预约截图", [at("2026-10-30 09:31:57")], "same-shot"),
    ("橘猫趴着的照片", [PIC + "IMG_2520.jpg"], "same-img"),
    ("录音里医生说换粮要过渡几天", [REC + "新录音 14.m4a"], "same-audio"),
    ("猫每天喂多少克粮", ["Documents/家庭/橘子.md"], "same-doc"),
    ("露营要带的装备", ["Documents/旅行/安吉.md"], "same-doc"),
    ("营地预订成功的截图", [at("2026-09-20 12:40:18")], "same-shot"),
    ("湖边帐篷的照片", [PIC + "IMG_2610.jpg", PIC + "IMG_2611.mov"], "same-img"),
    ("营地老板说几点以后要安静", [REC + "新录音 16.m4a"], "same-audio"),
    ("小满在溪边捡石头的视频", [PIC + "IMG_2611.mov"], "same-video"),
    ("半马最后三周怎么减量", ["Documents/个人/备赛.docx"], "same-doc"),
    ("半马成绩的截图", [at("2026-11-01 13:05:44")], "same-shot"),
    ("完赛奖牌的照片", [PIC + "IMG_2701.jpg"], "same-img"),
    ("跑完说小腿抽筋的录音", [REC + "新录音 18.m4a"], "same-audio"),
    ("比赛的号码布是多少", [at("2026-11-01 13:05:44")], "same-shot"),
    ("楼上赔了多少刷墙的钱", ["Documents/家庭/1602.txt"], "same-doc"),
    ("楼上业主说周六重做防水的聊天", [at("2026-06-24 20:16:32")], "same-shot"),
    ("天花板渗水发霉的照片", [PIC + "IMG_2303.jpg"], "same-img"),
    ("物业师傅说漏水原因的录音", [REC + "新录音 20.m4a"], "same-audio"),
    ("闭水试验要做多久", ["Documents/家庭/1602.txt"], "same-doc"),
    ("年夜饭打算做哪些菜", ["Documents/家庭/除夕.docx"], "same-doc"),
    ("买黄鱼和扇贝的订单截图", [at("2026-02-12 19:50:05")], "same-shot"),
    ("年夜饭一桌菜的照片", [PIC + "IMG_2014.jpg"], "same-img"),
    ("八宝饭要蒸多久", [REC + "新录音 2.m4a"], "same-audio"),
    ("年夜饭有哪道汤", ["Documents/家庭/除夕.docx"], "same-doc"),
    ("星耀和澄光哪个电池大", ["Documents/个人/换手机.md"], "same-doc"),
    ("新手机的下单截图", [at("2026-09-16 00:12:40")], "same-shot"),
    ("手机开箱的照片", [PIC + "IMG_2455.jpg"], "same-img"),
    ("录音里说换机要怎么传聊天记录", [REC + "新录音 22.m4a"], "same-audio"),
    ("新手机送了什么赠品", [at("2026-09-16 00:12:40")], "same-shot"),
    # no answer here
    ("搬家公司开的发票", [], "none-near"),
    ("车被刮的监控视频", [], "none-near"),
    ("半马的完赛证书", [], "none-near"),
    ("橘子绝育手术的录音", [], "none-near"),
    ("年夜饭在饭店订包厢的截图", [], "none-near"),
]
