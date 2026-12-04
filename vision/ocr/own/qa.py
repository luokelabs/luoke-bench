"""own_qa：照 OCRBench v2 中文四类出的题，图是自己做的。

| 类 | 题 | 判法（run_vision） |
|---|---|---|
| 文档问答 vqa | 25 | 答案（任一写法）在回答里，且前面没有否定 |
| 关键信息抽取 kie | 25 | 「从图中提取: A, B」，回 JSON；每个字段完全对的比例（不计空格） |
| 整页识别 page | 10 | 字准确率 |
| 手写答案 hand | 10 | 单选、多选、判断：答案在回答里；简答（长于 12 字）：字准确率 |

一页可以问几题，页名用这页第一题的 id。页面和答案出自同一份数据。人名、单位、号码全虚构。
"""
import json

from common import (BG, HANN, HEI, KAI, MONO, PAGE_PROMPT, PEN, SANS, SONG, WAWA, YUPPY, esc, glare, light, photo, scrawl,
                    row, scan, shadow, write)


# ------------------------------------------------------------------------------------------------ document pages

DOC_CSS = """
.pg{background:#fff;color:#1b1b1b;line-height:1.75}
.pg h1{font-family:%s;font-size:1.55em;text-align:center;margin:0 0 .6em;letter-spacing:.06em}
.pg h2{font-family:%s;font-size:1.08em;margin:.9em 0 .35em}
.pg p{text-indent:2em;margin:.2em 0}
.pg .l{margin:.2em 0}.pg .r{text-align:right;margin:.15em 0}.pg .c{text-align:center;margin:.15em 0}
.pg .s{color:#555;font-size:.88em}
.pg table{border-collapse:collapse;width:100%%;margin:.5em 0;font-size:.92em}
.pg td{border:1px solid #444;padding:.32em .6em;vertical-align:top}
.pg tr.h td{font-family:%s;background:#f1f1f1;text-align:center}
.pg td.n{text-align:right;font-family:%s}
""" % (HEI, HEI, HEI, SONG)


def docpage(blocks, w=780, fs=17, pad="52px 60px", font=SONG, extra=""):
    out = []
    for b in blocks:
        k = b[0]
        if k == "t":
            rows, hdr = b[1], (b[2] if len(b) > 2 else True)
            trs = []
            for i, r in enumerate(rows):
                tds = "".join(f'<td class="{"n" if hdr and c[:1].isdigit() and i else ""}">{esc(c)}</td>' for c in r)
                trs.append(f'<tr class="{"h" if hdr and i == 0 else ""}">{tds}</tr>')
            out.append("<table>" + "".join(trs) + "</table>")
        elif k in ("h1", "h2"):
            out.append(f"<{k}>{esc(b[1])}</{k}>")
        else:
            out.append(f'<div class="{k if k != "p" else ""}">{esc(b[1])}</div>' if k != "p" else f"<p>{esc(b[1])}</p>")
    return f'<div class="pg" style="width:{w}px;padding:{pad};font-family:{font};font-size:{fs}px;{extra}">{"".join(out)}</div>'


def doc_photo(pid, blocks, bg="desk", tf="perspective(1600px) rotateX(4deg) rotateZ(-1.2deg)", size="1080x1440", sc=1.18, w=780,
              fs=17, fx=None):
    fx = light() + glare(620, 160, 420, 300, 0.35) if fx is None else fx
    photo(pid, docpage(blocks, w=w, fs=fs, extra="min-height:1080px"), DOC_CSS + ".pg{box-shadow:0 14px 34px rgba(0,0,0,.45)}", bg=bg, tf=tf, size=size, sc=sc,
          fx=fx)


def doc_scan(pid, blocks, gray=False, rot=0.3, w=1000, fs=21):
    scan(pid, docpage(blocks, w=w, fs=fs, pad="90px 84px", extra="background:none"),
         DOC_CSS, size="1000x1414", rot=rot, gray=gray)


def money(x):
    return f"{x:,.2f}"


# ------------------------------------------------------------------------------------------------ 文档问答

def balance_sheet():
    cur = [("货币资金", 52318406.17, 48920113.64), ("交易性金融资产", 10000000.00, 15500000.00), ("应收票据", 3265880.00, 2904120.00),
           ("应收账款", 86447302.59, 79113845.26), ("预付款项", 7604215.90, 5882431.07), ("其他应收款", 1942668.33, 2117904.81),
           ("存货", 64871093.42, 58206377.15)]
    non = [("固定资产", 138021590.58, 142365017.92), ("在建工程", 21406775.00, 9830200.00), ("无形资产", 18553204.66, 19108417.30)]
    t = [["项目", "期末余额", "期初余额"], ["流动资产：", "", ""]]
    t += [[n, money(a), money(b)] for n, a, b in cur]
    ca, cb = sum(x[1] for x in cur), sum(x[2] for x in cur)
    t += [["流动资产合计", money(ca), money(cb)], ["非流动资产：", "", ""]]
    t += [[n, money(a), money(b)] for n, a, b in non]
    na, nb = sum(x[1] for x in non), sum(x[2] for x in non)
    t += [["非流动资产合计", money(na), money(nb)], ["资产总计", money(ca + na), money(cb + nb)]]
    return [("h1", "合并资产负债表"), ("c", "2026年9月30日"),
            ("l", "编制单位：远岫智能装备股份有限公司　　　　　　　　　单位：元"), ("t", t),
            ("s", "法定代表人：许望川　　主管会计工作负责人：童思嘉　　会计机构负责人：童思嘉")]


