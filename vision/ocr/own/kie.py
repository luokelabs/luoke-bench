"""own_kie：关键信息抽取 30 题（ok001–ok030），照 CC-OCR 的 EPHOIE（试卷头）和 COLD_CELL（表单）的考法自己做。

试卷 12：试卷头的照片，印好的栏目（学校、年级、班级、姓名、考号……）加手写填的字，红笔分数；旁边有题号得分表当干扰。
表单 18：行政处罚信息公开表、入职登记表、报修单、快递面单、体检报告首页等，扫描件或手机拍的，有的手填、有的盖章。

每页的数据只写一遍：表单的格子是 (栏目, 值)，答案模板里 "@栏目" 指那一格的值，"" 是表上空着的格（不计分），
"=title" 是表头标题。人名、单位、号码、地址全是编的。
"""
import json

import common
from common import BAOLI, HANN, HANDS, KAI, PEN, SANS, SONG, WAWA, XINGKAI, YUPPY, FANG, HEI, esc

BLUE, BLACK, RED = "#1d3a8a", "#222", "#c62828"

# ------------------------------------------------------------------------------------------------ 试卷

EXAM_CSS = """
.paper{width:1060px;background-color:#fbfaf5;background-image:%s;padding:30px 42px 34px;box-shadow:0 10px 30px rgba(0,0,0,.45);color:#111;font-family:%s}
.sealline{position:absolute;left:8px;top:20px;bottom:20px;width:20px;border-right:1.5px dashed #888;font-size:13px;color:#666;writing-mode:vertical-rl;text-align:center;letter-spacing:8px}
.ttl{text-align:center;font-size:30px;font-weight:700;letter-spacing:2px;margin-bottom:4px}
.sub{text-align:center;font-size:19px;margin-bottom:18px;color:#333}
.info{display:flex;flex-wrap:wrap;gap:6px 30px;font-size:21px;margin:8px 0 18px;justify-content:center}
.info span.f{display:inline-flex;align-items:flex-end}
.info .ln{display:inline-block;min-width:120px;border-bottom:1.5px solid #222;text-align:center;padding:0 8px 1px;margin-left:4px;height:34px}
.hw{font-size:28px;line-height:34px;position:relative;top:2px}
table.sc{border-collapse:collapse;margin:0 auto;font-size:19px}
table.sc td{border:1.5px solid #222;width:78px;height:42px;text-align:center}
.red{color:%s}
.big{position:absolute;font-size:64px;color:%s;transform:rotate(-8deg)}
.note{font-size:18px;color:#333;margin-top:16px;line-height:1.7}
""" % (common.PAPER, SONG, RED, RED)


def exam(pid, title, sub, fields, scores, total, hand, ink=BLUE, big=None, note="", tf=None, bg="desk", fx=""):
    """fields: [(栏目, 手写的值)]; scores: [(题号, 得分)] 填进得分表，total 进总分格；big：大红分数写在右上角。"""
    info = "".join(f'<span class="f">{esc(k)}：<span class="ln"><span class="hw" style="font-family:{hand};color:{ink}">{common.scrawl(v, pid)}</span></span></span>'
                   for k, v in fields)
    heads = "".join(f"<td>{esc(t)}</td>" for t, _ in scores) + "<td>总分</td>"
    vals = "".join(f'<td class="red" style="font-family:{hand};font-size:24px">{common.scrawl(s, pid)}</td>' for _, s in scores)
    vals += f'<td class="red" style="font-family:{hand};font-size:26px">{common.scrawl(total, pid) if total is not None else ""}</td>'
    sc = f'<table class="sc"><tr><td>题号</td>{heads}</tr><tr><td>得分</td>{vals}</tr></table>' if scores else ""
    bigs = f'<div class="big" style="right:70px;top:22px;font-family:{hand}">{common.scrawl(big, pid)}</div>' if big else ""
    obj = (f'<div class="paper" style="position:relative"><div class="sealline">密　封　线　内　不　要　答　题</div>'
           f'<div class="ttl">{esc(title)}</div><div class="sub">{esc(sub)}</div><div class="info">{info}</div>{sc}'
           f'<div class="note">{note}</div>{bigs}</div>')
    common.photo(pid, obj, EXAM_CSS, bg=bg, tf=tf or "perspective(1600px) rotateX(7deg) rotateZ(-1.2deg)", fx=fx or common.light(), sc=1.04)


