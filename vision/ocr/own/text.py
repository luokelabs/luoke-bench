"""own_text：中文整段识别（65 题，ot001–ot065）。照 CC-OCR 中文的五类出：文档 15、场景 20、手写 10、密集 10、竖排 10。

问法是 CC-OCR 的原提示（common.TEXT_PROMPT），答案是页面上所有的字，按阅读顺序（从上到下、从左到右；竖排从右往左一列列读），
各段之间一个空格；判法是字准确率（不计空格标点）。页面和答案出自同一份数据：每段字经 T.put() 画到页面上的同时记进答案，
页面上没有别的字。内容全虚构：人名、店名、公司、电话、地址（城市真、路名店名编的）。
"""
import common as c
from common import esc

PIECES = []          # the current page's text, in reading order


def put(text, tag="div", cls="", style="", hand=None):
    """Draw one piece of text and record it for the answer; hand=<key>: written by hand (common.scrawl)."""
    PIECES.append(text)
    a = f' class="{cls}"' if cls else ""
    s = ' style="%s"' % style.replace('"', "'") if style else ""   # font names are quoted with "
    return f"<{tag}{a}{s}>{c.scrawl(text, hand) if hand else esc(text)}</{tag}>"


ROWS = []


def done(pid, cat, design):
    ans = " ".join(p.strip() for p in PIECES if p.strip())
    PIECES.clear()
    ROWS.append(c.row(pid, pid, c.TEXT_PROMPT, cat, "text", design, answer=ans))


# ================================================================================================ 文档

def paper(title, paras, sign=(), font=c.SONG, width=760, tsize=30, size=19, extra_css="", head=()):
    """A printed sheet: optional head lines, a centred title, paragraphs, right-aligned sign-off lines."""
    h = "".join(put(x, cls="hd") for x in head)
    h += put(title, cls="tt") if title else ""
    h += "".join(put(p, "p") for p in paras)
    h += "".join(put(s, cls="sg") for s in sign)
    css = (f".pp{{width:{width}px;background:#fbfaf6;background-image:{c.PAPER};padding:50px 56px 56px;font-family:{font};color:#1d1d1d;"
           f"font-size:{size}px;line-height:1.75;box-shadow:0 10px 30px rgba(0,0,0,.35)}}"
           f".tt{{text-align:center;font-size:{tsize}px;font-weight:700;letter-spacing:3px;margin-bottom:18px}}"
           f".hd{{font-size:{size - 2}px;color:#444}}.pp p{{text-indent:2em;margin-bottom:6px}}.sg{{text-align:right;margin-top:6px}}{extra_css}")
    return f'<div class="pp">{h}</div>', css


def doc_photo(pid, obj, css, design, bg="desk", tf="perspective(1400px) rotateX(6deg) rotateZ(-2deg)", fx="", **kw):
    c.photo(pid, obj, css, bg=bg, tf=tf, fx=fx, **kw)
    done(pid, "文档", design)


def doc_scan(pid, title, paras, sign=(), font=c.SONG, design="", gray=False, rot=0.35, head=()):
    h = "".join(put(x, cls="hd") for x in head)
    h += put(title, cls="tt")
    h += "".join(put(p, "p") for p in paras)
    h += "".join(put(s, cls="sg") for s in sign)
    css = (f".pg{{padding:150px 140px;font-family:{font};font-size:27px;line-height:1.85;color:#151515}}"
           ".tt{text-align:center;font-size:40px;font-weight:700;letter-spacing:4px;margin-bottom:34px}"
           ".hd{font-size:24px;color:#333}.pg p{text-indent:2em;margin-bottom:10px}.sg{text-align:right;margin-top:14px}")
    c.scan(pid, f'<div class="pg">{h}</div>', css, gray=gray, rot=rot)
    done(pid, "文档", design)


