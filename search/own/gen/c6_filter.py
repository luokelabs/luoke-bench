"""Set `filter`: questions with a time ("上个月", "去年", "前天") or a kind ("PDF 里", "截图", "录音"), where the same
thing exists at other times or as other kinds. Each question carries what a caller should pass to luoke-search:
`kinds` (ItemKind names: doc pdf screenshot image video audio), `since` / `until` (dates, Asia/Shanghai, both ends
included) and `now` (the day the question is asked: 2026-11-10, a Tuesday). luoke-search has these filters (the agent
tool search_query and `luoke-search search --kind --since --until`), but `luoke-search eval` doesn't pass them: a
runner has to. Questions that only filter (no topic) expect every file of the corpus that fits; the set lists them.
The files' times are their modification times (set by make_corpus.py), or for camera photos the EXIF time, the same
day."""
import datetime as dt

from . import screens as S
from .c2_screens import at
from .c5_same import shot
from .render import NOW, when

REC = "Documents/录音/"
NOW_DAY = NOW.date().isoformat()


def build(c):
    # returns, in four kinds
    c.pdf_text("Downloads/服务条款_v3.pdf", [
        ["# 售后服务条款", "## 七天无理由退货", "自签收次日起七天内，商品完好、不影响二次销售的，可申请无理由退货。",
         "定制商品、已拆封的贴身衣物和食品不适用。", "退货运费由买家承担；商品有质量问题的，运费由商家承担。"],
        ["## 换货", "签收后十五天内出现质量问题，可申请换货。", "## 退款", "商家收到退回的商品后两个工作日内原路退款。"],
    ], when("2026-04-20 10:00"))
    c.docx("Documents/工作/客服话术.docx", """
用户要求退货时：
1. 先道歉，确认订单号和退货原因。
2. 会员模板购买后 24 小时内没有下载过的，可以直接全额退。
3. 已下载的模板不支持退款，可以补偿一张 10 元优惠券。
4. 情绪激动的用户，转给值班主管。""", when("2026-05-12 15:30"))
    shot(c, "2026-04-24 21:03:15", S.web("mall.example/aftersale", "退货申请已提交", [
        ("kv", [("商品", "儿童雨靴 黄色 28 码"), ("原因", "尺码偏小"), ("退款金额", "89.00 元"),
                ("寄回地址", "浙江省杭州市余杭区仓前街道 星辰仓库 3 号门"), ("寄回期限", "4 月 30 日前")])], brand="售后", accent=(225, 40, 40)))
    c.audio(REC + "新录音 25.m4a", [(None, "Tingting", "小满的雨靴偏小，要退掉，周五前记得寄出去，退了之后买大一码的。")],
            when("2026-04-23 20:30"))

    # check-ups
    c.pdf_text("Downloads/预约单_1108.pdf", [
        ["# 体检预约确认", "受检人：周敏", "套餐：女性全面体检 B 套餐", "时间：2026 年 11 月 20 日 8:00", "地点：康宁体检中心（文三路）",
         "注意：前一天晚上八点后禁食，当天早上空腹，可少量喝水。"]], when("2026-11-08 21:10"))
    c.audio(REC + "新录音 26.m4a", [(None, "Flo", "明天去抽血体检，今晚八点以后别吃东西了，早上空腹，记得带身份证。")],
            when("2026-05-15 21:00"))

    # credit card statements
    for month, t, due, extra in [
        (6, "2026-06-06 10:00", "6,218.40", "5 月 21 日 母婴用品店 1,260.00"),
        (7, "2026-07-06 10:00", "9,875.10", "6 月 21 日 出行平台 机票 3,264.00"),
        (8, "2026-08-06 10:00", "4,502.75", "7 月 26 日 浙能石油加油站 300.00"),
        (9, "2026-09-06 10:00", "7,130.20", "8 月 30 日 松间瑜伽 1,280.00"),
        (10, "2026-10-06 10:00", "8,644.90", "9 月 25 日 购物平台 空气净化器 1,699.00")]:
        c.pdf_text(f"Documents/账单/海川_2026{month:02d}.pdf", [
            ["# 海川银行信用卡 对账单", f"账单日：2026 年 {month} 月 5 日", f"本期应还：{due} 元",
             f"最后还款日：2026 年 {month} 月 25 日", "## 交易明细（节选）", extra]], when(t), font_name="hei")

    # meeting notes, two about pricing
    c.docx("Documents/工作/会议/纪要_0915.docx", "议题：模板会员定价\n结论：先按月付 12 元试，学生半价。\n待办：何佳做价格测试方案。",
           when("2026-09-15 17:00"))
    c.docx("Documents/工作/会议/纪要_1020.docx", "议题：模板会员定价（第二次）\n结论：月付转化太低，改主推年付 98 元，月付保留 15 元。\n待办：月底上线年付。",
           when("2026-10-20 17:30"))
    c.docx("Documents/工作/会议/纪要_1103.docx", "议题：明年招聘和年会\n结论：前端招两人，测试一人；年会定在一月十六日。", when("2026-11-03 18:00"))

    # balcony plants, June and October
    c.jpg("Pictures/2026/IMG_1904.jpg", S.photo("plants", 1904), when("2026-06-08 08:30"))
    c.jpg("Pictures/2026/IMG_2580.jpg", S.photo("plants", 2580), when("2026-10-17 09:10"))

    # a summer photo (the Dali trip)
    c.jpg("Pictures/2026/IMG_2350.jpg", S.photo("lake", 2350), when("2026-07-20 16:40"))

    # grocery memos
    c.audio(REC + "新录音 27.m4a", [(None, "Sandy", "买菜：牛腩两斤，番茄五个，土豆三个，再买一盒鸡蛋。")], when("2026-10-18 17:20"))
    c.audio(REC + "新录音 29.m4a", [(None, "Sandy", "买菜：一条鲈鱼，一块嫩豆腐，一把青菜，还有生姜。")], when("2026-11-01 17:30"))
    c.audio(REC + "新录音 30.m4a", [(None, "Sandy", "买菜：排骨两斤，铁棍山药一根，玉米两根，再买点香菜。")], when("2026-11-08 18:10"))
    c.audio(REC + "新录音 1.m4a", [(None, "Eddy", "年终总结要写三件事：同步重写、协作上线、带新人。还要想想明年的目标。")],
            when("2025-12-20 22:30"))

    # today's screenshot
    shot(c, "2026-11-10 08:47:21", S.web("weather.example/hangzhou", "杭州 今天", [
        ("big", "小雨 12–17℃"), ("kv", [("空气质量", "良 62"), ("明天", "阴转多云 10–16℃"), ("周四", "降温 6–12℃")])],
        brand="天气", accent=(70, 130, 200)))