EXAMS = [
    # (title, sub, fields, scores, total, big, hand, ink, schema keys -> field label or "总分"/"大")
    dict(title="2026—2027学年第一学期期中考试", sub="八年级数学试卷　（满分120分，时间100分钟）",
         fields=[("学校", "青岚县第二中学"), ("班级", "八（3）班"), ("姓名", "周子涵"), ("考号", "0827")],
         scores=[("一", "27"), ("二", "18"), ("三", "41"), ("四", "12")], total="98", hand=HANN,
         keys={"科目": "数学", "班级": "@班级", "姓名": "@姓名", "分数": "@总分"},
         design="试卷头，得分表四个小题分 27/18/41/12 和总分 98 挨着；分数要的是总分"),
    dict(title="南溪市实验小学2026年秋季学期单元测试", sub="六年级语文　第三单元",
         fields=[("班级", "六（2）班"), ("姓名", "陈雨桐"), ("学号", "23")],
         scores=[], total=None, big="92", hand=PEN,
         keys={"年级": "六年级", "科目": "语文", "班级": "@班级", "姓名": "@姓名", "分数": "@大"},
         design="没有得分表，分数是右上角红笔大字 92；学号 23 容易混成分数"),
    dict(title="2026年秋学期九年级第一次月考", sub="物理试题卷",
         fields=[("学校", "桐川镇中心初中"), ("班级", "九（4）"), ("姓名", "黄建峰"), ("考号", "31"), ("座位号", "07")],
         scores=[("一", "20"), ("二", "16"), ("三", "22"), ("四", "17")], total="75", hand=XINGKAI, ink=BLACK,
         keys={"学校": "@学校", "班级": "@班级", "姓名": "@姓名", "考号": "@考号"},
         design="五个手填栏，考号 31 和座位号 07 并排；不要分数，别把总分 75 填进去"),
    dict(title="七年级英语期末质量检测", sub="2026—2027学年度第一学期",
         fields=[("班级", "七（5）班"), ("姓名", "林可欣"), ("考号", "2026071538")],
         scores=[("听力", "26"), ("笔试", "61"), ("作文", "11")], total="98", hand=WAWA,
         keys={"年级": "七年级", "科目": "英语", "姓名": "@姓名", "考号": "@考号", "分数": "@总分"},
         design="题号是听力/笔试/作文，总分 98；考号是长数字 2026071538"),
    dict(title="2026年秋季学期五年级数学期中练习", sub="（考试时间：60分钟）",
         fields=[("学校", "白沙湾小学"), ("班级", "五年级一班"), ("姓名", "王浩然")],
         scores=[("一", "18"), ("二", "20"), ("三", "15"), ("四", "28"), ("五", "9")], total="90", hand=YUPPY,
         keys={"学校": "@学校", "班级": "@班级", "姓名": "@姓名", "分数": "@总分"},
         design="五道大题的得分加起来是总分 90；班级写成「五年级一班」要照抄"),
    dict(title="高一年级化学阶段性测试", sub="必修第一册　第一章、第二章",
         fields=[("班级", "高一（9）班"), ("姓名", "赵思远"), ("学号", "41")],
         scores=[("选择题", "36"), ("非选择题", "38")], total="74", hand=HANN, ink=BLACK, big="74",
         keys={"年级": "高一年级", "科目": "化学", "班级": "@班级", "姓名": "@姓名", "分数": "@总分"},
         design="总分 74 在表里也写在右上角；学号 41 和选择题 36 是干扰"),
    dict(title="八年级历史第一次月考试卷", sub="命题人：八年级历史组",
         fields=[("学校", "云栖实验学校"), ("班级", "八（7）"), ("姓名", "孙一鸣"), ("考号", "15")],
         scores=[("一", "38"), ("二", "29")], total="67", hand=PEN,
         keys={"学校": "@学校", "年级": "八年级", "科目": "历史", "班级": "@班级", "姓名": "@姓名", "分数": "@总分"},
         design="六个字段；班级只写「八（7）」没写「班」，要照写"),
    dict(title="四年级数学第四单元测试卷", sub="三位数乘两位数",
         fields=[("班级", "四（1）班"), ("姓名", "刘佳怡")],
         scores=[], total=None, big="100", hand=BAOLI,
         keys={"科目": "数学", "姓名": "@姓名", "分数": "@大"},
         design="红笔大字 100 分；栏目只有班级、姓名，单元名里的「三位数」「两位数」是干扰"),
    dict(title="2026—2027学年第一学期期末考试", sub="九年级道德与法治（开卷）",
         fields=[("学校", "长汀路中学"), ("班级", "九（2）班"), ("姓名", "郑雅琪"), ("考号", "260902")],
         scores=[("一", "40"), ("二", "35")], total="75", hand=KAI, ink=BLACK,
         keys={"年级": "九年级", "科目": "道德与法治", "姓名": "@姓名", "考号": "@考号"},
         design="科目名有括号「开卷」不算进科目；考号 260902 是 6 位"),
    dict(title="三年级语文期中检测", sub="2026年11月",
         fields=[("学校", "望江路小学"), ("班级", "三（4）班"), ("姓名", "吴梓萱"), ("等级", "优")],
         scores=[("积累", "38"), ("阅读", "27"), ("习作", "24")], total="89", hand=WAWA,
         keys={"学校": "@学校", "班级": "@班级", "姓名": "@姓名", "分数": "@总分"},
         design="另有手写等级「优」，分数要数字 89 而不是等级"),
    dict(title="高二年级生物周测（十二）", sub="选择性必修一　稳态与调节",
         fields=[("班级", "高二（3）班"), ("姓名", "何俊杰"), ("座号", "12")],
         scores=[("单选", "44"), ("多选", "12"), ("非选", "30")], total="86", hand=XINGKAI,
         keys={"年级": "高二年级", "科目": "生物", "班级": "@班级", "姓名": "@姓名", "分数": "@总分"},
         design="行楷手写；三栏小分 44/12/30，总分 86"),
    dict(title="六年级科学单元练习", sub="第二单元　生物的多样性",
         fields=[("学校", "梅溪小学"), ("班级", "六年级3班"), ("姓名", "杨晨曦"), ("学号", "09")],
         scores=[("一", "30"), ("二", "28"), ("三", "19")], total="77", hand=YUPPY, ink=BLACK,
         keys={"学校": "@学校", "科目": "科学", "姓名": "@姓名", "学号": "@学号", "分数": "@总分"},
         design="学号 09 前面的 0 要保留；总分 77"),
]

