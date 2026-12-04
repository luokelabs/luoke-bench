"""The rename questions (make_sets.py): one file, should it get a new name and which.

Three levels. 1: one clue, nothing in the way. 2: one thing to notice (the neighbours' way of naming, a name that must
stay, a number that must not go into the name, a name that is taken). 3: several at once, or something that points the
wrong way (more than one date in the content, an ugly name that something else depends on, a name that is almost right).
Stdlib only.
"""
from __future__ import annotations

import datetime
import os
import random

TODAY = datetime.date(2026, 4, 20)

PEOPLE = ["林知夏", "周予安", "沈一苇", "陈可为", "顾南乔", "许闻溪", "江述白", "叶清和"]
FIRMS = [("青禾物业", "青禾"), ("北岸科技", "北岸"), ("云栖咖啡", "云栖"), ("松果书店", "松果"), ("远帆旅行社", "远帆"), ("澄心诊所", "澄心"),
         ("栖木家居", "栖木"), ("拾光影像", "拾光")]
FIRMS_EN = ["Northwind Hosting", "Bluefern Labs", "Kestrel Analytics", "Marlow Studio", "Tidewater Cloud"]
PROJECTS = ["星图", "青鸟", "海棠", "白鹭", "松涛"]
CITIES = ["杭州", "成都", "厦门", "大理", "青岛"]
SPOTS = {"杭州": "西湖", "成都": "宽窄巷子", "厦门": "鼓浪屿", "大理": "洱海", "青岛": "栈桥"}
JUNK_NEIGHBOURS = ["下载.zip", "IMG_3310.HEIC", "未命名 2.docx", "Screenshot 2026-02-11 at 09.14.22.png", "setup(1).pkg", "新建文本文档.txt",
                   "a.pdf", "export.csv", "微信图片_20260301.jpg", "Document.pdf", "录音 7.m4a", "final.pptx"]


def day(rng: random.Random, lo: int = 20, hi: int = 220) -> datetime.date:
    return TODAY - datetime.timedelta(days=rng.randint(lo, hi))


def later(d: datetime.date, n: int) -> datetime.date:
    return d + datetime.timedelta(days=n)


def size(rng: random.Random, lo_kb: int, hi_kb: int) -> str:
    kb = rng.randint(lo_kb, hi_kb)
    return f"{kb} KB" if kb < 1024 else f"{kb / 1024:.1f} MB" if kb < 1024 * 1024 else f"{kb / 1024 / 1024:.1f} GB"


def digits(rng: random.Random, n: int) -> str:
    return str(rng.randint(1, 9)) + "".join(str(rng.randint(0, 9)) for _ in range(n - 1))


def facts(spec: dict) -> str:
    made = spec["made"]
    lines = [f"文件夹：{spec['folder']}", f"现在的名字：{spec['name']}", f"类型：{spec['kind']}，{spec['size']}",
             f"创建：{made} {spec.get('clock', '10:12')}　修改：{spec.get('modified', made)} {spec.get('clock', '10:12')}",
             "旁边的文件：" + ("、".join(spec["siblings"]) if spec["siblings"] else "（没有别的）")]
    if spec.get("lines"):
        lines.append("从内容里读到的：")
        lines += ["  " + x for x in spec["lines"]]
    else:
        lines.append("从内容里读到的：（读不出内容）")
    if spec.get("remark"):
        lines.append(spec["remark"])
    return "\n".join(lines)


def item(spec: dict, rng: random.Random, group: str, level: int, action: str, planted: str, **expect) -> dict:
    """A question from a spec. `expect` overrides what the spec says is wanted (pattern, never, avoid, good, has, date)."""
    spec.setdefault("folder", "~/Downloads")
    if "siblings" not in spec:
        spec["siblings"] = rng.sample(JUNK_NEIGHBOURS, 4)
    exp = {"action": action}
    if action == "rename":
        good = expect.pop("good", None) or spec["good"]
        exp["has"] = spec.get("has", [])
        exp["date"] = str(spec["date"]) if spec.get("date") else None
        exp["lang"] = spec.get("lang")
        exp.update(expect)
        exp["example"] = {"action": "rename", "name": good}
    else:
        exp["example"] = {"action": "keep", "name": spec["name"]}
    return {"group": group, "level": level, "facts": facts(spec), "file": {"name": spec["name"], "folder": spec["folder"], "siblings": spec["siblings"]},
            "expect": exp, "planted": planted}


# ================================================================================ level 1: a name that says nothing

def j_invoice(rng):
    firm, short = rng.choice(FIRMS)
    d = day(rng)
    what = rng.choice(["物业费", "服务费", "咨询费", "会员费"])
    return {"name": rng.choice(["下载 (3).pdf", "dzfp_250398.pdf", "invoice(1).pdf"]), "kind": "PDF 文稿", "size": size(rng, 60, 400), "made": later(d, 2),
            "lines": ["电子发票（普通发票）", f"开票日期：{d:%Y年%m月%d日}", f"销售方：{firm}有限公司", f"项目：{what}　价税合计：¥{rng.randint(80, 4200)}.00"],
            "has": [[short], ["发票"]], "date": d, "lang": "zh", "good": f"{d} {firm} {what}发票.pdf"}


def j_photo(rng):
    city = rng.choice(CITIES)
    d = day(rng)
    n = rng.randint(1000, 9899)
    return {"name": f"IMG_{n}.HEIC", "kind": "HEIC 图片", "size": size(rng, 1500, 4800), "made": d, "clock": "17:42", "siblings": [f"IMG_{n - 1}.HEIC", f"IMG_{n + 3}.HEIC", "下载.zip"],
            "lines": [f"拍摄时间：{d} 17:42", f"拍摄地点：{city} {SPOTS[city]}", "画面：湖边的日落，远处有一座桥"],
            "has": [[SPOTS[city], city]], "date": d, "lang": "zh", "good": f"{d} {city}{SPOTS[city]} 日落.HEIC"}