VQA = [
    # (builder, blocks, [(q, answers, design)])
    ("photo", [("h1", "个人简历"),
               ("t", [["姓名", "周以宁", "性别", "女"], ["出生年月", "1999.03", "籍贯", "安徽芜湖"],
                      ["电话", "138-0000-4172", "邮箱", "zhouyining@mail.example"], ["求职意向", "新媒体运营", "期望薪资", "8K–10K"],
                      ["到岗时间", "一周内到岗", "现居地", "杭州市西湖区"]], False),
               ("h2", "教育背景"), ("l", "2017.09–2021.06　江城师范大学　汉语言文学（本科）"),
               ("l", "主修课程：现代汉语、新闻写作、传播学概论、广告文案"),
               ("h2", "工作经历"), ("l", "2021.07–2023.12　杭州青禾文化传媒有限公司　内容编辑"),
               ("l", "负责公众号日常选题与排版，单篇最高阅读量12万；策划线下读书会18场。"),
               ("l", "2024.01–至今　绿芽亲子教育科技有限公司　新媒体运营"),
               ("l", "搭建短视频账号矩阵，半年内粉丝从3千增长到6.2万。"),
               ("h2", "技能证书"), ("l", "普通话二级甲等　全国计算机二级（MS Office）　英语六级"),
               ("h2", "自我评价"), ("p", "性格开朗，文字功底扎实，熟悉各类内容平台的推荐规则，能独立完成从选题、拍摄到复盘的整套流程。")],
     [("求职者毕业于哪一所大学？", ["江城师范大学"], "简历表格下方教育背景一行，学校名夹在时间和专业中间"),
      ("求职者什么时候可以到岗？", ["一周内到岗", "一周内"], "表格里「到岗时间」一格，旁边是期望薪资、现居地")]),
    ("scan", [("l", "青岚证券研究所　|　行业深度报告　|　第 24 页"),
              ("h2", "分析师声明"),
              ("p", "作者具有中国证券业协会授予的证券投资咨询执业资格，以勤勉的职业态度，独立、客观地出具本报告。报告所采用的数据均来自公开资料，分析逻辑基于作者的职业理解。"),
              ("l", "分析师：沈牧之　　执业证书编号：S0000521110003"),
              ("h2", "投资评级说明"),
              ("t", [["类别", "评级", "说明"],
                     ["公司评级", "买入", "未来6个月内公司股价相对大盘涨幅20%以上"],
                     ["", "增持", "未来6个月内公司股价相对大盘涨幅5%至20%"],
                     ["", "持有", "未来6个月内公司股价相对大盘涨跌幅在-5%至5%之间"],
                     ["", "减持", "未来6个月内公司股价相对大盘跌幅5%以上"],
                     ["行业评级", "强于大市", "未来6个月内行业指数相对大盘涨幅10%以上"],
                     ["", "中性", "未来6个月内行业指数相对大盘涨跌幅在-10%至10%之间"],
                     ["", "弱于大市", "未来6个月内行业指数相对大盘跌幅10%以上"]]),
              ("h2", "免责声明"),
              ("p", "本报告仅供青岚证券股份有限公司的客户使用。本公司不会因接收人收到本报告而视其为客户。本报告中的信息、意见仅供参考，不构成对任何人的投资建议。")],
     [("未来6个月内公司股价相对大盘涨幅在5%至20%之间，公司评级为？", ["增持"], "评级说明表里公司、行业两组七档，5%至20% 和 20%以上、10%以上容易看串行"),
      ("本报告分析师的执业证书编号是多少？", ["S0000521110003"], "14 位字母加数字，中间一串 0")]),
    ("photo", [("h1", "停水通知"), ("l", "尊敬的各位业主："),
               ("p", "因市政供水管网改造，接自来水公司通知，我小区将于2026年12月5日（星期六）8:00至17:00暂停供水，影响范围为3栋、5栋、7栋全体住户。"),
               ("p", "停水期间，物业将在北门岗亭旁设置临时供水点，请有需要的业主自带容器取水。恢复供水初期水质可能浑浊，请放水片刻后再使用。"),
               ("p", "如有疑问，请拨打物业服务热线0571-8000-2316。由此带来的不便，敬请谅解。"),
               ("r", "云栖苑物业服务中心"), ("r", "2026年12月2日")],
     [("停水期间临时供水点设在哪里？", ["北门岗亭旁", "北门岗亭"], "拍得有点斜的通知；地点在第二段中间"),
      ("这份通知是哪个单位发布的？", ["云栖苑物业服务中心", "云栖苑物业"], "落款在右下角，正文里还提到「自来水公司」，不是发布单位")]),
    ("scan", balance_sheet(),
     [("期末余额为7,604,215.90元的是哪个项目？", ["预付款项"], "金额在表中间，要从数字反查同一行的项目名"),
      ("期末货币资金是多少元？", ["52,318,406.17", "52318406.17"], "期末、期初两列挨着，要取左边期末那列")]),
    ("page5", None,
     [("这款水杯的额定功率是多少？", ["300W", "300瓦"], "参数表里功率、电压、温度档位几行都是带单位的数字"),
      ("水杯内胆是什么材质？", ["316不锈钢"], "参数表「内胆材质」一行；页面上方卖点也提到不锈钢但没写 316")]),
    ("page6", None,
     [("这张报销单是由哪个部门提出申请的？", ["市场推广部"], "手写填的表单，部门栏在左上，审批栏里还有财务部"),
      ("报销的住宿费是多少？", ["760.00", "760"], "明细表里交通费、住宿费、餐费三行手写金额")]),
    ("scan", [("h1", "2026年度城市更新论坛　会议议程"),
              ("c", "时间：2026年12月10日（周四）　　地点：临湖国际会议中心B厅"),
              ("t", [["时间", "内容", "主讲/主持"],
                     ["09:00–09:30", "签到入场", ""], ["09:30–09:45", "开幕致辞", "林佩瑶"],
                     ["09:45–10:40", "主旨演讲：老旧小区改造的资金逻辑", "许鹤年"],
                     ["10:40–11:50", "圆桌对话：街区更新中的居民参与", "主持：沈苇"], ["11:50–13:30", "午餐", ""],
                     ["13:30–14:30", "案例分享：从工业厂房到社区客厅", "赵一川"],
                     ["14:30–15:35", "专题报告：城市更新项目的运营收益测算", "顾承泽"], ["15:35–15:50", "茶歇", ""],
                     ["15:50–16:40", "分组研讨", "各组召集人"], ["16:40–17:00", "总结与闭幕", "林佩瑶"]]),
              ("s", "注：会议全程提供同声传译，请于签到处领取耳机。会务联系人：蒋晓禾 137-0000-6290")],
     [("14:30开始的专题报告由谁主讲？", ["顾承泽"], "议程表十行，14:30 既是上一场的结束也是这一场的开始"),
      ("茶歇安排在什么时间？", ["15:35"], "只有一次茶歇，在下午；回答 15:35–15:50 也算")]),
    ("photo", [("h1", "录用通知书"), ("l", "尊敬的何思远先生："),
               ("p", "感谢您对星河禾木科技有限公司的关注。经过面试评估，我们很高兴地通知您，您已被录用为我司数据分析师一职，具体安排如下："),
               ("l", "一、报到日期：2027年1月4日（星期一）上午9:30"),
               ("l", "二、报到地点：南京市建邺区江心路88号禾木大厦12层人力资源部"),
               ("l", "三、试用期：三个月，试用期月薪税前14,000元，转正后税前17,000元"),
               ("l", "四、报到时请携带：身份证原件、学历学位证书原件、离职证明、一寸照片两张"),
               ("p", "请于2026年12月15日前回复邮件确认是否接受本录用，逾期视为放弃。"),
               ("r", "星河禾木科技有限公司　人力资源部"), ("r", "2026年12月3日")],
     [("报到日期是哪一天？", ["1月4日", "2027-01-04", "2027-1-4", "2027.1.4"], "信里还有 12月15日（回复截止）、12月3日（落款）两个日期"),
      ("转正后的税前月薪是多少？", ["17,000", "17000", "1.7万"], "同一行先写试用期 14,000，后写转正 17,000")]),
    ("scan", [("h1", "滨江街道举办“邻里节”志愿服务集市"), ("c", "本报记者　陶闻溪"),
              ("p", "11月29日上午，滨江街道“邻里节”志愿服务集市在中心广场开市。理发、磨刀、家电维修、法律咨询等二十多个摊位一字排开，前来体验的居民络绎不绝。"),
              ("p", "活动现场，街道办事处副主任孟庆和宣布，自明年1月起，居民参加志愿服务累计满30小时，可凭积分兑换一次免费健康体检。“我们希望让每一份付出都被看见。”孟庆和说。"),
              ("p", "家住江悦社区的退休教师邵敏华已经连续三年参加集市，她负责的“老人手机课堂”摊位前排起了长队。邵敏华表示，很多老人想学视频通话，却不好意思问子女，“在这里学，大家一起问，就没那么难为情了。”"),
              ("p", "据统计，今年以来滨江街道新增注册志愿者1,260人，累计开展服务活动430余场。")],
     [("谁宣布了志愿服务积分可以兑换免费健康体检？", ["孟庆和"], "报道里有记者、副主任、退休教师三个人名"),
      ("志愿服务累计满多少小时可以兑换体检？", ["30小时", "三十小时", "30个小时", "三十个小时"], "段落里数字多：11月29日、二十多个、1,260人、430余场")], True),
    ("scan", [("h1", "关于调整城乡居民医疗保险门诊待遇的通知"), ("l", "各区医疗保障分局、各定点医疗机构："),
              ("p", "为进一步减轻参保人员门诊医疗费用负担，经研究，自2027年1月1日起，对城乡居民医疗保险普通门诊待遇作如下调整："),
              ("l", "一、在社区卫生服务中心（乡镇卫生院）就诊的，政策范围内费用报销比例由80%提高到90%。"),
              ("l", "二、在二级定点医疗机构就诊的，报销比例为65%；在三级定点医疗机构就诊的，报销比例为50%。"),
              ("l", "三、普通门诊年度最高支付限额由1,500元提高到2,000元。"),
              ("l", "四、本通知未尽事宜，按原有规定执行。"),
              ("r", "临川市医疗保障局"), ("r", "2026年11月20日")],
     [("在社区卫生服务中心就诊，调整后的报销比例是多少？", ["90%"], "同一句里有调整前 80% 和调整后 90%，下一条还有 65%、50%"),
      ("普通门诊年度最高支付限额调整为多少？", ["2,000元", "2000元", "2000"], "由 1,500 元提高到 2,000 元，要取后面那个")]),
    ("scan", [("h2", "3.2　四季度各地居民消费信心"),
              ("p", "从抽样结果看，四季度多数城市居民消费信心较三季度有所回升，其中长沙、成都升幅明显；合肥11月短暂回落后于12月企稳。"),
              ("c", "表3　部分城市居民消费信心指数（2026年第四季度）"),
              ("t", [["城市", "10月", "11月", "12月"], ["成都", "52.4", "51.9", "53.1"], ["西安", "49.6", "50.2", "50.8"],
                     ["长沙", "51.1", "52.7", "54.3"], ["合肥", "50.5", "48.7", "49.9"], ["昆明", "47.8", "49.2", "51.6"]]),
              ("s", "注：指数以50为荣枯线，高于50表示信心偏强。数据来源：远望消费研究院抽样调查。")],
     [("表中数字48.7是哪个城市的数据？", ["合肥"], "5×3 的数字表，要从数字反查行"),
      ("长沙12月的消费信心指数是多少？", ["54.3"], "行列交叉；同一行还有 51.1、52.7")], True),
    ("photo", [("h1", "致家长的一封信"), ("c", "——2027年寒假安排"), ("l", "尊敬的家长："),
               ("p", "根据区教育局校历安排，我校2027年寒假时间为1月23日至2月15日，共24天。2月16日（星期二）学生返校报到，2月17日正式上课。"),
               ("p", "寒假期间，请家长督促孩子合理安排作息，每天户外活动不少于1小时；外出注意交通安全，不到无人看管的水域、冰面玩耍。"),
               ("p", "各年级寒假作业清单已发至班级群，请于返校当天交给班主任。"),
               ("r", "枫林路小学"), ("r", "2027年1月18日")],
     [("学生哪天返校报到？", ["2月16日", "2027年2月16日"], "同一段有 1月23日、2月15日、2月16日、2月17日四个日期"),
      ("今年寒假一共多少天？", ["24天", "二十四天"], "天数直接写在信里")]),
    ("photo", [("h1", "产品保修卡"),
               ("t", [["产品名称", "智能扫地机器人", "产品型号", "RX-560"], ["机身编号", "RX56026110813", "购买日期", "2026年11月8日"],
                      ["购买门店", "青溪家电城和平店", "用户姓名", "柏子游"], ["联系电话", "139-0000-5826", "", ""]], False),
               ("h2", "保修条款"),
               ("l", "1. 自购买之日起，主机保修两年，电池保修一年，滚刷、边刷、滤网等耗材不在保修范围内。"),
               ("l", "2. 保修期内凭本卡及购买凭证享受免费维修；人为损坏、私自拆机的不予保修。"),
               ("l", "3. 售后服务热线：400-000-3721（每天9:00–21:00）。"),
               ("r", "请妥善保管本卡，遗失不补")],
     [("这台扫地机的电池保修多长时间？", ["一年", "1年", "12个月"], "同一句里主机两年、电池一年，耗材不保")]),
]