def documents():
    o, css = paper("停水通知", [
        "各位业主、住户：",
        "因小区二次供水泵房设备检修，定于2026年12月8日（星期二）上午9:00至下午17:00暂停供水，届时1至6栋高低区均受影响。",
        "请各位住户提前做好储水准备，停水期间请关闭家中水龙头，以免恢复供水时造成跑水。如检修提前完成，将提前恢复供水，不再另行通知。",
        "停水期间，小区东门消防栓旁设临时供水点，每户凭门禁卡可领取桶装水一桶；行动不便的老年住户如需送水上门，请提前告知楼栋管家。",
        "由此给您带来的不便，敬请谅解。如有疑问请拨打物业服务中心电话：0571-8800-6612。"],
        ["枫林苑物业服务中心", "2026年12月4日"], font=c.SONG)
    doc_photo("ot001", o, css, "贴在电梯间的物业通知，斜拍、纸张有纹理；有日期、时间、电话", bg="wall",
              fx=c.light(120, .18, .25))

    body = (put("荣誉证书", cls="big") + put("周晓禾同学：", cls="to") +
            put("在2026年青澜区中小学生秋季运动会中，荣获女子组800米跑第二名。", "p") +
            put("该同学在比赛中顽强拼搏、不言放弃，展现了良好的体育道德风尚。", "p") +
            put("特发此证，以资鼓励。", "p") + put("青澜区教育体育局", cls="sg") + put("二〇二六年十一月十八日", cls="sg") + put("证书编号：QL2026-0815", cls="no"))
    css = (".ct{width:900px;height:680px;background:#fff8ec;border:16px solid #b3262b;outline:4px solid #d9a441;outline-offset:-30px;"
           f"padding:70px 90px;font-family:{c.KAI};color:#2a1a10;font-size:28px;line-height:1.8;box-shadow:0 12px 30px rgba(0,0,0,.4)}}"
           ".big{text-align:center;font-size:58px;color:#b3262b;letter-spacing:12px;font-weight:700;margin-bottom:22px}"
           ".ct p{text-indent:2em}.sg{text-align:right;margin-right:20px}.no{font-size:18px;color:#555;margin-top:6px}")
    doc_photo("ot002", f'<div class="ct">{body}</div>', css, "红框荣誉证书，楷体，大标题和落款年月日是汉字数字；有反光",
              bg="whitedesk", tf="perspective(1500px) rotateX(8deg) rotateZ(1.5deg)", fx=c.glare(700, 160, 380, 240, .55))

    doc_scan("ot003", "关于开展冬季消防安全检查的通知", [
        "各部门、各租户单位：",
        "为切实做好冬季防火工作，园区定于12月10日至12月12日开展消防安全联合检查，现将有关事项通知如下：",
        "一、检查范围：园区A座、B座全部办公区域、配电间、仓库及地下车库。",
        "二、检查内容：消防通道是否畅通，灭火器是否在有效期内，电线是否私拉乱接，是否违规使用大功率电器。",
        "三、各单位须于12月9日前完成自查，并将自查表交至园区管理处202室。",
        "检查中发现的问题将限期整改，逾期未整改的将书面通报。"],
        ["溪岸科技园管理处", "2026年12月2日"], font=c.FANG, design="仿宋扫描件、多段编号条款、日期和房间号")

    o, css = paper("感谢信", [
        "尊敬的社区卫生服务中心全体医护人员：",
        "十月中旬，家父因突发头晕在家中摔倒，是贵中心的林医生和护士小郑第一时间赶到，耐心检查、细心护理，并协助我们联系转诊，为后续治疗争取了宝贵时间。",
        "家父出院后，林医生又多次上门随访，叮嘱用药和饮食，让我们全家深受感动。在此谨向你们表示衷心的感谢！",
        "另外也要感谢药房的周阿姨，每次取药都耐心讲解服用方法，还帮我们把药按早中晚分好装袋。",
        "家父常说，社区医生就像自家亲戚一样可靠。我们也会按时带他复查，遵照医嘱做好康复训练。",
        "祝各位工作顺利，身体健康！"],
        ["患者家属 陈立新", "2026年11月20日"], font=c.KAI, size=21)
    doc_photo("ot004", o, css, "楷体手写风感谢信打印件，平放桌面略俯拍", bg="graydesk",
              tf="perspective(1300px) rotateX(10deg) rotateZ(-3deg)", fx=c.shadow(-100, 600, 700, 500, .35))

    # timetable
    days = ["星期一", "星期二", "星期三", "星期四", "星期五"]
    rows = [("第一节", ["语文", "数学", "英语", "语文", "数学"]), ("第二节", ["数学", "语文", "科学", "数学", "英语"]),
            ("第三节", ["体育", "音乐", "语文", "美术", "语文"]), ("第四节", ["英语", "道德与法治", "数学", "体育", "班队会"]),
            ("第五节", ["科学", "美术", "书法", "英语", "劳动"]), ("第六节", ["阅读", "体育", "音乐", "科学", "社团活动"])]
    t = put("三年级（2）班课程表", cls="tt")
    t += "<table><tr>" + "<th>" + put("节次", "span") + "</th>" + "".join("<th>" + put(d, "span") + "</th>" for d in days) + "</tr>"
    for n, cs in rows:
        t += "<tr><td>" + put(n, "span") + "</td>" + "".join("<td>" + put(x, "span") + "</td>" for x in cs) + "</tr>"
    t += "</table>" + put("班主任：何静　　2026学年第一学期", cls="sg")
    css = (f".tb{{width:900px;background:#fff;padding:36px 40px;font-family:{c.HEI};box-shadow:0 10px 30px rgba(0,0,0,.35)}}"
           ".tt{text-align:center;font-size:32px;font-weight:700;margin-bottom:18px}table{width:100%;border-collapse:collapse;font-size:22px}"
           "th,td{border:2px solid #333;padding:12px 6px;text-align:center}th{background:#e6eef7}.sg{text-align:right;font-size:18px;margin-top:12px}")
    doc_photo("ot005", f'<div class="tb">{t}</div>', css, "贴在墙上的课程表，表格按行读；斜拍", bg="wall",
              tf="perspective(1300px) rotateY(-14deg) rotateZ(-1deg)", fx=c.light(90, .1, .3))

    doc_scan("ot006", "电热水壶使用说明", [
        "1. 首次使用前，请将水壶加满清水煮沸后倒掉，重复两到三次，以去除异味。",
        "2. 加水时水位不得低于最低水位线（0.5L），也不得高于最高水位线（1.7L）。",
        "3. 将壶身放在底座上，按下开关，指示灯亮起，开始加热；水沸腾后自动断电，指示灯熄灭。",
        "4. 严禁空烧。如不慎空烧，干烧保护装置会自动断电，请待壶体冷却约十分钟后再加水使用。",
        "5. 请勿将壶身或底座浸入水中清洗，可用湿布擦拭外壳。",
        "6. 水垢较多时，可加入适量白醋或柠檬酸浸泡一小时后煮沸，再用清水冲洗干净。",
        "售后服务热线：400-800-0000（工作日 9:00—18:00）"],
        [], font=c.HEI, design="说明书扫描件，编号条款、数字单位多、灰度复印", gray=True, rot=-0.5)

    o, css = paper("收　据", [
        "收据编号：No.0026517",
        "今收到 302室 租户 赵一鸣 交来 2026年12月 房租 人民币 贰仟捌佰元整（¥2800.00）。",
        "事由：12月房租（含物业费、垃圾清运费）",
        "付款方式：银行转账　备注：水电燃气费按表另计",
        "本收据一式两联，第一联交租户，第二联房东留存。经办人：李明　联系电话：138 0000 1357"],
        ["收款人：孙桂芬", "2026年12月1日"], font=c.SONG, size=22, width=820)
    doc_photo("ot007", o, css, "租房收据打印件，大写金额和小写金额都要读出；俯拍有阴影", bg="desk",
              tf="perspective(1200px) rotateX(9deg) rotateZ(2.5deg)", fx=c.shadow(800, -50, 600, 500, .4))

    doc_scan("ot008", "2027年元旦放假安排的通知", [
        "全体员工：",
        "根据国家有关规定，结合公司实际，现将2027年元旦放假安排通知如下：",
        "2027年1月1日（星期五）至1月3日（星期日）放假调休，共3天。1月4日（星期一）正常上班。",
        "1月1日公司食堂、班车暂停；1月4日起恢复正常。放假前一天（12月31日）下午三点提前下班，请各部门合理安排工作，未完成的订单交接给值班同事。",
        "放假期间，各部门须安排好值班人员，值班表请于12月28日前报行政部。离开办公室前请关闭电源、门窗，确保安全。",
        "祝大家节日愉快！"],
        ["南屿食品有限公司行政部", "2026年12月20日"], font=c.FANG, design="放假通知扫描件，日期星期多，仿宋", rot=0.6)

    o, css = paper("诚聘", [
        "本店因业务发展需要，现招聘以下岗位：",
        "1. 收银员 2名：女性优先，年龄20至40岁，能熟练使用电脑，月薪4500元起。",
        "2. 理货员 3名：吃苦耐劳，能适应早班，月薪4200元起，包午餐。",
        "3. 送货司机 1名：持C1驾照三年以上，熟悉本市道路，月薪6000元起。",
        "4. 兼职促销员 若干名：周末上班，日结工资150元，学生可报名。",
        "店内提供员工宿舍，四人一间，水电全免；工作满一年另发年终奖。",
        "以上岗位均缴纳五险，月休四天。有意者请到店内服务台面试，或致电 138 0000 5678 联系吴店长。"],
        ["百家惠生鲜超市", "地址：成都市桂溪路88号"], font=c.HEI, size=19, tsize=40)
    doc_photo("ot009", o, css, "贴在玻璃门上的招聘启事，有玻璃反光、斜拍", bg="street",
              tf="perspective(1200px) rotateY(16deg) rotateX(3deg)", fx=c.glare(300, 120, 520, 300, .5, -20))

    o, css = paper("家长会邀请函", [
        "尊敬的家长：",
        "您好！为加强家校沟通，共同关注孩子的成长，我校定于2026年12月12日（星期六）上午9:30在各班教室召开期中家长会。",
        "会议内容：通报期中考试情况，介绍下阶段教学安排，交流家庭教育经验。",
        "会议流程：9:30—10:10 校长在报告厅作全校情况通报（线上同步直播）；10:20—11:30 各班教室分班交流。",
        "会后各班班主任将留在教室，与有需要的家长个别交流；如因工作原因无法到场，请提前与班主任联系另约时间。",
        "请您准时参加，并于会前填写回执交给班主任。校园内车位紧张，建议绿色出行。"],
        ["青澜区实验中学", "2026年12月5日"], font=c.SONG, size=20, extra_css=".pp{border-top:10px solid #3a6ea5}")
    doc_photo("ot010", o, css, "邀请函打印件，平放桌面俯拍，一角有光斑", bg="whitedesk",
              tf="perspective(1400px) rotateX(7deg) rotateZ(-1deg)", fx=c.glare(820, 600, 420, 300, .5))

    o, css = paper("押金收条", [
        "今收到 林可欣 交来 青石路12号2单元501室 租房押金 人民币 伍仟元整（¥5000.00）。",
        "租期届满且房屋设施无损坏、水电燃气费用结清后，押金全额无息退还。",
        "如租户提前退租，须提前一个月书面告知，否则押金不予退还。本收条一式两份，双方各执一份。"],
        ["房东：钱德明", "身份证号后四位：0417", "2026年9月1日"], font=c.SONG, size=22, width=820)
    doc_photo("ot011", o, css, "押金收条，纸面略皱、低角度拍摄透视明显", bg="cloth",
              tf="perspective(900px) rotateX(18deg) rotateZ(-2deg)", fx=c.light(160, .12, .35))

    doc_scan("ot012", "青澜区图书馆借阅规则", [
        "一、读者凭本人读者证借阅图书，读者证仅限本人使用，不得转借他人。",
        "二、每证可同时借阅图书5册，借期30天；到期前可在自助机或网站续借一次，续借期15天。",
        "三、逾期归还的图书，每册每天收取逾期费0.10元；逾期超过60天未还的，暂停借阅权限。",
        "四、读者应爱护图书，不得在书上涂写、折页、剪裁。图书丢失或严重损坏的，按原价赔偿，并收取加工费5元。",
        "五、期刊、报纸、工具书及古籍仅限馆内阅览，不予外借。",
        "六、少儿读者证可借阅少儿图书，每证每次限借3册。十四周岁以上读者可办理成人读者证。",
        "七、开馆时间：周二至周日 9:00—20:30，周一闭馆（法定节假日除外）。",
        "八、馆内请保持安静，手机调至静音，不得饮食、吸烟，不得占座。",
        "九、读者对本规则有疑问的，可到一楼总服务台咨询，或拨打咨询电话 0571-8800-3000。",
        "本规则自2026年10月1日起施行，原规则同时废止。"],
        [], font=c.SONG, design="长规则扫描件（约 400 字），条款序号是汉字，数字金额多", rot=-0.3)

    o, css = paper("喜　报", [
        "热烈祝贺我校七年级（3）班 许嘉言 同学在第十二届青少年科技创新大赛中荣获市级一等奖！",
        "热烈祝贺我校八年级（1）班 宋雨桐、梁子墨 同学在市中学生英语演讲比赛中荣获二等奖！",
        "热烈祝贺我校九年级（2）班 唐一诺 同学在省青少年围棋锦标赛中荣获少年组第三名！",
        "希望全体同学以他们为榜样，勤学善思，勇于创新！"],
        ["桐溪中学", "2026年11月"], font=c.HEI, size=23, tsize=56, width=820,
        extra_css=".pp{background:#c8232c;background-image:none;color:#ffe9a8}.tt{color:#ffd23f}")
    doc_photo("ot013", o, css, "红底黄字喜报，贴在宣传栏玻璃后，有反光", bg="wall",
              tf="perspective(1300px) rotateY(-10deg)", fx=c.glare(500, 80, 600, 260, .45, 10))

    o, css = paper("电梯安全使用须知", [
        "1. 乘梯时请勿超载，超载报警时后进入者应主动退出。",
        "2. 请勿在轿厢内蹦跳、打闹，不得扒撬电梯门。",
        "3. 学龄前儿童及行动不便者须在成人陪同下乘梯。",
        "4. 发生火灾、地震时严禁乘坐电梯，请走安全通道。",
        "5. 电梯发生故障被困时，请保持冷静，按下警铃或拨打轿厢内救援电话，切勿强行扒门。",
        "6. 请勿在电梯内吸烟、乱扔杂物，不得运载易燃易爆物品。",
        "使用登记证编号：梯11浙A0000（26）", "维保单位：恒顺电梯工程有限公司　救援电话：0571-8800-9119",
        "下次检验日期：2027年10月"],
        [], font=c.HEI, size=18, tsize=28, width=700, extra_css=".pp{background:#f4f6f8;border:3px solid #9aa4ad;border-radius:8px}.pp p{text-indent:0}")
    doc_photo("ot014", o, css, "电梯轿厢里的告示牌，金属框、侧面拍摄、光照不匀", bg="graydesk",
              tf="perspective(1100px) rotateY(20deg) rotateX(2deg)", fx=c.light(60, .2, .35) + c.glare(200, 300, 300, 400, .4))

    o, css = paper("", [
        "第三章　安装与调试",
        "3.1 安装前请确认电源电压与铭牌标注一致，插座须有可靠接地。",
        "3.2 本机应水平放置，四周至少留出10厘米散热空间，避免阳光直射和靠近热源。",
        "3.3 首次开机后，屏幕显示“欢迎使用”，按“设置”键进入语言选择，用“+”“-”键选择中文，按“确认”键保存。",
        "提示：如需调整水温，按“温度”键在40℃、50℃、60℃之间切换，出厂默认为50℃。",
        "3.4 如屏幕显示“E1”，表示进水不畅，请检查水龙头是否打开、进水管是否弯折。",
        "3.5 如屏幕显示“E3”，表示加热异常，请断电后联系售后服务，切勿自行拆机。",
        "3.6 长期不用时，请拔下电源插头，排空机内余水，并保持机器内部干燥。",
        "— 7 —"], [], font=c.SONG, size=20, width=800, extra_css=".pp p{text-indent:0}.pp p:first-child{font-weight:700;font-size:24px;text-align:center}.pp p:last-child{text-align:center;color:#666}")
    doc_photo("ot015", o, css, "说明书内页俯拍，书页弯曲、靠订口一侧发暗，有页码", bg="desk",
              tf="perspective(1000px) rotateY(-12deg) rotateX(6deg)", fx=c.shadow(-200, 0, 600, 1000, .5))