NOTES = [
    "注意事项：1．答题前，考生务必将自己的学校、班级、姓名、考号填写清楚。2．请将答案写在答题卷相应位置上，写在本试卷上无效。<br>一、选择题（本大题共10小题，每小题3分，共30分。在每小题给出的四个选项中，只有一项是符合题目要求的）",
    "一、积累与运用（共30分）<br>1．看拼音，写词语。（8分）",
    "温馨提示：本卷共四大题，请认真审题，仔细作答，书写工整。<br>一、填空题（每空1分，共20分）",
    "说明：本试卷分第Ⅰ卷（选择题）和第Ⅱ卷（非选择题）两部分，考试结束后只交答题卡。<br>可能用到的相对原子质量：H 1　C 12　O 16　Na 23",
]

def note_for(e):
    """试卷头下面露出来的第一段：语文用积累运用，理化用说明和相对原子质量，别的用注意事项或温馨提示。"""
    t = e["title"] + e["sub"]
    if "语文" in t:
        return NOTES[1]
    if "化学" in t or "物理" in t:
        return NOTES[3] if "化学" in t else NOTES[0]
    return NOTES[0] if len(e["fields"]) % 2 else NOTES[2]


EXAM_LOOK = [
    ("desk", "perspective(1600px) rotateX(7deg) rotateZ(-1.2deg)"),
    ("graydesk", "perspective(1500px) rotateX(-4deg) rotateY(5deg) rotateZ(1deg)"),
    ("whitedesk", "perspective(1600px) rotateX(9deg) rotateZ(2deg)"),
    ("cloth", "perspective(1500px) rotateY(-6deg) rotateZ(-2deg)"),
]


def resolve(tmpl, cells, title=None):
    """答案模板：'@栏目' → 那一格的值，'=title' → 标题，'' 不动，别的字面值原样（印在页上的，比如年级、科目）。"""
    if isinstance(tmpl, dict):
        return {k: resolve(v, cells, title) for k, v in tmpl.items()}
    if tmpl.startswith("@"):
        v = cells[tmpl[1:]]
        assert v is not None and v is not DUP, tmpl
        return v
    if tmpl == "=title":
        return title
    return tmpl


def build_exams(start):
    rows = []
    for i, e in enumerate(EXAMS):
        pid = f"ok{start + i:03d}"
        bg, tf = EXAM_LOOK[i % len(EXAM_LOOK)]
        exam(pid, e["title"], e["sub"], e["fields"], e["scores"], e["total"], e["hand"], e.get("ink", BLUE), e.get("big"),
             note=note_for(e), tf=tf, bg=bg, fx=common.light(120 + 20 * i, .14, .28) + common.shadow(900, 600, 500, 400, .25))
        cells = dict(e["fields"])
        cells["总分"] = e["total"]
        cells["大"] = e.get("big")
        ans = resolve(e["keys"], cells)
        page_text = e["title"] + e["sub"]
        for k, v in ans.items():   # literal values (年级、科目) must be printed on the page
            assert v is not None and (v in cells.values() or v in page_text), (pid, k, v)
        rows.append(common.row(pid, pid, common.kie_q(ans), "试卷", "kie", e["design"],
                               answer=json.dumps(ans, ensure_ascii=False)))
    return rows


# ------------------------------------------------------------------------------------------------ 表单