def page5(pid):
    params = [("品名", "便携电热水杯"), ("型号", "QH-T26"), ("容量", "400ml"), ("额定功率", "300W"), ("额定电压", "220V~50Hz"),
              ("温度档位", "45℃/55℃/85℃/100℃"), ("内胆材质", "316不锈钢"), ("净重", "约0.62kg"), ("保修", "整机保修12个月")]
    trs = "".join(f"<tr><td>{esc(k)}</td><td>{esc(v)}</td></tr>" for k, v in params)
    body = f"""<div class="ph"><div class="img"><div class="cup"></div><div class="tag">出门在外，也能喝上热水</div></div>
<div class="tt">便携电热水杯 400ml 可调温 旅行款</div><div class="pr">¥<b>129</b><s>¥169</s><span>已售 2,184</span></div>
<div class="sel">卖点：不锈钢内胆 · 四档控温 · 一键烧水</div>
<div class="sec">产品参数</div><table>{trs}</table></div>"""
    css = f"""body{{background:#f2f2f2;font-family:{SANS}}}.ph{{width:620px;margin:0 auto;background:#fff;min-height:100%}}
.img{{height:330px;background:linear-gradient(160deg,#e9eef3,#c9d3dc);position:relative}}
.cup{{position:absolute;left:250px;top:50px;width:120px;height:230px;border-radius:24px 24px 30px 30px;background:linear-gradient(90deg,#7b8794,#dfe5ea 45%,#8d99a6)}}
.tag{{position:absolute;left:24px;bottom:22px;font-size:22px;color:#33414f;font-weight:600}}
.tt{{font-size:22px;font-weight:600;padding:18px 22px 6px}}.pr{{color:#e4393c;padding:0 22px;font-size:18px}}.pr b{{font-size:32px}}
.pr s{{color:#999;font-size:15px;margin-left:10px}}.pr span{{float:right;color:#999;font-size:14px;margin-top:14px}}
.sel{{margin:12px 22px;padding:10px 12px;background:#fff6ec;color:#a15c1c;font-size:15px;border-radius:6px}}
.sec{{font-size:19px;font-weight:600;padding:14px 22px 8px;border-top:8px solid #f2f2f2}}
table{{width:576px;margin:0 22px 24px;border-collapse:collapse;font-size:16px}}td{{border-bottom:1px solid #eee;padding:9px 6px}}td:first-child{{color:#888;width:150px}}"""
    write(pid, "620x980", css, body)


def page6(pid):
    rows = [("交通费", "642.00", "4"), ("住宿费", "760.00", "2"), ("餐费", "186.50", "1")]
    h = f'style="font-family:{PEN};color:#1d3f8f;font-size:21px"'
    trs = "".join(f"<tr><td>{n}</td><td {h}>{a}</td><td {h}>{c}</td></tr>" for n, a, c in rows)
    obj = f"""<div class="f"><div class="t">费 用 报 销 单</div>
<div class="m"><span>报销部门：<i {h}>市场推广部</i></span><span>报销人：<i {h}>叶知秋</i></span><span>日期：<i {h}>2026年11月18日</i></span></div>
<table><tr><td class="k">报销事由</td><td colspan="2" {h}>参加华东区客户答谢会差旅</td></tr>
<tr class="hd"><td>费用项目</td><td>金额（元）</td><td>单据张数</td></tr>{trs}
<tr><td>合计</td><td {h}>1,588.50</td><td {h}>7</td></tr>
<tr><td>大写金额</td><td colspan="2" {h}>壹仟伍佰捌拾捌元伍角</td></tr></table>
<div class="sg"><span>部门负责人：<i {h}>陆川</i></span><span>财务部审核：<i {h}>韩</i></span><span>领款人：<i {h}>叶知秋</i></span></div></div>"""
    css = f""".f{{width:860px;background:#fbfaf5;padding:34px 40px;font-family:{SONG};color:#222;font-size:17px;box-shadow:0 12px 30px rgba(0,0,0,.45)}}
.t{{text-align:center;font-size:28px;font-weight:700;letter-spacing:6px;margin-bottom:18px;font-family:{HEI}}}.m{{display:flex;justify-content:space-between;margin-bottom:10px}}
i{{font-style:normal}}table{{width:100%;border-collapse:collapse}}td{{border:1.5px solid #333;padding:9px 12px;height:46px}}.hd td{{text-align:center;background:#eee}}
.k{{width:160px}}.sg{{display:flex;justify-content:space-between;margin-top:16px}}"""
    photo(pid, obj, css, bg="graydesk", tf="perspective(1500px) rotateX(8deg) rotateZ(1.5deg)", fx=light(150) + shadow(900, 600, 500, 400, .3))


VQA_BUILDERS = {"page5": page5, "page6": page6}

# ------------------------------------------------------------------------------------------------ 关键信息抽取（票据）