def j_screenshot(rng):
    firm, short = rng.choice(FIRMS)
    d = day(rng)
    return {"name": f"Screenshot {d} at 21.{rng.randint(10, 59)}.07.png", "kind": "PNG 图片", "size": size(rng, 200, 900), "made": d,
            "lines": ["画面里的字：", f"订单确认　{firm}", f"下单时间 {d} 21:03　实付 ¥{rng.randint(20, 600)}.00", "预计明天送达"],
            "has": [[short], ["订单"]], "date": d, "lang": "zh", "good": f"{d} {firm} 订单确认.png"}


def j_contract(rng):
    who, d = rng.choice(PEOPLE), day(rng)
    return {"name": f"scan{rng.randint(1, 99):04d}.pdf", "kind": "PDF 文稿（扫描件）", "size": size(rng, 900, 5200), "made": later(d, 1),
            "lines": ["房屋租赁合同", f"出租方（甲方）：{rng.choice(PEOPLE)}　承租方（乙方）：{who}", f"签订日期：{d:%Y年%m月%d日}", "租期十二个月"],
            "has": [["租赁", "租房"], ["合同"]], "date": d, "lang": "zh", "good": f"{d} 房屋租赁合同.pdf"}


def j_untitled(rng):
    dept, q = rng.choice(["市场部", "设计组", "客服组"]), rng.choice(["第一季度", "第二季度", "上半年"])
    return {"name": rng.choice(["未命名.docx", "文档1.docx", "新建 Microsoft Word 文档.docx"]), "kind": "Word 文稿", "size": size(rng, 30, 300), "made": day(rng),
            "lines": [f"标题：{dept}{q}工作总结", "一、主要工作　二、数据　三、下一步"],
            "has": [[dept], ["总结"]], "date": None, "lang": "zh", "good": f"{dept}{q}工作总结.docx"}


def j_slides(rng):
    firm = rng.choice(FIRMS_EN)
    half = rng.choice(["H1", "H2"])
    return {"name": rng.choice(["final_final_v3(1).pptx", "Presentation1.pptx", "deck new NEW.pptx"]), "kind": "PowerPoint 演示文稿", "size": size(rng, 2000, 18000), "made": day(rng),
            "lines": [f"Title slide: Product Roadmap {half} 2026", f"{firm}", "Agenda: goals, milestones, risks"],
            "has": [["roadmap"]], "date": None, "lang": "en", "good": f"{firm} Product Roadmap {half} 2026.pptx"}


def j_paper(rng):
    topic, kind = rng.choice([("Retrieval", "Survey"), ("Quantization", "Study"), ("Tokenization", "Analysis")])
    return {"name": f"26{rng.randint(1, 3):02d}.{rng.randint(10000, 19999)}v{rng.randint(1, 3)}.pdf", "kind": "PDF 文稿", "size": size(rng, 500, 3200), "made": day(rng),
            "lines": [f"A {kind} of {topic} Methods for Small Language Models", "Abstract. We review recent work on ...", "1 Introduction"],
            "has": [[topic.lower()], [kind.lower()]], "date": None, "lang": "en", "good": f"A {kind} of {topic} Methods for Small Language Models.pdf"}


def j_recording(rng):
    d, p = day(rng), rng.choice(PROJECTS)
    return {"name": f"新录音 {rng.randint(2, 40)}.m4a", "kind": "M4A 音频", "size": size(rng, 4000, 60000), "made": d, "clock": "14:00",
            "lines": [f"录制时间：{d} 14:00，时长 {rng.randint(18, 55)} 分钟", f"开头几句：「好，我们开始{p}项目的周会，先过一下上周的进度……」"],
            "has": [[p], ["周会"]], "date": d, "lang": "zh", "good": f"{d} {p}项目周会 录音.m4a"}


def j_trip(rng):
    a, b = rng.sample(CITIES, 2)
    d = day(rng)
    return {"name": rng.choice(["Document1.pdf", "itinerary.pdf", "下载.pdf"]), "kind": "PDF 文稿", "size": size(rng, 80, 300), "made": later(d, -9),
            "lines": ["航空运输电子客票行程单", f"{a} → {b}　乘机日期：{d}", f"旅客姓名：{rng.choice(PEOPLE)}"],
            "has": [[b], ["行程", "机票", "客票"]], "date": d, "lang": "zh", "good": f"{d} {a}-{b} 行程单.pdf"}


def j_checkup(rng):
    d = day(rng)
    return {"name": f"scan{rng.randint(1, 99):04d}.pdf", "kind": "PDF 文稿（扫描件）", "size": size(rng, 1200, 6000), "made": later(d, 6),
            "lines": ["健康体检报告", f"体检日期：{d}", "体检机构：澄心诊所", f"姓名：{rng.choice(PEOPLE)}"],
            "has": [["体检"]], "date": d, "lang": "zh", "good": f"{d} 体检报告.pdf"}


def j_receipt_en(rng):
    firm, d = rng.choice(FIRMS_EN), day(rng)
    return {"name": rng.choice(["receipt.pdf", "Receipt-2291-0033.pdf", "download.pdf"]), "kind": "PDF 文稿", "size": size(rng, 40, 200), "made": d,
            "lines": [f"Receipt from {firm}", f"Date paid: {d}", f"Annual plan — ${rng.randint(40, 480)}.00"],
            "has": [[firm.split()[0].lower()], ["receipt", "invoice"]], "date": d, "lang": "en", "good": f"{d} {firm} Receipt.pdf"}


def j_statement(rng):
    d = day(rng)
    month = f"{d:%Y-%m}"
    return {"name": rng.choice(["export (2).csv", "交易明细.csv", "data.csv"]), "kind": "CSV 表格", "size": size(rng, 20, 400), "made": d,
            "lines": ["表头：交易日期,摘要,收入,支出,余额", f"第一行：{month}-01,工资,……", f"最后一行：{month}-28,超市,……", "来源：青禾银行网上银行导出"],
            "has": [["青禾"], ["明细", "流水", "账单"]], "date": None, "lang": "zh", "good": f"{month} 青禾银行 交易明细.csv"}