# ================================================================================================ 场景

FAR = {"ot016": .62, "ot019": .7, "ot020": .5, "ot021": .55, "ot023": .6, "ot025": .6, "ot029": .55, "ot031": .6, "ot033": .65}


def scene(pid, signs, design,bg="street", extra="", tf="perspective(1400px) rotateY(-8deg)", css="", size="1280x960", fx=""):
    """signs: HTML already built with put() in reading order. Laid out by absolute positions inside a 1280x960 frame."""
    far = FAR.get(pid, 1)   # seen from further away: the signs smaller in the frame, the wall around them as before
    signs = f'<div style="position:absolute;inset:0;transform:scale({far})">{signs}</div>' if far != 1 else signs
    body = f'<div class="sc">{extra}{signs}</div>{fx}<div class="noise"></div><div class="vig"></div>'
    css = (f"body{{{c.BG.get(bg, bg)};position:relative;font-family:{c.HEI}}}"
           f".sc{{position:absolute;inset:0;transform:{tf};filter:blur(.45px) saturate(.95)}}.s{{position:absolute}}{css}")
    c.write(pid, size, css, body, look="photo")
    done(pid, "场景", design)


def box(x, y, w, h, style, inner):
    return f'<div class="s" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;{style}">{inner}</div>'


WALL = '<div class="s" style="left:-100px;top:0;width:1500px;height:960px;background:{c};background-image:{img}"></div>'
BRICK = "repeating-linear-gradient(0deg,rgba(0,0,0,.18) 0 3px,transparent 3px 40px),repeating-linear-gradient(90deg,rgba(0,0,0,.14) 0 3px,transparent 3px 90px)"
TILE = "repeating-linear-gradient(0deg,rgba(0,0,0,.08) 0 2px,transparent 2px 60px),repeating-linear-gradient(90deg,rgba(0,0,0,.08) 0 2px,transparent 2px 60px)"


def wall(color, img=BRICK):
    return WALL.format(c=color, img=img)