RC_CSS = f""".rc{{background:#fbf9f3;color:#2a2a2a;font-family:{MONO};font-size:17px;line-height:1.65;padding:22px 24px;box-shadow:0 10px 26px rgba(0,0,0,.45)}}
.rc .c{{text-align:center}}.rc .b{{font-weight:700;font-size:21px}}.rc .hr{{border-top:1.5px dashed #888;margin:6px 0}}.rc .sm{{font-size:14px;color:#555}}
.rc .kv{{display:flex;justify-content:space-between;align-items:baseline}}
.fp{{font-family:{SONG};color:#24418f;padding:20px 26px;box-shadow:0 10px 26px rgba(0,0,0,.45);font-size:17px;line-height:1.7}}
.fp .tt{{text-align:center;font-size:24px;font-weight:700;letter-spacing:3px}}.fp b{{color:#111;font-family:{MONO};font-weight:400}}
"""


def rc(lines, w=420):
    """Thermal receipt; lines: str (left), ('c', s) centred, ('b', s) bold centred, ('kv', k, v), '-' rule, ('sm', s)."""
    out = []
    for x in lines:
        if x == "-":
            out.append('<div class="hr"></div>')
        elif isinstance(x, str):
            out.append(f"<div>{esc(x)}</div>")
        elif x[0] == "kv":
            out.append(f'<div class="kv"><span>{esc(x[1])}</span><span>{esc(x[2])}</span></div>')
        else:
            cls = {"c": "c", "b": "c b", "sm": "sm"}[x[0]]
            out.append(f'<div class="{cls}">{esc(x[1])}</div>')
    return f'<div class="rc" style="width:{w}px">{"".join(out)}</div>'


def rphoto(pid, obj, bg="desk", rot=-2, fx=None, sc=1.3):
    photo(pid, obj, RC_CSS, bg=bg, tf=f"perspective(1400px) rotateX(6deg) rotateZ({rot}deg)", sc=sc,
          fx=light() + glare(700, 200, 380, 260, .3) if fx is None else fx)


def k_fixed(pid, code, no, amount, color="#24418f", paper="#eef3fb"):
    obj = f"""<div class="fp" style="width:560px;background:{paper};color:{color}"><div class="tt">临川市通用定额发票</div>
<div style="text-align:center;letter-spacing:8px">发　票　联</div>
<div style="display:flex;justify-content:space-between;margin-top:8px"><span>发票代码 <b>{code}</b></span></div>
<div>发票号码 <b>{no}</b></div>
<div style="text-align:center;font-size:46px;font-weight:700;letter-spacing:10px;margin:14px 0;font-family:{KAI}">{amount}</div>
<div style="display:flex;justify-content:space-between;font-size:14px"><span>（手写无效）</span><span>临川市税务局监制</span></div></div>"""
    rphoto(pid, obj, rot=-3)


def k_taxi(pid, f):
    obj = rc([("b", "临川市出租汽车专用发票"), ("kv", "发票代码", "136011920031"), ("kv", "发票号码", "20583714"), "-",
              ("kv", "车号", f["车号"]), ("kv", "证号", "027413"), ("kv", "日期", "2026-11-27"), ("kv", "上车", f["上车"]),
              ("kv", "下车", f["下车"]), ("kv", "单价(元)", "2.30"), ("kv", "里程(km)", f["里程"]), ("kv", "等候", "00:03:15"),
              ("kv", "金额(元)", f["金额"]), "-", ("sm", "监督电话 0794-800-1234")], w=380)
    rphoto(pid, obj, rot=1)


def k_toll(pid, f):
    obj = f"""<div class="fp" style="width:600px;background:#fdf6ee;color:#7b2f1d"><div class="tt">临川市车辆通行费专用票据</div>
<div style="display:flex;justify-content:space-between"><span>票据代码 <b>{f['发票代码']}</b></span><span>票据号码 <b>{f['发票号码']}</b></span></div>
<div style="display:grid;grid-template-columns:1fr 1fr;gap:4px 20px;margin-top:10px">
<span>入口：<b>{f['入口']}</b></span><span>出口：<b>{f['出口']}</b></span><span>车型：<b>{f['车型']}</b></span><span>金额(元)：<b>{f['金额']}</b></span>
<span>收费员：<b>0726</b></span><span>时间：<b>2026-11-22 18:04</b></span></div></div>"""
    rphoto(pid, obj, bg="graydesk", rot=-1.5)


def k_parking(pid, f):
    obj = rc([("b", "云栖广场停车场"), ("c", "临时停车凭证"), "-", ("kv", "车牌号", f["车牌号"]), ("kv", "入场时间", f["入场时间"]),
              ("kv", "出场时间", "2026-11-30 16:47:09"), ("kv", "停车时长", "3小时41分"), ("kv", "应收", "15.00"), ("kv", "实收", f["实收"]),
              "-", ("sm", "首小时5元，之后每小时3元，当日封顶30元"), ("c", "请妥善保管 遗失按当日最高收费")], w=470)
    rphoto(pid, obj, bg="cloth", rot=1, sc=1.2)


def k_train(pid, f):
    obj = f"""<div style="width:620px;background:linear-gradient(135deg,#dfeefa,#c4dff3);border-radius:10px;padding:20px 30px;font-family:{SANS};color:#123;box-shadow:0 10px 26px rgba(0,0,0,.45)">
<div style="color:#b22;font-family:{MONO};font-size:16px">G026E041873　　　检票：12A</div>
<div style="display:flex;justify-content:space-between;align-items:flex-end;margin-top:8px"><span style="font-size:30px">{f['出发站']}</span>
<span style="font-size:24px;font-weight:700">{f['车次']} →</span><span style="font-size:30px">{f['到达站']}</span></div>
<div style="display:flex;justify-content:space-between;font-size:20px;margin-top:8px"><span>2026年12月12日 07:48开</span><span>{f['座位号']}</span></div>
<div style="display:flex;justify-content:space-between;font-size:20px"><span>{f['票价']}</span><span>二等座</span></div>
<div style="font-size:16px;margin-top:8px">限乘当日当次车</div><div style="font-size:17px;margin-top:6px">3601**********2416　舒*宁</div>
<div style="font-size:14px;color:#456;margin-top:8px">买票请到滨海城际铁路官方渠道　　报销凭证 遗失不补</div></div>"""
    rphoto(pid, obj, bg="desk", rot=-2.5)


def k_bus(pid, f):
    obj = rc([("b", "临川长途汽车客运站"), ("c", "客　票"), "-", ("kv", "发车日期", "2026-12-20"), ("kv", "发车时间", f["发车时间"]),
              ("kv", "到站", "宜黄"), ("kv", "座号", "23"), ("kv", "检票口", f["检票口"]), ("kv", "票价(元)", f["票价"]), "-",
              ("sm", "请提前20分钟到检票口检票"), ("sm", "票号 KY2612200388")], w=340)
    rphoto(pid, obj, bg="graydesk", rot=-1)


def k_meal(pid, f):
    obj = rc([("b", "山野小馆（临川店）"), ("c", "结账单"), ("kv", "单号", f["单号"]), ("kv", "桌号", f["桌号"]), ("kv", "人数", "4"),
              ("kv", "时间", "2026-11-27 19:52"), "-", ("kv", "小炒黄牛肉 x1", "68.00"), ("kv", "剁椒鱼头 x1", "88.00"),
              ("kv", "手撕包菜 x1", "26.00"), ("kv", "米酒 x2", "36.00"), ("kv", "米饭 x4", "12.00"), ("kv", "酸辣汤 x1", "56.00"),
              "-", ("kv", "合计", "286.00"), ("kv", "优惠", "-20.00"), ("kv", "实付", f["实付"]), "-", ("c", "谢谢光临")], w=430)
    rphoto(pid, obj, bg="desk", rot=0.8, sc=1.08)