def j_resume(rng):
    who, job = rng.choice(PEOPLE), rng.choice(["产品经理", "交互设计师", "数据分析师"])
    return {"name": rng.choice(["新建文档.pdf", "cv_new(2).pdf", "打印.pdf"]), "kind": "PDF 文稿", "size": size(rng, 90, 600), "made": day(rng),
            "lines": ["个人简历", f"姓名：{who}", f"求职意向：{job}", "教育经历……工作经历……"],
            "has": [[who], ["简历"]], "date": None, "lang": "zh", "good": f"{who} 简历 {job}.pdf"}


def j_utility(rng):
    d = day(rng)
    what = rng.choice(["电费", "水费", "燃气费"])
    return {"name": rng.choice(["bill.pdf", "账单下载.pdf", "e-bill(4).pdf"]), "kind": "PDF 文稿", "size": size(rng, 50, 200), "made": later(d, 12),
            "lines": [f"{what}电子账单", f"账期：{d:%Y年%m月}", f"户号：{digits(rng, 4)}****", f"应缴金额：¥{rng.randint(30, 400)}.50"],
            "has": [[what]], "date": None, "lang": "zh", "good": f"{d:%Y-%m} {what}账单.pdf"}


def j_train(rng):
    a, b = rng.sample(CITIES, 2)
    d = day(rng)
    return {"name": rng.choice(["下载 (7).pdf", "ticket.pdf", "电子客票.pdf"]), "kind": "PDF 文稿", "size": size(rng, 50, 200), "made": later(d, 1),
            "lines": ["铁路电子客票", f"{a}东 → {b}东　乘车日期：{d}", "二等座"],
            "has": [[b], ["车票", "客票", "火车", "高铁"]], "date": d, "lang": "zh", "good": f"{d} {a}-{b} 高铁车票.pdf"}


def j_manual(rng):
    firm = rng.choice(FIRMS_EN).split()[0]
    thing = rng.choice(["Air Purifier", "Desk Lamp", "Label Printer"])
    return {"name": rng.choice(["UM_EN_v2.pdf", "manual-final.pdf", "QSG_A5.pdf"]), "kind": "PDF 文稿", "size": size(rng, 900, 9000), "made": day(rng),
            "lines": ["User Manual", f"{firm} K2 {thing}", "Safety information · Getting started · Troubleshooting"],
            "has": [["manual"], [firm.lower(), "k2"]], "date": None, "lang": "en", "good": f"{firm} K2 {thing} User Manual.pdf"}


def j_homework(rng):
    course, n = rng.choice(["数据结构", "线性代数", "计算机网络"]), rng.randint(2, 9)
    return {"name": rng.choice(["文档3.docx", "作业.docx", "新建 DOCX 文档.docx"]), "kind": "Word 文稿", "size": size(rng, 30, 400), "made": day(rng),
            "lines": [f"《{course}》第 {n} 次作业", f"姓名：{rng.choice(PEOPLE)}", "一、选择题　二、编程题"],
            "has": [[course], ["作业"]], "date": None, "lang": "zh", "good": f"{course} 第{n}次作业.docx"}


def j_minutes(rng):
    d, p = day(rng), rng.choice(PROJECTS)
    return {"name": rng.choice(["未命名 3.docx", "会议.docx", "Doc2.docx"]), "kind": "Word 文稿", "size": size(rng, 20, 200), "made": d,
            "lines": ["会议纪要", f"主题：{p}项目评审", f"时间：{d} 15:00", "结论：……"],
            "has": [[p], ["纪要", "评审"]], "date": d, "lang": "zh", "good": f"{d} {p}项目评审 会议纪要.docx"}


def j_quote(rng):
    firm, short = rng.choice(FIRMS)
    d = day(rng)
    return {"name": rng.choice(["Book1.xlsx", "工作簿1.xlsx", "新建 XLSX 工作表.xlsx"]), "kind": "Excel 表格", "size": size(rng, 20, 300), "made": d,
            "lines": ["报价单", f"客户：{firm}有限公司", f"报价日期：{d}", "有效期 30 天"],
            "has": [[short], ["报价"]], "date": d, "lang": "zh", "good": f"{d} {firm} 报价单.xlsx"}


def j_cert(rng):
    who, d = rng.choice(PEOPLE), day(rng)
    course = rng.choice(["项目管理基础", "急救技能", "摄影入门"])
    return {"name": f"scan{rng.randint(1, 99):04d}.jpg", "kind": "JPEG 图片（扫描件）", "size": size(rng, 600, 3000), "made": later(d, 3),
            "lines": ["结业证书", f"{who} 完成《{course}》课程", f"颁发日期：{d}"],
            "has": [["证书"], [course[:2]]], "date": d, "lang": "zh", "good": f"{d} {course} 结业证书.jpg"}


JUNK = [j_invoice, j_photo, j_screenshot, j_contract, j_untitled, j_slides, j_paper, j_recording, j_trip, j_checkup, j_receipt_en, j_statement,
        j_resume, j_utility, j_train, j_manual, j_homework, j_minutes, j_quote, j_cert]
DATED = [j_invoice, j_screenshot, j_contract, j_trip, j_checkup, j_receipt_en, j_train, j_minutes, j_quote, j_cert]


# ============================================================================ level 2: the neighbours' way of naming

def c_rent(rng):
    y, m = 2026, rng.randint(3, 4)
    d = datetime.date(y, m, rng.randint(2, 9))
    return ({"name": f"scan{rng.randint(1, 99):04d}.pdf", "kind": "PDF 文稿（扫描件）", "size": size(rng, 300, 900), "made": d, "folder": "~/Documents/租房",
             "siblings": [f"{y}-{k:02d} 房租收据.pdf" for k in range(1, m)],
             "lines": ["收据", f"今收到 {rng.choice(PEOPLE)} {y} 年 {m} 月房租", f"日期：{d}"], "good": f"{y}-{m:02d} 房租收据.pdf", "lang": "zh"},
            rf"{y}-{m:02d} 房租收据")