def scenes():
    flex = "display:flex;flex-direction:column;align-items:center;justify-content:center;"
    s = box(160, 140, 960, 230, flex + "background:linear-gradient(#1f5a3a,#174a2f);border:8px solid #c9a34e;box-shadow:0 10px 20px rgba(0,0,0,.4)",
            put("青禾面馆", style=f"font-family:{c.WEIBEI};font-size:120px;color:#f5e3a1;letter-spacing:20px") +
            put("手工拉面　现煮现卖", style="font-size:34px;color:#fff;letter-spacing:6px"))
    s += box(160, 420, 960, 520, "background:#2b2a28;border:10px solid #6b5a44", "")
    scene("ot016", s, "面馆门头，绿底金字魏碑大字加一行小字，仰拍", extra=wall("#9a8f80"), tf="perspective(1200px) rotateX(-8deg) rotateY(10deg)")

    s = box(300, 200, 680, 300, flex + "background:#1d4fa0;border:6px solid #fff;border-radius:10px;outline:4px solid #1d4fa0",
            put("桂溪路", style="font-size:110px;color:#fff;font-weight:700;letter-spacing:14px") +
            put("GUIXI RD", style="font-size:44px;color:#fff;letter-spacing:6px"))
    s += box(625, 500, 30, 460, "background:linear-gradient(90deg,#666,#bbb,#666)", "")
    scene("ot017", s, "蓝底路名牌，中文加拼音，背景天空", bg="sky", tf="perspective(1400px) rotateY(18deg)")

    lines = put("梧桐里站", style="font-size:80px;font-weight:700;color:#fff;letter-spacing:8px")
    lines += put("36路　112路　K7路", style="font-size:40px;color:#ffe066;margin-top:10px")
    lines += put("开往 火车东站方向", style="font-size:30px;color:#fff;margin-top:6px")
    stops = put("36路　首班6:00　末班22:30", style="font-size:30px;font-weight:700;color:#0f6b5e;margin-bottom:8px")
    stops += put("梧桐里 → 桂溪路口 → 市民中心 → 临江公园 → 火车东站", style="font-size:26px;color:#222")
    stops += put("票价2元　支持刷卡、扫码乘车", style="font-size:26px;color:#c0392b;margin-top:8px")
    s = box(300, 60, 680, 330, flex + "background:#0f6b5e;border:6px solid #ccc", lines)
    s += box(300, 390, 680, 230, flex + "background:#f4f4f0;border:6px solid #ccc;padding:0 20px;text-align:center", stops)
    s += box(300, 620, 20, 340, "background:#999", "") + box(960, 620, 20, 340, "background:#999", "")
    scene("ot018", s, "公交站牌：站名、线路、方向，下面是线路站点和首末班时间，近处有光斑", bg="street", tf="perspective(1300px) rotateY(-22deg)",
          fx=c.glare(300, 100, 500, 400, .45))

    s = box(60, 260, 1160, 170, flex + "background:#c3151c;box-shadow:0 8px 14px rgba(0,0,0,.35)",
            put("热烈欢迎2026级新同学入学", style="font-size:78px;color:#fff;font-weight:700;letter-spacing:6px;white-space:nowrap"))
    scene("ot019", s, "校门口红色横幅，白色黑体，横幅有起伏", extra=wall("#d6cfc2", TILE),
          tf="perspective(1200px) rotateY(18deg) rotateX(4deg) scale(.9)", css=".s{border-radius:4px/40px}")

    s = box(420, 260, 440, 300, flex + "background:linear-gradient(135deg,#d9d9d9,#a9a9a9);border-radius:8px;box-shadow:0 6px 16px rgba(0,0,0,.4)",
            put("302", style="font-size:110px;font-weight:700;color:#333") + put("第二会议室", style="font-size:48px;color:#333;letter-spacing:6px"))
    scene("ot020", s, "拉丝金属门牌，门牌号和房间名，侧拍反光", extra=wall("#e8e3d8", "none"),
          tf="perspective(1100px) rotateY(32deg)", fx=c.glare(500, 250, 300, 300, .6, 30))

    s = box(200, 180, 880, 560, flex + "background:#fff;border:14px solid #d0201b;border-radius:16px",
            put("消防通道", style="font-size:130px;font-weight:700;color:#d0201b;letter-spacing:14px") +
            put("禁止停车", style="font-size:130px;font-weight:700;color:#d0201b;letter-spacing:14px") +
            put("违者后果自负", style="font-size:40px;color:#333;margin-top:10px"))
    scene("ot021", s, "墙上的消防通道禁停牌，红字大字", extra=wall("#b9b2a5"), tf="perspective(1300px) rotateY(-26deg) rotateX(5deg)",
          fx=c.light(90, .05, .4))

    items = [("招牌牛肉粉", "18元"), ("酸辣粉", "12元"), ("肥肠粉", "20元"), ("炸酱面", "15元"), ("鸡蛋饼", "6元"),
             ("卤蛋", "2元"), ("冰豆浆", "4元"), ("加粉加面", "3元")]
    inner = put("今日推荐", style="font-size:56px;color:#ffda44;font-weight:700;margin-bottom:16px")
    for n, p in items:
        inner += f'<div style="display:flex;justify-content:space-between;width:620px;font-size:40px;color:#fff;margin:3px 0">{put(n, "span")}{put(p, "span")}</div>'
    inner += put("辣度可选：微辣　中辣　特辣", style="font-size:30px;color:#ffda44;margin-top:14px")
    s = box(300, 50, 720, 830, flex + "background:linear-gradient(#3a1e12,#24130b);border:10px solid #c97b2a;box-shadow:0 0 40px rgba(255,190,90,.5)", inner)
    scene("ot022", s, "店里的灯箱菜单，菜名和价格左右对齐，暖光、暗环境", bg="dark", tf="perspective(1200px) rotateY(12deg) rotateX(-4deg)",
          fx=c.glare(500, 200, 400, 300, .25))

    s = box(160, 60, 960, 840, "background:linear-gradient(110deg,rgba(200,220,235,.55),rgba(120,140,160,.35));border:12px solid #333", "")
    s += box(420, 280, 440, 260, flex + "background:rgba(255,255,255,.92);border-radius:10px",
             put("营业时间", style="font-size:52px;font-weight:700;color:#222") +
             put("9:00-21:00", style="font-size:60px;color:#c0392b;font-family:Menlo,monospace") +
             put("周一店休", style="font-size:40px;color:#222"))
    scene("ot023", s, "玻璃门上的营业时间贴纸，玻璃反光、背后店内模糊", bg="street", tf="perspective(1200px) rotateY(20deg)",
          fx=c.glare(150, 100, 600, 500, .5, -15))

    s = box(200, 90, 880, 170, flex + "background:transparent",
            put("嘉禾大厦", style="font-size:150px;font-weight:700;color:#e9eef3;letter-spacing:40px;text-shadow:0 3px 0 #8a96a3"))
    s += box(150, 280, 980, 700, "background:#7a8796;background-image:repeating-linear-gradient(90deg,#5c6875 0 6px,transparent 6px 120px),repeating-linear-gradient(0deg,#5c6875 0 6px,transparent 6px 90px)", "")
    scene("ot024", s, "楼顶的大厦名大字，仰拍透视强烈、天空背景", bg="sky", tf="perspective(900px) rotateX(-22deg)")

    s = box(160, 200, 960, 300, "background:#1b1b1b;border-radius:8px;display:flex;align-items:center;padding:0 40px;gap:40px",
            put("B", style="font-size:150px;font-weight:700;color:#111;background:#ffd400;padding:0 40px;border-radius:10px") +
            '<div style="display:flex;flex-direction:column">' +
            put("出口", style="font-size:70px;color:#fff;font-weight:700") +
            put("临江公园　市民中心", style="font-size:52px;color:#fff;margin-top:6px") + "</div>")
    scene("ot025", s, "地铁出口指示牌，字母出口号加两个目的地，黑底", bg="dark", tf="perspective(1300px) rotateY(-18deg) rotateX(-6deg)",
          extra=wall("#3b3e44", TILE), fx=c.glare(700, 200, 500, 260, .3))

    s = box(140, 160, 1000, 260, flex + "background:#0d8a4a;border:6px solid #e6e6e6",
            put("安泰大药房", style="font-size:130px;color:#fff;font-weight:700;letter-spacing:16px"))
    s += box(140, 470, 470, 110, flex + "background:#fff;border:4px solid #0d8a4a",
             put("24小时营业", style="font-size:62px;color:#0d8a4a;font-weight:700"))
    s += box(670, 450, 470, 330, flex + "background:rgba(255,255,255,.9);border-radius:6px;padding:10px 20px",
             put("医保定点药店", style="font-size:40px;color:#c0392b;font-weight:700") +
             put("夜间购药请按门铃", style="font-size:34px;color:#222;margin-top:10px") +
             put("免费测量血压", style="font-size:34px;color:#222;margin-top:8px") +
             put("执业药师在岗", style="font-size:34px;color:#222;margin-top:8px"))
    scene("ot026", s, "药店门头、小招牌和玻璃上的告示贴，夜景、灯箱发光；先门头，再左下招牌，再右下告示", bg="dusk", tf="perspective(1200px) rotateY(14deg)",
          fx=c.glare(200, 150, 900, 300, .3), css=".s{box-shadow:0 0 50px rgba(120,255,170,.35)}")

    inner = (put("今日特价", style=f"font-family:{c.HANN};font-size:84px;color:#ffe14d", hand="ot027") +
             put("砂糖橘 5.8元/斤", style=f"font-family:{c.HANN};font-size:66px;color:#fff;margin-top:20px", hand="ot027") +
             put("红富士 6.5元/斤", style=f"font-family:{c.HANN};font-size:66px;color:#ff9ec4;margin-top:12px", hand="ot027"))
    s = box(340, 120, 600, 720, flex + "background:#20302a;border:18px solid #8a5a2b;box-shadow:0 10px 20px rgba(0,0,0,.5)", inner)
    scene("ot027", s, "水果店门口的粉笔小黑板，手写体彩色粉笔", extra=wall("#a69482", TILE), tf="perspective(1200px) rotateX(8deg) rotateZ(-3deg)")

    s = box(110, 230, 1060, 210, flex + "background:linear-gradient(#f2f2f2,#cfcfcf);border:4px solid #999",
            put("杭州市青澜小学", style=f"font-family:{c.KAI};font-size:140px;color:#b8191f;letter-spacing:10px;font-weight:700"))
    s += box(110, 440, 1060, 520, "background:#bdb5a5;background-image:" + BRICK, "")
    scene("ot028", s, "校门上的校名，红色楷体，斜着拍", bg="sky", tf="perspective(1000px) rotateY(-30deg)")

    s = box(450, 120, 380, 720, flex + "background:#ffcf00;border:8px solid #222;border-radius:18px;clip-path:polygon(0 0,100% 0,100% 100%,0 100%)",
            '<div style="width:0;height:0;border-left:110px solid transparent;border-right:110px solid transparent;border-bottom:190px solid #222;margin-bottom:30px"></div>' +
            put("小心地滑", style="font-size:80px;font-weight:700;color:#222;writing-mode:horizontal-tb") +
            put("CAUTION WET FLOOR", style="font-size:28px;font-weight:700;color:#222;margin-top:10px"))
    scene("ot029", s, "商场地上的黄色警示牌，中英文，地面反光", extra=wall("#d8d4cc", TILE), tf="perspective(1000px) rotateX(10deg) rotateY(-14deg)",
          fx=c.glare(300, 700, 700, 260, .5))

    s = box(80, 360, 520, 600, "background:#4a4a48", "") + box(680, 360, 520, 600, "background:#5a5248", "")
    s += box(596, 120, 88, 840, "background:#8d857a;background-image:" + BRICK, "")     # a pillar between the two shops
    s += box(80, 160, 520, 200, flex + "background:#fff;border:6px solid #2a5caa",
             put("理发　烫染", style="font-size:90px;color:#2a5caa;font-weight:700"))
    s += box(150, 430, 380, 300, flex + "background:#fff8d6;border:3px solid #999;padding:10px",
             put("洗剪吹 25元", style="font-size:40px;color:#222") + put("烫发 128元起", style="font-size:40px;color:#222") +
             put("老人小孩 15元", style="font-size:40px;color:#222") + put("周二休息", style="font-size:34px;color:#c0392b;margin-top:8px"))
    s += box(680, 160, 520, 200, flex + "background:#f7e04a;border:6px solid #8a6d0c",
             put("王师傅修鞋配钥匙", style="font-size:58px;color:#222;font-weight:700"))
    s += box(740, 430, 400, 260, flex + "background:#fff;border:3px solid #999;padding:10px",
             put("修鞋 换鞋跟 配钥匙", style="font-size:34px;color:#222") + put("修拉链 修包", style="font-size:34px;color:#222") +
             put("电话 138 0000 4321", style="font-size:34px;color:#222;margin-top:8px"))
    scene("ot030", s, "相邻两家小店，中间隔一根墙垛：一家一家读，先左店招牌和门口价目贴，再右店招牌和说明", extra=wall("#c4bbaa"), tf="perspective(1400px) rotateY(10deg) rotateX(-4deg)")

    neon = "text-shadow:0 0 8px currentColor,0 0 24px currentColor;font-weight:700"
    s = box(120, 200, 1040, 400, "display:flex;justify-content:space-around;align-items:center",
            put("夜宵", "span", style=f"font-size:160px;color:#ff4fa3;{neon}") + put("烧烤", "span", style=f"font-size:160px;color:#4fe3ff;{neon}") +
            put("啤酒", "span", style=f"font-size:160px;color:#ffe14f;{neon}"))
    scene("ot031", s, "夜里的霓虹灯字，三种颜色、光晕重", bg="dark", tf="perspective(1300px) rotateY(-12deg)")

    s = box(200, 260, 1000, 320, flex + "background:#1c5d99;border-top:20px solid #f3c300;border-bottom:20px solid #f3c300",
            put("道路施工期间 给您出行带来不便 敬请谅解", style="font-size:42px;color:#fff;font-weight:700;white-space:nowrap") +
            put("青川路改造工程", style="font-size:36px;color:#fff;margin-top:14px;white-space:nowrap"))
    scene("ot032", s, "工地围挡上的标语，长条透视、远端变小", bg="street", tf="perspective(800px) rotateY(38deg)")

    s = box(160, 300, 960, 200, "background:#1d3b5c;border-radius:10px;display:flex;justify-content:space-around;align-items:center",
            put("← 电梯", "span", style="font-size:80px;color:#fff;font-weight:700") + put("洗手间 →", "span", style="font-size:80px;color:#fff;font-weight:700"))
    scene("ot033", s, "商场吊牌，左右两个箭头方向，先左后右", extra=wall("#e4e0d8", TILE), tf="perspective(1200px) rotateX(-14deg) rotateY(-10deg)",
          fx=c.light(90, .2, .2))

    s = box(160, 140, 960, 250, flex + "background:linear-gradient(#fff6f1,#ffe2d6);border:6px solid #e46b52;border-radius:30px",
            put("茶语时光", style=f"font-family:{c.YUAN};font-size:130px;color:#e46b52;font-weight:700"))
    s += box(160, 420, 960, 110, flex + "background:#e46b52;border-radius:20px",
             put("奶茶　果茶　咖啡　甜品", style="font-size:56px;color:#fff"))
    scene("ot034", s, "奶茶店门头圆体大字加一排品类", extra=wall("#ebe6df", TILE), tf="perspective(1300px) rotateY(16deg)",
          fx=c.glare(700, 100, 400, 300, .4))

    s = box(300, 180, 680, 440, flex + "background:#fff;border:10px solid #1a7f3c;border-radius:14px",
            put("P", style="font-size:170px;font-weight:700;color:#fff;background:#1a5fb4;padding:0 50px;border-radius:14px") +
            put("临时停车 限时30分钟", style="font-size:52px;color:#1a7f3c;font-weight:700;margin-top:20px"))
    s += box(300, 650, 680, 240, flex + "background:#fff;border:6px solid #1a7f3c;border-radius:10px",
             put("每天7:00-21:00　超时每小时5元", style="font-size:36px;color:#222") +
             put("夜间21:00后免费停放", style="font-size:36px;color:#222;margin-top:6px") +
             put("请勿占用盲道和消防通道", style="font-size:36px;color:#c0392b;margin-top:6px"))
    scene("ot035", s, "路边停车提示牌，P 字加限时说明，下面一块收费和注意事项，逆光", bg="sky", tf="perspective(1200px) rotateY(-24deg)",
          fx=c.light(200, .35, .2))