def k_einvoice(pid, f):
    body = f"""<div class="iv"><div class="ttl">电子发票（普通发票）</div>
<div class="meta">发票号码：<b>{f['发票号码']}</b><br>开票日期：<b>{f['开票日期']}</b></div>
<table class="pt"><tr><td class="v">购<br>买<br>方</td><td>名称：临川云帆网络科技有限公司<br>统一社会信用代码：91361000MA00000Y2K</td>
<td class="v">销<br>售<br>方</td><td>名称：{f['销售方名称']}<br>统一社会信用代码：913610000000000ABC</td></tr></table>
<table class="it"><tr class="th"><td>项目名称</td><td>规格型号</td><td>单位</td><td>数量</td><td>单价</td><td>金额</td><td>税率</td><td>税额</td></tr>
<tr><td>*茶*绿茶</td><td>250g</td><td>盒</td><td>4</td><td>212.39</td><td>849.56</td><td>13%</td><td>110.44</td></tr>
<tr><td>合　　计</td><td></td><td></td><td></td><td></td><td>¥849.56</td><td></td><td>¥110.44</td></tr>
<tr><td>价税合计（大写）</td><td colspan="4">{f['价税合计（大写）']}</td><td colspan="3">（小写）¥960.00</td></tr></table>
<div class="sg">开票人：吴**</div></div>"""
    css = f"""body{{background:#808086;display:flex;align-items:center;justify-content:center}}
.iv{{background:#fff;width:1160px;padding:26px 30px;color:#8b3a2a;font-family:{SONG};position:relative}}
.ttl{{text-align:center;font-size:26px;font-weight:700;letter-spacing:4px;border-bottom:3px double #8b3a2a;width:360px;margin:0 auto 18px;padding-bottom:4px}}
.meta{{position:absolute;right:30px;top:26px;font-size:15px;line-height:1.8}}.meta b{{color:#222;font-family:{MONO};font-weight:400}}
table{{width:100%;border-collapse:collapse;font-size:15px}}td{{border:1px solid #c98a7a;padding:7px 8px;color:#222}}
.pt td{{height:80px;line-height:1.8}}.pt .v{{width:30px;text-align:center;color:#8b3a2a;line-height:1.2}}.it .th td{{color:#8b3a2a;text-align:center}}
.sg{{font-size:14px;margin-top:10px}}"""
    write(pid, "1280x640", css, body)


def k_express(pid, f):
    obj = f"""<div style="width:640px;background:#fff;font-family:{SANS};font-size:17px;color:#111;border:2px solid #111;box-shadow:0 10px 26px rgba(0,0,0,.45)">
<div style="display:flex;justify-content:space-between;align-items:center;padding:10px 16px;border-bottom:2px solid #111"><b style="font-size:26px">迅鹿速运</b><span>标准快递</span></div>
<div style="padding:10px 16px;border-bottom:2px solid #111"><div style="height:56px;background:repeating-linear-gradient(90deg,#111 0 3px,#fff 3px 5px,#111 5px 6px,#fff 6px 10px)"></div>
<div style="text-align:center;font-family:{MONO};font-size:20px;letter-spacing:2px">运单号 {f['运单号']}</div></div>
<div style="padding:10px 16px;border-bottom:2px solid #111"><b>收</b>　{f['收件人']}　{f['收件人电话']}<br>江西省临川市文昌区青云路218号锦绣花园6栋1502</div>
<div style="padding:10px 16px;font-size:15px"><b>寄</b>　{f['寄件人']}　135****0417<br>浙江省杭州市余杭区梧桐街77号</div>
<div style="padding:6px 16px;border-top:2px solid #111;font-size:14px">物品：衣物　　重量：1.2kg　　已验视</div></div>"""
    rphoto(pid, obj, bg="cloth", rot=-2)


def k_hospital(pid, f):
    obj = f"""<div class="fp" style="width:680px;background:#fff;color:#a12a2a;font-size:16px"><div class="tt" style="font-size:22px">临川市第二人民医院</div>
<div style="text-align:center">门诊收费票据（电子）</div>
<div style="display:flex;justify-content:space-between;margin-top:8px"><span>姓名：<b>钟雨桐</b></span><span>业务流水号：<b>{f['业务流水号']}</b></span></div>
<table style="width:100%;border-collapse:collapse;margin-top:6px">{''.join(f'<tr><td style="border:1px solid #d99;padding:4px 8px">{a}</td><td style="border:1px solid #d99;padding:4px 8px;text-align:right"><b>{b}</b></td></tr>' for a, b in [('西药费', '126.40'), ('检查费', '210.00'), ('治疗费', '45.00')])}</table>
<div>合计：<b>{f['合计']}</b></div>
<div>医保统筹支付：<b>152.56</b>　个人账户支付：<b>0.00</b>　个人现金支付：<b>{f['个人现金支付']}</b></div>
<div style="font-size:14px;margin-top:6px">开票日期：2026-11-25　收款人：0418</div></div>"""
    rphoto(pid, obj, bg="whitedesk", rot=1)


def k_fuel(pid, f):
    obj = rc([("b", "青岚能源南湖加油站"), ("c", "加油凭条"), "-", ("kv", "油品", f["油品"]), ("kv", "油枪", "6"),
              ("kv", "升数", f["升数"]), ("kv", "单价", "7.12"), ("kv", "金额", f["金额"]), "-", ("kv", "交易时间", "2026-11-28 07:31"),
              ("sm", "流水号 0619 2611 2800 3317")], w=400)
    rphoto(pid, obj, bg="graydesk", rot=1)


def k_movie(pid, f):
    obj = rc([("b", "星幕影城（南湖店）"), ("c", "电影票"), "-", ("c", "《远山的回声》"), ("kv", "影厅", f["影厅"]),
              ("kv", "座位", f["座位"]), ("kv", "场次", "2026-12-06 19:35"), ("kv", "票价", f["票价"]), "-", ("sm", "请提前十分钟入场")], w=420)
    rphoto(pid, obj, bg="dark", rot=-1, fx=glare(400, 250, 500, 400, .25))


def k_market(pid, f):
    obj = rc([("b", "邻家优选超市"), ("c", "购物小票"), "-", ("kv", "苹果 1.35kg", "17.55"), ("kv", "鸡蛋 30枚", "26.80"),
              ("kv", "酱油 500ml", "12.90"), ("kv", "抽纸 6包", "19.90"), ("kv", "牛奶 1L", "10.15"), "-", ("kv", "应付金额", f["应付金额"]),
              ("kv", "现金", "100.00"), ("kv", "找零", f["找零"]), "-", ("c", "谢谢惠顾")], w=420)
    rphoto(pid, obj, bg="desk", rot=-1)


def k_water(pid, f):
    obj = f"""<div class="fp" style="width:620px;background:#f3f8f5;color:#1f5a3c"><div class="tt" style="font-size:22px">临川清源水务有限公司</div>
<div style="text-align:center">水费缴费通知单</div>
<div style="display:grid;grid-template-columns:1fr 1fr;gap:4px 20px;margin-top:10px">
<span>户号：<b>{f['户号']}</b></span><span>用户名：<b>程*</b></span><span>上期读数：<b>1286</b></span><span>本期读数：<b>1304</b></span>
<span>本期用水量：<b>18吨</b></span><span>单价：<b>3.40元/吨</b></span><span>应缴金额（元）：<b>{f['应缴金额']}</b></span><span>缴费截止：<b>2026-12-25</b></span></div></div>"""
    rphoto(pid, obj, bg="whitedesk", rot=2)