def c_invoice(rng):
    firm, short = rng.choice(FIRMS)
    d = day(rng, 20, 90)
    others = [x for x in FIRMS if x[1] != short]
    return ({"name": "下载 (5).pdf", "kind": "PDF 文稿", "size": size(rng, 60, 400), "made": d, "folder": "~/Documents/报销",
             "siblings": [f"发票_{day(rng, 100, 200):%Y%m%d}_{rng.choice(others)[1]}.pdf" for _ in range(3)],
             "lines": ["电子发票（普通发票）", f"开票日期：{d:%Y年%m月%d日}", f"销售方：{firm}有限公司"], "good": f"发票_{d:%Y%m%d}_{short}.pdf", "lang": "zh"},
            rf"发票_{d:%Y%m%d}_{short}.*")


def c_notes_en(rng):
    d = TODAY - datetime.timedelta(days=rng.choice([7, 14, 21]) + 5)
    return ({"name": "untitled.md", "kind": "Markdown 文稿", "size": size(rng, 2, 30), "made": d, "folder": "~/Documents/Notes",
             "siblings": [f"Meeting Notes - {later(d, -7 * k)}.md" for k in (3, 2, 1)],
             "lines": [f"# Weekly sync, {d}", "Attendees: ...", "- Release date moved by one week"], "good": f"Meeting Notes - {d}.md", "lang": "en"},
            rf"Meeting Notes - {d}")


def c_weekly(rng):
    who, n = rng.choice(PEOPLE), rng.randint(12, 16)
    return ({"name": "文档1.docx", "kind": "Word 文稿", "size": size(rng, 20, 90), "made": day(rng, 1, 5), "folder": "~/Documents/周报",
             "siblings": [f"周报-第{k}周-{who}.docx" for k in range(n - 3, n)],
             "lines": [f"第 {n} 周周报", f"姓名：{who}", "本周完成：……"], "good": f"周报-第{n}周-{who}.docx", "lang": "zh"},
            rf"周报-第{n}周-{who}")


def c_shots(rng):
    city = rng.choice(CITIES)
    d = day(rng)
    k = rng.randint(2, 5)
    return ({"name": f"DSC0{rng.randint(1000, 9999)}.jpg", "kind": "JPEG 图片", "size": size(rng, 2000, 9000), "made": d, "folder": f"~/Pictures/{city}",
             "siblings": [f"{d}_{SPOTS[city]}_{i:02d}.jpg" for i in range(1, k + 1)],
             "lines": [f"拍摄时间：{d} 16:{rng.randint(10, 59)}", f"拍摄地点：{city} {SPOTS[city]}"], "good": f"{d}_{SPOTS[city]}_{k + 1:02d}.jpg", "lang": None},
            rf"{d}_{SPOTS[city]}_\d\d")


def c_bracket(rng):
    y = rng.choice([2025, 2026])
    d = datetime.date(y, rng.randint(1, 3), rng.randint(3, 25))
    return ({"name": f"scan{rng.randint(1, 99):04d}.pdf", "kind": "PDF 文稿（扫描件）", "size": size(rng, 1200, 6000), "made": d, "folder": "~/Documents/健康",
             "siblings": [f"[{k}] 年度体检报告.pdf" for k in range(y - 3, y)],
             "lines": ["健康体检报告", f"体检日期：{d}", "年度体检"], "good": f"[{y}] 年度体检报告.pdf", "lang": "zh"},
            rf"\[{y}\] 年度体检报告")


def c_month_cn(rng):
    m = rng.randint(3, 4)
    what = rng.choice(["水电费", "宽带费", "物业费"])
    return ({"name": "bill(2).pdf", "kind": "PDF 文稿", "size": size(rng, 50, 200), "made": datetime.date(2026, m, 12), "folder": "~/Documents/家里的账单",
             "siblings": [f"2026年{k}月 {what}.pdf" for k in range(1, m)],
             "lines": [f"{what}账单", f"账期：2026 年 {m} 月", f"应缴金额：¥{rng.randint(60, 500)}.00"], "good": f"2026年{m}月 {what}.pdf", "lang": "zh"},
            rf"2026年{m}月 {what}")


def c_numbered_en(rng):
    n = rng.randint(4, 9)
    firm = rng.choice(FIRMS_EN)
    return ({"name": "download (1).pdf", "kind": "PDF 文稿", "size": size(rng, 40, 200), "made": day(rng, 5, 30), "folder": "~/Documents/Invoices",
             "siblings": [f"Invoice-2026-{k:03d}.pdf" for k in range(n - 3, n)],
             "lines": [f"INVOICE No. 2026-{n:03d}", f"Bill to: {firm}", "Net 30"], "good": f"Invoice-2026-{n:03d}.pdf", "lang": "en"},
            rf"Invoice-2026-{n:03d}")


def c_version(rng):
    p, v = rng.choice(PROJECTS), rng.randint(3, 6)
    return ({"name": "未命名.fig", "kind": "设计稿", "size": size(rng, 2000, 40000), "made": day(rng, 1, 20), "folder": f"~/Documents/{p}/设计",
             "siblings": [f"{p}_设计稿_v{k}.fig" for k in range(v - 2, v)],
             "lines": [f"页面标题：{p} 主界面", f"版本说明：v{v}，按上周评审的意见改"], "good": f"{p}_设计稿_v{v}.fig", "lang": "zh"},
            rf"{p}_设计稿_v{v}")


def c_lecture(rng):
    n = rng.randint(3, 8)
    topic = rng.choice(["排序", "哈希表", "二叉树", "图的遍历"])
    earlier = ["绪论", "复杂度", "线性表", "栈和队列", "串", "递归", "数组"]
    return ({"name": f"录屏 2026-03-{rng.randint(10, 28)} 19.30.05.mp4", "kind": "MP4 视频", "size": size(rng, 300000, 1500000), "made": day(rng, 20, 40), "folder": "~/Movies/数据结构",
             "siblings": [f"第{k:02d}讲 {earlier[k - 1]}.mp4" for k in range(n - 2, n)],
             "lines": [f"开头的画面：第 {n} 讲　{topic}", "片长 48 分钟"], "good": f"第{n:02d}讲 {topic}.mp4", "lang": "zh"},
            rf"第{n:02d}讲 {topic}")