# ================================================================================================ 手写

PAPER_CSS = {
    "lined": "background:#fdfcf6;background-image:repeating-linear-gradient(180deg,transparent 0 51px,#9ec3e6 51px 53px);background-position:0 30px",
    "grid": "background:#fffdf5;background-image:repeating-linear-gradient(90deg,transparent 0 59px,#e8a3a3 59px 61px),repeating-linear-gradient(180deg,transparent 0 59px,#e8a3a3 59px 61px)",
    "sticky": "background:#ffe97a;box-shadow:0 12px 24px rgba(0,0,0,.35)",
    "plain": "background:#fbfaf3",
    "card": "background:#fff3f3;border:6px double #e08a8a",
}


def hand(pid, lines, font, paper="lined", width=880, size=34, color="#1f2a6b", tf="perspective(1300px) rotateX(6deg) rotateZ(-2deg)",
         bg="desk", design="", jitter=(0.6, -0.8, 0.3, -0.4, 0.9, -0.2), fx="", lh=1.55, shot="1280x960"):
    inner = ""
    for i, l in enumerate(lines):
        j = jitter[i % len(jitter)]
        inner += put(l, style=f"transform:rotate({j * .6:.2f}deg) translateX({j * 6:.0f}px)", hand=pid)
    css = (f".hw{{width:{width}px;{PAPER_CSS[paper]};padding:40px 50px 50px;font-family:{font};font-size:{size}px;line-height:{lh};"
           f"color:{color};box-shadow:0 10px 26px rgba(0,0,0,.35)}}")
    c.photo(pid, f'<div class="hw">{inner}</div>', css, bg=bg, tf=tf, fx=fx, size=shot)
    done(pid, "手写", design)


PORTRAIT = dict(shot="960x1280", width=860, size=33, lh=1.6)


def handwriting():
    hand("ot036", ["成语听写", "1. 守株待兔　2. 画蛇添足　3. 井底之蛙", "4. 拔苗助长　5. 刻舟求剑　6. 狐假虎威",
                   "7. 亡羊补牢　8. 对牛弹琴　9. 半途而废", "10. 胸有成竹　11. 叶公好龙　12. 掩耳盗铃",
                   "造句：", "1. 做事情不能半途而废，要坚持到底。", "2. 他胸有成竹地走上讲台，把题目讲得清清楚楚。",
                   "3. 发现错误要及时改正，亡羊补牢，为时不晚。", "订正：“拔苗助长”的“拔”是提手旁。"],
         c.HANN, paper="grid", size=32, lh=1.85, width=900, design="作业本上的成语听写加造句和订正，方格纸、编号和成语交错",
         shot="1280x960", tf="perspective(1300px) rotateX(5deg) rotateZ(-1.5deg)")
    hand("ot037", ["周六要买：", "鸡蛋一盒　牛奶两箱", "西红柿 土豆 青椒", "洗衣液　抽纸", "酱油（要生抽）", "给妈妈带降压药", "顺路取干洗的大衣"],
         c.PEN, paper="sticky", width=520, size=40, design="冰箱上的便利贴购物清单，字少、纸面黄色", bg="whitedesk",
         tf="perspective(1300px) rotateZ(4deg)")
    hand("ot038", ["小陈：", "我今天加班，晚饭不用等我，冰箱里有昨天剩的饺子。", "楼下快递柜有你的包裹，取件码 6283，明早八点前要取，",
                   "过了时间会退回去。", "猫粮在阳台柜子第二层，记得喂一下，水也换一换。", "空调遥控器没电了，抽屉里有新电池。", "我妈寄来的腊肠放在冷冻层，周末我们一起做煲仔饭吧。",
                   "房东说周五上午来修热水器，你要是在家帮忙开个门。", "—— 阿杰　周三下午"], c.WAWA, paper="plain", width=980, size=31,
         design="室友留的便条，取件码数字要读准；娃娃体", bg="graydesk", tf="perspective(1300px) rotateX(10deg) rotateZ(-3deg)")
    hand("ot039", ["11月29日　星期日　晴", "今天和爸爸去西溪湿地骑车，一圈下来腿都酸了。", "芦苇已经黄了，风一吹就沙沙地响，",
                   "湖边有很多白鹭，站在浅水里一动不动，", "好像在想什么心事。爸爸说它们在等小鱼游过来。", "中午我们在农家乐吃了笋干烧肉和清炒茭白，",
                   "爸爸说比家里做的好吃，我觉得还是妈妈做的香。", "吃完饭我们去看了一个小小的湿地博物馆，", "里面有很多鸟的标本，还有一张很大的地图，",
                   "上面画着每种鸟冬天从哪里飞来。", "回家路上下起了小雨，我们躲进路边的亭子，", "一边吃橘子一边等雨停。", "今天虽然累，但是真开心！",
                   "下次想叫上妈妈一起去。"], c.HANN, paper="lined", design="一整页横线本日记（约 230 字），行微斜", **PORTRAIT,
         tf="perspective(1300px) rotateX(5deg) rotateZ(1.5deg)")
    hand("ot040", ["红烧肉做法（外婆教的）", "1. 五花肉一斤切成麻将块，冷水下锅焯水，加姜片和料酒，", "　 撇去浮沫后捞出，用温水冲干净。",
                   "2. 锅里少放油，放二十克冰糖，小火慢慢炒出枣红色的糖色。", "3. 下肉块翻炒上色，加生抽两勺、老抽半勺，炒匀。",
                   "4. 加开水没过肉，放八角两个、桂皮一小块、香叶两片，", "　 盖上盖子小火炖一小时，中间翻一次，别糊底。",
                   "5. 最后开大火收汁，汁变浓稠就关火，撒葱花出锅。", "外婆说：糖色别炒过头，发苦就得重来。"],
         c.KAI, paper="lined", width=1000, size=29, lh=1.82, color="#222", design="楷体手写菜谱，步骤编号、调料用量",
         bg="whitedesk", tf="perspective(1200px) rotateX(8deg) rotateZ(-1deg)", fx=c.shadow(700, 500, 700, 500, .3))
    hand("ot041", ["电话留言", "11月30日 下午3点20分", "王阿姨来电：", "明天上午十点的体检改到下午两点，", "地点不变，在社区医院二楼。",
                   "记得空腹，带上医保卡。", "另外：物业通知周四停电检修，",
                   "上午九点到十一点，冰箱里的东西别放太多。", "快递员说包裹放在门卫室了，下班顺路取。", "回电：139 0000 2468"],
         c.YUPPY, paper="plain", width=860, size=33, shot="960x1280",
         design="电话旁的留言条，改了的时间和号码", bg="desk", tf="perspective(1300px) rotateX(6deg) rotateZ(3deg)")
    hand("ot042", ["期末复习计划", "周一：数学第三、四单元错题，重做练习册第45页到52页", "周二：英语单词 Unit 5-8 默写，背课文对话",
                   "周三：语文古诗文背诵 + 作文提纲（写景、写人各一篇）", "周四：物理实验题、电路图，整理公式卡片",
                   "周五：模拟卷一套，限时90分钟，对答案后把错题抄到本子上", "周六上午：化学方程式默写　下午：休息、打球",
                   "周日：整理所有科目的笔记，早点睡！", "每天晚上十点半前睡觉，手机交给妈妈。"],
         c.PEN, paper="grid", width=1060, size=29, lh=2.07, design="方格纸上的复习计划，中英数字混排",
         tf="perspective(1300px) rotateX(4deg) rotateZ(-2.5deg)")
    hand("ot043", ["静夜思　李白", "床前明月光，疑是地上霜。", "举头望明月，低头思故乡。", "春晓　孟浩然", "春眠不觉晓，处处闻啼鸟。",
                   "夜来风雨声，花落知多少。", "望庐山瀑布　李白", "日照香炉生紫烟，遥看瀑布挂前川。", "飞流直下三千尺，疑是银河落九天。",
                   "登鹳雀楼　王之涣", "白日依山尽，黄河入海流。", "欲穷千里目，更上一层楼。",
                   "早发白帝城　李白", "朝辞白帝彩云间，千里江陵一日还。", "两岸猿声啼不住，轻舟已过万重山。"], c.XINGKAI, paper="grid", size=33, lh=1.82, color="#111",
         design="行楷抄写四首古诗，一整页格子纸，行书连笔", bg="graydesk", shot="960x1280", width=860,
         tf="perspective(1300px) rotateX(7deg) rotateZ(1deg)")
    hand("ot044", ["周例会记录 12/1", "参会：刘总、小周、雅琴、老韩（请假：阿峰）", "1. 新品包装打样下周二前定稿，小周跟印刷厂确认交期",
                   "2. 双十二活动预算控制在三万以内，雅琴周四前出方案", "3. 客服排班改成两班倒，早班8:00-16:00，晚班14:00-22:00",
                   "4. 仓库盘点安排在12月15日，当天暂停发货", "5. 老韩反映退货率上升，下周拿数据再讨论",
                   "6. 年会定在1月10日，地点待定，预算人均三百", "待办：刘总签采购合同；雅琴约设计师；小周对账",
                   "下次例会：12月8日 上午10点"], c.BAOLI, paper="lined", design="一整页会议记录，日期、人名、预算、时间段",
         **dict(PORTRAIT, size=30, lh=1.77), tf="perspective(1200px) rotateX(9deg) rotateZ(-2deg)", fx=c.glare(600, 300, 400, 300, .3))
    hand("ot045", ["亲爱的小雨：", "生日快乐！", "愿你十岁的这一年", "每天都有好心情，", "考试顺顺利利，", "交到更多的好朋友，",
                   "多读几本喜欢的书，", "长成你想成为的样子。", "寒假来姑姑家，带你去看海！", "爱你的姑姑", "2026.12.6"],
         c.HANN, paper="card", width=660, size=34, color="#a8325e", design="生日贺卡，粉色笔迹、居中排", bg="cloth",
         shot="960x1280", tf="perspective(1300px) rotateZ(-4deg)")