KIE = [
    (lambda p: k_fixed(p, "136012680021", "07419352", "贰元整"),
     [("从图中提取: 发票号码, 金额", {"发票号码": "07419352", "金额": "贰元整"}, "定额发票，金额只印大写"),
      ("从图中提取: 发票代码，并按json格式返回", {"发票代码": "136012680021"}, "12 位代码和 8 位号码挨着")]),
    (lambda p: k_taxi(p, {"车号": "赣F T3628", "上车": "08:42", "下车": "09:11", "里程": "12.6", "金额": "36.80"}),
     [("从图中提取: 车号, 里程, 金额", {"车号": "赣F T3628", "里程": "12.6", "金额": "36.80"}, "热敏纸出租车票，单价、等候时间也是数字"),
      ("从图中提取: 上车, 下车", {"上车": "08:42", "下车": "09:11"}, "两个时间挨着，别对调")]),
    (lambda p: k_toll(p, {"发票代码": "136021870014", "发票号码": "30927516", "入口": "青峰", "出口": "南岭东", "车型": "一型车", "金额": "15"}),
     [("从图中提取: 入口, 出口, 金额", {"入口": "青峰", "出口": "南岭东", "金额": "15"}, "过路费票据，入口出口并排"),
      ("从图中提取: 发票号码, 车型，并按json格式返回", {"发票号码": "30927516", "车型": "一型车"}, "票面写的是「票据号码」，题里叫发票号码")]),
    (lambda p: k_parking(p, {"车牌号": "浙A 7M2K5", "入场时间": "2026-11-30 13:05:22", "实收": "15.00"}),
     [("从图中提取: 车牌号, 实收", {"车牌号": "浙A 7M2K5", "实收": "15.00"}, "停车凭证，应收实收同额"),
      ("从图中提取: 入场时间", {"入场时间": "2026-11-30 13:05:22"}, "入场、出场两个时间到秒")]),
    (lambda p: k_train(p, {"车次": "C5302", "出发站": "南湖东站", "到达站": "青川北站", "座位号": "05车12F号", "票价": "68.5元"}),
     [("从图中提取: 车次, 检票口，并按json格式返回", {"车次": "C5302", "检票口": "12A"}, "检票口在左上角票号那一行；车票上还有票价、座位号、身份证号"),
      ("从图中提取: 出发站, 到达站, 座位号", {"出发站": "南湖东站", "到达站": "青川北站", "座位号": "05车12F号"}, "左边出发右边到达")]),
    (lambda p: k_bus(p, {"发车时间": "14:20", "检票口": "7", "票价": "42.00"}),
     [("从图中提取: 发车时间, 检票口, 票价", {"发车时间": "14:20", "检票口": "7", "票价": "42.00"}, "座号 23 和检票口 7 挨着")]),
    (lambda p: k_meal(p, {"单号": "2611270093", "桌号": "A08", "实付": "266.00"}),
     [("从图中提取: 桌号, 实付", {"桌号": "A08", "实付": "266.00"}, "合计 286.00、优惠 -20.00、实付 266.00 三行"),
      ("从图中提取: 单号", {"单号": "2611270093"}, "10 位数字")]),
    (lambda p: k_einvoice(p, {"发票号码": "26362000000731905418", "开票日期": "2026年11月26日", "销售方名称": "赣南绿岭茶业有限公司",
                              "价税合计（大写）": "玖佰陆拾圆整"}),
     [("从图中提取: 发票号码, 开票日期", {"发票号码": "26362000000731905418", "开票日期": "2026年11月26日"}, "20 位发票号码，中间一串 0"),
      ("从图中提取: 销售方名称, 价税合计（大写）", {"销售方名称": "赣南绿岭茶业有限公司", "价税合计（大写）": "玖佰陆拾圆整"}, "购买方、销售方并排，别拿错")]),
    (lambda p: k_express(p, {"运单号": "XL662041873302", "收件人": "汤明川", "收件人电话": "136****8821", "寄件人": "卢小满"}),
     [("从图中提取: 运单号, 收件人", {"运单号": "XL662041873302", "收件人": "汤明川"}, "条码下的运单号，字母加 12 位数字"),
      ("从图中提取: 寄件人, 收件人电话", {"寄件人": "卢小满", "收件人电话": "136****8821"}, "收件、寄件两栏都有人名和电话")]),
    (lambda p: k_hospital(p, {"业务流水号": "MZ2611250417", "合计": "381.40", "个人现金支付": "228.84"}),
     [("从图中提取: 合计, 个人现金支付", {"合计": "381.40", "个人现金支付": "228.84"}, "医保统筹、个人账户、个人现金三种支付在一行"),
      ("从图中提取: 业务流水号", {"业务流水号": "MZ2611250417"}, "字母开头的流水号")]),
    (lambda p: k_fixed(p, "136012680031", "11683025", "壹拾圆", color="#2f6b2f", paper="#eef7ec"),
     [("从图中提取: 金额", {"金额": "壹拾圆"}, "定额发票，只印大写「壹拾圆」")]),
    (lambda p: k_fuel(p, {"油品": "92#汽油", "升数": "38.62", "金额": "274.97"}),
     [("从图中提取: 油品, 升数, 金额", {"油品": "92#汽油", "升数": "38.62", "金额": "274.97"}, "单价 7.12 和升数、金额挨着")]),
    (lambda p: k_movie(p, {"影厅": "5号激光厅", "座位": "8排12座", "票价": "45.00"}),
     [("从图中提取: 影厅, 座位", {"影厅": "5号激光厅", "座位": "8排12座"}, "暗处拍的电影票"),
      ("从图中提取: 票价，并按json格式返回", {"票价": "45.00"}, "场次时间里也有数字")]),
    (lambda p: k_market(p, {"应付金额": "87.30", "找零": "12.70"}),
     [("从图中提取: 应付金额, 找零", {"应付金额": "87.30", "找零": "12.70"}, "五样商品加起来是应付，现金 100 减应付是找零")]),
    (lambda p: k_water(p, {"户号": "0307216548", "应缴金额": "61.20"}),
     [("从图中提取: 户号, 应缴金额", {"户号": "0307216548", "应缴金额": "61.20"}, "户号以 0 开头；读数、单价都是数字")]),
]

# ------------------------------------------------------------------------------------------------ 整页识别

PAGE_CSS = f""".pn{{position:relative;overflow:hidden}}"""


def pg_panel(pid, title, items, colors=("#f6efe6", "#7a4a2a")):
    """E-commerce detail panel: big title, then numbered selling points (head + two lines)."""
    lines = [title]
    blocks = []
    for h, a, b in items:
        lines += [h, a, b]
        blocks.append(f'<div class="it"><div class="h">{esc(h)}</div><div>{esc(a)}</div><div>{esc(b)}</div></div>')
    body = f'<div class="pn"><div class="t">{esc(title)}</div><div class="g">{"".join(blocks)}</div></div>'
    css = f"""body{{background:{colors[0]};font-family:{SANS};color:{colors[1]}}}.pn{{padding:50px 56px}}
.t{{font-size:40px;font-weight:700;letter-spacing:3px;margin-bottom:34px}}.g{{display:grid;grid-template-columns:1fr 1fr;gap:34px 40px}}
.it{{font-size:20px;line-height:1.6;background:rgba(255,255,255,.55);border-radius:14px;padding:22px 24px}}.it .h{{font-size:24px;font-weight:600;margin-bottom:6px}}"""
    write(pid, "900x600", css, body)
    return "\n".join(lines)


def pg_book(pid, head, paras, num, photo_look=False):
    lines = [head] + paras + [num]
    inner = (f'<div class="hd">{esc(head)}</div>' + "".join(f"<p>{esc(p)}</p>" for p in paras) + f'<div class="nm">{esc(num)}</div>')
    css = f""".bk{{width:700px;background:#fbf7ee;padding:46px 58px 30px;font-family:{SONG};font-size:20px;line-height:1.9;color:#222}}
.bk .hd{{font-size:14px;color:#777;text-align:center;margin-bottom:18px;letter-spacing:2px}}.bk p{{text-indent:2em;margin-bottom:.2em}}.bk .nm{{text-align:center;font-size:14px;color:#777;margin-top:14px}}"""
    if photo_look:
        photo(pid, f'<div class="bk" style="box-shadow:-12px 12px 30px rgba(0,0,0,.45)">{inner}</div>', css, bg="cloth",
              tf="perspective(1400px) rotateY(9deg) rotateX(3deg)", size="1080x760", sc=1.3,
              fx=shadow(0, 0, 300, 1200, .45) + light(120))
    else:
        scan(pid, f'<div class="bk" style="margin:30px auto;background:none">{inner}</div>', css, size="820x640", rot=-0.4, gray=True)
    return "\n".join(lines)