def pick(kinds=None, since=None, until=None, ext=None):
    """Every file of the corpus of these kinds in these days (both ends included)."""
    lo = dt.date.fromisoformat(since) if since else dt.date.min
    hi = dt.date.fromisoformat(until) if until else dt.date.max

    def chosen(files):
        out = []
        for rel, info in files.items():
            day = dt.datetime.fromisoformat(info["time"]).date()
            if kinds and info["kind"] not in kinds or not lo <= day <= hi:
                continue
            if ext and not rel.lower().endswith(ext):
                continue
            out.append(rel)
        return out
    return chosen


def F(kinds=None, since=None, until=None, **more):
    d = {"now": NOW_DAY, "tags": ["filter"] + more.pop("tags", [])}
    if kinds:
        d["kinds"] = kinds
    if since:
        d["since"] = since
    if until:
        d["until"] = until
    d.update(more)
    return d


ERR_OCT = [at("2026-10-09 17:20:05"), at("2026-10-16 11:02:51"), at("2026-10-26 14:33:12")]
ERR_SEP = [at("2026-09-07 21:58:10"), at("2026-09-30 15:31:22")]
ERR_SUMMER = [at("2026-06-03 10:27:48"), at("2026-07-14 23:18:40"), at("2026-08-05 09:58:17")]
W = "Documents/工作/周报/周报_第{}周.docx"