# ================================================================================================ 密集

def label(pid, title, kvs, table=None, tail=(), width=820, size=17, design="", bg="whitedesk", tf="perspective(1300px) rotateX(5deg) rotateZ(-1.5deg)",
          fx="", style="background:#fff", font=c.HEI, cols=1, sc=1.15):
    kvs = list(kvs) + MORE.get(pid, [])
    inner = put(title, cls="lt") if title else ""
    inner += f'<div class="kv" style="column-count:{cols};column-gap:30px">' + "".join(put(k, "p") for k in kvs) + "</div>"
    if table:
        inner += "<table>" + "".join("<tr>" + "".join("<td>" + put(x, "span") + "</td>" for x in r) + "</tr>" for r in table) + "</table>"
    inner += "".join(put(t, "p", cls="tl") for t in tail)
    css = (f".lb{{width:{width}px;color:#1a1a1a;{style};padding:26px 30px;font-family:{font};font-size:{size}px;line-height:1.55;"
           "box-shadow:0 10px 26px rgba(0,0,0,.35)}.lt{font-size:" + str(size + 9) + "px;font-weight:700;margin-bottom:8px}"
           ".kv p{break-inside:avoid}table{border-collapse:collapse;margin:8px 0;width:70%}td{border:1px solid #333;padding:2px 8px}.tl{margin-top:4px}")
    c.photo(pid, f'<div class="lb">{inner}</div>', css, bg=bg, tf=tf, fx=fx, sc=sc)
    done(pid, "密集", design)


MORE = {   # later lines of each label (kept apart so the pages above read as written first)
    "ot046": ["温馨提示：本品生产线同时加工含花生、芝麻的产品", "开封后请密封保存，避免受潮影响口感"],
    "ot047": ["温馨提示：乳糖不耐受者请适量饮用", "产品编号：QLR-200-YW", "消费者服务热线：400-800-0000"],
    "ot048": ["【注意事项】忌烟、酒及辛辣、生冷、油腻食物。孕妇慎用。", "【药物相互作用】如与其他药物同时使用可能会发生药物相互作用，详情请咨询医师或药师。"],
    "ot049": ["限压阀压力：70kPa", "售后服务电话：400-800-0000", "请勿在无人看管时长时间保温"],
    "ot050": ["使用期限内请置于阴凉干燥处，避免阳光直射", "如出现皮肤不适请立即停止使用", "消费者热线：400-800-0000"],
    "ot051": ["温馨提示：本品为食用农产品，冲泡前无需洗茶", "茶汤放置过久请勿饮用", "客服电话：0571-8800-7788"],
    "ot052": ["里布：防钻绒面料", "拉链：双头金属拉链", "口袋：两侧斜插袋＋内胆口袋", "发货地：浙江杭州"],
    "ot053": ["使用方法：凉拌、炒菜、红烧时适量添加", "提示：瓶底少量沉淀为大豆蛋白，不影响食用", "客服电话：0750-8800-1122"],
    "ot054": ["使用环境温度：0℃～40℃", "请使用原装数据线充电", "长期不用时请每三个月充电一次"],
    "ot055": ["质量指标：碎米总量≤5.0%　不完善粒≤3.0%", "客服电话：0451-8800-6677", "蒸煮建议：米水比例1:1.2"],
}