FORM_CSS = """
.pg{background:#fff;color:#111;font-family:%s}
.ft{text-align:center;font-weight:700;letter-spacing:1px}
.fs{text-align:center;color:#333}
.tb{border:2px solid #222;border-bottom:0}
.tr{display:flex;border-bottom:1.5px solid #222}
.tr>div{padding:8px 10px;border-right:1.5px solid #222;display:flex;align-items:center;word-break:break-all}
.tr>div:last-child{border-right:0}
.lb{background:#f3f3f3;justify-content:center;text-align:center;flex:0 0 auto}
.vl{flex:1 1 0;line-height:1.55;white-space:pre-line}
.hw{color:%s}
.foot{margin-top:18px;line-height:1.9}
.pp{background-color:#fdfcf8;background-image:%s;box-shadow:0 10px 30px rgba(0,0,0,.45)}
.sb{position:relative;height:210px;margin-top:10px;text-align:right;padding:150px 60px 0 0}
.seal{position:absolute;width:190px;height:190px;border:5px solid rgba(205,30,30,.82);border-radius:50%%;color:rgba(205,30,30,.85);
  display:flex;align-items:center;justify-content:center;flex-direction:column;font-family:%s;font-weight:700;mix-blend-mode:multiply;transform:rotate(-14deg)}
.seal .st{font-size:46px;line-height:1}.seal .sn{font-size:17px;width:150px;text-align:center;line-height:1.25;margin-top:4px}
""" % (SONG, BLUE, common.PAPER, SONG)


def seal(org, fs):
    """落款：右下写「（盖章）」，章盖在它上面，不压表格里的字。"""
    return (f'<div class="sb" style="font-size:{fs}px">（盖章）<div class="seal" style="right:30px;top:0"><div class="st">★</div>'
            f'<div class="sn">{esc(org)}</div></div></div>')


def table(rows, hand=None, lw=150, fs=20):
    """rows: [[(栏目, 值, 选项)...]...]；值 None 表示没有值格（整行是一段说明）；hand：手写字体（值用蓝笔）。
    选项 dict：w 值格的比例（flex），lw 栏目宽，nohand 印刷体。"""
    out = []
    for r in rows:
        cells = []
        for c in r:
            lab, val = c[0], c[1]
            o = c[2] if len(c) > 2 else {}
            cells.append(f'<div class="lb" style="width:{o.get("lw", lw)}px">{esc(lab)}</div>')
            if val is not None:
                style = f"flex-grow:{o.get('w', 1)}"
                cls = "vl"
                if hand and not o.get("nohand"):
                    style += f";font-family:{hand};font-size:{fs + 5}px"
                    cls += " hw"
                cells.append(f'<div class="{cls}" style="{style}">{common.scrawl(val, lab) if "hw" in cls else esc(val)}</div>')
        out.append(f'<div class="tr" style="font-size:{fs}px">{"".join(cells)}</div>')
    return f'<div class="tb">{"".join(out)}</div>'


DUP = object()


def cellmap(rows):
    m = {}
    for r in rows:
        for c in r:
            if c[1] is not None:
                m[c[0]] = DUP if c[0] in m else c[1]   # a label used twice can't be pointed at
    return m