def pg_poster(pid, parts, bg="#21313f", fg="#f5e9cf", accent="#e9a23b"):
    """parts: ('t', big) ('s', sub) ('l', line) in order."""
    html_parts, lines = [], []
    for k, s in parts:
        lines.append(s)
        html_parts.append(f'<div class="{k}">{esc(s)}</div>')
    css = f""".ps{{padding:80px 64px;color:{fg};font-family:{SANS};box-shadow:0 14px 34px rgba(0,0,0,.45)}}
.t{{font-size:80px;font-weight:800;letter-spacing:4px;color:{accent};margin-bottom:14px;font-family:{HEI}}}.s{{font-size:36px;margin-bottom:60px}}
.l{{font-size:31px;line-height:2}}"""
    photo(pid, f'<div class="ps" style="width:760px;height:840px;background:{bg}">{"".join(html_parts)}</div>', css, bg="wall",
          tf="perspective(1500px) rotateY(-7deg) rotateX(3deg)", size="1080x1100", fx=glare(300, 300, 600, 500, .35) + light())
    return "\n".join(lines)


def pg_slide(pid, title, bullets, foot):
    lines = [title] + bullets + [foot]
    lis = "".join(f"<li>{esc(b)}</li>" for b in bullets)
    css = f"""body{{background:#fff;font-family:{SANS};color:#1d2733}}.sl{{position:absolute;inset:0;padding:56px 70px;border-top:14px solid #2f6db5}}
h1{{font-size:40px;margin-bottom:30px;color:#2f6db5}}li{{font-size:25px;line-height:1.6;margin:0 0 14px 1.2em}}.ft{{position:absolute;left:70px;bottom:30px;font-size:16px;color:#888}}"""
    write(pid, "1280x720", css, f'<div class="sl"><h1>{esc(title)}</h1><ul>{lis}</ul><div class="ft">{esc(foot)}</div></div>')
    return "\n".join(lines)


def pg_label(pid, title, lines_):
    lines = [title] + lines_
    inner = f'<div class="tt">{esc(title)}</div>' + "".join(f"<div>{esc(x)}</div>" for x in lines_)
    css = f""".lb{{width:640px;background:#f4efe2;border:3px solid #6b4e2e;padding:30px 36px;font-family:{KAI};color:#3b2a18;font-size:22px;line-height:1.75;box-shadow:0 12px 30px rgba(0,0,0,.45)}}
.lb .tt{{font-size:34px;text-align:center;margin-bottom:12px;letter-spacing:6px;font-family:{SONG};font-weight:700}}"""
    photo(pid, f'<div class="lb">{inner}</div>', css, bg="desk", tf="perspective(1400px) rotateX(7deg) rotateZ(1deg)", size="1080x960",
          fx=glare(500, 150, 400, 300, .3) + light())
    return "\n".join(lines)


PAGES_FULL = [
    (lambda p: pg_panel(p, "长效保温　一杯暖一天", [
        ("01/双层真空", "内外双层真空隔热，", "12小时后水温仍在60℃以上。"),
        ("02/一键弹盖", "单手即可开合，", "通勤路上也方便。"),
        ("03/食品级硅胶圈", "密封不漏水，", "可拆卸清洗更卫生。"),
        ("04/轻巧杯身", "500ml只有280g，", "放进包里不压肩。")]), "两列卖点卡片，阅读顺序先左后右、逐行"),
    (lambda p: pg_book(p, "第三章　小城的早晨", [
        "天还没亮透，巷口的早点铺就先醒了。蒸笼一层层摞起来，白气从门缝里挤出去，把半条街都熏得暖烘烘的。",
        "老板娘姓郑，在这条街上卖了二十多年包子。她记得每个熟客的口味：开出租的老刘要两个肉的一个菜的，读初三的小姑娘只吃豆沙。",
        "七点钟一过，买早点的人便排到了邮局门口。有人站着吃，有人边走边吃，也有人捧着豆浆蹲在台阶上，看对面的理发店慢慢卷起卷帘门。"],
        "· 47 ·"), "扫描的书页，页眉页码也要读"),
    (lambda p: pg_poster(p, [("t", "冬日读书会"), ("s", "第12期 · 我们为什么需要散步"),
                             ("l", "时间：12月14日（周日）14:00–16:30"), ("l", "地点：枫林社区文化中心三楼阅览室"),
                             ("l", "领读人：苏晚晴（本地作家）"), ("l", "名额30人，请提前在社区公众号报名"),
                             ("l", "现场提供热茶和小点心，欢迎带上你最近在读的书")]), "贴在墙上的海报，斜拍有反光"),
    (lambda p: pg_slide(p, "用户访谈的五个常见误区", [
        "只问“你喜不喜欢”，得到的多是客气话", "一次访谈塞进二十个问题，后半程对方已经走神",
        "用自己的专业词汇提问，对方听不懂也不好意思说", "只访谈老用户，听不到流失用户的声音",
        "访谈结束不当天整理，三天后细节全忘了"], "产品研究方法 · 第3讲　　　12 / 36"), "投影片，页脚有页码"),
    (lambda p: pg_label(p, "高山云雾茶", [
        "产地：江西省临川市南岭山区", "海拔八百米以上茶园，春分前后采摘一芽一叶。", "冲泡建议：85℃热水，投茶3克，",
        "第一泡约40秒，之后每泡延长10秒。", "储存：密封、避光、防潮、防异味。", "净含量：100克"]), "礼盒标签，楷体"),
    (lambda p: pg_panel(p, "尺码怎么选", [
        ("身高90–100cm", "建议选100码，", "可以套在棉服外面。"),
        ("身高100–110cm", "建议选110码，", "下摆盖过膝盖。"),
        ("身高110–120cm", "建议选120码，", "袖口有松紧不灌风。"),
        ("拿不准的时候", "选大一码，", "明年还能接着穿。")], colors=("#e8f3fb", "#1f4f78")), "儿童雨衣详情图，四张卡片"),
    (lambda p: pg_book(p, "雨季手记", [
        "那年夏天的雨下得格外长。我们住的二楼朝北，墙角返潮，书架最下面一层的书都起了皱。母亲把它们一本本搬到阳台上，等难得的太阳出来时翻开晾着。",
        "父亲说，书受了潮就像人受了委屈，晾一晾就好了。我当时不懂这句话，只觉得那些鼓起来的书页很好看，像一排排小小的波浪。"],
        "112", photo_look=True), "翻开的书页，斜拍、左边有阴影"),
    (lambda p: pg_label(p, "青釉莲瓣纹碗", [
        "年代：宋", "尺寸：口径16.4厘米，高7.2厘米", "碗外壁刻莲瓣纹两层，釉色青中泛灰，", "釉面开细小纹片。",
        "2009年出土于临川城北窑址，", "同出的还有瓷片两千余件。"]), "展品说明牌"),
    (lambda p: pg_poster(p, [("t", "今日供应"), ("s", "老街面馆 · 每日现熬骨汤"),
                             ("l", "红烧牛肉面　22元"), ("l", "番茄鸡蛋面　16元"), ("l", "酸菜肉丝面　18元"),
                             ("l", "葱油拌面　12元"), ("l", "加煎蛋　3元　加卤蛋　2元"), ("l", "营业时间 6:30–14:00")],
                         bg="#2b2b2b", fg="#fafafa", accent="#f2c94c"), "店里的价目牌，暗底白字"),
    (lambda p: pg_slide(p, "课程介绍：家庭理财入门", [
        "第一周：记账——看清钱都花在了哪里", "第二周：预算——把每月收入分成固定的几份",
        "第三周：应急金——先存够三到六个月的生活费", "第四周：保险——先给家里的顶梁柱配齐保障",
        "每节课后有一份练习表，完成后可领取结业证书"], "社区学堂 · 2027年春季班"), "课程投影片"),
]

# ------------------------------------------------------------------------------------------------ 手写答案