def dense():
    label("ot046", "黄油曲奇饼干", [
        "配料：小麦粉、黄油（含量≥15%）、白砂糖、鸡蛋、食用盐、膨松剂（碳酸氢铵）、食用香精",
        "致敏物质提示：含有麸质谷物、乳制品、蛋类", "净含量：320克", "贮存条件：常温、阴凉干燥处保存，开封后请尽快食用",
        "保质期：9个月", "生产日期：见包装底部", "产品标准号：GB/T 20980", "食品生产许可证编号：SC10833010000123",
        "生产商：杭州禾香食品有限公司", "地址：杭州市余杭区禾丰路16号", "客服电话：0571-8800-2233"],
        table=[["项目", "每100克", "营养素参考值%"], ["能量", "2190千焦", "26%"], ["蛋白质", "6.2克", "10%"], ["脂肪", "26.0克", "43%"],
               ["碳水化合物", "62.5克", "21%"], ["钠", "260毫克", "13%"]],
        design="饼干包装背面：配料、许可证编号、营养成分表，小字密集")
    label("ot047", "原味风味发酵乳", [
        "配料：生牛乳（≥85%）、白砂糖、乳清蛋白粉、保加利亚乳杆菌、嗜热链球菌", "净含量：200克", "贮存条件：2℃～6℃冷藏",
        "保质期：21天", "执行标准：GB 19302", "食品生产许可证编号：SC10633050000456", "生产日期及批号：见杯盖",
        "本产品每杯含活性乳酸菌不少于1×10⁶CFU/g", "委托方：青澜乳业有限公司　受委托方：湖州青牧乳品厂", "开盖前请摇匀，开盖后请立即饮用"],
        table=[["项目", "每100克", "NRV%"], ["能量", "385千焦", "5%"], ["蛋白质", "3.1克", "5%"], ["脂肪", "3.2克", "5%"], ["碳水化合物", "12.4克", "4%"], ["钠", "55毫克", "3%"]],
        width=700, size=17, design="酸奶杯身标签，弯曲面透视、冷藏温度和菌数", bg="cloth", tf="perspective(800px) rotateY(-18deg)",
        fx=c.glare(500, 100, 200, 700, .45))
    label("ot048", "清喉润肺颗粒", [
        "【成份】桔梗、甘草、麦冬、金银花、薄荷。辅料为蔗糖、糊精。", "【性状】本品为棕黄色的颗粒；味甜、微苦。",
        "【功能主治】清热利咽，润肺止咳。用于咽喉肿痛，干咳少痰。", "【规格】每袋装10克", "【用法用量】开水冲服。一次1袋，一日3次。",
        "【不良反应】尚不明确。", "【禁忌】糖尿病患者禁服。", "【贮藏】密封，置阴凉干燥处。", "【有效期】24个月",
        "【批准文号】国药准字Z00000000（本品为示例）", "【生产企业】青岚制药有限公司", "生产批号 260918　有效期至 2028/09"],
        width=760, size=17, design="药盒侧面说明，【】条目多，批号有效期数字", bg="whitedesk", tf="perspective(1100px) rotateY(14deg) rotateZ(1deg)",
        style="background:#fff;border-left:22px solid #1d7a4b")
    label("ot049", "", [
        "产品名称：智能电饭煲", "型号：MB-FS4018", "额定电压：220V~", "额定频率：50Hz", "额定功率：860W", "额定容量：4.0L",
        "适用人数：2-8人", "防水等级：IPX1", "防触电保护类别：Ⅰ类", "内胆材质：铝合金不粘涂层", "执行标准：GB 4706.1　GB 4706.19", "产品编号：2611187402356", "生产日期：2026年11月",
        "制造商：佛山禾川电器有限公司", "地址：佛山市顺德区北滘镇工业大道28号", "注意：使用时请勿遮挡蒸汽口，必须使用带接地线的插座"],
        width=720, size=19, design="电器底部铭牌，银色反光、数字单位多", bg="dark", tf="perspective(1000px) rotateX(20deg) rotateZ(-4deg)",
        style="background:linear-gradient(135deg,#d8dadd,#a7abb0);border-radius:10px", fx=c.glare(400, 300, 400, 300, .45))
    label("ot050", "丝滑柔顺洗发露", [
        "适用发质：干枯、毛躁发质", "使用方法：取适量于湿发上，轻轻揉搓至起泡，按摩头皮1-2分钟后用清水冲净。",
        "全成分：水、月桂醇聚醚硫酸酯钠、椰油酰胺丙基甜菜碱、甘油、氯化钠、聚季铵盐-10、柠檬酸、苯甲酸钠、香精",
        "注意事项：仅供外用，避免接触眼睛，如不慎入眼，请立即用清水冲洗。", "净含量：500mL", "保质期：三年", "限期使用日期：见瓶底",
        "生产企业：广州禾露日化有限公司", "化妆品生产许可证编号：粤妆20260000", "产地：广东省广州市"],
        width=640, size=17, design="洗发水瓶背面，成分表长、瓶身曲面", bg="whitedesk", tf="perspective(700px) rotateY(20deg)",
        style="background:#eef6fb", fx=c.glare(380, 120, 160, 700, .5))
    label("ot051", "西湖明前龙井", [
        "产品类别：绿茶", "等级：特级", "原料：鲜茶叶", "净含量：250克（50克×5袋）", "产地：浙江省杭州市", "执行标准：GB/T 18650",
        "冲泡方法：取3克茶叶，用80℃左右的水冲泡，2至3分钟后即可饮用，可续水三次。", "贮存方法：密封、避光、防潮、防异味，冷藏保存更佳",
        "保质期：18个月", "生产日期：2026年4月2日", "茶叶采摘于清明节前，芽叶细嫩，色泽嫩绿，香气清高，滋味鲜醇。", "生产商：杭州云栖茶业有限公司", "食品生产许可证编号：SC11433010000789"],
        width=760, size=18, design="茶叶礼盒侧面，宋体小字、浅底", bg="desk", tf="perspective(1200px) rotateY(-12deg) rotateX(5deg)",
        style="background:#f3efe1", font=c.SONG)
    label("ot052", "产品参数", [
        "品名：加厚连帽羽绒服", "面料：100%聚酯纤维", "里料：100%聚酯纤维", "填充物：白鸭绒（含绒量90%）", "充绒量：180克（L码）",
        "颜色：雾霾蓝 / 燕麦白 / 黑色", "尺码：S M L XL XXL", "版型：宽松", "货号：YR26W-0512", "吊牌价：899元", "上市时间：2026年冬季", "领型：连帽", "袖长：长袖", "厚度：加厚", "适用季节：冬季", "适用场景：通勤、户外、日常", "洗涤说明：建议干洗，不可漂白，不可熨烫",
        "温馨提示：由于拍摄光线及显示器差异，实物颜色可能略有不同，请以实物为准。"],
        width=900, size=19, design="电商详情页的参数块截图，一行一项、小字密排", bg="white", tf="none", style="background:#fafafa")
    label("ot053", "特级酿造酱油", [
        "配料：水、非转基因黄豆、小麦、食用盐、白砂糖、谷氨酸钠、5'-呈味核苷酸二钠", "氨基酸态氮≥1.20g/100mL", "酿造方式：高盐稀态发酵",
        "用途：佐餐和/或烹调", "净含量：1.28L", "贮存条件：阴凉干燥处，开启后请拧紧瓶盖", "保质期：24个月", "产品标准号：GB/T 18186",
        "生产许可证编号：SC10344060000321", "生产商：江门禾美调味食品有限公司"],
        table=[["项目", "每15mL", "NRV%"], ["能量", "42千焦", "1%"], ["蛋白质", "1.2克", "2%"], ["钠", "960毫克", "48%"]],
        width=700, size=17, design="酱油瓶标签，曲面透视，含数字比例和营养表", bg="graydesk", tf="perspective(800px) rotateY(16deg)",
        style="background:#fff8e8", fx=c.glare(450, 100, 180, 760, .4))
    label("ot054", "", [
        "移动电源", "型号：PB-10C", "电池容量：10000mAh 3.7V（37Wh）", "额定容量：6000mAh（5V⎓3A）", "输入：5V⎓2A / 9V⎓2A",
        "USB-C输出：5V⎓3A / 9V⎓2.22A / 12V⎓1.67A", "USB-A输出：5V⎓3A", "总输出：20W Max", "电芯类型：锂离子聚合物电池", "充电时间：约3.5小时（9V⎓2A）", "产品尺寸：102×66×24mm　重量：约210g", "执行标准：GB 4943.1　GB/T 35590",
        "制造商：深圳禾电科技有限公司", "请勿拆解、挤压、投入火中；请勿在高温环境下充电"],
        width=700, size=20, design="充电宝背面丝印，深色底浅色小字、单位符号多", bg="whitedesk", tf="perspective(1000px) rotateX(14deg) rotateZ(5deg)",
        style="background:#26282c;color:#f2f2f2", fx=c.glare(300, 250, 400, 240, .18))
    label("ot055", "东北长粒香大米", [
        "产品类型：粳米", "质量等级：一级", "净含量：5千克", "产地：黑龙江省五常市", "执行标准：GB/T 1354",
        "加工日期：2026年10月15日", "保质期：12个月", "贮存方法：常温、通风干燥处，开袋后请密封保存", "加工单位：五常禾田米业有限公司",
        "地址：五常市稻香路8号", "淘洗次数不宜过多，浸泡30分钟后蒸煮口感更佳", "食品生产许可证编号：SC10123010000654", "营养成分：每100克 能量1470千焦 蛋白质7.4克 脂肪0.8克 碳水化合物77.2克 钠0毫克"],
        width=780, size=18, design="米袋背面，编织袋纹理、褶皱、斜拍", bg="graydesk", tf="perspective(1000px) rotateX(10deg) rotateY(-8deg)",
        style="background:#f5f1e6;background-image:repeating-linear-gradient(90deg,rgba(0,0,0,.04) 0 2px,transparent 2px 5px)", fx=c.shadow(500, 200, 600, 400, .3))


# ================================================================================================ 竖排

def vcol(text, style=""):
    return put(text, style="writing-mode:vertical-rl;width:max-content;height:max-content;flex:none;" + style)


def vscene(pid, inner, design, bg="wall", tf="perspective(1300px) rotateY(-6deg)", css="", fx="", size="1280x960"):
    c.photo(pid, inner, css, bg=bg, tf=tf, fx=fx, size=size)
    done(pid, "竖排", design)