# 每个表单：title、sub（副标题）、rows、answer 模板、look（scan/photo 的参数）、hand、foot、seal、design
FORMS = [
    dict(title="青岚县市场监督管理局行政处罚信息公开表", sub="",
         rows=[[("行政处罚决定书文号", "青市监罚〔2026〕118号", {"lw": 230})],
               [("案由", "青岚县禾悦食品商行销售超过保质期食品案", {"lw": 230})],
               [("当事人名称", "青岚县禾悦食品商行", {"lw": 230})],
               [("统一社会信用代码", "92331100MA0000118K", {"lw": 230}), ("经营者", "钱立群", {"lw": 110, "w": .5})],
               [("违法事实及证据", "2026年8月12日，执法人员检查发现当事人经营场所货架上摆放超过保质期的风味酸牛奶12盒、全麦面包6袋。", {"lw": 230})],
               [("行政处罚依据", "《中华人民共和国食品安全法》第一百二十四条第一款第（二）项", {"lw": 230})],
               [("行政处罚内容", "没收超过保质期食品，罚款人民币5000元。", {"lw": 230})],
               [("作出处罚决定的机关", "青岚县市场监督管理局", {"lw": 230})],
               [("作出处罚决定的日期", "2026年9月3日", {"lw": 230})]],
         ans={"标题": "=title", "行政处罚决定书文号": "@行政处罚决定书文号",
              "被处罚当事人": {"个人": {"姓名": "", "身份证号": ""}, "单位": {"名称": "@当事人名称", "负责人姓名": "@经营者"}},
              "主要违法违规事实(案由)": "@案由", "行政处罚依据": "@行政处罚依据", "行政处罚决定": "@行政处罚内容",
              "作出处罚决定的机关名称": "@作出处罚决定的机关", "作出处罚决定的日期": "@作出处罚决定的日期"},
         look="scan", seal="青岚县市场监督管理局",
         design="嵌套模板，个人一栏表上没有（空），案由取「案由」那一格，别填下面「违法事实及证据」的长句；长句要逐字对"),
    dict(title="南溪市卫生健康行政处罚案件信息公开表", sub="编号：（2026）047号",
         rows=[[("案件名称", "冯春梅未取得《医疗机构执业许可证》擅自执业案", {"lw": 200})],
               [("行政处罚决定书文号", "南卫医罚〔2026〕31号", {"lw": 200})],
               [("违法自然人姓名", "冯春梅", {"lw": 200}), ("身份证号", "3311**********0428", {"lw": 120})],
               [("违法事实", "2026年6月4日，卫生监督员在日常监督中发现当事人在南溪市柳岸路86号开展针灸推拿诊疗活动，未取得《医疗机构执业许可证》。", {"lw": 200})],
               [("行政处罚依据", "《医疗机构管理条例》第四十三条", {"lw": 200})],
               [("行政处罚内容", "警告，没收药品器械，罚款人民币3000元。", {"lw": 200})],
               [("作出处罚决定日期", "2026年7月15日", {"lw": 200})]],
         ans={"标题": "=title", "编号": "=sub", "案件名称": "@案件名称", "行政处罚决定书文号(编号)": "@行政处罚决定书文号",
              "行政处罚当事人基本情况": {"违法单位名称或违法自然人姓名": "@违法自然人姓名", "社会信用代码或组织机构代码": ""},
              "行政处罚内容": "@行政处罚内容", "作出行政处罚决定日期": "@作出处罚决定日期"},
         look="scan_gray", seal="南溪市卫生健康局",
         design="灰度复印件；当事人是个人，社会信用代码为空；编号在副标题里写成「编号：（2026）047号」，值是「（2026）047号」"),
    dict(title="员工入职登记表", sub="填表日期：2026年11月2日",
         rows=[[("姓名", "许晓雯"), ("性别", "女", {"lw": 80, "w": .5}), ("出生日期", "1999.03.17", {"lw": 120})],
               [("籍贯", "浙江丽水"), ("学历", "本科", {"lw": 80, "w": .5}), ("婚姻状况", "未婚", {"lw": 120})],
               [("毕业院校", "东川师范学院", {"w": 1.4}), ("专业", "市场营销", {"lw": 80})],
               [("联系电话", "138 0000 2716", {"w": 1.4}), ("应聘岗位", "品牌专员", {"lw": 120})],
               [("现住址", "杭州市拱墅区青柚路17号3幢502室")],
               [("紧急联系人", "许国平"), ("关系", "父女", {"lw": 80, "w": .6}), ("电话", "139 0000 5508", {"lw": 80})]],
         ans={"姓名": "@姓名", "性别": "@性别", "出生日期": "@出生日期", "学历": "@学历", "毕业院校": "@毕业院校",
              "联系电话": "@联系电话", "应聘岗位": "@应聘岗位", "紧急联系人": {"姓名": "@紧急联系人", "电话": "@电话"}},
         look="photo", hand=PEN, foot="本人承诺以上信息真实有效。　　签名：许晓雯",
         design="手填的登记表，两个电话（本人、紧急联系人）要分清；出生日期写成 1999.03.17 照抄"),
    dict(title="宿舍报修单", sub="No. 0012587",
         rows=[[("报修人", "蒋一帆"), ("宿舍号", "7号楼 412", {"lw": 110})],
               [("联系电话", "137 0000 8842"), ("报修时间", "11月20日 21:40", {"lw": 110})],
               [("报修内容", "卫生间水龙头关不紧一直滴水，阳台灯不亮")],
               [("维修人", ""), ("完成时间", "", {"lw": 110})]],
         ans={"报修人": "@报修人", "宿舍号": "@宿舍号", "联系电话": "@联系电话", "报修内容": "@报修内容", "维修人": "@维修人"},
         look="photo", hand=HANN,
         design="维修人、完成时间还空着（空值不计分）；宿舍号「7号楼 412」"),
    dict(title="青鸟速运　快递运单", sub="运单号 QN 7302 6118 4057",
         rows=[[("寄件人", "沈立", {"lw": 90}), ("电话", "136 0000 1189", {"lw": 70})],
               [("寄件地址", "南京市鼓楼区汉桥路218号", {"lw": 90})],
               [("收件人", "蔡思琪", {"lw": 90}), ("电话", "189 0000 6627", {"lw": 70, "nohand": True})],
               [("收件地址", "成都市武侯区桂溪街道锦苑路5号2单元1801", {"lw": 90})],
               [("物品", "书籍", {"lw": 90}), ("重量", "2.4kg", {"lw": 70, "nohand": True}), ("运费", "18元", {"lw": 70, "nohand": True})]],
         ans={"运单号": "QN 7302 6118 4057", "寄件人": {"姓名": "@寄件人", "地址": "@寄件地址"},
              "收件人": {"姓名": "@收件人", "地址": "@收件地址"}, "运费": "@运费"},
         look="photo_small", hand=WAWA,
         design="两个「电话」格不进模板；寄件和收件地址分开，运单号只填号码（不带「运单号」三字），字母和号码照抄"),
    dict(title="体检报告", sub="桐川健康体检中心",
         rows=[[("体检编号", "TJ26110700315"), ("体检日期", "2026-11-07")],
               [("姓名", "马俊"), ("性别", "男", {"lw": 80, "w": .4}), ("年龄", "34", {"lw": 80, "w": .4})],
               [("单位", "云帆物流有限公司"), ("部门", "仓储部")],
               [("套餐", "入职体检套餐（男）")],
               [("主检医师", "叶文"), ("总检日期", "2026-11-10")]],
         ans={"体检编号": "@体检编号", "姓名": "@姓名", "性别": "@性别", "年龄": "@年龄", "单位": "@单位",
              "体检日期": "@体检日期", "主检医师": "@主检医师"},
         look="scan", foot="温馨提示：本报告仅对本次体检负责，请妥善保管。",
         design="报告首页，体检日期 11-07 和总检日期 11-10 两个日期要分清"),
    dict(title="会议室预约单", sub="行政部",
         rows=[[("会议室", "3楼 云杉厅"), ("预约日期", "12月5日")],
               [("使用时段", "14:00—16:30"), ("参会人数", "12")],
               [("预约人", "邓可"), ("部门", "产品部")],
               [("设备需求", "投影、视频会议")]],
         ans={"会议室": "@会议室", "预约日期": "@预约日期", "使用时段": "@使用时段", "预约人": "@预约人"},
         look="photo", hand=YUPPY,
         design="手填，时段写 14:00—16:30 带长横线；人数 12 不在模板里"),
    dict(title="青藤摄影社2026年秋季招新报名表", sub="",
         rows=[[("姓名", "卢嘉怡"), ("学号", "2026031142")],
               [("学院", "外国语学院"), ("年级", "大一")],
               [("手机", "135 0000 7436"), ("邮箱", "jiayi.lu@campus.example")],
               [("有无相机", "有，微单"), ("意向部门", "外拍部")],
               [("自我介绍", "喜欢拍街景和猫，高中时在校刊做过摄影，希望多学一点后期。")]],
         ans={"姓名": "@姓名", "学号": "@学号", "学院": "@学院", "手机": "@手机", "邮箱": "@邮箱", "意向部门": "@意向部门"},
         look="photo", hand=HANN,
         design="手写邮箱和长学号，邮箱里的点和 @ 要逐个对"),
    dict(title="南溪市第三人民医院　处方笺", sub="普通",
         rows=[[("门诊号", "M2611180462"), ("科别", "呼吸内科", {"lw": 90})],
               [("姓名", "唐美兰"), ("性别", "女", {"lw": 90, "w": .5}), ("年龄", "58岁", {"lw": 80, "w": .5})],
               [("临床诊断", "急性支气管炎")],
               [("Rp", "1. 盐酸氨溴索片 30mg×20片　每次1片 一日3次\n2. 复方甘草口服溶液 100ml×1瓶　每次10ml 一日3次")],
               [("医师", "顾明远"), ("开具日期", "2026年11月18日")]],
         ans={"姓名": "@姓名", "性别": "@性别", "年龄": "@年龄", "科别": "@科别", "临床诊断": "@临床诊断",
              "医师": "@医师", "开具日期": "@开具日期"},
         look="photo", hand=XINGKAI,
         design="行楷手写的处方，药品明细不进模板；年龄带「岁」"),
    dict(title="访客车辆出入登记单", sub="青柚花园小区物业服务中心",
         rows=[[("车牌号", "浙A3K7Q9"), ("车辆颜色", "白")],
               [("来访人", "钟浩"), ("联系电话", "152 0000 3317")],
               [("被访住户", "9幢2单元703"), ("事由", "送货")],
               [("进入时间", "11-24 09:12"), ("离开时间", "11-24 09:55")],
               [("门岗值班", "老魏")]],
         ans={"车牌号": "@车牌号", "来访人": "@来访人", "被访住户": "@被访住户", "进入时间": "@进入时间", "离开时间": "@离开时间"},
         look="photo", hand=BAOLI,
         design="手写车牌「浙A3K7Q9」，字母数字混排；进出两个时间要分清"),
    dict(title="房屋租赁登记备案表", sub="备案编号：ZL-2026-04417",
         rows=[[("出租人", "邵建华"), ("证件号码", "3301**********2215", {"lw": 120})],
               [("出租人电话", "133 0000 6750")],
               [("承租人", "彭亦凡"), ("证件号码", "4201**********1863", {"lw": 120})],
               [("承租人电话", "177 0000 2048")],
               [("房屋坐落", "杭州市西湖区云栖路112号4幢1单元601室")],
               [("建筑面积", "68.5平方米"), ("用途", "居住", {"lw": 80})],
               [("租赁期限", "2026年10月1日至2027年9月30日")],
               [("月租金", "3800元"), ("押金", "3800元", {"lw": 80})]],
         ans={"备案编号": "=sub", "出租人": {"姓名": "@出租人", "电话": "@出租人电话"},
              "承租人": {"姓名": "@承租人", "电话": "@承租人电话"}, "房屋坐落": "@房屋坐落", "建筑面积": "@建筑面积",
              "租赁期限": "@租赁期限", "月租金": "@月租金", "押金": "@押金"},
         look="scan", seal="杭州市西湖区住房租赁服务站",
         design="11 个字段，出租人、承租人各有电话；月租金和押金都是 3800元"),
    dict(title="2026—2027学年校级奖学金申请表", sub="",
         rows=[[("姓名", "范雨萌"), ("学号", "2024110327"), ("性别", "女", {"lw": 80, "w": .4})],
               [("学院", "计算机学院"), ("专业班级", "软件工程2402")],
               [("申请等级", "一等奖学金"), ("综合测评排名", "3/96")],
               [("学年绩点", "3.86"), ("英语等级", "CET-6 571")],
               [("辅导员意见", "情况属实，同意推荐。")]],
         ans={"姓名": "@姓名", "学号": "@学号", "学院": "@学院", "专业班级": "@专业班级", "申请等级": "@申请等级",
              "综合测评排名": "@综合测评排名", "学年绩点": "@学年绩点"},
         look="scan", seal="东川理工大学计算机学院",
         design="排名写成 3/96 要照写；绩点 3.86 和英语 571 是干扰"),
    dict(title="实验室设备借用单", sub="",
         rows=[[("借用人", "白一凡"), ("所在课题组", "材料表征组")],
               [("设备名称", "便携式光谱仪"), ("设备编号", "SB-2023-0716")],
               [("借用日期", "2026.11.23"), ("预计归还", "2026.11.30")],
               [("用途", "外场样品测试")],
               [("管理员签字", "")]],
         ans={"借用人": "@借用人", "设备名称": "@设备名称", "设备编号": "@设备编号", "借用日期": "@借用日期",
              "预计归还日期": "@预计归还", "管理员": "@管理员签字"},
         look="photo", hand=PEN,
         design="管理员还没签（空值）；模板写「预计归还日期」，表上栏目是「预计归还」"),
    dict(title="东川市生态环境局行政处罚决定信息公开表", sub="",
         rows=[[("决定书文号", "东环罚字〔2026〕56号", {"lw": 190})],
               [("单位名称", "东川市汇丰印染有限公司", {"lw": 190})],
               [("统一社会信用代码", "91330700MA0000561T", {"lw": 190}), ("法定代表人", "沈国栋", {"lw": 120, "w": .5})],
               [("违法事实", "该公司废水处理设施未正常运行，总排口废水化学需氧量浓度超过排放标准1.8倍。", {"lw": 190})],
               [("处罚依据", "《中华人民共和国水污染防治法》第八十三条第（二）项", {"lw": 190})],
               [("处罚内容", "责令限制生产，罚款人民币二十八万元。", {"lw": 190})],
               [("执行情况", "已缴纳罚款", {"lw": 190})],
               [("处罚机关", "东川市生态环境局", {"lw": 190}), ("决定日期", "2026年10月21日", {"lw": 120, "w": .6})]],
         ans={"标题": "=title", "行政处罚决定书文号": "@决定书文号",
              "被处罚当事人": {"单位名称": "@单位名称", "统一社会信用代码": "@统一社会信用代码", "法定代表人": "@法定代表人"},
              "违法事实": "@违法事实", "行政处罚依据": "@处罚依据", "行政处罚决定": "@处罚内容",
              "作出处罚决定的机关名称": "@处罚机关", "作出处罚决定的日期": "@决定日期", "执行情况": "@执行情况"},
         look="photo_doc", seal="东川市生态环境局",
         design="12 个字段的大表，拍照有透视；罚款写成大写「二十八万元」；代码里 0 和 O 易混"),
    dict(title="借书证挂失申请", sub="南溪市图书馆",
         rows=[[("读者姓名", "汪晓"), ("读者证号", "NX0049271")],
               [("挂失原因", "遗失"), ("申请日期", "11月21日")]],
         ans={"读者姓名": "@读者姓名", "读者证号": "@读者证号"},
         look="photo", hand=WAWA,
         design="只要两个字段；证号字母加数字"),
    dict(title="停车收费票据", sub="云栖广场地下停车场",
         rows=[[("车牌号", "苏E8M26P")],
               [("入场时间", "2026-11-22 18:47")],
               [("出场时间", "2026-11-22 21:15")],
               [("停车时长", "2小时28分")],
               [("应收金额", "15.00元")]],
         ans={"车牌号": "@车牌号", "停车时长": "@停车时长", "金额": "@应收金额"},
         look="photo_small",
         design="小票，三个字段；入场、出场时间是干扰"),
    dict(title="收入证明", sub="",
         rows=[[("姓名", "曹文静"), ("身份证号", "3205**********3624")],
               [("工作单位", "苏州青禾智能科技有限公司")],
               [("职务", "测试工程师"), ("入职时间", "2022年7月")],
               [("月均税前收入", "人民币壹万贰仟元整（¥12,000.00）")]],
         ans={"姓名": "@姓名", "工作单位": "@工作单位", "职务": "@职务", "入职时间": "@入职时间", "月收入": "@月均税前收入"},
         look="scan", seal="苏州青禾智能科技有限公司", foot="特此证明。<br>（本证明仅用于办理个人贷款，不作其他用途）<br>证明单位（盖章）　　　联系人：人力资源部 徐女士　电话：0512-0000-3381<br>2026年11月25日",
         design="月收入格是大写加小写的整句，要整句照抄"),
    dict(title="犬只免疫登记卡", sub="青岚县动物疫病预防控制中心",
         rows=[[("犬主姓名", "苗春燕"), ("联系电话", "158 0000 9023")],
               [("犬名", "豆豆"), ("品种", "柯基")],
               [("毛色", "黄白"), ("性别", "母")],
               [("疫苗种类", "狂犬病灭活疫苗")],
               [("免疫日期", "2026年11月15日"), ("下次免疫", "2027年11月")]],
         ans={"犬主": {"姓名": "@犬主姓名", "电话": "@联系电话"}, "犬只": {"名字": "@犬名", "品种": "@品种", "毛色": "@毛色"},
              "免疫日期": "@免疫日期"},
         look="photo", hand=HANN,
         design="嵌套两组；免疫日期和下次免疫两个日期"),
]