SHEET_CSS = f""".sh{{width:1000px;background:#fcfbf7;padding:30px 36px;font-family:{SONG};color:#222;box-shadow:0 12px 30px rgba(0,0,0,.45)}}
.sh .tt{{font-size:26px;font-weight:700;text-align:center;font-family:{HEI};margin-bottom:6px}}.sh .ms{{text-align:center;font-size:16px;margin-bottom:14px}}
.sh .sec{{font-size:18px;font-weight:700;margin:12px 0 6px;font-family:{HEI}}}
.sh table{{border-collapse:collapse;width:100%;margin-bottom:10px}}.sh td{{border:1.5px solid #555;text-align:center;font-size:16px;height:30px;width:9%}}
.sh td.k{{width:10%;background:#eee}}.sh tr.a td{{height:50px;font-size:28px;color:#1d3f8f}}.sh tr.a td.k{{font-size:16px;color:#222}}"""


def answer_table(start, answers, font):
    nums = "".join(f"<td>{start + i}</td>" for i in range(len(answers)))
    ans = "".join(f'<td style="font-family:{font}">{scrawl(a, start + i, 1.3) if a != "×" else '<span style="font-size:1.8em;line-height:.6">×</span>'}</td>'
                  for i, a in enumerate(answers))
    return f'<table><tr><td class="k">题号</td>{nums}</tr><tr class="a"><td class="k">答案</td>{ans}</tr></table>'


def sheet(pid, title, secs, font, rot):
    """secs: [(heading, start, answers)] with answers in rows of ten."""
    body = f'<div class="tt">{esc(title)}</div><div class="ms">姓名：<span style="font-family:{font};color:#1d3f8f;font-size:22px">彭小禾</span>　　考号：<span style="font-family:{font};color:#1d3f8f;font-size:22px">2605031127</span></div>'
    for head, start, ans in secs:
        body += f'<div class="sec">{esc(head)}</div>'
        for i in range(0, len(ans), 10):
            body += answer_table(start + i, ans[i:i + 10], font)
    photo(pid, f'<div class="sh">{body}</div>', SHEET_CSS, bg="desk", tf=f"perspective(1600px) rotateX(6deg) rotateZ({rot}deg)", sc=1.15,
          size="1280x900", fx=light() + glare(780, 140, 400, 300, .3))


SC1 = list("BDACCABDBACDDBACBADCBBDACADCBA")          # 单选 1–30
SC2 = list("CABDDCABBD")                               # 单选 41–50
MC = ["ABD", "AC", "BCD", "ABCD", "AD", "BC", "ACD", "AB", "ABC", "BD"]   # 多选 51–60
TF = list("√×√√×××√×√√√×√×√×√√×")                    # 判断 61–80
SHORT = [("简述冷链运输中“断链”的常见原因。",
          "答：1.装卸货时车门长时间敞开，冷气流失；2.中转仓库温控设备故障或没有预冷；3.运输途中制冷机组断电；4.交接记录不全，货物超时等待。"),
         ("社区开展垃圾分类宣传时，可以采取哪些方法？",
          "答：在小区出入口设宣传展板，安排志愿者在投放点值守指导；开展亲子分类游戏，用积分兑换生活用品；在业主群定期发分类小知识。"),
         ("什么是边际效用递减规律？",
          "答：在一定时间内，其他条件不变，消费者连续消费某种商品，每增加一单位所得到的满足程度会逐渐减少。")]


def h_short(pid):
    qs = "".join(f'<div class="q">{i + 1}. {esc(q)}（10分）</div><div class="an" style="font-family:{f}">{scrawl(a, i)}</div>'
                 for i, ((q, a), f) in enumerate(zip(SHORT, (HANN, PEN, KAI))))
    css = f""".ex{{width:880px;background:#fcfbf7;padding:36px 44px;font-family:{SONG};color:#222;font-size:19px;box-shadow:0 12px 30px rgba(0,0,0,.45)}}
.ex .sec{{font-size:22px;font-weight:700;font-family:{HEI};margin-bottom:10px}}.ex .q{{margin:14px 0 4px}}
.ex .an{{color:#1d3f8f;font-size:26px;line-height:48px;background:repeating-linear-gradient(180deg,transparent 0 47px,#b9b4a8 47px 48px);min-height:144px}}"""
    photo(pid, f'<div class="ex"><div class="sec">三、简答题（共30分）</div>{qs}</div>', css, bg="graydesk",
          tf="perspective(1600px) rotateX(5deg) rotateZ(-1deg)", size="1080x1360", fx=light(140) + glare(600, 200, 380, 300, .28))


def tf_word(x):
    return "对" if x == "√" else "错"


Q_SC = "在单项选择题第{}题中，考生答题的手写内容是什么？请输出考生选择的选项"
Q_MC = "在多项选择题第{}题中，考生答题的手写内容是什么？选项可能有多个，请输出考生选择的所有选项"
Q_TF = "在判断题第{}题中，考生答题的手写内容是什么？若考生的手写答案为√则输出对，若考生的手写答案为×则输出错，请输出对或错"
Q_SA = "在简答题第{}题中，考生答题的手写内容是什么？"

HAND = [
    (lambda p: sheet(p, "2026年秋季职业技能综合测试　答题卡（一）", [("一、单项选择题（每题1分，共30分）", 1, SC1)], HANN, -1.5),
     [(Q_SC.format(7), [SC1[6]], "答题卡 30 格，第 7 题左右是 A、B，要数准格子"),
      (Q_SC.format(23), [SC1[22]], "第三张表第 3 格，手写字母")]),
    (lambda p: sheet(p, "2026年秋季职业技能综合测试　答题卡（二）",
                     [("一、单项选择题（续，每题1分）", 41, SC2), ("二、多项选择题（每题2分，共20分）", 51, MC)], PEN, 1.2),
     [(Q_SC.format(46), [SC2[5]], "单选续表，41 起编号"),
      (Q_MC.format(53), [MC[2]], "多选一格写三个字母"),
      (Q_MC.format(59), [MC[8]], "多选，ABC 和隔壁的 AB、BD 容易看串")]),
    (lambda p: sheet(p, "2026年秋季职业技能综合测试　答题卡（三）", [("三、判断题（每题1分，共20分，对的打√，错的打×）", 61, TF)], WAWA, -0.8),
     [(Q_TF.format(66), [tf_word(TF[5])], "手写 √、× 二十格"),
      (Q_TF.format(68), [tf_word(TF[7])], "第一张表第 8 格，左边三格都是 ×")]),
    (h_short,
     [(Q_SA.format(1), [SHORT[0][1]], "手写一段，分条带序号"),
      (Q_SA.format(2), [SHORT[1][1]], "手写一段，用另一种字体"),
      (Q_SA.format(3), [SHORT[2][1]], "楷体手写，比较工整")]),
]


# ------------------------------------------------------------------------------------------------ build

def build():
    rows = []
    n = [0]

    def nid():
        n[0] += 1
        return f"oq{n[0]:03d}"

    for spec in VQA:
        kind, blocks, qs = spec[0], spec[1], spec[2]
        pid = f"oq{n[0] + 1:03d}"
        if kind == "photo":
            doc_photo(pid, blocks, bg=["desk", "whitedesk", "wall", "graydesk"][len(rows) % 4])
        elif kind == "scan":
            doc_scan(pid, blocks, gray=len(spec) > 3 and spec[3])
        else:
            VQA_BUILDERS[kind](pid)
        for q, ans, d in qs:
            rows.append(row(nid(), pid, q, "文档问答", "vqa", d, answers=ans))
    for make, qs in KIE:
        pid = f"oq{n[0] + 1:03d}"
        make(pid)
        for q, fields, d in qs:
            rows.append(row(nid(), pid, q, "关键信息抽取", "kie", d, answers=[json.dumps(fields, ensure_ascii=False)], fields=fields))
    for make, d in PAGES_FULL:
        pid = f"oq{n[0] + 1:03d}"
        text = make(pid)
        rows.append(row(nid(), pid, PAGE_PROMPT, "整页识别", "page", d, answers=[text]))
    for make, qs in HAND:
        pid = f"oq{n[0] + 1:03d}"
        make(pid)
        for q, ans, d in qs:
            rows.append(row(nid(), pid, q, "手写答案", "hand", d, answers=ans))
    return rows