def vertical():
    # 对联：大门（横批、上联在右、下联在左），左边侧门同样，再往左是门牌；整页从右往左读
    red = f"font-family:{c.KAI};color:#111;font-weight:700;background:#c4161c"

    def door(hp, up, down, fs):
        h = put(hp, style=f"{red};padding:10px 30px;font-size:{fs}px;letter-spacing:10px")
        u = vcol(up, f"{red};padding:24px 12px;font-size:{fs}px;letter-spacing:4px")
        d = vcol(down, f"{red};padding:24px 12px;font-size:{fs}px;letter-spacing:4px")
        return (f'<div style="display:flex;flex-direction:column;align-items:center;gap:14px">{h}'
                f'<div style="display:flex;gap:{fs * 3}px">{d}{u}</div></div>')
    main = door("家和业兴", "春回大地山河添锦绣", "福满人间日月焕新光", 52)
    side = door("吉星高照", "一年四季行好运", "八方财宝进家门", 40)
    plate = vcol("梧桐巷十六号", f"font-family:{c.HEI};font-size:30px;color:#fff;background:#1d4fa0;padding:14px 8px;border:3px solid #fff")
    note = vcol("春节休息　正月初一至初五　初六照常营业", f"font-family:{c.HEI};font-size:30px;color:#222;background:#fff;padding:14px 10px;border:2px solid #999")
    inner = f'<div style="display:flex;flex-direction:row-reverse;align-items:flex-start;gap:50px">{main}{side}{plate}{note}</div>'
    vscene("ot056", inner, "两扇门的春联加门牌和一张告示：先大门（横批 → 右上联 → 左下联），再左边侧门，再门牌，最左告示；红纸黑字楷体",
           bg="wall", tf="perspective(1300px) rotateY(-8deg)")

    def strip(pid, cols, font, fs0, fs, fg, bg_, design, bg="wall", tf="perspective(1200px) rotateY(14deg)", fx="", gap=16):
        built = [vcol(t, f"font-family:{font};font-size:{fs0 if i == 0 else fs}px;color:{fg};background:{bg_};padding:24px 14px;"
                         f"margin:0 {gap // 2}px;letter-spacing:4px;box-shadow:0 8px 16px rgba(0,0,0,.4)")
                 for i, t in enumerate(cols)]
        inner = '<div style="display:flex;flex-direction:row-reverse;align-items:flex-start">' + "".join(built) + "</div>"
        vscene(pid, inner, design, bg=bg, tf=tf, fx=fx)

    strip("ot057", ["老街茶馆", "明前龙井　碧螺春　安吉白茶　凤凰单丛", "茶室包厢　棋牌雅座　欢迎预约", "营业时间　早九点至夜十一点", "地址　老街东口石桥边", "茶点　瓜子　花生　桂花糕　绿豆糕", "每位茶位费十元　续水免费", "周末下午有评弹演出", "本店茶叶均可外带"],
          c.LIBIAN, 96, 36, "#f4ead2", "#5a2a1a", "茶馆门口五条竖招牌：最右店名，往左八条说明，从右往左读")

    def scroll(pid, lines, font, fs, design, small=(), fx="", tf="perspective(1400px) rotateY(-4deg)", bg="wall"):
        built = [vcol(t, f"font-family:{font};font-size:{fs * .6 if i in small else fs:.0f}px;color:{'#6a1a1a' if i in small else '#111'};margin:0 10px;"
                         + ("margin-top:120px" if i in small else ""))
                 for i, t in enumerate(lines)]
        inner = ('<div class="scr" style="display:flex;flex-direction:row-reverse;background-color:#f0e7d0;'
                 'padding:46px 50px;border:14px solid #6b4a2b;box-shadow:0 10px 30px rgba(0,0,0,.45)">' + "".join(built) + "</div>")
        vscene(pid, inner, design, bg=bg, tf=tf, fx=fx, css=".scr{background-image:%s}" % c.PAPER)

    scroll("ot058", ["登高　杜甫", "风急天高猿啸哀", "渚清沙白鸟飞回", "无边落木萧萧下", "不尽长江滚滚来", "万里悲秋常作客", "百年多病独登台",
                     "艰难苦恨繁霜鬓", "潦倒新停浊酒杯", "丙午冬月录杜工部登高一首于临江寓所"], c.XINGKAI, 64, "行楷竖写书法条幅（七律加落款），最右是题目作者，最左是落款，从右往左读",
           small=(0, 9), fx=c.light(120, .15, .3))

    dishes = ["本店招牌", "酸菜鱼　六十八元", "红烧狮子头　四十二元", "宫保鸡丁　三十二元", "鱼香肉丝　二十八元", "清炒时蔬　十八元", "糖醋排骨　四十八元", "水煮牛肉　五十八元", "干锅花菜　二十六元",
              "番茄蛋汤　十五元", "手工馒头　一元一个", "凉拌木耳　十六元", "老鸭汤　三十八元", "米饭　二元"]
    built = [vcol(t, f"font-family:{c.KAI};font-size:{52 if i == 0 else 40}px;color:{'#c00' if i == 0 else '#222'};margin:0 9px;padding:10px 0")
             for i, t in enumerate(dishes)]
    inner = ('<div style="display:flex;flex-direction:row-reverse;background:#e5cfa3;padding:40px 50px;border:14px solid #6b4423;'
             'background-image:repeating-linear-gradient(90deg,rgba(0,0,0,.05) 0 3px,transparent 3px 14px)">' + "".join(built) + "</div>")
    vscene("ot059", inner, "木板竖排菜单，菜名加汉字价格，从右往左读", bg="dark", tf="perspective(1300px) rotateY(10deg) rotateX(-3deg)",
           fx=c.glare(400, 200, 500, 400, .25))

    # 竖排书页：正文一列列从右往左读，最右是篇名，左下角是页码
    body = ("镇子西头有一座石桥，桥下的水终年不急不缓。每到秋天，河边的乌桕叶子一片片红起来，"
            "落在水面上，顺着水慢慢漂到下游的磨坊。小时候我常趴在桥栏上数叶子，忘了回家吃饭，"
            "祖母便提着竹篮站在巷口喊我的小名。后来磨坊拆了，石桥也换成了水泥桥，可每年秋天叶子照样红，"
            "照样落进河里。前些日子回去，桥头多了一家卖桂花糕的小铺，老板娘说她家的方子是从外婆那里传下来的。")
    n = 19
    cols = [body[i:i + n] for i in range(0, len(body), n)]
    built = vcol("桥头的秋天", f"font-family:{c.HEI};font-size:34px;font-weight:700;color:#111;margin:0 26px 0 10px;letter-spacing:6px")
    built += "".join(vcol(t, f"font-family:{c.SONG};font-size:27px;color:#1d1d1d;margin:0 5px;letter-spacing:2px") for t in cols)
    built += vcol("五十三", f"font-family:{c.SONG};font-size:18px;color:#555;margin:0 4px;align-self:flex-end")
    inner = ('<div class="bk" style="display:flex;flex-direction:row-reverse;align-items:flex-start;background-color:#f4efe2;'
             'padding:54px 56px;height:760px;box-shadow:0 10px 30px rgba(0,0,0,.45)">' + built + "</div>")
    vscene("ot060", inner, "竖排印刷的书页：最右是篇名，正文十几列从右往左读，左下角汉字页码；宋体小字", bg="desk",
           tf="perspective(1200px) rotateX(6deg) rotateZ(-2deg)", fx=c.light(70, .12, .35) + c.shadow(-150, 0, 450, 1000, .4),
           css=".bk{background-image:%s}" % c.PAPER)

    strip("ot061", ["福建安溪铁观音　清香型　浓香型", "云南普洱熟茶　七年陈", "武夷山大红袍　岩茶", "茶具　茶点　茶叶礼盒　批发零售", "新茶上市　欢迎品鉴", "本店另售　手工茶饼　陈皮白茶", "支持送货上门　满二百元包邮"],
          c.KAI, 44, 44, "#fff", "#2f5d3a", "茶叶店挂的七条竖幅，楷体，从右往左", tf="perspective(1100px) rotateY(20deg) rotateX(4deg)",
          fx=c.glare(600, 100, 300, 600, .3))

    scroll("ot062", ["钱塘湖春行　白居易", "孤山寺北贾亭西", "水面初平云脚低", "几处早莺争暖树", "谁家新燕啄春泥", "乱花渐欲迷人眼", "浅草才能没马蹄",
                     "最爱湖东行不足", "绿杨阴里白沙堤", "壬寅春日录白乐天诗"], c.LIBIAN, 64,
           "隶书竖写古诗，题目和作者在最右一列，落款在最左，从右往左读", small=(0, 9),
           bg="graydesk", tf="perspective(1300px) rotateX(6deg) rotateZ(-2deg)")

    strip("ot063", ["山居小馆", "营业时间　上午十点至晚上九点", "今日特色　土灶柴火鸡　腊味煲仔饭", "本店不设最低消费　包间可坐十二人", "预订电话　零五七一八八零零四四五六", "停车　门口可停三辆车", "外卖　请提前一小时预订", "本店食材均来自附近农家", "欢迎带朋友来尝尝"],
          c.SONG, 84, 38, "#3a2a1a", "#d9c39a", "饭馆门口竖排立牌：店名和八列说明，电话用汉字写，从右往左读", bg="street",
          tf="perspective(1200px) rotateY(-18deg)", gap=8)

    strip("ot064", ["听雨轩", "民宿", "客房　茶室　露台　观景阳台", "古镇西街十八号", "入住时间　下午两点以后", "退房时间　中午十二点以前", "茶室提供明前龙井与本地桂花茶", "露台可看古镇夜景", "欢迎入住"],
          c.KAI, 100, 40, "#f3e6c2", "#3b2a1e", "古镇民宿门口木刻竖牌，大小不一，从右往左", tf="perspective(1000px) rotateY(24deg)",
          fx=c.shadow(0, 0, 600, 960, .4))

    inner = ('<div style="display:flex;flex-direction:row-reverse;gap:22px;background:#f7f2e6;padding:44px 44px;border:8px solid #9b1b1b">' +
             vcol("翰墨飘香", f"font-family:{c.XINGKAI};font-size:110px;color:#9b1b1b") +
             vcol("青澜区第三届书法作品展", f"font-family:{c.SONG};font-size:50px;color:#222;font-weight:700") +
             vcol("展期　十二月十日至十二月二十日", f"font-family:{c.SONG};font-size:38px;color:#333") +
             vcol("开放时间　每日九点至十七点　周一闭馆", f"font-family:{c.SONG};font-size:38px;color:#333") +
             vcol("地点　区文化馆二楼展厅", f"font-family:{c.SONG};font-size:38px;color:#333") +
             vcol("主办　青澜区文化馆", f"font-family:{c.SONG};font-size:38px;color:#333") +
             vcol("参展作者　六十余位本地书法爱好者", f"font-family:{c.SONG};font-size:38px;color:#333") +
             vcol("每周六下午现场有书法体验课", f"font-family:{c.SONG};font-size:38px;color:#333") +
             vcol("咨询电话　零五七一八八零零六四九七", f"font-family:{c.SONG};font-size:38px;color:#333") +
             vcol("免费参观", f"font-family:{c.HEI};font-size:42px;color:#9b1b1b") + "</div>")
    vscene("ot065", inner, "竖排书法展海报：大标题行楷，后面九列信息，从右往左", bg="wall",
           tf="perspective(1300px) rotateY(-10deg)", fx=c.glare(300, 100, 400, 300, .35))


# ================================================================================================ build

RANGE = {"文档": (100, 1200), "场景": (4, 120), "手写": (40, 400), "密集": (190, 900), "竖排": (45, 190)}


def build():
    ROWS.clear()
    PIECES.clear()
    documents()
    scenes()
    handwriting()
    dense()
    vertical()
    import os
    import sys
    sys.path.insert(0, os.path.dirname(os.path.dirname(c.HERE)))
    import vlm
    for r in ROWS:
        n = len(vlm.norm(r["answer"]))
        lo, hi = RANGE[r["category"]]
        if not lo <= n <= hi:
            print(f"  {r['id']} {r['category']}: 答案 {n} 字，不在 {lo}–{hi}")
    ids = [r["id"] for r in ROWS]
    assert ids == [f"ot{i:03d}" for i in range(1, 66)], ids
    return list(ROWS)
