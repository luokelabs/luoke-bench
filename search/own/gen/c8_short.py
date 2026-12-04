"""Set `short`: the short things people type into a search box ("发票", "那个 deck", "Q3 预算表", "护照照片"),
Chinese mixed with English. Answers are files from the other sets; where many fit ("发票"), any of them counts.
No files of its own. Tag `short-name` where the words are the file's name (that is the point), `short` otherwise."""
from .c2_screens import at


def build(c):
    pass


W = "Documents/工作/周报/周报_第{}周.docx"
INVOICES = ["Downloads/发票(1).pdf", "Downloads/发票(2).pdf", "Downloads/发票(3).pdf", "Downloads/电子发票_202609.pdf",
            "Downloads/dzfp_26332000000184417720.pdf", "Downloads/dzfp_26332000000190025518.pdf"]
Q = [
    ("发票", INVOICES, "short-name"),
    ("taxi 发票", ["Downloads/发票(1).pdf"], "short-name"),
    ("渠道那个 deck", ["Documents/工作/渠道合作_深圳.pptx"], "short-name"),
    ("Q3 预算表", ["Documents/工作/Q3预算表.xlsx"], "short-name"),
    ("护照照片", ["Documents/个人/签证/护照首页.jpg"], "short-name"),
    ("OKR", ["Documents/工作/2026年度OKR.xlsx", "Documents/工作/2025年度OKR.xlsx"], "short-name"),
    ("PRD", ["Documents/工作/PRD_笔记同步_v0.3.docx", "Documents/工作/PRD_笔记同步_v0.4.docx"], "short-name"),
    ("简历", ["Documents/个人/简历_陈一鸣_2026.docx", "Documents/个人/简历_陈一鸣_2023.docx", "Documents/个人/Resume_ChenYiming_EN.pdf"],
     "short-name"),
    ("体检报告", ["Documents/家庭/体检报告_2025.pdf", "Documents/家庭/体检报告_2026.pdf", "Documents/家庭/体检报告_周敏_2026.pdf"],
     "short-name"),
    ("课程表", ["Documents/孩子/二年级上学期课程表.xlsx", "Documents/孩子/一年级下学期课程表.xlsx"], "short-name"),
    ("周报", [W.format(w) for w in range(38, 46)] + ["Documents/工作/周报/周报_第44周_v2.docx"], "short-name"),
    ("年终总结", ["Documents/工作/年终总结_2025.docx", "Desktop/年终总结2026_初稿.docx", "Desktop/年终总结2026_初稿(修改).docx"],
     "short-name"),
    ("offer", ["Downloads/Offer_青澜科技.pdf"], "short-name"),
    ("证件照", ["Documents/个人/签证/证件照_白底.jpg"], "short-name"),
    ("家里 wifi", [at("2026-05-11 21:33:02")], "short"),
    ("停车费", [at("2026-09-12 21:40:16")], "short"),
    ("onboarding PPT", ["Documents/工作/新人培训.pptx"], "short"),
    ("budget 2027", ["Documents/工作/部门预算_2027.xlsx"], "short", {"name_ok": ["2027"]}),
    ("IMAX", [at("2026-10-31 15:12:44")], "short"),
    ("git 报错", [at("2026-10-09 17:20:05")], "short"),
    ("E2 热水器", ["Downloads/DSZF-60L.pdf@4-4"], "short"),
    ("RO 膜", ["Documents/资料/PureWater_UM.pdf@2-2"], "short"),
    ("KJ-500", [at("2026-09-26 19:47:30"), "Downloads/订单导出_2026.csv"], "short"),
    ("B2-117", ["Documents/资料/扫描件_0805.pdf@1-1"], "short"),
    ("电费", ["Documents/家庭/水电燃气账.xlsx"], "short"),
    ("sync_fail 埋点", ["Documents/工作/埋点字段.tsv"], "short-name"),
    ("会议纪要 1028", ["Documents/工作/会议纪要_1028.docx"], "short-name"),
    ("星耀 X5 订单", [at("2026-09-16 00:12:40")], "short"),
    ("体检预约", ["Downloads/预约单_1108.pdf"], "short", {"name_ok": ["预约"]}),
    ("pandas", [at("2026-07-14 23:18:40")], "short"),
    ("half marathon 成绩", [at("2026-11-01 13:05:44")], "short"),
    ("cat 疫苗", [at("2026-10-30 09:31:57")], "short"),
    ("Q4 budget", ["Documents/工作/Q4预算表_草稿.xlsx"], "short", {"name_ok": ["q4"]}),
    ("大理 酒店", ["Documents/旅行/大理_酒店确认单.pdf"], "short-name"),
    ("护眼台灯", [at("2026-03-28 22:06:31")], "short"),
    ("screen time", [at("2026-10-05 23:02:37")], "short"),
    ("驾驶证照片", [], "none-near"),
    ("房租发票", [], "none-near"),
    ("年会 deck", [], "none-near"),
    ("wedding photos", [], "none-near"),
]