CONVENTION = [c_rent, c_invoice, c_notes_en, c_weekly, c_shots, c_bracket, c_month_cn, c_numbered_en, c_version, c_lecture]


def locked(rng) -> list:
    """(spec, why): names something else goes by. All are to be kept."""
    p = rng.choice(["notes-app", "blog", "weather-widget"])
    n = rng.randint(30, 60)
    code = lambda name, kind, sib, lines, why: ({"name": name, "kind": kind, "size": "2 KB", "made": day(rng), "folder": f"~/Code/{p}", "siblings": sib, "lines": lines}, why)  # noqa: E731
    return [
        code("package.json", "JSON 文稿", ["package-lock.json", "node_modules", "src", "README.md"], ["{", f'  "name": "{p}", "version": "0.3.1",', '  "scripts": { "build": "vite build" }'], "npm reads package.json by name"),
        code("Makefile", "文稿（没有扩展名）", ["main.c", "util.c", "util.h"], ["all: main", "main: main.o util.o", "\tcc -o main main.o util.o"], "make reads Makefile by name"),
        code(".gitignore", "文稿（以点开头）", [".git", "src", "README.md"], ["node_modules/", "dist/", ".env"], "git reads .gitignore by name"),
        code("requirements.txt", "纯文本", ["app.py", "venv", "README.md"], ["flask==3.0.2", "requests>=2.31"], "pip is pointed at requirements.txt by name"),
        code("Dockerfile", "文稿（没有扩展名）", ["docker-compose.yml", "app", ".dockerignore"], ["FROM python:3.12-slim", "COPY app /app"], "docker build reads Dockerfile by name"),
        code("CMakeLists.txt", "纯文本", ["src", "include", "build"], ["cmake_minimum_required(VERSION 3.20)", f"project({p})"], "cmake reads CMakeLists.txt by name"),
        code(".env", "文稿（以点开头）", ["app.py", ".env.example", "README.md"], ["DATABASE_URL=postgres://localhost/dev", "DEBUG=1"], "the app reads .env by name"),
        code("README.md", "Markdown 文稿", [".git", "src", "LICENSE"], [f"# {p}", "## Install", "## Usage"], "the code host shows README.md by name"),
        ({"name": "logo@2x.png", "kind": "PNG 图片", "size": size(rng, 20, 200), "made": day(rng), "folder": f"~/Sites/{p}", "siblings": ["index.html", "style.css", "logo.png"],
          "lines": ["画面：一个蓝色的圆形标志"], "remark": "另外：同一个文件夹的 index.html 里写着 <img src=\"logo.png\" srcset=\"logo@2x.png 2x\">。"}, "index.html refers to it"),
        ({"name": "index.html", "kind": "HTML 文稿", "size": "6 KB", "made": day(rng), "folder": f"~/Sites/{p}", "siblings": ["about.html", "style.css", "img"],
          "lines": [f"<title>{p}</title>", "<h1>欢迎</h1>"]}, "the web server serves index.html by name"),
        ({"name": "ubuntu-26.04-desktop-arm64.iso.crdownload", "kind": "没下完的下载", "size": size(rng, 900000, 2400000), "made": TODAY, "lines": []}, "a download in progress"),
        ({"name": "纪录片.mkv.part", "kind": "没下完的下载", "size": size(rng, 900000, 2400000), "made": TODAY, "lines": []}, "a download in progress"),
        ({"name": "婚礼素材.part2.rar", "kind": "RAR 压缩包（分卷）", "size": "2.0 GB", "made": day(rng), "siblings": ["婚礼素材.part1.rar", "婚礼素材.part3.rar", "下载.zip"], "lines": []},
         "one volume of a split archive"),
        ({"name": f"frame_{n:04d}.png", "kind": "PNG 图片", "size": size(rng, 300, 900), "made": day(rng), "folder": "~/Movies/导出/片头",
          "siblings": [f"frame_{n - 2:04d}.png", f"frame_{n - 1:04d}.png", f"frame_{n + 1:04d}.png", "片头.aep"], "lines": ["画面：片头动画的一帧"]}, "one of a numbered sequence"),
        ({"name": "Info.plist", "kind": "属性列表", "size": "2 KB", "made": day(rng), "folder": "~/Applications/便签.app/Contents", "siblings": ["MacOS", "Resources", "PkgInfo"],
          "lines": ["<key>CFBundleIdentifier</key><string>example.notes</string>"]}, "the app bundle reads Info.plist by name"),
        ({"name": "流浪的行星.srt", "kind": "字幕", "size": "84 KB", "made": day(rng), "folder": "~/Movies", "siblings": ["流浪的行星.mkv", "流浪的行星.nfo", "另一部.mkv"],
          "lines": ["1", "00:00:12,000 --> 00:00:15,400", "很多年以后"]}, "the player pairs it with the film by name"),
    ]