LOOKS = {
    # (页宽, 字号, 扫描/拍照)
    "scan": dict(kind="scan"), "scan_gray": dict(kind="scan", gray=True),
    "photo": dict(kind="photo", w=980, fs=21, bg="desk"), "photo_small": dict(kind="photo", w=760, fs=20, bg="graydesk"),
    "photo_doc": dict(kind="photo", w=1060, fs=19, bg="whitedesk", size="1280x1100", sc=1.08),
}
PHOTO_TF = ["perspective(1500px) rotateX(6deg) rotateZ(-1.5deg)", "perspective(1500px) rotateY(5deg) rotateZ(1.2deg)",
            "perspective(1600px) rotateX(-5deg) rotateZ(2deg)", "perspective(1500px) rotateY(-6deg) rotateX(3deg)"]
PHOTO_BG = ["desk", "graydesk", "whitedesk", "cloth"]


def build_forms(start):
    rows = []
    for i, f in enumerate(FORMS):
        pid = f"ok{start + i:03d}"
        look = LOOKS[f["look"]]
        cells = cellmap(f["rows"])
        hand = f.get("hand")
        sub = f'<div class="fs" style="font-size:{"20" if look["kind"] == "scan" else "18"}px;margin-bottom:14px">{esc(f["sub"])}</div>' if f["sub"] else '<div style="height:14px"></div>'
        foot = f'<div class="foot" style="font-size:20px">{f["foot"]}</div>' if f.get("foot") else ""
        sl = seal(f["seal"], 20) if f.get("seal") else ""
        if look["kind"] == "scan":
            fs = 25
            obj = (f'<div class="pg" style="position:absolute;inset:0;padding:110px 100px">'
                   f'<div class="ft" style="font-size:38px;margin-bottom:10px">{esc(f["title"])}</div>{sub}'
                   f'{table(f["rows"], hand, 190, fs)}{foot}{sl}</div>')
            common.scan(pid, obj, FORM_CSS, gray=look.get("gray", False), rot=[0.35, -0.5, 0.2, -0.3][i % 4], size="1240x1500")
        else:
            fs = look["fs"]
            w = look["w"]
            obj = (f'<div class="pg pp" style="width:{w}px;padding:34px 36px 40px;position:relative">'
                   f'<div class="ft" style="font-size:{fs + 9}px;margin-bottom:6px">{esc(f["title"])}</div>{sub}'
                   f'{table(f["rows"], hand, 130 if w < 900 else 150, fs)}{foot}{sl}</div>')
            common.photo(pid, obj, FORM_CSS, bg=PHOTO_BG[i % 4], tf=PHOTO_TF[i % 4], size=look.get("size", "1280x960"),
                         sc=look.get("sc", 1.12), fx=common.light(110 + 25 * i, .15, .3) + common.glare(700, 200, 500, 300, .35))
        sub_val = f["sub"].split("：", 1)[1] if "：" in f["sub"] else f["sub"]
        ans = resolve(f["ans"], cells, f["title"])
        ans = json.loads(json.dumps(ans).replace('"=sub"', json.dumps(sub_val)))
        rows.append(common.row(pid, pid, common.kie_q(ans), "表单", "kie", f["design"],
                               answer=json.dumps(ans, ensure_ascii=False)))
    return rows


def build():
    rows = build_exams(1)
    rows += build_forms(len(rows) + 1)
    return rows