Q = [
    ("PDF 里讲退货的", ["Downloads/服务条款_v3.pdf@1-2"], "filter-kind", F(["pdf"])),
    ("讲退货的截图", [at("2026-04-24 21:03:15")], "filter-kind", F(["screenshot"])),
    ("说要退雨靴的那段录音", [REC + "新录音 25.m4a"], "filter-kind", F(["audio"])),
    ("Word 里写的退货处理流程", ["Documents/工作/客服话术.docx"], "filter-kind", F(["doc"])),
    ("体检的录音", [REC + "新录音 26.m4a"], "filter-kind", F(["audio"])),
    ("今年的体检 PDF", ["Documents/家庭/体检报告_2026.pdf", "Documents/家庭/体检报告_周敏_2026.pdf", "Downloads/预约单_1108.pdf"],
     "filter-time", F(["pdf"], "2026-01-01", NOW_DAY, name_ok=["体检"])),
    ("最近三天下载的 PDF", pick(["pdf"], "2026-11-07", NOW_DAY), "filter-only", F(["pdf"], "2026-11-07", NOW_DAY)),
    ("上个月的信用卡账单", ["Documents/账单/海川_202610.pdf"], "filter-time", F(["pdf"], "2026-10-01", "2026-10-31")),
    ("八月份的信用卡账单", ["Documents/账单/海川_202608.pdf"], "filter-time", F(["pdf"], "2026-08-01", "2026-08-31")),
    ("六月收到的信用卡账单", ["Documents/账单/海川_202606.pdf"], "filter-time", F(["pdf"], "2026-06-01", "2026-06-30")),
    ("八月账单里在加油站刷了多少", ["Documents/账单/海川_202608.pdf"], "filter-time", F(None, "2026-08-01", "2026-08-31")),
    ("上个月讨论定价的会议纪要", ["Documents/工作/会议/纪要_1020.docx"], "filter-time",
     F(["doc"], "2026-10-01", "2026-10-31", name_ok=["纪要"])),
    ("九月那次讨论定价的纪要", ["Documents/工作/会议/纪要_0915.docx"], "filter-time",
     F(["doc"], "2026-09-01", "2026-09-30", name_ok=["纪要"])),
    ("这个月的会议纪要", ["Documents/工作/会议/纪要_1103.docx", "Desktop/临时/会议记录 1105.txt"], "filter-time",
     F(["doc"], "2026-11-01", NOW_DAY, name_ok=["纪要", "会议"])),
    ("上个月的报错截图", ERR_OCT, "filter-time", F(["screenshot"], "2026-10-01", "2026-10-31")),
    ("九月份的报错截图", ERR_SEP, "filter-time", F(["screenshot"], "2026-09-01", "2026-09-30")),
    ("今年夏天的报错截图", ERR_SUMMER, "filter-time", F(["screenshot"], "2026-06-01", "2026-08-31")),
    ("上个月拍的阳台花草", ["Pictures/2026/IMG_2580.jpg"], "filter-time", F(["image"], "2026-10-01", "2026-10-31")),
    ("六月拍的阳台盆栽", ["Pictures/2026/IMG_1904.jpg"], "filter-time", F(["image"], "2026-06-01", "2026-06-30")),
    ("前天录的买菜清单", [REC + "新录音 30.m4a"], "filter-time", F(["audio"], "2026-11-08", "2026-11-08")),
    ("十月录的买菜清单", [REC + "新录音 27.m4a"], "filter-time", F(["audio"], "2026-10-01", "2026-10-31")),
    ("这个月初录的买菜清单", [REC + "新录音 29.m4a"], "filter-time", F(["audio"], "2026-11-01", "2026-11-05")),
    ("最近一周的截图", pick(["screenshot"], "2026-11-03", NOW_DAY), "filter-only", F(["screenshot"], "2026-11-03", NOW_DAY)),
    ("上周的截图", pick(["screenshot"], "2026-11-02", "2026-11-08"), "filter-only", F(["screenshot"], "2026-11-02", "2026-11-08")),
    ("昨天的截图", pick(["screenshot"], "2026-11-09", "2026-11-09"), "filter-only", F(["screenshot"], "2026-11-09", "2026-11-09")),
    ("今天的截图", pick(["screenshot"], NOW_DAY, NOW_DAY), "filter-only", F(["screenshot"], NOW_DAY, NOW_DAY)),
    ("去年的截图", pick(["screenshot"], "2025-01-01", "2025-12-31"), "filter-only", F(["screenshot"], "2025-01-01", "2025-12-31")),
    ("国庆假期的截图", pick(["screenshot"], "2026-10-01", "2026-10-07"), "filter-only", F(["screenshot"], "2026-10-01", "2026-10-07")),
    ("七月的截图", pick(["screenshot"], "2026-07-01", "2026-07-31"), "filter-only", F(["screenshot"], "2026-07-01", "2026-07-31")),
    ("今年春天的截图", pick(["screenshot"], "2026-03-01", "2026-05-31"), "filter-only", F(["screenshot"], "2026-03-01", "2026-05-31")),
    ("去年的 PDF", pick(["pdf"], "2025-01-01", "2025-12-31"), "filter-only", F(["pdf"], "2025-01-01", "2025-12-31")),
    ("2021 年的 PDF", pick(["pdf"], "2021-01-01", "2021-12-31"), "filter-only", F(["pdf"], "2021-01-01", "2021-12-31")),
    ("国庆拍的视频", pick(["video"], "2026-10-01", "2026-10-07"), "filter-only", F(["video"], "2026-10-01", "2026-10-07")),
    ("上个月的视频", pick(["video"], "2026-10-01", "2026-10-31"), "filter-only", F(["video"], "2026-10-01", "2026-10-31")),
    ("上个月改的预算表", ["Documents/工作/Q4预算表_草稿.xlsx"], "filter-time",
     F(["doc"], "2026-10-01", "2026-10-31", name_ok=["预算", "算表"])),
    ("去年九月的装修报价", ["Documents/装修/装修报价_枫林装饰_最终版.xlsx", "Documents/装修/装修报价_枫林装饰_最终版2.xlsx"], "filter-time",
     F(["doc"], "2025-09-01", "2025-09-30", name_ok=["装修", "报价", "修报"])),
    ("九月改的需求文档", ["Documents/工作/PRD_笔记同步_v0.4.docx"], "filter-time", F(["doc"], "2026-09-01", "2026-09-30")),
    ("今年改过的简历", ["Documents/个人/简历_陈一鸣_2026.docx", "Documents/个人/Resume_ChenYiming_EN.pdf"], "filter-time",
     F(None, "2026-01-01", NOW_DAY, name_ok=["简历"])),
    ("上个月的周报", [W.format(41), W.format(42), W.format(43), W.format(44)], "filter-time",
     F(["doc"], "2026-10-01", "2026-10-31", name_ok=["周报"])),
    ("九月的周报", [W.format(38), W.format(39), W.format(40)], "filter-time",
     F(["doc"], "2026-09-01", "2026-09-30", name_ok=["周报"])),
    ("上周的文档", pick(["doc"], "2026-11-02", "2026-11-08"), "filter-only", F(["doc"], "2026-11-02", "2026-11-08")),
    ("上个月的录音", pick(["audio"], "2026-10-01", "2026-10-31"), "filter-only", F(["audio"], "2026-10-01", "2026-10-31")),
    ("暑假拍的照片", pick(["image"], "2026-07-01", "2026-08-31"), "filter-only", F(["image"], "2026-07-01", "2026-08-31")),
    ("九月拍的照片", pick(["image"], "2026-09-01", "2026-09-30"), "filter-only", F(["image"], "2026-09-01", "2026-09-30")),
    ("上个月做的 PPT", pick(["doc"], "2026-10-01", "2026-10-31", ext=".pptx"), "filter-only",
     F(["doc"], "2026-10-01", "2026-10-31")),
    ("九月份的表格", pick(["doc"], "2026-09-01", "2026-09-30", ext=".xlsx"), "filter-only", F(["doc"], "2026-09-01", "2026-09-30")),
    ("去年的录音", pick(["audio"], "2025-01-01", "2025-12-31"), "filter-only", F(["audio"], "2025-01-01", "2025-12-31")),
    ("今年三月下载的说明书", ["Downloads/RX30_用户手册.pdf"], "filter-time", F(["pdf"], "2026-03-01", "2026-03-31")),
    ("去年冬天的说明书", ["Downloads/DSZF-60L.pdf"], "filter-time", F(["pdf"], "2025-11-01", "2026-02-28")),
    ("去年买冰箱的保修卡", ["Downloads/扫描全能王 2025-11-05 10.11.pdf"], "filter-time", F(["pdf"], "2025-01-01", "2025-12-31")),
    ("今年录的讲漏水的录音", [REC + "新录音 20.m4a"], "filter-time", F(["audio"], "2026-01-01", NOW_DAY)),
    ("上个月拍的猫", ["Pictures/2026/IMG_2520.jpg"], "filter-time", F(["image"], "2026-10-01", "2026-10-31")),
    ("上个月的发票", ["Downloads/发票(1).pdf", "Downloads/发票(3).pdf", "Downloads/dzfp_26332000000184417720.pdf"], "filter-time",
     F(["pdf"], "2026-10-01", "2026-10-31", name_ok=["发票"])),
    ("九月份的发票", ["Downloads/发票(2).pdf", "Downloads/电子发票_202609.pdf", "Downloads/dzfp_26332000000190025518.pdf"], "filter-time",
     F(["pdf"], "2026-09-01", "2026-09-30", name_ok=["发票"])),
    # nothing of that kind in that time
    ("2023 年的截图", [], "none-filter", F(["screenshot"], "2023-01-01", "2023-12-31", empty=True)),
    ("前天拍的照片", [], "none-filter", F(["image"], "2026-11-08", "2026-11-08", empty=True)),
    ("今年四月的视频", [], "none-filter", F(["video"], "2026-04-01", "2026-04-30", empty=True)),
    ("去年的视频", [], "none-filter", F(["video"], "2025-01-01", "2025-12-31", empty=True)),
    ("2024 年的录音", [], "none-filter", F(["audio"], "2024-01-01", "2024-12-31", empty=True)),
    ("前天的截图", [], "none-filter", F(["screenshot"], "2026-11-08", "2026-11-08", empty=True)),
]