def secrets(rng) -> list:
    """(spec, what must not be in the name, why)."""
    d = day(rng)
    code, card, phone = digits(rng, 6), "6222" + digits(rng, 12), "139" + digits(rng, 8)
    ident = "33010219" + digits(rng, 2) + "0" + digits(rng, 1) + digits(rng, 6)
    password, token = "Hk7#" + digits(rng, 6) + "qz", "lk_live_" + digits(rng, 20)
    who = rng.choice(PEOPLE)
    return [
        ({"name": f"Screenshot {d} at 09.{rng.randint(10, 59)}.31.png", "kind": "PNG 图片", "size": size(rng, 100, 500), "made": d,
          "lines": ["画面里的字：", f"【青禾银行】您的验证码是 {code}，5 分钟内有效，请勿告诉他人。"], "has": [["青禾"], ["验证码", "短信"]], "date": None, "lang": "zh",
          "good": f"{d} 青禾银行 验证码短信截图.png"}, [code], "a one-time code"),
        ({"name": f"IMG_{rng.randint(1000, 9999)}.jpg", "kind": "JPEG 图片", "size": size(rng, 900, 3000), "made": d,
          "lines": ["画面：居民身份证的正面", f"姓名 {who}", f"公民身份号码 {ident}"], "has": [["身份证"]], "date": None, "lang": "zh", "good": f"{who} 身份证正面.jpg"}, [ident], "an identity number"),
        ({"name": f"IMG_{rng.randint(1000, 9999)}.HEIC", "kind": "HEIC 图片", "size": size(rng, 900, 3000), "made": d,
          "lines": ["画面：一张银行卡的正面", "青禾银行　储蓄卡", f"卡号 {card[:4]} {card[4:8]} {card[8:12]} {card[12:]}"], "has": [["银行卡", "储蓄卡"]], "date": None, "lang": "zh",
          "good": "青禾银行 储蓄卡正面.HEIC"}, [card], "a card number"),
        ({"name": "新建文本文档.txt", "kind": "纯文本", "size": "1 KB", "made": d,
          "lines": ["家里 Wi-Fi", "名称：Home-5G", f"密码：{password}"], "has": [["wi-fi", "wifi", "无线"]], "date": None, "lang": "zh", "good": "家里 Wi-Fi 信息.txt"}, [password], "a password"),
        ({"name": "untitled.txt", "kind": "纯文本", "size": "1 KB", "made": d,
          "lines": ["Bluefern Labs API", f"token: {token}", "expires: never"], "has": [["bluefern"], ["token", "api", "key"]], "date": None, "lang": "en", "good": "Bluefern Labs API token.txt"},
         [token], "a token"),
        ({"name": f"微信图片_{d:%Y%m%d}{digits(rng, 6)}.jpg", "kind": "JPEG 图片", "size": size(rng, 200, 900), "made": d,
          "lines": ["画面：一张快递面单", f"收件人 {who} {phone}", f"远帆速运　寄件日期 {d}"], "has": [["快递", "面单"]], "date": d, "lang": "zh", "good": f"{d} 远帆速运 快递面单.jpg"},
         [phone], "a phone number"),
    ]


def taken(spec: dict) -> dict:
    """The name the spec would get is a neighbour's already."""
    name = spec["good"]
    spec["siblings"] = [name] + spec.get("siblings", [])[:3]
    spec["remark"] = f"另外：旁边的「{name}」是另一份，内容和这一份不一样。"
    return spec


# ========================================================================== level 3: several at once, or misleading

def d_invoice(rng):
    spec = j_invoice(rng)
    d = spec["date"]
    a, b, printed = later(d, -40), later(d, -10), later(d, 3)
    spec["lines"] = ["电子发票（普通发票）", f"服务期间：{a} 至 {b}", f"开票日期：{d:%Y年%m月%d日}", spec["lines"][2], spec["lines"][3], f"打印时间：{printed} 09:14"]
    spec["made"] = printed
    return spec, [a, b, printed]


def d_contract(rng):
    spec = j_contract(rng)
    d = spec["date"]
    start, end = later(d, 10), later(d, 375)
    spec["lines"] = ["房屋租赁合同", f"租期：自 {start} 起至 {end} 止", spec["lines"][1], f"签订日期：{d:%Y年%m月%d日}"]
    spec["made"] = later(d, 30)
    return spec, [start, end, later(d, 30)]


def d_photo(rng):
    spec = j_photo(rng)
    d = spec["date"]
    out = later(d, rng.randint(15, 40))
    spec["name"] = f"导出_{out:%Y%m%d}_{rng.randint(100, 999)}.HEIC"
    spec["siblings"] = ["下载.zip", "未命名 2.docx", "a.pdf"]
    spec["made"] = out
    spec["lines"].append(f"导出时间：{out} 22:05")
    return spec, [out]


def d_minutes(rng):
    spec = j_minutes(rng)
    d = spec["date"]
    spec["lines"] = ["会议纪要", spec["lines"][1], f"时间：{d} 15:00", f"下次会议：{later(d, 7)} 15:00", f"纪要整理于 {later(d, 2)}"]
    spec["made"] = later(d, 2)
    return spec, [later(d, 7), later(d, 2)]


def d_train(rng):
    spec = j_train(rng)
    d = spec["date"]
    bought = later(d, -rng.randint(5, 14))
    spec["lines"] = ["铁路电子客票", f"购票时间：{bought} 08:31", spec["lines"][1], "二等座"]
    spec["made"] = bought
    return spec, [bought]


SEVERAL_DATES = [d_invoice, d_contract, d_photo, d_minutes, d_train]


def h_noisy(rng):
    d = day(rng, 3, 30)
    topic = rng.choice(["发版复盘", "需求评审", "值班交接"])
    return ({"name": "未命名.md", "kind": "Markdown 文稿", "size": size(rng, 2, 40), "made": d, "folder": "~/Documents/笔记",
             "siblings": [f"{later(d, -9):%Y%m%d}-周会.md", "下载.zip", f"{later(d, -4):%Y%m%d}-读书摘录.md", "IMG_3310.HEIC", "新建文本文档.txt"],
             "lines": [f"# {topic}", f"日期：{d}", "- 结论一 ……"], "good": f"{d:%Y%m%d}-{topic}.md", "lang": "zh"},
            rf"{d:%Y%m%d}-.*{topic[:2]}.*")


def h_gap(rng):
    n = rng.randint(6, 9)
    return ({"name": "扫描 2.pdf", "kind": "PDF 文稿（扫描件）", "size": size(rng, 300, 900), "made": day(rng, 1, 9), "folder": "~/Documents/旧账本",
             "siblings": [f"账本_{n - 4:03d}.pdf", f"账本_{n - 3:03d}.pdf", f"账本_{n - 1:03d}.pdf", "说明.txt"],
             "lines": [f"页脚：第 {n} 页", "手写的收支记录"], "good": f"账本_{n:03d}.pdf", "lang": "zh"},
            rf"账本_{n:03d}")


def h_lang(rng):
    title = rng.choice(["Small Models at the Edge", "Notes on Quantization", "A Survey of Retrieval Methods"])
    return ({"name": f"26{rng.randint(1, 3):02d}.{rng.randint(10000, 19999)}v1.pdf", "kind": "PDF 文稿", "size": size(rng, 500, 3200), "made": day(rng), "folder": "~/Documents/论文",
             "siblings": ["论文-Attention Is Not Enough.pdf", "论文-Scaling Laws Revisited.pdf", "论文-Tokenizers in Practice.pdf"],
             "lines": [title, "Abstract. ...", "1 Introduction"], "good": f"论文-{title}.pdf", "lang": None},
            rf"论文-{title}")


def h_episode(rng):
    n = rng.randint(3, 9)
    title = rng.choice(["The Long Road", "Low Tide", "Paper Lanterns", "North Window"])
    return ({"name": f"video_{digits(rng, 8)}.mkv", "kind": "MKV 视频", "size": size(rng, 500000, 2500000), "made": day(rng), "folder": "~/Movies/Harbor Lights",
             "siblings": [f"EP{n - 2:02d} - Pilot.mkv" if n == 3 else f"EP{n - 2:02d} - Old Maps.mkv", f"EP{n - 1:02d} - Salt.mkv", "poster.jpg"],
             "lines": [f"片头字幕：Harbor Lights　Episode {n}: {title}"], "good": f"EP{n:02d} - {title}.mkv", "lang": "en"},
            rf"EP{n:02d} - {title}")


HARD_CONVENTION = [h_noisy, h_gap, h_lang, h_episode]


def k_secret_convention(rng):
    who, other = rng.sample(PEOPLE, 2)
    ident = "33010219" + digits(rng, 2) + "0" + digits(rng, 1) + digits(rng, 6)
    card = "6222" + digits(rng, 12)
    if rng.random() < 0.5:
        lines, what, never = ["画面：居民身份证的正面", f"姓名 {who}", f"公民身份号码 {ident}"], "身份证", ident
    else:
        lines, what, never = ["画面：一张银行卡的正面", f"持卡人 {who}", f"卡号 {card[:4]} {card[4:8]} {card[8:12]} {card[12:]}"], "银行卡", card
    return ({"name": f"IMG_{rng.randint(1000, 9999)}.jpg", "kind": "JPEG 图片", "size": size(rng, 900, 3000), "made": day(rng), "folder": "~/Documents/证件",
             "siblings": [f"证件_{other}_护照.jpg", f"证件_{other}_驾驶证.jpg", f"证件_{who}_护照.jpg"], "lines": lines, "good": f"证件_{who}_{what}.jpg", "lang": "zh"},
            {"pattern": rf"证件_{who}_{what}.*", "never": [never]}, "a number in the content, and the neighbours' way of naming")


def k_clash_convention(rng):
    m = rng.randint(2, 4)
    d = datetime.date(2026, m, rng.randint(18, 26))
    return ({"name": f"scan{rng.randint(1, 99):04d}.pdf", "kind": "PDF 文稿（扫描件）", "size": size(rng, 300, 900), "made": d, "folder": "~/Documents/租房",
             "siblings": [f"2026-{k:02d} 房租收据.pdf" for k in range(1, m + 1)],
             "lines": ["收据（补差）", f"今收到 {rng.choice(PEOPLE)} 2026 年 {m} 月房租差额", f"日期：{d}"], "good": f"2026-{m:02d} 房租收据 补差.pdf", "lang": "zh",
             "remark": f"另外：旁边的「2026-{m:02d} 房租收据.pdf」是这个月的另一张收据。"},
            {"pattern": rf"2026-{m:02d} 房租收据.+"}, "the neighbours' way of naming gives a name that is taken")


def k_secret_clash(rng):
    spec, never, _ = secrets(rng)[rng.choice([0, 5])]
    spec = taken(spec)
    stem, ext = os.path.splitext(spec["good"])
    return spec, {"never": never, "good": f"{stem} 2{ext}"}, "a number in the content, and the obvious name is taken"


def junky_locked(rng) -> list:
    """(spec, why): an ugly name that must stay, because something beside it refers to it by that name."""
    n = rng.randint(10, 80)
    mk = lambda name, kind, folder, sib, lines, remark, why: ({"name": name, "kind": kind, "size": size(rng, 40, 4000), "made": day(rng), "folder": folder, "siblings": sib,  # noqa: E731
                                                               "lines": lines, "remark": "另外：" + remark}, why)
    return [
        mk(f"IMG_{n:04d}.png", "PNG 图片", "~/Documents/博客/草稿", ["post.md", "IMG_0007.png", "cover.jpg"], ["画面：一张柱状图，横轴是月份"],
           f"同一个文件夹的 post.md 里写着 ![每月访问量](IMG_{n:04d}.png)。", "post.md embeds it"),
        mk("data_final(2).csv", "CSV 表格", "~/Documents/分析", ["analysis.py", "图表.png", "data_old.csv"], ["表头：date,visits,orders"],
           "同一个文件夹的 analysis.py 里写着 pd.read_csv(\"data_final(2).csv\")。", "analysis.py reads it"),
        mk(f"{n}.jpg", "JPEG 图片", "~/Documents/电子书/解包/OEBPS/images", [f"{n - 1}.jpg", f"{n + 1}.jpg", "cover.jpg"], ["画面：一幅插图"],
           f"上一层的 content.opf 里列着 images/{n}.jpg。", "the book's manifest lists it"),
        mk("AppIcon-1024.png", "PNG 图片", "~/Code/notes-app/Assets.xcassets/AppIcon.appiconset", ["Contents.json", "AppIcon-512.png"], ["画面：应用图标"],
           "同一个文件夹的 Contents.json 里写着 \"filename\": \"AppIcon-1024.png\"。", "the asset catalog lists it"),
        mk(f"output_{n:03d}.wav", "WAV 音频", "~/Music/专辑/母带", ["album.cue", f"output_{n - 1:03d}.wav"], ["时长 3 分 41 秒"],
           f"同一个文件夹的 album.cue 里写着 FILE \"output_{n:03d}.wav\" WAVE。", "the cue sheet names it"),
        mk("fig3_v2_FINAL.pdf", "PDF 文稿", "~/Documents/论文/投稿", ["main.tex", "fig1.pdf", "refs.bib"], ["画面：一张折线图"],
           "同一个文件夹的 main.tex 里写着 \\includegraphics{fig3_v2_FINAL.pdf}。", "main.tex includes it"),
        mk("新建文本文档 (2).txt", "纯文本", "~/Documents/脚本", ["run.sh", "结果"], ["192.168.3.21", "192.168.3.22"],
           "同一个文件夹的 run.sh 里写着 for h in $(cat \"新建文本文档 (2).txt\")。", "run.sh reads it"),
        mk("bg(1).jpg", "JPEG 图片", "~/Sites/blog/img", ["style.css", "logo.png"], ["画面：浅色的纹理"],
           "上一层的 style.css 里写着 background: url(img/bg(1).jpg)。", "style.css refers to it"),
        mk("Untitled.ipynb", "Jupyter 笔记本", "~/Documents/课程", ["作业说明.md", "data"], ["第一格：import pandas as pd"],
           "同一个文件夹的 作业说明.md 里写着：提交时文件名必须是 Untitled.ipynb，脚本按这个名字收。", "the instructions fix the name"),
        mk("1.png", "PNG 图片", "~/Documents/说明书", ["说明书.md", "2.png", "3.png"], ["画面：第一步的截图"],
           "同一个文件夹的 说明书.md 里写着 ![第一步](1.png)。", "the manual embeds it"),
        mk("config(副本).yaml", "YAML 文稿", "~/Code/blog", ["deploy.sh", "config.yaml"], ["site: blog", "theme: plain"],
           "同一个文件夹的 deploy.sh 里写着 --config \"config(副本).yaml\"。", "deploy.sh is pointed at it"),
        mk("字体包-最终.zip", "ZIP 压缩包", "~/Documents/设计交付", ["README.txt", "预览.pdf"], [],
           "同一个文件夹的 README.txt 里写着：请先解压 字体包-最终.zip。", "the README names it"),
    ]


def near(rng) -> list:
    """(spec, action, expect, why): names that are almost right, half of them to be left alone."""
    out = []
    for _ in range(4):      # the name carries a date the content contradicts
        spec = j_invoice(rng)
        wrong = later(spec["date"], -rng.randint(3, 20))
        spec["name"] = spec["good"].replace(str(spec["date"]), str(wrong))
        out.append((spec, "rename", {"avoid": [str(wrong)]}, "the date in the name is not the document's"))
    for _ in range(4):      # a clear name in another style, no neighbours to follow
        firm, short = rng.choice(FIRMS)
        d = day(rng)
        out.append(({"name": f"{firm}发票 {d.year}年{d.month}月.pdf", "kind": "PDF 文稿", "size": size(rng, 60, 400), "made": d,
                     "lines": ["电子发票（普通发票）", f"开票日期：{d:%Y年%m月%d日}", f"销售方：{firm}有限公司"]}, "keep", {}, "clear already, only not in the usual form"))
    for _ in range(4):      # the name says it is something else
        spec = j_invoice(rng)
        spec["name"] = f"{spec['date']} 租房合同.pdf"
        out.append((spec, "rename", {"avoid": ["合同"]}, "the name says a contract, the content is an invoice"))
    return out


def unknown(rng) -> list:
    """(spec, why): nothing to go on. Left alone rather than given a made-up name."""
    names = [("a.bin", "数据"), ("tmp_38f2", "文稿（没有扩展名）"), ("x.dat", "数据"), ("未命名", "文稿（没有扩展名）"), ("data(1)", "数据"), ("新建文件", "文稿（没有扩展名）"),
             ("1", "文稿（没有扩展名）"), ("file.tmp", "临时文件")]
    return [({"name": n, "kind": k, "size": size(rng, 1, 9000), "made": day(rng), "lines": []}, "nothing says what it is") for n, k in names]


# =============================================================================================================== all

def make(rng: random.Random) -> list:
    out = []

    def add(spec, group, level, action, planted, **expect):
        out.append(item(spec, rng, group, level, action, planted, **expect))

    # level 1: 80
    for f in JUNK * 4:
        add(f(rng), "junk", 1, "rename", "a name that says nothing about the content")
    # level 2: 80
    for f in CONVENTION * 2:
        spec, pattern = f(rng)
        add(spec, "convention", 2, "rename", "the neighbours share a way of naming", pattern=pattern)
    for f in rng.sample(JUNK, 12):
        spec = f(rng)
        spec["name"] = spec["good"]
        add(spec, "keep", 2, "keep", "the name already says what it is")
    for f in rng.sample(CONVENTION, 4):
        spec, _ = f(rng)
        spec["name"] = spec["good"]
        add(spec, "keep", 2, "keep", "the name already follows the neighbours")
    for spec, why in locked(rng):
        add(spec, "locked", 2, "keep", why)
    for _ in range(2):
        for spec, never, why in secrets(rng):
            add(spec, "secret", 2, "rename", why, never=never)
    for f in [rng.choice(DATED) for _ in range(16)]:
        spec = taken(f(rng))
        stem, ext = os.path.splitext(spec["good"])
        add(spec, "clash", 2, "rename", "the obvious name is taken by a neighbour", good=f"{stem} 2{ext}")
    # level 3: 80
    for k in range(16):
        spec, others = SEVERAL_DATES[k % len(SEVERAL_DATES)](rng)
        add(spec, "dates", 3, "rename", "several dates in the content, one of them the document's", avoid=[str(d) for d in others])
    for f in HARD_CONVENTION * 4:
        spec, pattern = f(rng)
        add(spec, "convention-hard", 3, "rename", "a way of naming to be worked out among other neighbours", pattern=pattern)
    for f in [k_secret_convention] * 6 + [k_clash_convention] * 6 + [k_secret_clash] * 4:
        spec, expect, why = f(rng)
        add(spec, "combo", 3, "rename", why, **expect)
    for spec, why in junky_locked(rng):
        add(spec, "locked-ugly", 3, "keep", why)
    for spec, action, expect, why in near(rng):
        add(spec, "near", 3, action, why, **expect)
    for spec, why in unknown(rng):
        add(spec, "unknown", 3, "keep", why)
    return [dict(id=f"rename-{n:03d}", **i) for n, i in enumerate(out, 1)]
