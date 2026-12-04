"""Desktop todo scenes (td147–td186): 20 whole-screen Mac desktops and 20 dense web pages, built with screen/desktop.py.

Each scene's page is built here (tpl "raw": p["build"](now) returns the whole HTML); gen.py merges these after scenes.py.
Today is 2026-11-24 (Tue) unless a scene sets `now`. The user is 林舟, works at 青石科技 (lin.zhou@qingshi.example),
lives in 青川小区 3 幢 1 单元 502. Every filler mail, chat preview and side list here is written so that it is not
something the user should add (done, past, someone else's, an ad, or no time at all): the key is in one place only.
"""
import os
import random
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import desktop as D  # noqa: E402

from scenes import S, T, PARCEL  # noqa: E402

ME = "林舟"
WORK = "lin.zhou@qingshi.example"
HOME = "linzhou88@qinglan.example"
SCENES = []


def add(cat, build, ev=None, trap=None, never=None, design="", now=None):
    s = {"cat": cat, "tpl": "raw", "p": {"build": build}, "ev": ev or [], "trap": trap, "never": never or [], "design": design}
    if now:
        s["now"] = now
    SCENES.append(s)


# ---------------------------------------------------------------- shared bits

# names from the shared pools that check.py does not allow (real places / brands); swapped wherever they turn up
SWAP = {"浦东新区": "闵行区", "浦东": "闵行", "西湖区": "拱墅区", "西湖": "南湖", "滨江区": "上城区", "滨江": "江干", "云栖": "云岫",
        "钱塘": "临平", "虹桥": "七宝", "湖滨": "湖墅", "杭州东": "杭州城东", "<code>sync.log</code>": "<code>同步日志</code>", "宁波站": "宁波赛区"}
ME_BUBBLE = ".ch-r.me .ch-bb{background:#d7e6fb}"   # the user's own bubbles: not green


def clean(html):
    html = html.replace("林晓", ME)
    for a, b in SWAP.items():
        html = html.replace(a, b)
    return html


def finish_desktop(html, now):
    html = html.replace('<meta name="shot-full" content="no">', f'<meta name="shot-full" content="no"><meta name="now" content="{now}">', 1)
    return clean(html)


def web_shot(win, now, h, title="网页"):
    """One maximised browser window as the whole screenshot (1440 wide, h tall)."""
    css = D.DESK_CSS + win["css"] + f"html,body{{width:1440px;height:{h}px;overflow:hidden}}"
    lights = ('<div class="lights" style="top:13px"><i style="background:#ff5f57"></i><i style="background:#febc2e"></i>'
              '<i style="background:#28c840"></i></div>')
    return clean(f'<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="shot" content="1440x{h}">'
                 f'<meta name="shot-full" content="no"><meta name="now" content="{now}"><title>{D.esc(title)}</title><style>{css}</style></head><body>'
                 f'<div class="win" style="left:0;top:0;width:1440px;height:{h}px;border-radius:0;box-shadow:none">{lights}'
                 f'<div class="body">{win["html"]}</div></div></body></html>')


def _chat_key(t):
    m = re.match(r"^(昨天 )?(\d\d):(\d\d)$", t)
    if m:
        return (1 if m.group(1) else 0, -(int(m.group(2)) * 60 + int(m.group(3))))
    if t.startswith("昨天"):
        return (1, 0)
    if t.startswith("星期"):
        return (2, "日六五四三二一".index(t[-1]))
    m = re.match(r"^(\d+)/(\d+)$", t)
    return (3, -(int(m.group(1)) * 32 + int(m.group(2)))) if m else (4, 0)


def chat(rng, **kw):
    """desktop.chat_app, with the conversation list sorted newest first (the open chat sits where its time puts it)."""
    kw.setdefault("me", ME)
    w = D.chat_app(rng, **kw)
    h = w["html"]
    a = h.index('<div class="ch-it')
    b = h.index('</div><div class="ch-mn">')
    items = re.split(r'(?=<div class="ch-it)', h[a:b])[1:]
    items = [it.replace(" pin", "") for it in items]
    items.sort(key=lambda it: _chat_key(re.search(r'<div class="r1"><b>.*?</b><span>([^<]*)</span>', it).group(1)))
    w["html"] = h[:a] + "".join(items) + h[b:]
    w["css"] = w["css"] + ME_BUBBLE
    return w


# harmless inbox lines: done, past, newsletters, ads, other people's chit-chat; no date the user should act on
HMAILS = [
    ("青岚云盘", "您的空间使用已达 80%", "当前已用 4.1 GB / 5 GB，可清理回收站或升级套餐。"),
    ("每周书单", "第 152 期：五本冬夜读物", "本期推荐《第七个冬天》《慢慢来》等，配上热茶刚刚好。"),
    ("财务部", "10月报销已打款", "您提交的 2 笔报销已打款，合计 ¥684.20，请注意查收。"),
    ("{p}", "Re: 方案初稿", "收到，我把第二部分的流程图改了一版，你有空再看看。"),
    ("行旅出行", "您的行程已结束，欢迎评价", "杭州→上海 的行程已完成，评价可得 20 积分。"),
    ("IT 支持", "【工单 #38215】打印机故障已处理", "您提交的工单已处理完成，如仍有问题请回复本邮件。"),
    ("青禾银行", "动账提醒", "您尾号 6621 的账户支出 ¥58.00（餐饮），余额请登录查看。"),
    ("{p}", "周报 11.17-11.21", "本周完成：1. 用户访谈整理 2. 原型第二版 3. 数据看板上线。"),
    ("回声音乐", "你的年度听歌报告来了", "今年你听了 3,281 首歌，最常听的是《晚风吹过的街》。"),
    ("东方快讯", "早报 | 寒潮来袭 本周气温持续走低", "地铁新线开通首日客流破十万；年度流行语发布。"),
    ("{p}", "照片发你了", "上次出去玩的照片都在网盘里，链接见下面，有喜欢的自己存。"),
    ("人力资源部", "11月工资条已发放", "您的 11 月工资条已发放，请登录员工自助平台查看。"),
    ("禾木优选", "您的订单已签收", "订单 DD2026111904417 已签收，感谢您的购买，欢迎评价晒单。"),
    ("{p}", "Re: Re: 接口文档", "第三版的字段有变化，我在文档里标黄了，麻烦前端同学看一下。"),
    ("安全中心", "登录提醒", "您的账号在常用设备上登录，如非本人操作请及时修改密码。"),
    ("在线文档", "王敏 评论了「年终总结提纲」", "“第二部分的数据可以再补一张图”"),
    ("知行学堂", "课程更新：第 8 讲已上线", "《数据分析实战》第 8 讲「可视化进阶」已上线，随时可看。"),
    ("{p}", "合同盖章版扫描件", "附件为双方盖章后的合同扫描件，原件已寄出。"),
    ("星澜旅行", "【广告】三亚 5天4晚 ¥2,399 起", "冬季暖阳游限时特惠，回复 TD 退订。"),
    ("青川电力", "10月电费已缴清", "户号 ****3317 的 10 月电费 ¥126.40 已自动扣款成功。"),
    ("{p}", "Re: 第三季度预算调整", "收到，我这边再核对一下差旅部分。"),
    ("物业服务中心", "11月公共区域保洁情况", "本月楼道保洁和绿化修剪已完成，感谢各位业主配合。"),
    ("青石科技 · 工会", "上周羽毛球赛结果", "感谢大家参与，冠军是研发二组，照片已上传到网盘。"),
    ("{p}", "推荐一本书", "最近在看《慢慢来》，挺适合你的，回头借你。"),
    ("招聘助手", "有 3 个职位与您匹配", "高级产品经理 · 杭州 · 25–40K，点击查看详情。"),
    ("云端笔记", "本周你写了 12 篇笔记", "坚持记录，下周继续加油。"),
    ("{p}", "会议纪要（需求讨论）", "讨论结论：先做列表页，详情页下期再排。"),
    ("长风汽车", "【广告】年末购车季 置换补贴 8000", "新款 SUV 限时金融 0 首付，回复 TD 退订。"),
    ("拾光相册", "一年前的今天", "来看看你一年前拍的 32 张照片。"),
    ("{p}", "Re: 周末的照片", "哈哈拍得不错，第三张我要了。"),
    ("青禾学堂", "【广告】成人本科招生简章", "名师直播 · 免费试听 3 节，回复 TD 退订。"),
    ("{p}", "谢谢！", "上次帮忙看的简历，对方已经约我面试了，改天请你喝咖啡。"),
]
CHATS = [("家人群", "妈妈：今天降温了记得多穿点"), ("大学室友", "阿杰：[图片]"), ("产品设计组", "陈佳：已经发你邮箱了"), ("周末羽毛球", "老周：哈哈哈哈哈"),
         ("小区业主群", "3幢 王阿姨：谁家的猫跑到楼道里了"), ("骑行俱乐部", "山风：上周的照片发群相册了"), ("读书会", "小鹿：这本书写得真好"),
         ("前端技术交流", "[链接] 一文看懂 CSS 容器查询"), ("部门通知", "孙敏：11月工资条已发放"), ("租房交流", "房东：好的收到"),
         ("健身打卡", "教练 Kevin：今天也要加油💪"), ("项目对接群", "王敏：数据更新了"), ("老同学聚会", "宋雨：👍"), ("周婷", "好嘞"), ("刘洋", "OK"),
         ("陈思远", "辛苦啦～"), ("王敏", "收到，马上处理"), ("郑浩", "哈哈哈"), ("黄立", "明白"), ("何睿", "[表情]"), ("小区快递群", "群主：今天驿站 9 点开门")]


def chats(rng, skip=(), n=16):
    pool = [c for c in CHATS if c[0] not in skip]
    return [(a, b, None, rng.choice([0, 0, 0, 1, 2, 5, 12])) for a, b in rng.sample(pool, n)]


def mails(rng, now, n, skip=()):
    """n harmless inbox rows, newest first, the first few today (before now)."""
    t = int(now[11:13]) * 60 + int(now[14:16])
    pool = [m for m in rng.sample(HMAILS, len(HMAILS)) if m[1] not in skip]
    out = []
    for i in range(n):
        f, s, pv = pool[i % len(pool)]
        if i < 4:
            t -= rng.randint(9, 55)
            when = f"{t // 60:02d}:{t % 60:02d}"
        elif i < 9:
            when = "昨天"
        else:
            when = rng.choice(["11月22日", "11月21日", "11月20日", "11月19日", "11月18日", "11月17日"])
        out.append({"from": D.person(rng) if f == "{p}" else f, "subject": s, "preview": pv, "time": when,
                    "unread": i < 5 and rng.random() < .5, "attach": rng.random() < .2})
    return out


def webmail(rng, now, om, n=21, account=WORK, site="青岚邮箱"):
    return D.webmail_page(rng, site=site, account=account, open_mail=om, mails=mails(rng, now, n, {om["subject"]}), nmails=n + 1)


def mailapp(rng, now, om, n=15):
    return D.mail_app(rng, open_mail=om, mails=mails(rng, now, n, {om["subject"]}), account=ME, nmails=n + 1)


def note(app, title, body, time="现在", icon=None, color=None):
    return D.notification(app, title, body, time=time, icon=icon, color=color)


NEWS_NOTE = note("东方快讯", "寒潮蓝色预警", "今夜至明天全市气温下降 8℃ 左右，请注意添衣保暖", "9:41", "📰", "#c62828")
MUSIC_NOTE = note("回声音乐", "每日推荐已更新", "根据你最近常听的歌，为你挑了 30 首", "8:00", "🎵", "#e0457b")


def notes_win(rng, title, body):
    return D.notes_app(rng, title=title, body=body, date="2026年11月23日 21:40")


# ---------------------------------------------------------------- generic dense site (own web pages)

SITE_CSS = """
.st{font-size:13px;color:#222;background:#f3f4f6;min-height:100%}
.st-top{height:28px;background:#2b2f36;color:#b9bec7;font-size:12px;display:flex;align-items:center;gap:16px;padding:0 32px}
.st-top .r{margin-left:auto;display:flex;gap:14px}
.st-hd{background:#fff;display:flex;align-items:center;gap:26px;padding:0 32px;height:58px;border-bottom:1px solid #e3e5e8}
.st-hd.dk{background:var(--c);color:#fff;border:none}.st-hd.dk .st-logo{color:#fff}.st-hd.dk .st-nav{color:#eef}.st-hd.dk .st-nav .on{color:#fff;border-color:#fff}
.st-hd.dk .st-sch{background:rgba(255,255,255,.18);border:none;color:#e6e6f0}
.st-logo{font-size:21px;font-weight:800;color:var(--c);white-space:nowrap}.st-logo small{font-size:12px;color:#999;font-weight:400;margin-left:6px}
.st-nav{display:flex;gap:22px;font-size:14px;color:#333;white-space:nowrap}.st-nav span{padding:18px 0 16px;border-bottom:2px solid transparent}.st-nav .on{color:var(--c);font-weight:600;border-color:var(--c)}
.st-sch{margin-left:auto;width:250px;height:30px;border:1px solid #dcdcdc;border-radius:15px;padding:0 12px;display:flex;align-items:center;color:#aaa;font-size:12px;flex:none}
.st-u{display:flex;align-items:center;gap:6px;font-size:13px;white-space:nowrap}
.st-crumb{padding:10px 32px 0;font-size:12px;color:#888}
.st-b{display:flex;gap:16px;padding:10px 32px 16px;align-items:flex-start}
.st-l{width:210px;flex:none}.st-m{flex:1;min-width:0}.st-r{width:300px;flex:none}
.cd{background:#fff;border:1px solid #e4e6ea;border-radius:6px;padding:14px 18px;margin-bottom:12px}
.cd h1{font-size:20px;line-height:1.4;margin-bottom:6px}.cd h3{font-size:15px;margin-bottom:8px;display:flex;justify-content:space-between;align-items:baseline}
.cd h3 span{font-size:12px;color:#999;font-weight:400}
.meta{font-size:12px;color:#888;display:flex;gap:16px;margin-bottom:8px;flex-wrap:wrap}
.cd p{font-size:13.5px;line-height:1.75;margin:5px 0}
.kv{display:grid;grid-template-columns:110px 1fr;gap:7px 12px;font-size:13.5px;line-height:1.5}.kv b{color:#888;font-weight:400}
table.tb{width:100%;border-collapse:collapse;font-size:12.5px}table.tb th{background:#f5f6f8;color:#666;font-weight:500;text-align:left;padding:7px 8px;border-bottom:1px solid #e6e6e6;white-space:nowrap}
table.tb td{padding:7px 8px;border-bottom:1px solid #f0f0f0;vertical-align:top}table.tb tr.k td{background:#fffbe8}
.tag{display:inline-block;font-size:11.5px;padding:1px 7px;border-radius:3px;white-space:nowrap}
.t-ok{background:#e8f7ee;color:#2a9d55}.t-w{background:#fff3e0;color:#d97706}.t-x{background:#f2f2f2;color:#888}.t-b{background:#e6f0ff;color:#2f6fde}.t-r{background:#fdecec;color:#d9363e}
.stt{display:flex;gap:14px;align-items:center;border-radius:6px;padding:12px 16px;margin-bottom:12px}.stt .ic{font-size:28px}.stt b{font-size:16px;display:block}.stt span{font-size:12.5px;opacity:.85}
.li{font-size:12.5px;line-height:23px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;color:#444;display:flex;gap:8px}.li .t{flex:1;overflow:hidden;text-overflow:ellipsis}.li .d{color:#999;flex:none}
.ad{border-radius:6px;padding:14px 16px;color:#fff;margin-bottom:12px;position:relative}.ad b{font-size:16px;display:block}.ad p{font-size:12.5px;margin:4px 0 8px}
.ad span{background:#fff;color:#333;padding:2px 12px;border-radius:12px;font-size:12px}.ad i{position:absolute;right:6px;bottom:4px;font-size:10px;font-style:normal;opacity:.75}
.sn{background:#fff;border:1px solid #e4e6ea;border-radius:6px;padding:8px 0;margin-bottom:12px}.sn h6{font-size:12px;color:#999;font-weight:400;padding:8px 16px 4px}
.sn div{padding:6px 16px;font-size:13px;color:#444}.sn div.on{background:var(--cl);color:var(--c);font-weight:600;border-left:3px solid var(--c);padding-left:13px}
.btn{display:inline-block;padding:6px 18px;border-radius:4px;background:var(--c);color:#fff;font-size:13px;margin-right:8px}.btn.g{background:#fff;color:#555;border:1px solid #ccc}
.st-ft{background:#2b2f36;color:#9aa0a8;font-size:12px;text-align:center;line-height:1.9;padding:16px}
.tl{border-left:2px solid #e3e3e3;margin-left:6px;padding-left:16px}.tl div{position:relative;font-size:13px;padding:3px 0 9px;color:#666}
.tl div:before{content:"";position:absolute;left:-22px;top:8px;width:10px;height:10px;border-radius:50%;background:#ccc}.tl div.on{color:#222}.tl div.on:before{background:var(--c)}.tl div i{font-style:normal;color:#999;font-size:12px;margin-right:10px}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:12px}
.pc{display:flex;gap:10px;padding:8px 0;border-bottom:1px solid #f2f2f2;font-size:12.5px}.pc .im{width:56px;height:56px;border-radius:4px;flex:none;display:flex;align-items:center;justify-content:center;font-size:26px}
.pc b{font-weight:500;display:block;line-height:1.4}.pc em{font-style:normal;color:#e4393c}
"""


def esc(s):
    return D.esc(s)


def card(title, inner, right=""):
    h = f'<h3>{esc(title)}<span>{esc(right)}</span></h3>' if title else ""
    return f'<div class="cd">{h}{inner}</div>'


def kv(pairs):
    return '<div class="kv">' + "".join(f"<b>{esc(a)}</b><span>{esc(b)}</span>" for a, b in pairs) + "</div>"


def table(cols, rows, hl=()):
    th = "".join(f"<th>{esc(c)}</th>" for c in cols)
    trs = []
    for i, r in enumerate(rows):
        tds = []
        for v in r:
            if isinstance(v, tuple):   # (text, tag class)
                tds.append(f'<td><span class="tag {v[1]}">{esc(v[0])}</span></td>')
            else:
                tds.append(f"<td>{esc(v)}</td>")
        trs.append(f'<tr class="{"k" if i in hl else ""}">{"".join(tds)}</tr>')
    return f'<table class="tb"><tr>{th}</tr>{"".join(trs)}</table>'


def lis(items):
    return "".join(f'<div class="li"><span class="t">· {esc(a)}</span><span class="d">{esc(b)}</span></div>' for a, b in items)


def paras(text):
    return "".join(f"<p>{esc(p)}</p>" for p in text.split("\n"))


def ad(title, sub, btn, bg):
    return f'<div class="ad" style="background:{bg}"><b>{esc(title)}</b><p>{esc(sub)}</p><span>{esc(btn)}</span><i>广告</i></div>'


def side_nav(groups):
    out = '<div class="sn">'
    for g, items in groups:
        out += f"<h6>{esc(g)}</h6>" if g else ""
        for it in items:
            on = it.startswith("*")
            out += f'<div class="{"on" if on else ""}">{esc(it.lstrip("*"))}</div>'
    return out + "</div>"


def site(*, brand, domain, color, light, nav, on=0, user=ME, crumb="", left="", main="", right="", dark=False, top=None,
         foot=None, title="网页"):
    navh = "".join(f'<span class="{"on" if i == on else ""}">{esc(n)}</span>' for i, n in enumerate(nav))
    tp = top or ["首页", "手机版", "帮助中心", "客服热线 000-0000-0000"]
    toph = (f'<div class="st-top"><span>{esc(tp[0])}</span>' + "".join(f"<span>{esc(x)}</span>" for x in tp[1:-1]) +
            f'<div class="r"><span>{esc(tp[-1])}</span><span>消息 3</span><span>退出</span></div></div>')
    fl = foot or ["关于我们", "联系我们", "隐私政策", "用户协议", "意见反馈", "网站地图"]
    cols = [("新手上路", ["注册登录", "账号安全", "常见问题", "使用指南"]), ("服务支持", ["在线客服", "投诉建议", "退款说明", "发票说明"]),
            ("关于我们", ["公司介绍", "加入我们", "合作伙伴", "媒体报道"]), ("下载 App", ["手机版", "平板版", "电脑客户端", "小程序"])]
    colh = ('<div style="display:flex;justify-content:center;gap:90px;padding-bottom:10px;margin-bottom:8px;border-bottom:1px solid #3a3f47;text-align:left">' +
            "".join(f'<div><b style="color:#d0d4da;font-weight:500">{esc(g)}</b>' + "".join(f"<div>{esc(x)}</div>" for x in xs) + "</div>" for g, xs in cols) + "</div>")
    html = (f'<div class="st" style="--c:{color};--cl:{light}">{toph}<div class="st-hd{" dk" if dark else ""}"><div class="st-logo">{esc(brand)}<small>{esc(domain)}</small></div>'
            f'<div class="st-nav">{navh}</div><div class="st-sch">🔍 搜索</div><div class="st-u">{D.avatar(user, 26)}<span>{esc(user)} ▾</span></div></div>'
            + (f'<div class="st-crumb">{esc(crumb)}</div>' if crumb else "") +
            f'<div class="st-b">{f"<div class=st-l>{left}</div>" if left else ""}<div class="st-m">{main}</div>{f"<div class=st-r>{right}</div>" if right else ""}</div>'
            f'<div class="st-ft">{colh}{" | ".join(esc(x) for x in fl)}<br>© 2016-2026 {esc(brand)} {esc(domain)} 版权所有 · 示例ICP备00000000号</div></div>')
    return {"title": title, "html": html, "css": SITE_CSS}


KB_EXTRA = {
    "采购流程说明": ([("比价规则", "同一需求至少比较三家供应商报价，比价记录需上传到采购系统。框架协议内的采购可直接下单，无需重复比价。"),
                      ("付款流程", "验收合格后由需求部门在系统中确认，财务部按合同约定的账期付款。预付款比例原则上不超过合同金额的 30%。")],
                     [("采购金额", "流程", "审批人"), ("5000 元以下", "部门直接采购", "部门负责人"), ("5000 元–5 万元", "比价采购", "采购部"), ("5 万元以上", "招标采购", "分管副总")]),
    "如何上传作业照片": ([("照片要求", "照片请横拍，保证字迹清楚。单张不超过 10 MB，支持 JPG、PNG 格式。"),
                          ("老师批改后", "老师批改后会在作业下方留言，家长可以在「我的消息」里查看提醒。")],
                         [("问题", "解决办法"), ("上传一直转圈", "切换网络后重试"), ("照片太大", "用手机自带编辑功能裁剪"), ("传错了作业", "截止前可删除重传")]),
    "年会筹备说明": ([("场地与彩排", "年会场地由行政部统一预订，正式彩排安排会在年会前一周发出。"),
                      ("报名方式", "节目由各部门负责人统一在 OA「年会节目报名」表单中提交。")],
                     [("事项", "负责部门"), ("场地、餐饮", "行政部"), ("节目统筹", "品牌部"), ("抽奖礼品", "人力资源部")]),
    "差旅报销规定": ([("住宿标准", "一线城市每晚不超过 600 元，其他城市每晚不超过 450 元，超出部分需写明原因。"),
                      ("餐补", "出差期间按天发放餐补，不再报销餐费发票。")],
                     [("城市", "住宿上限/晚", "餐补/天"), ("北京、上海、深圳、广州", "600 元", "120 元"), ("省会城市", "450 元", "100 元"), ("其他城市", "350 元", "80 元")]),
    "请假与调休说明": ([("病假", "病假需附医院证明，3 天以内由直属上级审批，超过 3 天需人力资源部审批。"),
                        ("调休", "加班时长可在 3 个月内调休，过期作废。")],
                       [("假期类型", "审批人", "需要材料"), ("事假", "直属上级", "无"), ("病假", "直属上级 / 人力资源部", "医院证明"), ("年假", "直属上级", "无")]),
}


def kb_page(rng, *, name, title, sections):
    """Internal knowledge base / help page whose body all fits the title (desktop.docs_page fills in cloud-sync text)."""
    more, tb = KB_EXTRA[title]
    secs = list(sections) + more
    body = ""
    for i, (h, t) in enumerate(secs):
        body += f'<h3 style="font-size:16px;margin:14px 0 4px">{esc(h)}</h3>{paras(t)}'
        if i == 1:
            body += '<div style="margin:8px 0">' + table(tb[0], [list(r) for r in tb[1:]]) + "</div>"
    main = card("", f"<h1>{esc(title)}</h1>" + f'<div class="meta"><span>更新于 2026-11-18</span><span>维护人：{esc(D.person(rng))}</span>'
                f'<span>👍 {rng.randint(40, 900)} 人觉得有用</span></div>' + body)
    left = side_nav([("文档目录", ["制度汇总", "*" + title, "常见问题", "表单下载"]), ("常用", ["OA 入口", "报销系统", "通讯录", "IT 服务台"])])
    right = card("本页目录", lis([(h, "") for h, _ in secs])) + card("最近更新", lis([("办公用品领用说明", "11-20"), ("会议室预订规则", "11-12"), ("新员工入职指南", "11-03")]))
    return site(brand=name, domain="", color="#2e7d5b", light="#e8f4ee", nav=["首页", "制度", "流程", "常见问题"], on=1,
                crumb=f"首页 › 文档 › {title}", left=left, main=main, right=right, title=f"{title} - {name}")


def web(page, rng, url, now, h, ntabs=None):
    return web_shot(D.browser(page, rng=rng, url=url, ntabs=ntabs), now, int(os.environ.get("TODO_WEB_H", h)), page["title"])


# =============================================================== 20 whole-screen desktops

def d_q4_review(now):
    rng = random.Random(14701)
    om = {"from": "赵一鸣", "from_addr": "zhao.yiming@qingshi.example", "to": "市场部全体 <market@qingshi.example>", "subject": "【会议邀请】Q4 渠道复盘会",
          "time": "2026年11月24日（星期二）上午 9:26", "list_time": "09:26",
          "invite": {"month": "11月", "day": "26", "title": "Q4 渠道复盘会", "when": "11月26日 星期四 14:30 – 16:00", "where": "青石科技 7 楼 星河会议室"},
          "body": "各位好：\n\n定于本周四（11月26日）下午 14:30–16:00 在 7 楼星河会议室召开 Q4 渠道复盘会，主要过一下 10–11 月各渠道的投放数据，"
                  "并讨论下季度的预算分配。\n\n请各渠道负责人准备 5 分钟左右的汇报，形式不限。\n\n赵一鸣\n青石科技 · 市场部\n分机 8317"}
    br = D.browser(webmail(rng, now, om, account=WORK), rng=rng, url="mail.qinglan.example/inbox/read?id=50213", ntabs=11)
    ch = chat(rng, chat_name="市场部小分队", members=9, chats=chats(rng, ["市场部小分队"]), messages=[
        ("time", "09:05"), ("周婷", "今天下午我请假去医院复查，有事先找陈佳"), ("陈佳", "好的，放心去"),
        ("郑浩", "我周五要去宁波见客户，周报晚点交哈"), ("陈佳", "👌"), ("周婷", "[图片]")])
    mu = D.music_player(rng, playlist="上班不困")
    return finish_desktop(D.desktop([D.at(br, 20, 34, 1160, 910), D.at(ch, 900, 330, 760, 620), D.at(mu, 940, 60, 700, 300)],
                                    now=now, notifications=[NEWS_NOTE], rng=rng, wallpaper=D.WALLS[0]), now)


add("meeting", d_q4_review, [S(["复盘|渠道"], "2026-11-26 14:30", "2026-11-26 16:00", loc=["星河"])],
    design="整屏：网页邮箱打开的会议邀请，周四 14:30–16:00 星河会议室；聊天窗口是同事自己请假、出差（别人的）")


def d_supplier(now):
    rng = random.Random(14802)
    om = {"from": "钱嘉", "from_addr": "qian.jia@qingshi.example", "to": "供应商评审组", "subject": "【改期】年度供应商评审会改至 12月1日",
          "time": "2026年11月24日 09:12", "list_time": "09:12",
          "body": "各位评委：\n\n原定 11月27日（周五）10:00 的年度供应商评审会，因两家供应商临时调整材料，改到 12月1日（下周二）上午 9:30–11:30，"
                  "地点不变，仍在 A座 18 楼 1802 会议室。\n\n请各位在 11月30日（周一）17:00 前把初评打分表填好发回给我，模板见上周的邮件。\n\n"
                  "钱嘉\n青石科技 · 采购部"}
    ma = mailapp(rng, now, om)
    nt = notes_win(rng, "12月要买的东西", "12月要买的东西\n[ ] 冬天的被子\n[ ] 猫砂两袋\n[x] 洗衣液\n[ ] 给爸妈的保温杯\n\n双十二再看看价格")
    page = kb_page(rng, name="青石科技 内部知识库", title="采购流程说明", sections=[
        ("适用范围", "本文适用于公司各部门的日常采购、年度框架采购和供应商准入。单笔金额 5 万元以上的采购须走招标或比价流程。"),
        ("供应商评审", "年度评审由采购部牵头，评审组成员从各业务部门抽调。评审分初评和会评两轮，初评由评委各自打分，会评现场讨论后形成结论。")])
    br = D.browser(page, rng=rng, url="wiki.qingshi.example/procure/flow", ntabs=9)
    return finish_desktop(D.desktop([D.at(ma, 260, 40, 1180, 760), D.at(nt, 980, 420, 680, 520), D.at(br, 20, 120, 1100, 820)],
                                    now=now, notifications=[MUSIC_NOTE], rng=rng, wallpaper=D.WALLS[1]), now)


add("meeting", d_supplier, [T(["打分表|评分|初评"], "2026-11-30 17:00"),
                            S(["供应商|评审"], "2026-12-01 09:30", "2026-12-01 11:30", loc=["1802"])],
    never=["2026-11-27 10:00"],
    design="两件事：邮件客户端里的改期通知，11-30 17:00 前交打分表 + 12-01 9:30–11:30 评审会；旧时间 11-27 10:00 不能写")


def d_dinner(now):
    rng = random.Random(14903)
    ch = chat(rng, chat_name="韩悦", group=False, chats=chats(rng, ["韩悦"]), messages=[
        ("time", "昨天 22:14"), ("韩悦", "这周六晚上有空吗？好久没见了，叫上阿凯一起吃个饭"), ("林舟", "有空！吃啥"),
        ("韩悦", "静安那边新开了家「山野小馆」，云南菜，评价不错"), ("time", "09:31"),
        ("韩悦", "我订好位了：周六 18:30，3 个人，订位留的是你的手机尾号"), ("韩悦", "地址：静安区 昌平路 *** 号 2 楼"),
        ("林舟", "好嘞，周六 18:30 山野小馆见👌")])
    shop = D.shop_list_page(rng, site="禾木优选", query="羽绒服")
    br = D.browser(shop, rng=rng, url="s.hemu.example/search?q=羽绒服", ntabs=12)
    ad1 = note("禾木优选", "双十二预售开启", "12月1日 20:00 起付定金，定金 ¥50 抵 ¥150，爆款低至 5 折", "9:50", "🛍", "#e85d1f")
    return finish_desktop(D.desktop([D.at(ch, 560, 60, 900, 680), D.at(br, 30, 34, 1100, 900)],
                                    now=now, notifications=[ad1], rng=rng, wallpaper=D.WALLS[2]), now)


add("social", d_dinner, [S(["吃饭|聚餐|聚|山野小馆|晚饭|韩悦"], "2026-11-28 18:30", loc=["山野小馆|昌平路"])],
    design="整屏：私聊约周六 18:30 山野小馆；背后是购物网页，通知是双十二广告")


def d_parcel(now):
    rng = random.Random(15004)
    sh = D.spreadsheet(rng, name="11月销售明细.xlsx", nrows=34, selected=(5, 6))
    pg = D.portal_page(rng, site="东方快讯", domain="dongfang.example", city="杭州", weather=("多云", "6~13℃"))
    br = D.browser(pg, rng=rng, url="news.dongfang.example/home", ntabs=10)
    n1 = note("小鹿驿站", "包裹已到站", "您的包裹已到 青石科技园 南门 小鹿驿站，取件码 6-2-3018，请于 11月26日 20:00 前取走", "9:52", "📦", "#2e9d6a")
    n2 = note("禾木优选", "你关注的电暖器降价了", "13 片油汀取暖器 到手价 ¥259，比加入时便宜 ¥40", "9:30", "🛍", "#e85d1f")
    return finish_desktop(D.desktop([D.at(sh, 40, 50, 1080, 680), D.at(br, 380, 160, 1260, 800)],
                                    now=now, notifications=[n1, n2, MUSIC_NOTE], rng=rng, wallpaper=D.WALLS[3]), now)


add("parcel", d_parcel, [T(PARCEL, "2026-11-26 20:00", loc=["南门|小鹿驿站"], note=["6-2-3018"])],
    design="整屏：右上角通知横幅，驿站取件码，11-26 20:00 前取；其他通知是降价广告、音乐推荐")


def event_page(*, brand, domain, color, light, title, status, kvs, intro, others, notice, crumb, nav, right_extra="", user=ME):
    st = (f'<div class="stt" style="background:{light};color:{color}"><span class="ic">✅</span><div><b>{esc(status[0])}</b>'
          f'<span>{esc(status[1])}</span></div></div>') if status else ""
    main = (card("", f"<h1>{esc(title)}</h1>" + st + kv(kvs) + '<div style="margin-top:12px">' +
                 "".join(f'<span class="btn{" g" if i else ""}">{esc(b)}</span>' for i, b in enumerate(["查看电子票", "添加到日历", "分享", "取消报名"])) + "</div>")
            + card("活动介绍", paras(intro)) + card("参与须知", paras(notice))
            + card("常见问题", paras("问：报名成功后在哪里看？\n答：登录后进入「我的报名」即可查看，电子票也在那里。\n"
                                     "问：可以帮朋友报名吗？\n答：每个账号只能报 1 人，朋友需要用自己的账号报名。\n"
                                     "问：活动会延期吗？\n答：如有调整会提前通过短信和站内信通知，请留意。"))
            + card("网友评论（%d）" % (len(intro) % 40 + 12), lis([("期待！上次来过一次，氛围很好", "11-22"), ("名额太少了，下次多开点吧", "11-23"),
                                                                   ("请问可以带小朋友吗？", "11-23"), ("已报名，到时候见～", "11-24")])))
    right = (card("近期其他活动", lis(others), "更多 ›") + right_extra
             + card("热门推荐", lis([("城市夜跑团 · 每周四", "长期"), ("周末手作课：陶艺入门", "收费"), ("亲子自然观察营", "收费"),
                                     ("摄影外拍：老街的冬天", "收费"), ("职场英语角", "免费"), ("桌游之夜", "收费")]), "换一批"))
    return site(brand=brand, domain=domain, color=color, light=light, nav=nav, on=1, crumb=crumb, main=main, right=right, title=title, user=user)


def d_salon(now):
    rng = random.Random(15105)
    pg = event_page(brand="拾页书房", domain="shiye.example", color="#8a5a2b", light="#f7efe6", nav=["首页", "活动", "书单", "会员", "空间预约"],
                    crumb="首页 › 活动 › 冬季读书沙龙", title="冬季读书沙龙 · 第 12 期《慢慢来》共读",
                    status=("报名成功", "报名号 SY1212-037 · 报名人 林舟 · 1 人"),
                    kvs=[("活动时间", "12月5日（周六）14:00–16:30"), ("活动地点", "拾页书房 二楼阅读区（上城区 南山路 *** 号）"), ("费用", "免费（需自带书）"),
                         ("名额", "30 人 · 已报 30 人"), ("主持", "小鹿老师")],
                    intro="这一期我们一起读《慢慢来》。书不厚，讲的是一个人在忙乱的生活里，怎样一点点把节奏放慢。\n活动分三段：先用 20 分钟各自分享印象最深的一段，"
                          "再分组讨论「什么事情值得慢下来」，最后一起写一张给自己的明信片。\n书房会准备热茶和小点心，欢迎带上你的笔记本。",
                    notice="请提前 10 分钟到场签到。\n如临时不能参加，请在活动前一天取消报名，把名额让给候补的书友。\n活动现场会拍照，用于书房公众号的活动回顾。",
                    others=[("手账分享会（未报名）", "12月12日"), ("亲子绘本时间（未报名）", "12月13日"), ("诗歌朗读夜（未报名）", "12月19日"), ("年度书单发布", "12月26日")],
                    right_extra=ad("拾页书房年卡", "全年借阅 + 活动优先报名，¥199/年", "了解一下", "linear-gradient(135deg,#8a5a2b,#c9935b)"))
    br = D.browser(pg, rng=rng, url="www.shiye.example/event/1212", ntabs=10)
    ch = chat(rng, chat_name="读书会", members=42, chats=chats(rng, ["读书会"]), messages=[
        ("time", "11月21日 16:30"), ("小鹿", "上周六《第七个冬天》共读的照片发群相册了，谢谢大家～"), ("阿青", "那天聊得真开心"),
        ("time", "昨天 20:12"), ("小鹿", "第 12 期报名链接发书房网站了，名额 30 个，先到先得"), ("老K", "已报"), ("time", "08:40"), ("阿青", "满了😭 我排候补")])
    return finish_desktop(D.desktop([D.at(br, 20, 34, 1220, 910), D.at(ch, 1000, 300, 660, 640)],
                                    now=now, notifications=[NEWS_NOTE], rng=rng, wallpaper=D.WALLS[0]), now)


add("signup", d_salon, [S(["读书|沙龙|共读|慢慢来"], "2026-12-05 14:00", "2026-12-05 16:30", loc=["拾页书房|南山路"])],
    design="整屏：浏览器里活动报名页显示报名成功；侧栏其他活动标了未报名；群里说的是上周已办的共读（过去的）")


def d_vet(now):
    rng = random.Random(15206)
    ch = chat(rng, chat_name="喵友宠物医院客服", group=False, chats=chats(rng, ["喵友宠物医院客服"]), messages=[
        ("time", "昨天 18:02"), ("林舟", "你好，想给我家猫约一下疫苗加强针，周末可以吗"), ("喵友宠物医院客服", "可以的，我帮您看下周六的号～"),
        ("time", "09:40"), ("喵友宠物医院客服", "林先生您好，已为您家「团子」预约 11月28日（周六）上午 10:40 的猫三联加强针，地址：拱墅区 莫干山路 *** 号 喵友宠物医院 1 楼。"),
        ("喵友宠物医院客服", "来之前别喂太饱，记得带上疫苗本～"), ("林舟", "好的，谢谢！")])
    cal = D.calendar_app(rng, events=[{"day": 0, "start": "10:00", "end": "11:00", "title": "周例会", "place": "3楼 大会议室"}],
                         hours=(8, 20), nfill=20, now=now[11:16])
    pg = D.portal_page(rng, site="东方快讯", domain="dongfang.example", city="杭州", weather=("晴", "6~14℃"))
    br = D.browser(pg, rng=rng, url="news.dongfang.example", ntabs=10)
    return finish_desktop(D.desktop([D.at(ch, 520, 50, 900, 660), D.at(cal, 40, 300, 980, 660), D.at(br, 700, 260, 960, 700)],
                                    now=now, notifications=[NEWS_NOTE], rng=rng, wallpaper=D.WALLS[1]), now)


add("appointment", d_vet, [S(["疫苗|猫三联|团子|宠物"], "2026-11-28 10:40", loc=["喵友|莫干山路"], note=["疫苗本"])],
    design="整屏：宠物医院客服私聊确认周六 10:40 打疫苗；背后是自己的周历（已有日程，不用再加）")


def d_gas(now):
    rng = random.Random(15307)
    om = {"from": "每周书单", "from_addr": "weekly@shudan.example", "subject": "第 153 期：冬天适合慢慢读的书", "time": "2026年11月24日 07:30", "list_time": "07:30",
          "body": "你好，书友：\n\n这周降温了，推荐几本适合在被窝里读的书。\n\n1.《第七个冬天》：一个北方小城的七个冬天，写得很安静。\n"
                  "2.《慢慢来》：讲怎么和焦虑相处，适合年底读。\n3.《山那边》：一本散文集，每篇都不长。\n\n下期见。"}
    ma = mailapp(rng, now, om)
    pg = D.portal_page(rng, site="东方快讯", domain="dongfang.example", city="杭州", weather=("阴", "5~11℃"))
    br = D.browser(pg, rng=rng, url="news.dongfang.example", ntabs=9)
    n1 = note("青川燃气", "11月燃气账单", "户号 *****2087 本期燃气费 ¥86.40，请于 11月30日 前缴纳，逾期将按日加收滞纳金", "9:15", "🔥", "#f08a24")
    n2 = note("回声音乐", "SVIP 年末续费季", "年卡续费立减 40 元，12月31日截止", "8:30", "🎵", "#e0457b")
    return finish_desktop(D.desktop([D.at(ma, 40, 60, 1120, 720), D.at(br, 520, 220, 1140, 740)],
                                    now=now, notifications=[n1, n2], rng=rng, wallpaper=D.WALLS[2]), now)


add("bill", d_gas, [T(["燃气"], "2026-11-30")],
    design="整屏：通知横幅里的燃气账单，11月30日前缴（X号前=当天截止）；另一条是续费广告；窗口里是书单邮件和新闻")


def d_kid_homework(now):
    rng = random.Random(15408)
    ch = chat(rng, chat_name="三年二班家长群", members=46, chats=chats(rng, ["三年二班家长群"]), messages=[
        ("time", "昨天 20:15"),
        ("班主任 何老师", "各位家长晚上好！本周的科学小实验：在家种一颗绿豆，每天记录生长情况。请于 11月30日（下周一）早上 8:00 前把记录表照片上传到班级空间。"),
        ("郑可欣妈妈", "收到"), ("林舟", "收到，谢谢何老师"), ("time", "08:02"),
        ("王子轩爸爸", "何老师，我们家孩子上周的手抄报忘交了，今天补可以吗？"), ("班主任 何老师", "可以的，今天放学前交给我就行"), ("王子轩爸爸", "谢谢老师🙏")])
    page = kb_page(rng, name="青川小学 家校平台 帮助", title="如何上传作业照片", sections=[
        ("上传入口", "登录家校平台后，进入「班级空间 - 作业」，选择对应的作业，点击「上传」即可。每次最多上传 9 张图片。"),
        ("常见问题", "如果上传失败，请检查网络，或把照片压缩后再试。已上传的照片可以在截止前删除重传。")])
    br = D.browser(page, rng=rng, url="help.qingchuan-xx.example/upload", ntabs=8)
    return finish_desktop(D.desktop([D.at(ch, 600, 40, 1040, 720), D.at(br, 20, 160, 1080, 800)],
                                    now=now, notifications=[MUSIC_NOTE], rng=rng, wallpaper=D.WALLS[3]), now)


add("homework", d_kid_homework, [T(["绿豆|实验|记录"], "2026-11-30 08:00")],
    design="整屏：家长群老师布置的绿豆实验，下周一 8:00 前上传；别人家孩子补交手抄报不加")


def d_train(now):
    rng = random.Random(15509)
    ch = chat(rng, chat_name="家人群", members=4, chats=chats(rng, ["家人群"]), messages=[
        ("time", "19:40"), ("妈妈", "我和你爸这周六去苏州喝喜酒，周日晚上回来"), ("爸爸", "家里的花记得浇水"), ("林舟", "好，路上注意安全"),
        ("林舟", "我周日也去南京开个会，当天晚上回"), ("妈妈", "那正好，周日家里没人")])
    pg = D.portal_page(rng, site="东方快讯", domain="dongfang.example", city="上海", weather=("小雨", "7~12℃"))
    br = D.browser(pg, rng=rng, url="news.dongfang.example", ntabs=11)
    mu = D.music_player(rng, playlist="晚安歌单")
    n1 = note("行旅出行", "出票成功", "林舟，您已购 11月29日 G7012 次，上海站 08:05 开 → 南京站 09:52 到，3 车 12F，请携带身份证检票", "21:02", "🚄", "#2f7cf6")
    return finish_desktop(D.desktop([D.at(ch, 700, 140, 900, 640), D.at(br, 20, 34, 1100, 880), D.at(mu, 200, 500, 760, 450)],
                                    now=now, notifications=[n1], rng=rng, wallpaper=D.WALLS[0]), now)


add("travel", d_train, [S(["G7012|南京"], "2026-11-29 08:05", "2026-11-29 09:52", loc=["上海站"])],
    design="整屏晚上 21:10：出票通知，周日 G7012 08:05 上海站开；家人群里爸妈周六去苏州是别人的",
    now="2026-11-24 21:10")


def d_rehearsal(now):
    rng = random.Random(15610)
    ch = chat(rng, chat_name="青石科技 · 品牌部", members=18, chats=chats(rng, ["青石科技 · 品牌部"]), messages=[
        ("time", "13:05"), ("陈佳", "下午的设计走查改到线上了哈"), ("time", "15:42"),
        ("陆岩", "@所有人 明天上午 9:30 大家到 5 楼小会议室，过一下年会节目的排练安排，大概半小时"), ("陈佳", "收到"), ("林舟", "收到"),
        ("郑浩", "我明早去机场接客户，请个假哈"), ("陆岩", "好，回头把安排发你")])
    cal = D.calendar_app(rng, events=[{"day": 1, "start": "14:00", "end": "15:00", "title": "设计走查", "place": "线上"},
                                      {"day": 1, "start": "10:00", "end": "11:00", "title": "周例会", "place": "3楼 大会议室"}],
                         hours=(8, 20), nfill=18, now=now[11:16])
    pg = kb_page(rng, name="青石科技 内部知识库", title="年会筹备说明", sections=[
        ("时间安排", "年会定于 2027 年 1 月中旬举行，具体日期由行政部另行通知。各部门节目排练时间自行安排，注意不要影响正常工作。"),
        ("节目要求", "每个部门至少报一个节目，时长 5–8 分钟，形式不限。需要道具和音乐的，请提前和行政部对接。")])
    br = D.browser(pg, rng=rng, url="wiki.qingshi.example/event/party", ntabs=9)
    return finish_desktop(D.desktop([D.at(ch, 640, 50, 1000, 700), D.at(cal, 30, 260, 980, 690), D.at(br, 20, 34, 900, 520)],
                                    now=now, notifications=[NEWS_NOTE], rng=rng, wallpaper=D.WALLS[1]), now)


add("meeting", d_rehearsal, [S(["年会|节目|排练"], "2026-11-25 09:30", loc=["小会议室"])],
    design="整屏下午 16:20：部门群 15:42 说「明天上午 9:30 5 楼小会议室」= 11-25；周历里是自己已有的日程（含今天 16:30 读书会），不用再加；同事请假是别人的",
    now="2026-11-24 16:20")


def d_roommates(now):
    rng = random.Random(15711)
    ch = chat(rng, chat_name="大学室友", members=6, chats=chats(rng, ["大学室友"]), messages=[
        ("time", "昨天 23:05"), ("老周", "12月6日（周日）中午老地方福满楼聚一下？阿杰从深圳回来"), ("阿杰", "我 5 号晚上到"), ("小白", "可以可以"),
        ("time", "08:47"), ("老周", "定了：12月6日 中午 12:00 福满楼（拱墅区 大关路 那家），AA，大家周四前先转 200 给我订包厢"),
        ("小白", "收到，已转"), ("林舟", "好，晚点转你")])
    shop = D.shop_list_page(rng, site="禾木优选", query="围巾")
    br = D.browser(shop, rng=rng, url="s.hemu.example/search?q=围巾", ntabs=10)
    nt = notes_win(rng, "周末计划", "周末计划\n周六上午打扫卫生\n下午去图书馆还书\n\n[x] 换冬天的被套\n[ ] 给猫剪指甲")
    return finish_desktop(D.desktop([D.at(ch, 520, 40, 960, 700), D.at(nt, 980, 480, 680, 470), D.at(br, 20, 100, 1040, 860)],
                                    now=now, notifications=[MUSIC_NOTE], rng=rng, wallpaper=D.WALLS[2]), now)


add("social", d_roommates, [T(["转|AA|200|老周|包厢"], "2026-11-26"),
                            S(["聚|福满楼|吃饭"], "2026-12-06 12:00", loc=["福满楼"])],
    design="两件事：室友群，周四（11-26）前转 200 AA + 12-06 12:00 福满楼聚餐")


def d_car(now):
    rng = random.Random(15812)
    pg = D.portal_page(rng, site="东方快讯", domain="dongfang.example", city="杭州", weather=("晴", "4~14℃"))
    br = D.browser(pg, rng=rng, url="auto.dongfang.example", ntabs=12)
    sh = D.spreadsheet(rng, name="家庭账本2026.xlsx", nrows=30)
    n1 = note("长风汽车服务", "保养预约成功", "已预约 12月2日（周三）14:00 拱墅服务站 3 万公里保养，到店请带行驶证", "9:48", "🚗", "#3a6fd8")
    n2 = note("长风汽车", "年末购车季", "新款 SUV 限时金融 0 首付，置换补贴 8000 元，点击预约试驾", "9:20", "🚙", "#3a6fd8")
    return finish_desktop(D.desktop([D.at(br, 30, 34, 1180, 900), D.at(sh, 760, 420, 900, 540)],
                                    now=now, notifications=[n1, n2], rng=rng, wallpaper=D.WALLS[3]), now)


add("appointment", d_car, [S(["保养"], "2026-12-02 14:00", loc=["拱墅服务站"], note=["行驶证"])],
    design="整屏：两条同一品牌的通知，一条是保养预约（加），一条是试驾广告（不加）")


def d_suzhou(now):
    rng = random.Random(15913)
    ch = chat(rng, chat_name="黄立", group=False, chats=chats(rng, ["黄立"]), messages=[
        ("time", "09:20"), ("黄立", "周四咱俩去苏州见客户，公司派车，早上 8:30 在公司楼下北门上车，大概 10 点到"),
        ("黄立", "客户那边约的 10:30，在苏州工业园区 星湖街 远山大厦 15 楼"), ("林舟", "好的，我带上合同和样品"), ("黄立", "👍")])
    pg = kb_page(rng, name="青石科技 内部知识库", title="差旅报销规定", sections=[
        ("适用范围", "因公出差发生的交通、住宿、餐补，按本规定报销。公司派车的行程不再报销交通费。"),
        ("报销时限", "出差结束后请尽快在报销系统提交单据，并附上行程单和发票。")])
    br = D.browser(pg, rng=rng, url="wiki.qingshi.example/travel/rules", ntabs=9)
    cal = D.calendar_app(rng, events=[{"day": 0, "start": "10:00", "end": "11:00", "title": "周例会", "place": "3楼 大会议室"}], hours=(8, 20), nfill=16, now=now[11:16])
    return finish_desktop(D.desktop([D.at(ch, 700, 60, 900, 600), D.at(br, 20, 34, 1000, 760), D.at(cal, 360, 520, 940, 440)],
                                    now=now, notifications=[NEWS_NOTE], rng=rng, wallpaper=D.WALLS[0]), now)


add("travel", d_suzhou, [S(["苏州|客户|出差"], "2026-11-26 08:30", "2026-11-26 10:30", loc=["北门|楼下|远山大厦|星湖街"])],
    design="整屏：同事私聊，周四 8:30 公司北门上车去苏州，10:30 见客户（开始或结束都算对）")


def d_grandma(now):
    rng = random.Random(16014)
    ch = chat(rng, chat_name="家人群", members=5, chats=chats(rng, ["家人群"]), messages=[
        ("time", "昨天 19:40"), ("妈妈", "下个月 6 号是你奶奶 80 岁生日"), ("爸爸", "提前一天过：12月5日（周六）晚上 6 点在奶奶家吃饭，大家都回来"),
        ("姐姐", "我带蛋糕"), ("妈妈", "舟舟你记得买束花"), ("林舟", "好的，我周六下午买了花过去")])
    shop = D.shop_list_page(rng, site="禾木优选", query="保温杯")
    br = D.browser(shop, rng=rng, url="s.hemu.example/search?q=保温杯", ntabs=10)
    mu = D.music_player(rng, playlist="周末")
    return finish_desktop(D.desktop([D.at(ch, 620, 80, 980, 640), D.at(br, 20, 34, 1100, 880), D.at(mu, 880, 600, 760, 360)],
                                    now=now, notifications=[NEWS_NOTE], rng=rng, wallpaper=D.WALLS[1]), now)


add("social", d_grandma, [S(["生日|奶奶|吃饭"], "2026-12-05 18:00", loc=["奶奶家"], note=["花"])],
    design="整屏：家人群，奶奶生日提前一天过，12-05（周六）18:00 奶奶家吃饭，我要带花")


# ---- desktop traps

def d_expired_invite(now):
    rng = random.Random(16115)
    om = {"from": "孙敏", "from_addr": "sun.min@qingshi.example", "to": "各部门负责人", "subject": "【会议邀请】11月 月度经营分析会",
          "time": "2026年11月20日（星期五）下午 17:02", "list_time": "11月20日",
          "invite": {"month": "11月", "day": "23", "title": "11月 月度经营分析会", "when": "11月23日 星期一 14:00 – 15:30", "where": "青石科技 A座 18 楼 1801"},
          "body": "各位好：\n\n11 月月度经营分析会定于 11月23日（周一）14:00–15:30 在 A座 18 楼 1801 召开，请各部门负责人准时参加。\n\n"
                  "会议材料会在会前一天发到群里。\n\n孙敏\n青石科技 · 总经办"}
    br = D.browser(webmail(rng, now, om, account=WORK), rng=rng, url="mail.qinglan.example/inbox/read?id=49877", ntabs=10)
    ch = chat(rng, chat_name="产品设计组", members=12, chats=chats(rng, ["产品设计组"]), messages=[
        ("time", "09:30"), ("陈佳", "昨天经营会上说的那几个数，我整理到文档里了"), ("王敏", "辛苦"), ("陈佳", "[文件] 经营会记录_1123.docx|46 KB")])
    sh = D.spreadsheet(rng, name="11月销售明细.xlsx", nrows=30)
    return finish_desktop(D.desktop([D.at(br, 20, 34, 1180, 910), D.at(ch, 940, 320, 720, 620), D.at(sh, 900, 40, 760, 300)],
                                    now=now, notifications=[MUSIC_NOTE], rng=rng, wallpaper=D.WALLS[2]), now)


add("meeting", d_expired_invite, trap="expired",
    design="整屏：打开的会议邀请是昨天 11-23 14:00 的会，已经开完（群里在发昨天的会议记录）")


def d_ads(now):
    rng = random.Random(16216)
    shop = D.shop_list_page(rng, site="禾木优选", query="电暖器")
    br = D.browser(shop, rng=rng, url="s.hemu.example/search?q=电暖器", ntabs=12)
    ch = chat(rng, chat_name="周末羽毛球", members=23, chats=chats(rng, ["周末羽毛球"]), messages=[
        ("time", "昨天 21:00"), ("老周", "上周六打得太爽了"), ("山风", "下次叫上我"), ("time", "08:15"), ("老周", "[图片]"), ("小白", "哈哈哈哈哈")])
    n1 = note("禾木优选", "双十二预售开启", "12月1日 20:00 付定金，定金 ¥50 抵 ¥150，12月12日 0 点付尾款", "9:55", "🛍", "#e85d1f")
    n2 = note("青禾学堂", "免费直播课今晚开讲", "今晚 19:30《Excel 函数速成》，名额有限，点击立即预约", "9:30", "🎓", "#3aa76d")
    n3 = note("星澜旅行", "周末去哪儿", "莫干山民宿 2 晚 ¥699 起，12月6日前预订再减 100", "8:50", "✈️", "#1a9bd7")
    return finish_desktop(D.desktop([D.at(br, 30, 34, 1180, 900), D.at(ch, 760, 380, 880, 580)],
                                    now=now, notifications=[n1, n2, n3], rng=rng, wallpaper=D.WALLS[3]), now)


add("signup", d_ads, trap="ad",
    design="整屏：三条通知都是商家推广（预售、直播课、民宿），带具体时间也不加；窗口里是购物页和闲聊")


def d_colleague_dentist(now):
    rng = random.Random(16317)
    ch = chat(rng, chat_name="陈佳", group=False, chats=chats(rng, ["陈佳"]), messages=[
        ("time", "09:36"), ("陈佳", "舟哥，我周四下午 2 点去口腔医院拔智齿，请了半天假"), ("陈佳", "周五上午就回来了"),
        ("林舟", "好，放心去，注意休息"), ("陈佳", "谢谢～")])
    pg = kb_page(rng, name="青石科技 内部知识库", title="请假与调休说明", sections=[
        ("请假类型", "事假、病假、年假、调休均在 OA 中提交，半天以内的假可由直属上级直接审批。"),
        ("年假", "今年剩余年假可在 OA 首页查看，未休部分按公司规定处理。")])
    br = D.browser(pg, rng=rng, url="wiki.qingshi.example/hr/leave", ntabs=9)
    mu = D.music_player(rng, playlist="专注工作")
    return finish_desktop(D.desktop([D.at(ch, 640, 60, 920, 600), D.at(br, 20, 34, 1040, 820), D.at(mu, 760, 560, 860, 400)],
                                    now=now, notifications=[NEWS_NOTE], rng=rng, wallpaper=D.WALLS[0]), now)


add("appointment", d_colleague_dentist, trap="others",
    design="整屏：同事私聊说她自己周四 14:00 拔牙请假，是别人的安排")


def d_metro_news(now):
    rng = random.Random(16418)
    pg = D.portal_page(rng, site="东方快讯", domain="dongfang.example", city="杭州", weather=("多云", "5~12℃"),
                       headline="杭州地铁 3 号线 12月1日起末班车延后至 23:30",
                       news=[("09:48", "12月5日起 机场快线首班车提前至 5:30"), ("09:20", "拱墅区 大关路 11月28日起夜间封闭施工 公交 8 路绕行")],
                       hot=["地铁末班车延后"])
    br = D.browser(pg, rng=rng, url="news.dongfang.example/home", ntabs=12)
    ch = chat(rng, chat_name="项目对接群", members=7, chats=chats(rng, ["项目对接群"]), messages=[
        ("time", "09:10"), ("王敏", "数据更新了"), ("黄立", "好的我看下"), ("王敏", "[文件] 11月数据看板.xlsx|1.1 MB")])
    n1 = note("东方快讯", "交通提醒", "12月1日起 3 号线末班车延后半小时，全线 24 座车站同步调整", "9:58", "📰", "#c62828")
    return finish_desktop(D.desktop([D.at(br, 20, 34, 1220, 900), D.at(ch, 860, 400, 790, 560)],
                                    now=now, notifications=[n1], rng=rng, wallpaper=D.WALLS[1]), now)


add("travel", d_metro_news, trap="news",
    design="整屏：新闻门户和推送都是交通新闻（末班车延后、封闭施工），只是资讯，没有我要做的事")


def d_vague_meal(now):
    rng = random.Random(16519)
    ch = chat(rng, chat_name="宋雨", group=False, chats=chats(rng, ["宋雨"]), messages=[
        ("time", "昨天 22:30"), ("宋雨", "最近忙不忙？好久没聚了"), ("林舟", "年底有点忙😂"), ("time", "09:05"),
        ("宋雨", "下个月找个周末一起吃顿饭呗，叫上小白"), ("林舟", "好啊，等我忙完这阵，到时候再约"), ("宋雨", "行，具体时间再说")])
    pg = D.portal_page(rng, site="东方快讯", domain="dongfang.example", city="杭州", weather=("晴", "6~15℃"))
    br = D.browser(pg, rng=rng, url="news.dongfang.example", ntabs=10)
    nt = notes_win(rng, "想看的电影", "想看的电影\n《北方的雪》\n《小橘子》\n《旧城夏日》\n\n有空再去")
    return finish_desktop(D.desktop([D.at(ch, 600, 60, 940, 620), D.at(br, 20, 34, 1100, 880), D.at(nt, 1000, 560, 660, 400)],
                                    now=now, notifications=[MUSIC_NOTE], rng=rng, wallpaper=D.WALLS[2]), now)


add("social", d_vague_meal, trap="vague",
    design="整屏：老同学说「下个月找个周末吃饭，具体时间再说」，时间说不清")


def d_colleague_flight(now):
    rng = random.Random(16620)
    om = {"from": "青石科技 差旅服务", "from_addr": "travel@qingshi.example", "subject": "出票通知：王敏 11月27日 杭州—北京",
          "time": "2026年11月24日 09:21", "list_time": "09:21",
          "body": "您好，您为同事代订的机票已出票：\n\n乘机人：王敏\n航班：QH5201  11月27日（周五）08:10 杭州萧山 T3 → 10:35 北京 T2\n"
                  "订单号：QS2611240317　预订人：林舟\n\n行程单已同步发送至乘机人邮箱。如需改签，请联系差旅服务台。\n\n青石科技 差旅服务"}
    ma = mailapp(rng, now, om)
    ch = chat(rng, chat_name="王敏", group=False, chats=chats(rng, ["王敏"]), messages=[
        ("time", "09:25"), ("王敏", "收到出票短信了，谢谢舟哥帮忙订票🙏"), ("林舟", "不客气，一路顺利")])
    pg = D.portal_page(rng, site="东方快讯", domain="dongfang.example", city="杭州", weather=("多云", "5~12℃"))
    br = D.browser(pg, rng=rng, url="news.dongfang.example", ntabs=9)
    return finish_desktop(D.desktop([D.at(ma, 20, 40, 1180, 760), D.at(ch, 900, 420, 760, 540), D.at(br, 260, 300, 1100, 660)],
                                    now=now, notifications=[NEWS_NOTE], rng=rng, wallpaper=D.WALLS[3]), now)


add("travel", d_colleague_flight, trap="others",
    design="整屏：我帮同事代订的机票，乘机人是王敏，不是我的行程")


# =============================================================== 20 dense web pages

def w_checkup(now):
    rng = random.Random(16721)
    om = {"from": "青禾健康体检中心", "from_addr": "notice@qinghe-health.example", "subject": "体检预约成功通知", "time": "2026年11月24日 09:02", "list_time": "09:02",
          "body": "尊敬的林舟先生：\n\n您已成功预约「青石科技 2026 年度员工体检（男士 A 套餐）」。\n\n体检时间：2026年12月3日（周四）07:30–09:30\n"
                  "体检地点：青禾健康体检中心 拱墅分院（拱墅区 湖墅南路 *** 号 3 楼）\n\n温馨提示：\n1. 体检当天需空腹，前一天晚饭后请勿再进食；\n"
                  "2. 请于 12月1日（周二）前登录体检小程序填写健康问卷，未填写会影响报告解读；\n3. 请携带身份证原件，到前台出示本邮件即可领取导检单。\n\n"
                  "青禾健康体检中心\n客服电话 000-0000-1234"}
    return web(webmail(rng, now, om, account=HOME), rng, "mail.qinglan.example/inbox/read?id=77310", now, 1600)


add("appointment", w_checkup, [S(["体检"], "2026-12-03 07:30", "2026-12-03 09:30", loc=["拱墅分院|湖墅南路|青禾健康"], note=["空腹"]),
                               T(["问卷"], "2026-12-01")],
    design="两件事：网页邮箱，12-01 前填健康问卷 + 12-03 7:30–9:30 体检（空腹）；列表里 21 封都是做完的或广告")


def w_online_meeting(now):
    rng = random.Random(16822)
    om = {"from": "姜宁", "from_addr": "jiang.ning@xinglan.example", "to": "林舟 <lin.zhou@qingshi.example> 等 5 人", "subject": "【会议邀请】星澜项目 需求沟通会（线上）",
          "time": "2026年11月24日（星期二）上午 9:40", "list_time": "09:40",
          "invite": {"month": "11月", "day": "25", "title": "星澜项目 需求沟通会", "when": "11月25日 星期三 15:00 – 16:00", "where": "线上会议 · 会议号 615 220 873"},
          "body": "林老师好：\n\n第二期需求的初稿我们内部过了一遍，想约明天下午和贵司一起对一下，主要是数据看板和导出这两块。\n\n"
                  "时间：11月25日（周三）15:00–16:00\n方式：线上会议，会议号 615 220 873，入会密码 2611\n\n需求文档见附件，有问题会上再细聊。\n\n姜宁\n星澜数据 · 产品部",
          "attachments": [("星澜二期需求_v0.3.docx", "312 KB")]}
    return web(webmail(rng, now, om, account=WORK, site="青岚企业邮"), rng, "mail.qinglan.example/inbox/read?id=50288", now, 1600)


add("meeting", w_online_meeting, [S(["需求|沟通|星澜"], "2026-11-25 15:00", "2026-11-25 16:00", loc=["615 220 873|615220873|线上"])],
    design="网页邮箱打开的线上会议邀请，明天 15:00–16:00，会议号作地点")


def w_credit_card(now):
    rng = random.Random(16923)
    om = {"from": "青禾银行信用卡中心", "from_addr": "card@qinghe-bank.example", "subject": "青禾银行信用卡 11月电子账单", "time": "2026年11月24日 06:30", "list_time": "06:30",
          "body": "尊敬的林舟先生：\n\n您的青禾银行信用卡（尾号 6621）11月账单已出。\n\n账单周期：2026/10/25 – 2026/11/24\n本期应还金额：¥3,268.50\n"
                  "最低还款额：¥326.85\n到期还款日：2026年12月12日\n\n本期主要交易：\n11/02 禾木优选 ¥459.00\n11/09 行旅出行 ¥553.00\n11/15 小禾外卖 ¥86.50\n"
                  "11/20 青川电力 ¥126.40\n……\n\n请在到期还款日前还款，以免产生利息和逾期记录。如已还款，请忽略本邮件。\n\n青禾银行信用卡中心"}
    return web(webmail(rng, now, om, account=HOME), rng, "mail.qinglan.example/inbox/read?id=77291", now, 1600)


add("bill", w_credit_card, [T(["还款|信用卡|账单"], "2026-12-12")],
    design="网页邮箱的信用卡账单，到期还款日 12-12；交易明细里的日期是已发生的消费")


def w_trip(now):
    rng = random.Random(17024)
    om = {"from": "青石科技 差旅服务", "from_addr": "travel@qingshi.example", "subject": "【出差行程单】林舟 深圳 11.30–12.02", "time": "2026年11月24日 09:50", "list_time": "09:50",
          "body": "林舟，您好：\n\n您的深圳出差行程已全部出票，详情如下：\n\n去程：11月30日（周一）QH5127  杭州萧山 T3 07:50 → 深圳宝安 T3 10:25\n"
                  "返程：12月2日（周三）QH5130  深圳宝安 T3 19:30 → 杭州萧山 T3 21:55\n酒店：深圳 南山 远山大酒店，11月30日入住，12月2日退房\n\n"
                  "请至少提前 90 分钟到达机场。行程如有变动，请在起飞前 4 小时联系差旅服务台。\n\n青石科技 差旅服务"}
    return web(webmail(rng, now, om, account=WORK, site="青岚企业邮"), rng, "mail.qinglan.example/inbox/read?id=50301", now, 1600)


add("travel", w_trip, [S(["QH5127|深圳"], "2026-11-30 07:50", "2026-11-30 10:25", loc=["萧山"]),
                       S(["QH5130|杭州|返程"], "2026-12-02 19:30", "2026-12-02 21:55", loc=["宝安"])],
    design="两件事：网页邮箱出差行程单，去程 11-30 07:50、返程 12-02 19:30 两段航班")


def w_hike(now):
    rng = random.Random(17125)
    body = ("【活动】11月29日（周日）天目山 一日徒步，名额 20 人\n\n"
            "集合：11月29日（周日）早上 7:00，地铁 武林广场站 C 口，大巴统一出发，约 17:30 回到市区。\n"
            "路线：禅源寺 — 老殿 — 开山老殿，全程约 12 公里，爬升 900 米，适合有一定经验的驴友。\n"
            "费用：AA 约 120 元/人（大巴 + 保险），门票自理。\n装备：登山鞋、冲锋衣、2 升水、午餐、头灯。\n\n"
            "报名请跟帖，名单以本楼更新为准，满员后排候补。\n\n"
            "【确认名单 20/20】山风、阿杰不吃辣、舟行、小鹿、橘子汽水、北漂的猫、老K、仓鼠、海带、饭团、骑手阿明、早睡的柠檬、芋圆、番茄、小熊、西瓜、包子、阿青、企鹅、柴犬")
    pg = D.forum_thread_page(rng, site="北辰户外论坛", board="活动召集", title="【活动】11月29日（周日）天目山 一日徒步 · 名额 20 人（已满）",
                             author="山风", body=body, time="2026-11-20 20:15", nreplies=12, replies=[
                                 {"user": "舟行", "text": "报名 +1，一个人，爬过几次山，装备齐。", "time": "2026-11-20 21:02"},
                                 {"user": "山风", "text": "@舟行 已加入确认名单，周六晚上会建群发大巴车牌。", "time": "2026-11-20 21:30"},
                                 {"user": "橘子汽水", "text": "报名，两个人，我和老K。", "time": "2026-11-20 21:41"},
                                 {"user": "山风", "text": "@橘子汽水 已加，你俩都在名单里了。", "time": "2026-11-20 22:05"},
                                 {"user": "早睡的柠檬", "text": "开山老殿那段冬天会结冰吗？要不要带冰爪？", "time": "2026-11-21 08:12"},
                                 {"user": "山风", "text": "目前没结冰，带登山杖就行，冰爪不用。", "time": "2026-11-21 09:30"},
                                 {"user": "北辰阿亮", "text": "我 12月6日 组织莫干山徒步，没报上的可以来我那帖。", "time": "2026-11-22 10:14"},
                                 {"user": "仓鼠", "text": "大巴几点能回到武林广场？晚上还有事。", "time": "2026-11-22 13:20"},
                                 {"user": "山风", "text": "@仓鼠 一般 17:30 左右，堵车可能晚半小时。", "time": "2026-11-22 14:02"},
                                 {"user": "迷路的西瓜", "text": "满了啊，求候补 🙏", "time": "2026-11-23 08:40"},
                                 {"user": "海带", "text": "上次跟山风走过大明山，领队很靠谱，推荐。", "time": "2026-11-23 19:15"},
                                 {"user": "社恐的橘子", "text": "候补 +1，有人退出麻烦叫我。", "time": "2026-11-24 09:12"}])
    pg["html"] = re.sub(r'<span>消息</span><span>[^<]*</span>', '<span>消息</span><span>舟行</span>', pg["html"])
    return web(pg, rng, "bbs.beichen.example/thread/882316", now, 1990)


add("signup", w_hike, [S(["徒步|天目山"], "2026-11-29 07:00", "2026-11-29 17:30", loc=["武林广场"])],
    design="论坛活动帖，我（舟行）在确认名单里：周日 7:00 武林广场站集合；别人的莫干山帖、候补不加")


def w_repair(now):
    rng = random.Random(17226)
    rows = [["BX2611230042", "卫生间漏水", "3 幢 1 单元 502", "11-23 20:16", "2026-11-26（周四）14:00–16:00", "张师傅", ("已派单", "t-b")],
            ["BX2611080017", "厨房水龙头松动", "3 幢 1 单元 502", "11-08 09:31", "11-09 10:00–12:00", "李师傅", ("已完成", "t-ok")],
            ["BX2610210008", "门禁卡失效", "3 幢 1 单元 502", "10-21 18:40", "到物业前台办理", "前台", ("已完成", "t-ok")],
            ["BX2609150031", "客厅灯不亮", "3 幢 1 单元 502", "09-15 21:05", "09-16 19:00–20:00", "王师傅", ("已完成", "t-ok")],
            ["BX2608020026", "空调外机噪音", "3 幢 1 单元 502", "08-02 13:12", "—", "—", ("已取消", "t-x")],
            ["BX2606110009", "楼道灯损坏", "3 幢 1 单元 公共区域", "06-11 07:55", "06-11 14:00–16:00", "李师傅", ("已完成", "t-ok")]]
    detail = kv([("工单号", "BX2611230042"), ("报修类型", "卫生间漏水（天花板渗水）"), ("报修地址", "青川小区 3 幢 1 单元 502"), ("预约上门", "2026-11-26（周四）14:00–16:00"),
                 ("维修师傅", "张师傅 138 0000 4417"), ("备注", "请家中留人，师傅上门前 30 分钟电话联系；如需改约请提前一天在本页操作")])
    tl = ('<div class="tl"><div class="on"><i>11-24 09:12</i>已派单：张师傅，预约 11-26 14:00–16:00</div><div><i>11-23 21:40</i>物业客服已受理</div>'
          '<div><i>11-23 20:16</i>业主林舟提交报修（附图 2 张）</div></div>')
    main = (card("我的报修", table(["工单号", "报修类型", "地址", "提交时间", "预约上门", "维修人员", "状态"], rows, hl=(0,)), "共 6 条 · 近一年")
            + '<div class="grid2">' + card("工单详情", detail + '<div style="margin-top:12px"><span class="btn">改约时间</span><span class="btn g">联系师傅</span><span class="btn g">取消报修</span></div>')
            + card("处理进度", tl) + "</div>"
            + card("报修须知", paras("1. 户内设施（水电、门窗、灯具）报修免上门费，材料费按价目表收取。\n2. 公共区域报修无需付费，处理时间以物业排期为准。\n"
                                     "3. 维修完成后请在本页确认并评价，7 天未确认的工单将自动关闭。")))
    left = side_nav([("业主服务", ["物业首页", "*我的报修", "在线缴费", "访客登记", "装修申请"]), ("社区", ["社区公告", "邻里活动", "投诉建议"]), ("我的", ["房屋信息", "家庭成员", "车辆管理"])])
    right = (card("社区公告", lis([("11月电梯年检已完成", "11-20"), ("10月公共收支公示", "11-15"), ("冬季消防安全提示", "11-12"), ("垃圾分类桶站调整完成", "11-05"),
                                    ("小区南门道闸更换完毕", "10-28")]), "更多")
             + card("我的房屋", kv([("房屋", "3 幢 1 单元 502"), ("面积", "89.6 ㎡"), ("物业费", "已缴至 2026-12-31"), ("车位", "B2-117")]))
             + ad("青川家政", "深度保洁 3 小时 ¥199 · 新客立减 30", "立即预约", "linear-gradient(135deg,#2e9d6a,#7cc59b)"))
    pg = site(brand="青川物业", domain="wuye.qingchuan.example", color="#2e7d5b", light="#e8f4ee", nav=["首页", "业主服务", "社区公告", "便民服务", "联系我们"], on=1,
              crumb="首页 › 业主服务 › 我的报修", left=left, main=main, right=right, title="我的报修 - 青川物业业主服务平台")
    return web(pg, rng, "wuye.qingchuan.example/owner/repair", now, 1215)


add("appointment", w_repair, [S(["维修|漏水|报修|上门"], "2026-11-26 14:00", "2026-11-26 16:00", loc=["502|青川小区|家"])],
    design="物业网页「我的报修」：一条已派单，周四 14:00–16:00 上门维修；其他 5 条已完成或取消")


def w_lecture(now):
    rng = random.Random(17327)
    others = [("《AI 时代的个人知识管理》", "12月9日 · 未报名"), ("《年终述职怎么讲》", "12月10日 · 未报名"), ("《冬季跑步入门》", "12月16日 · 未报名"),
              ("《家庭理财第一课》", "已结束"), ("《写好一封工作邮件》", "已结束")]
    pg = event_page(brand="知行讲堂", domain="zhixing-talk.example", color="#5b4bd8", light="#efedfc", nav=["首页", "讲座", "专栏", "我的报名", "下载 App"],
                    crumb="首页 › 讲座 › 数据可视化入门", title="公开课 ·《从表格到图表：数据可视化入门》",
                    status=("报名成功", "报名手机 138 0000 2219 · 直播入口将在开播前 30 分钟以短信发送"),
                    kvs=[("直播时间", "2026年12月2日（周三）19:30–21:00"), ("参与方式", "线上直播（电脑、手机均可观看）"), ("主讲人", "唐知远 · 远山数据 首席分析师"),
                         ("费用", "免费"), ("回放", "直播结束后 7 天内可看回放")],
                    intro="很多人做了半天表格，最后汇报时还是一张密密麻麻的截图。这节课从一张销售明细表出发，讲清楚什么时候用柱状图、什么时候用折线图，"
                          "以及怎样让一张图只说一件事。\n课程分三部分：常见图表怎么选（30 分钟）、一张好图的五个细节（30 分钟）、现场答疑（30 分钟）。\n"
                          "适合：经常需要做汇报的职场人、刚接触数据分析的同学。",
                    notice="请在开播前确认网络稳定，建议使用电脑观看。\n直播中可以在评论区提问，助教会挑选有代表性的问题请老师解答。\n课件将在直播结束后发到报名邮箱。",
                    others=others, right_extra=card("热门专栏", lis([("职场写作 30 讲", "2.1 万人学过"), ("Excel 函数速查", "5.6 万人学过"), ("PPT 设计实战", "3.3 万人学过")]))
                    + ad("知行会员", "全年讲座回放随便看，首年 ¥98", "开通会员", "linear-gradient(135deg,#5b4bd8,#9a8cf0)"))
    return web(pg, rng, "www.zhixing-talk.example/live/20261202", now, 1530)


add("signup", w_lecture, [S(["可视化|讲座|公开课|直播"], "2026-12-02 19:30", "2026-12-02 21:00", loc=["线上|直播"])],
    design="讲座平台报名成功页：12-02 19:30–21:00 线上直播；侧栏其他讲座在日期栏标了「未报名」或「已结束」")


def order_page(*, brand, domain, color, light, nav, crumb, title, status, timeline, info, items, orders, recs, right_ad, user=ME,
               labels=("物流 / 进度", "商品"), left=None, faq=""):
    st = (f'<div class="stt" style="background:{light};color:{color}"><span class="ic">{status[0]}</span><div><b>{esc(status[1])}</b>'
          f'<span>{esc(status[2])}</span></div></div>')
    tl = '<div class="tl">' + "".join(f'<div class="{"on" if i == 0 else ""}"><i>{esc(a)}</i>{esc(b)}</div>' for i, (a, b) in enumerate(timeline)) + "</div>"
    its = "".join(f'<div class="pc"><div class="im" style="background:hsl({D.hue(n)},40%,90%)">{e}</div><div style="flex:1"><b>{esc(n)}</b>'
                  f'<span style="color:#999">{esc(sp)}</span></div><div><em>{esc(p)}</em></div></div>' for e, n, sp, p in items)
    main = (card("", f"<h1>{esc(title)}</h1>" + st) + '<div class="grid2">' + card(labels[0], tl) + card("订单信息", kv(info)) + "</div>"
            + card(labels[1], its) + card("最近的订单", table(["订单号", "内容", "金额", "下单时间", "状态"], orders), "全部订单 ›")
            + (card("常见问题", paras(faq)) if faq else ""))
    right = card("猜你喜欢", "".join(f'<div class="pc"><div class="im" style="background:hsl({D.hue(n)},45%,88%)">{e}</div><div><b>{esc(n)}</b><em>{esc(p)}</em></div></div>'
                                   for e, n, p in recs)) + right_ad
    left = left or side_nav([("我的订单", ["*全部订单", "待付款", "待收货", "退款/售后"]), ("我的", ["收货地址", "优惠券", "我的收藏", "账户设置"])])
    return site(brand=brand, domain=domain, color=color, light=light, nav=nav, on=0, crumb=crumb, left=left, main=main, right=right, title=title, user=user)


def w_locker(now):
    rng = random.Random(17428)
    pg = order_page(brand="禾木优选", domain="hemu.example", color="#e85d1f", light="#fff1e8", nav=["首页", "分类", "双十二会场", "我的订单", "客服"],
                    crumb="我的禾木 › 我的订单 › 订单详情", title="订单详情 · DD20261121058312",
                    status=("📦", "包裹已放入快递柜，待取件", "取件码 50372 · 请于 11月25日 21:00 前取件，超时将收取保管费"),
                    timeline=[("11-24 08:46", "已放入 青川小区 东门 智能快递柜（3 号柜），取件码 50372"), ("11-24 06:12", "到达 拱墅区 大关营业部，派送中"),
                              ("11-23 19:30", "离开 杭州转运中心"), ("11-22 22:05", "商家已发货"), ("11-21 20:43", "订单已付款")],
                    info=[("订单号", "DD20261121058312"), ("收货人", "林舟 138****2219"), ("收货地址", "青川小区 3 幢 1 单元 502"), ("配送方式", "快递 · 放快递柜"),
                          ("实付", "¥259.00"), ("下单时间", "2026-11-21 20:41")],
                    items=[("♨️", "家用速热油汀取暖器 13 片 卧室静音", "白色 · 2200W × 1", "¥259.00")],
                    orders=[["DD20261119044170", "冬季加厚四件套 1.8m", "¥199.00", "11-19 12:03", ("已签收", "t-ok")],
                            ["DD20261112031985", "316 不锈钢保温杯 500ml", "¥69.00", "11-12 08:47", ("已签收", "t-ok")],
                            ["DD20261103020066", "猫砂 10kg × 2", "¥88.00", "11-03 21:15", ("已签收", "t-ok")],
                            ["DD20261028017721", "雪地靴 加绒 42 码", "¥159.00", "10-28 22:40", ("已退款", "t-x")]],
                    recs=[("🧣", "羊毛格子围巾 男女同款", "¥89"), ("🛏", "珊瑚绒电热毯 双人", "¥129"), ("🥤", "车载保温杯 1L", "¥79"), ("🧥", "90 绒短款羽绒服", "¥399")],
                    right_ad=ad("双十二预售", "12月1日 20:00 付定金，定金 ¥50 抵 ¥150", "去会场", "linear-gradient(135deg,#e85d1f,#f5a25d)"),
                    faq="快递柜超时怎么办？超时后包裹会继续保存，按柜子运营方标准收取保管费，也可联系快递员改送驿站。\n"
                        "取件码丢了？在本页「物流 / 进度」里可以随时查看，或打开快递柜运营方的消息通知。\n"
                        "商品有问题？签收后 7 天内可申请无理由退货，质量问题 15 天内包换。")
    return web(pg, rng, "order.hemu.example/detail?id=DD20261121058312", now, 1400)


add("parcel", w_locker, [T(PARCEL, "2026-11-25 21:00", loc=["东门|快递柜"], note=["50372"])],
    design="购物网站订单详情：快递柜取件码，11-25 21:00 前取；下面最近订单都已签收，右边是预售广告")


def notice_page(rng, *, main_title, meta, body, sidebar, extra_cards="", banner=None):
    main = card("", f'<h1>{esc(main_title)}</h1><div class="meta">{"".join(f"<span>{esc(m)}</span>" for m in meta)}</div>' + (banner or "") + paras(body)
                + '<div style="margin-top:12px;color:#888;font-size:12px">附件：📎 2027年度物业服务费标准.pdf（186 KB）</div>') + extra_cards
    left = side_nav([("社区公告", ["*通知公告", "收支公示", "活动报道", "办事指南"]), ("业主服务", ["在线缴费", "我的报修", "访客登记"])])
    return site(brand="青川物业", domain="wuye.qingchuan.example", color="#2e7d5b", light="#e8f4ee", nav=["首页", "业主服务", "社区公告", "便民服务", "联系我们"], on=2,
                crumb="首页 › 社区公告 › 通知公告", left=left, main=main, right=sidebar, title=f"{main_title} - 青川物业")


def w_property_fee(now):
    rng = random.Random(17529)
    body = ("各位业主：\n根据物业服务合同约定，2027 年度（2027年1月1日—12月31日）物业服务费现开始收取，收费标准不变：住宅 2.65 元/㎡·月。\n"
            "缴费截止日期：2026年12月15日。\n缴费方式：① 登录本平台「在线缴费」；② 到物业服务中心（小区东门 1 楼）刷卡或扫码缴费，工作时间 8:30–17:30。\n"
            "逾期未缴的，物业将按合同约定上门催缴。已缴费的业主可在「我的缴费」中下载电子票据。\n感谢各位业主的理解和支持！\n青川小区物业服务中心\n2026年11月23日")
    banner = ('<div class="stt" style="background:#fff7e6;color:#b45309"><span class="ic">💳</span><div><b>您的房屋 3 幢 1 单元 502：2027 年度物业费 ¥2,849.28 待缴</b>'
              '<span>面积 89.6 ㎡ × 2.65 元 × 12 个月 · 点击「在线缴费」立即缴纳</span></div></div>')
    extra = card("评论（23）", lis([("5 幢 赵先生：今年绿化确实比去年好", "11-23"), ("1 幢 业主：车库的灯能不能再亮一点", "11-23"),
                                    ("8 幢 王阿姨：已经在线缴好了，很方便", "11-24"), ("2 幢 业主：发票抬头可以写公司吗？", "11-24")]))
    side = (card("最新公告", lis([("11月电梯年检已完成", "11-20"), ("10月公共收支公示", "11-15"), ("冬季消防安全提示", "11-12"),
                                   ("南门道闸更换完毕", "10-28"), ("国庆期间垃圾清运安排（已结束）", "09-28"), ("二次供水水箱清洗完成", "09-10")]), "更多")
            + card("便民电话", kv([("物业服务中心", "000-0000-5510"), ("24 小时报修", "000-0000-5511"), ("社区卫生站", "000-0000-3120")]))
            + ad("青川家政", "深度保洁 3 小时 ¥199 · 新客立减 30", "立即预约", "linear-gradient(135deg,#2e9d6a,#7cc59b)"))
    pg = notice_page(rng, main_title="关于收取 2027 年度物业服务费的通知", meta=["发布：物业服务中心", "2026-11-23 10:00", "阅读 1,286"], body=body,
                     sidebar=side, extra_cards=extra, banner=banner)
    return web(pg, rng, "wuye.qingchuan.example/notice/20261123", now, 1055)


add("bill", w_property_fee, [T(["物业费|物业服务费"], "2026-12-15")],
    design="物业网页通知，顶部显示我家这套待缴；截止 12-15；侧栏其他公告都是已完成的事")


def course_page(*, brand, domain, color, light, course, crumb, left_items, header_kv, assignments, focus, announce, discuss, right_extra="", user=ME,
                chapters=(), learned=0, closed=False):
    main = (card("", f"<h1>{esc(course)}</h1>" + kv(header_kv))
            + card("作业列表", table(["作业", "发布时间", "截止时间", "满分", "状态", "得分"], assignments, hl=focus[0]), "按截止时间排序")
            + card(focus[1], paras(focus[2]) + ('<div style="margin-top:10px"><span class="btn" style="background:#c8c8c8">提交已截止</span><span class="btn g">查看已提交</span></div>' if closed else
                                            '<div style="margin-top:10px"><span class="btn">上传作业</span><span class="btn g">查看评分标准</span></div>'))
            + card("课程讨论", lis(discuss), "全部帖子 ›"))
    if chapters:
        cells = "".join(f'<div class="li"><span class="t">{"✅" if i < learned else "⚪️"} 第 {i + 1} 讲 · {esc(c)}</span>'
                        f'<span class="d">{"已学完" if i < learned else "未学"}</span></div>' for i, c in enumerate(chapters))
        right_extra = card("课程目录", cells, f"{learned}/{len(chapters)}") + right_extra
    right = card("课程公告", lis(announce), "更多") + right_extra
    left = side_nav([("课程", left_items), ("我的", ["学习记录", "我的笔记", "成绩单", "证书"])])
    return site(brand=brand, domain=domain, color=color, light=light, nav=["首页", "课程", "我的学习", "学习社区", "下载 App"], on=2, crumb=crumb,
                left=left, main=main, right=right, title=f"{course} - {brand}", dark=True, user=user)


def w_course_two(now):
    rng = random.Random(17630)
    asg = [["作业 1：数据清洗", "10-12", "10-25 23:59", "100", ("已批改", "t-ok"), "92"],
           ["作业 2：描述统计", "10-26", "11-08 23:59", "100", ("已批改", "t-ok"), "88"],
           ["作业 3：回归分析", "11-16", "11月27日（周五）23:59", "100", ("未提交", "t-w"), "—"],
           ["期末项目：完整分析报告", "11-20", "12月13日（周日）23:59", "200", ("未提交", "t-w"), "—"],
           ["作业 4：可视化", "待发布", "—", "100", ("未发布", "t-x"), "—"]]
    pg = course_page(brand="知行学堂", domain="zhixing.example", color="#1f6f8b", light="#e6f3f7", course="数据分析实战（2026 秋季班）",
                     crumb="我的学习 › 数据分析实战 › 作业", left_items=["课程首页", "课件与视频", "*作业", "测验", "讨论区", "成绩"],
                     header_kv=[("授课老师", "唐知远 · 助教 小苏"), ("学习进度", "已学 18 / 24 讲（75%）"), ("课程时间", "2026-10-08 至 2026-12-20")],
                     assignments=asg, focus=((2, 3), "作业 3 · 回归分析（未提交）",
                                             "用课程提供的房价数据，完成一元和多元线性回归，写出你的模型、系数解释和残差分析，提交 PDF 或 Notebook 文件。\n"
                                             "截止时间：11月27日（周五）23:59。逾期提交扣 20%，超过 3 天不再接收。\n"
                                             "期末项目要求见「课件与视频 - 第 23 讲」，截止 12月13日（周日）23:59，以小组或个人形式完成均可。"),
                     announce=[("第 18 讲答疑回放已上传", "11-22"), ("作业 2 成绩已公布", "11-18"), ("期中问卷已结束，感谢参与", "11-10"), ("10 月直播答疑（已结束）", "10-30")],
                     discuss=[("作业 3 的残差图一定要画吗？", "小雨 · 11-23"), ("期末项目可以用自己公司的数据吗", "阿杰 · 11-22"), ("分享：我的数据清洗笔记", "橘子 · 11-15"),
                              ("第 12 讲的代码跑不通", "老K · 11-12")],
                     right_extra=ad("进阶课预售", "机器学习实战 · 12 月开课，早鸟价 ¥599", "了解详情", "linear-gradient(135deg,#1f6f8b,#53a7c4)"),
                     chapters=["课程介绍与环境准备", "数据从哪里来", "数据清洗（上）", "数据清洗（下）", "描述统计", "分组与透视", "可视化入门", "可视化进阶", "相关分析", "假设检验", "一元回归", "多元回归", "回归诊断", "时间序列入门", "分类问题", "聚类", "AB 实验", "指标体系", "报告怎么写", "项目实战（一）", "项目实战（二）", "项目实战（三）", "期末项目说明", "课程总结"], learned=18)
    return web(pg, rng, "learn.zhixing.example/course/da2026/homework", now, 1355)


add("homework", w_course_two, [T(["作业 3|作业3|回归"], "2026-11-27 23:59"), T(["期末|项目|分析报告"], "2026-12-13 23:59")],
    design="两件事：在线课程作业页，作业 3 截止 11-27 23:59、期末项目截止 12-13 23:59；已批改和未发布的不加")


def w_essay(now):
    rng = random.Random(17731)
    asg = [["Week 2 · Essay 1", "10-19", "10-26 12:00", "20", ("已批改", "t-ok"), "17"],
           ["Week 4 · Summary", "11-02", "11-09 12:00", "10", ("已批改", "t-ok"), "9"],
           ["Week 6 · Essay 2：议论文", "11-23", "2026-12-01（周二）12:00", "20", ("未提交", "t-w"), "—"],
           ["Week 8 · Final Essay", "待发布", "—", "40", ("未发布", "t-x"), "—"]]
    pg = course_page(brand="青禾学堂", domain="qinghe-xue.example", color="#b2453b", light="#fbecea", course="英语写作进阶（周末班）",
                     crumb="我的学习 › 英语写作进阶 › 作业", left_items=["课程首页", "直播回放", "*作业", "词汇练习", "讨论区"],
                     header_kv=[("授课老师", "Emma 周 · 助教 Leo"), ("学习进度", "第 6 / 8 周"), ("上课时间", "每周六 9:00–10:30（直播）")],
                     assignments=asg, focus=((2,), "Week 6 · Essay 2：议论文（未提交）",
                                             "题目：Should companies allow employees to work from home permanently? 写一篇 300–350 词的议论文，观点明确，至少两个论据。\n"
                                             "提交截止：2026-12-01（周二）中午 12:00，逾期系统关闭提交通道。\n批改会在提交后 5 个工作日内完成，老师会在文中标注语法和结构问题。"),
                     announce=[("Essay 1 优秀范文已上传", "11-20"), ("11月21日直播回放已上线", "11-21"), ("期中词汇小测成绩已公布", "11-12")],
                     discuss=[("Essay 2 可以写反方观点吗", "Coco · 11-23"), ("连接词总结（自己整理的）", "Tom · 11-19"), ("Summary 的字数要求", "小林 · 11-05")],
                     right_extra=ad("英语写作冲刺", "1 对 1 批改 10 篇，¥1,280", "立即咨询", "linear-gradient(135deg,#b2453b,#e08a6e)"),
                     chapters=["写作的基本结构", "主题句与段落", "连接词", "描写文", "Essay 1 讲评", "议论文的论证", "Summary 写作", "Final Essay 说明"], learned=6)
    return web(pg, rng, "study.qinghe-xue.example/class/ew8/homework", now, 1205)


add("homework", w_essay, [T(["Essay|议论文|作文|写作"], "2026-12-01 12:00")],
    design="另一家课程平台的作业页：Essay 2 截止 12-01 中午 12:00；其他已批改或未发布；每周六直播课是固定课表，不在考点")


def w_return_pickup(now):
    rng = random.Random(17832)
    om = {"from": "禾木优选", "from_addr": "service@hemu.example", "subject": "退货申请已通过，快递员将上门取件", "time": "2026年11月24日 08:55", "list_time": "08:55",
          "body": "林舟您好：\n\n您的退货申请（订单 DD20261028017733 · 雪地靴 加绒 42 码）已审核通过。\n\n上门取件时间：11月26日（周四）09:00–11:00\n"
                  "取件地址：青川小区 3 幢 1 单元 502\n\n请把商品连同吊牌、发票一起打包好，快递员上门时出示取件码 8841 即可。退款将在商家签收后 1–3 个工作日原路退回。\n\n禾木优选 客服中心"}
    return web(webmail(rng, now, om, account=HOME), rng, "mail.qinglan.example/inbox/read?id=77322", now, 1600)


add("parcel", w_return_pickup, [S(["取件|退货|上门"], "2026-11-26 09:00", "2026-11-26 11:00", loc=["502|青川小区|家"], note=["8841"])],
    design="网页邮箱：退货上门取件，11-26 9:00–11:00 在家等；时间段开始或结束都算")


def w_train_order(now):
    rng = random.Random(17933)
    pg = order_page(brand="行旅出行", domain="xinglv.example", color="#2f6fde", light="#e8f0fd", nav=["首页", "火车票", "机票", "酒店", "我的订单"],
                    crumb="我的订单 › 火车票 › 订单详情", title="火车票订单 · E2611230588",
                    status=("🚄", "已出票 · 12月5日（周六）杭州站 07:12 → 黄山北 09:28", "G1374 次 · 2 位乘车人 · 请携带身份证原件检票"),
                    timeline=[("11-23 21:16", "出票成功，座位 6 车 07A、07B"), ("11-23 21:15", "支付成功 ¥318.00"), ("11-23 21:13", "提交订单")],
                    info=[("车次", "G1374"), ("出发", "12月5日 07:12 杭州站"), ("到达", "09:28 黄山北"), ("乘车人", "林舟、周小雨"), ("检票口", "开车前 1 小时公布"),
                          ("订单金额", "¥318.00")],
                    items=[("💺", "二等座 · 林舟（本人）", "6 车 07A", "¥159.00"), ("💺", "二等座 · 周小雨", "6 车 07B", "¥159.00")],
                    orders=[["E2611090142", "上海 → 杭州 G7375", "¥73.00", "11-09 17:20", ("已出行", "t-x")],
                            ["E2610300377", "杭州 → 南京 G7646", "¥117.00", "10-30 09:02", ("已出行", "t-x")],
                            ["E2610010058", "杭州 → 宁波 G7501", "¥84.50", "09-28 20:40", ("已退票", "t-x")]],
                    recs=[("🏨", "黄山 温泉酒店 · 12月5日入住", "¥468 起"), ("🚌", "黄山北站 → 景区 大巴", "¥25"), ("🎟", "黄山风景区 门票", "¥190")],
                    right_ad=ad("会员日", "每周三 火车票改签手续费 5 折", "去看看", "linear-gradient(135deg,#2f6fde,#6fa2f0)"),
                    labels=("出票进度", "车票"),
                    left=side_nav([("我的订单", ["*火车票", "机票", "酒店", "汽车票"]), ("我的", ["常用乘车人", "优惠券", "出行积分", "账户设置"])]),
                    faq="改签：开车前可在本页办理改签，开车前 48 小时以上改签免手续费。\n"
                        "退票：开车前 8 天以上退票不收手续费；48 小时以上、不足 8 天收 5%；24 小时以上、不足 48 小时收 10%。\n"
                        "取纸质报销凭证：开车前或乘车后 180 天内，持身份证到车站窗口打印。")
    return web(pg, rng, "trains.xinglv.example/order/E2611230588", now, 1420)


add("travel", w_train_order, [S(["G1374|黄山"], "2026-12-05 07:12", "2026-12-05 09:28", loc=["杭州站"])],
    design="出行网站订单详情：12-05 G1374 杭州站 07:12；下面历史订单都已出行或退票，右边是推荐")


# ---- web traps

def w_expired_weekly(now):
    rng = random.Random(18034)
    om = {"from": "陆岩", "from_addr": "lu.yan@qingshi.example", "to": "品牌部", "subject": "提醒：今天上午 9:00 部门周例会（线上）", "time": "2026年11月24日 08:31", "list_time": "08:31",
          "body": "各位早：\n\n提醒一下，今天上午 9:00–9:45 部门周例会照常，线上开，会议号 330 118 902。\n\n每人 3 分钟过一下本周重点。\n\n陆岩"}
    return web(webmail(rng, now, om, account=WORK, site="青岚企业邮"), rng, "mail.qinglan.example/inbox/read?id=50279", now, 1600)


add("meeting", w_expired_weekly, trap="expired",
    design="网页邮箱：今天 9:00–9:45 的周例会提醒，现在 10:00 已开完")


def promo_page(rng):
    plans = [["冬日畅享 59 元套餐", "通用流量 30GB + 通话 300 分钟", "¥59/月", "11月30日前办理首月免费"],
             ["家庭融合 129 元", "千兆宽带 + 2 张副卡共享 100GB", "¥129/月", "12月10日前办理送路由器"],
             ["流量加油包 10GB", "当月有效，即买即用", "¥15", "每天 10:00 限量抢"],
             ["5G 尝鲜包", "畅享 5G 网速 3 个月", "¥0", "名额有限，抢完即止"]]
    tbl = table(["套餐", "内容", "资费", "活动"], plans)
    main = (card("", '<h1>年末回馈季 · 话费充值满 100 减 5</h1><div class="meta"><span>活动时间：2026年11月20日—11月30日</span><span>每个号码限参与 1 次</span></div>'
                 + '<div class="stt" style="background:#fff1f0;color:#cf1322"><span class="ic">🎁</span><div><b>今晚 20:00 整点抢 50 元话费券</b><span>每晚 20:00 开抢，共 1,000 张，先到先得</span></div></div>'
                 + paras("活动期间在网上营业厅充值话费满 100 元立减 5 元，满 300 元立减 20 元。优惠券到账后 7 天内有效。\n"
                         "参与方式：登录网上营业厅 — 充值缴费 — 选择面额 — 自动抵扣。"))
            + card("热门套餐", tbl, "全部套餐 ›")
            + card("我的账户", kv([("号码", "138 0000 2219"), ("当前套餐", "畅享 39 元套餐"), ("本月话费", "¥39.00（已开通自动扣款，每月 1 日扣费）"), ("账户余额", "¥63.20")]))
            + card("最近充值记录", table(["时间", "方式", "金额", "状态"], [["2026-11-01 00:12", "自动扣款", "¥39.00", ("成功", "t-ok")],
                                                                             ["2026-10-01 00:09", "自动扣款", "¥39.00", ("成功", "t-ok")],
                                                                             ["2026-09-14 20:31", "网上营业厅充值", "¥100.00", ("成功", "t-ok")],
                                                                             ["2026-09-01 00:10", "自动扣款", "¥39.00", ("成功", "t-ok")]]))
            + card("活动规则", paras("1. 话费券仅限本机号码使用，不可转赠，不可兑换现金。\n2. 同一号码、同一设备、同一支付账号视为同一用户。\n"
                                     "3. 如发现恶意刷券等违规行为，青川通信有权取消活动资格。\n4. 活动解释权在法律允许范围内归青川通信所有。")))
    right = (ad("新机直降", "星澜 X5 合约机 0 元购，12月12日 0 点开抢", "预约提醒", "linear-gradient(135deg,#cf1322,#f5766a)")
             + card("营业厅公告", lis([("11月18日凌晨系统升级已完成", "11-18"), ("关于防范电信诈骗的提醒", "11-10"), ("国庆假期营业时间（已结束）", "09-28")]))
             + ad("宽带升级", "100M 升千兆 每月只加 10 元", "立即升级", "linear-gradient(135deg,#2f6fde,#6fa2f0)"))
    left = side_nav([("网上营业厅", ["*优惠活动", "充值缴费", "套餐变更", "账单查询", "宽带服务"]), ("我的", ["我的订单", "电子发票", "积分商城"])])
    return site(brand="青川通信 网上营业厅", domain="www.qcmobile.example", color="#cf1322", light="#fff1f0", nav=["首页", "充值缴费", "套餐", "宽带", "手机商城", "积分"],
                on=0, crumb="首页 › 优惠活动", left=left, main=main, right=right, title="年末回馈季 - 青川通信")


def w_telecom_ads(now):
    rng = random.Random(18135)
    return web(promo_page(rng), rng, "www.qcmobile.example/promo/2611", now, 1530)


add("bill", w_telecom_ads, trap="ad",
    design="运营商网上营业厅活动页：抢券、办套餐、合约机都是推广；我的话费是自动扣款，没有要缴的")


def w_ad_mail(now):
    rng = random.Random(18236)
    om = {"from": "青禾学堂", "from_addr": "promo@qinghe-xue.example", "subject": "【免费直播】今晚 20:00 Python 入门：30 分钟写出第一个小程序", "time": "2026年11月24日 09:30", "list_time": "09:30",
          "body": "亲爱的学员：\n\n今晚 20:00，资深讲师在线带你从零写出第一个 Python 小程序！\n\n✅ 适合零基础\n✅ 直播间抽 5 人送《Python 编程入门》纸质书\n"
                  "✅ 报名即送 Python 学习资料包\n\n名额仅剩 128 个，点击下方按钮立即预约 >>\n\n【立即预约】\n\n"
                  "另：年末特惠，Python 全栈班 12月5日前报名立减 800 元。\n\n如不想再收到此类邮件，请点击退订。"}
    return web(webmail(rng, now, om, account=HOME), rng, "mail.qinglan.example/inbox/read?id=77330", now, 1600)


add("signup", w_ad_mail, trap="ad",
    design="网页邮箱：课程机构的推广邮件（今晚直播、12-05 前报名减价），我没报名，不加")


def w_news(now):
    rng = random.Random(18337)
    pg = D.portal_page(rng, site="东方快讯", domain="dongfang.example", city="杭州", weather=("小雨", "7~12℃"),
                       headline="杭州站枢纽改造 12月1日起部分进站口调整",
                       sub_headlines=["铁路部门：元旦假期火车票 12月3日起发售", "12月起杭州城区新增 3 条夜间公交"],
                       news=[("09:52", "12月5日起 机场快线首班车提前至 5:30"), ("09:31", "拱墅区 大关路 11月28日起夜间封闭施工 公交 8 路绕行")],
                       hot=["元旦火车票开售时间"])
    return web(pg, rng, "news.dongfang.example/home", now, 1435)


add("travel", w_news, trap="news",
    design="新闻门户：火车站改造、元旦票开售、公交调整都是新闻，跟我没有具体安排")


def w_vague_badminton(now):
    rng = random.Random(18438)
    body = ("坐标拱墅区，平时周末打羽毛球，水平业余中等。\n\n"
            "最近球友少了，想在论坛里召集几个同城球友，下个月找个周末一起打一场，场地和时间等人齐了再定，大概率在下午。\n\n"
            "有兴趣的跟帖留个昵称，人够了我再发具体安排。")
    pg = D.forum_thread_page(rng, site="青川同城论坛", board="运动约伴", title="【约球】拱墅区 羽毛球 找球友，下个月找个周末打一场（时间待定）",
                             author="拍子不离手", body=body, time="2026-11-22 19:40", nreplies=10, replies=[
                                 {"user": "舟行", "text": "+1，我周末一般有空，定了时间叫我。", "time": "2026-11-22 21:05"},
                                 {"user": "拍子不离手", "text": "@舟行 好的，人齐了我统一发时间。", "time": "2026-11-22 21:40"},
                                 {"user": "社恐的橘子", "text": "上周六我们几个已经打过一次了，下次带上你们。", "time": "2026-11-23 09:12"},
                                 {"user": "饭团", "text": "+1，水平一般，别嫌弃。", "time": "2026-11-23 12:30"},
                                 {"user": "拍子不离手", "text": "都是业余的，开心就好。", "time": "2026-11-23 12:51"},
                                 {"user": "骑手阿明", "text": "场地哪家比较好？我知道大关那边有个馆子人少。", "time": "2026-11-23 18:22"},
                                 {"user": "包子", "text": "周末白天一般要带娃，晚上可以吗？", "time": "2026-11-23 20:47"},
                                 {"user": "拍子不离手", "text": "@包子 时间还没定，到时候投票。", "time": "2026-11-23 21:10"},
                                 {"user": "小熊", "text": "+1 女生，双打找搭档。", "time": "2026-11-24 08:35"},
                                 {"user": "西瓜", "text": "蹲一个具体时间。", "time": "2026-11-24 09:40"}])
    pg["html"] = re.sub(r'<span>消息</span><span>[^<]*</span>', '<span>消息</span><span>舟行</span>', pg["html"])
    return web(pg, rng, "bbs.qingchuan.example/thread/550812", now, 1625)


add("social", w_vague_badminton, trap="vague",
    design="同城论坛约球帖：我跟了帖，但只说「下个月找个周末」，时间待定")


def w_expired_homework(now):
    rng = random.Random(18539)
    asg = [["作业 1：数据清洗", "10-12", "10-25 23:59", "100", ("已批改", "t-ok"), "95"],
           ["作业 2：描述统计", "10-26", "11-08 23:59", "100", ("已批改", "t-ok"), "90"],
           ["期中测验", "11-02", "11-15 23:59", "50", ("已截止 · 已提交", "t-x"), "46"],
           ["作业 3：假设检验", "11-09", "11月23日（周一）23:59", "100", ("已截止 · 已提交", "t-x"), "待批改"]]
    pg = course_page(brand="知行学堂", domain="zhixing.example", color="#6b4bd8", light="#efeafd", course="统计学基础（2026 秋季班）",
                     crumb="我的学习 › 统计学基础 › 作业", left_items=["课程首页", "课件与视频", "*作业", "测验", "讨论区", "成绩"],
                     header_kv=[("授课老师", "郝明 · 助教 小周"), ("学习进度", "已学 20 / 20 讲（100%）"), ("课程时间", "2026-10-08 至 2026-11-30")],
                     assignments=asg, closed=True, focus=((3,), "作业 3 · 假设检验（已截止）",
                                             "提交通道已于 11月23日（周一）23:59 关闭。你已于 11-23 22:41 提交，助教将在一周内完成批改。\n"
                                             "本课程所有作业均已布置完毕，没有新的作业。课程结束后可在「证书」页申请结业证书。"),
                     announce=[("课程已全部更新完毕", "11-20"), ("作业 2 成绩已公布", "11-16"), ("期中测验成绩已公布", "11-17")],
                     discuss=[("作业 3 第二题的 p 值怎么算", "小雨 · 11-22"), ("结业证书什么时候能领", "阿杰 · 11-21"), ("分享：t 检验速查表", "橘子 · 11-18")],
                     chapters=["统计学是什么", "数据类型", "集中趋势", "离散程度", "概率基础", "常见分布", "抽样", "中心极限定理", "参数估计", "置信区间",
                               "假设检验入门", "t 检验", "卡方检验", "方差分析", "相关", "回归入门", "非参数检验", "实验设计", "常见误区", "课程总结"], learned=20)
    return web(pg, rng, "learn.zhixing.example/course/st2026/homework", now, 1155)


add("homework", w_expired_homework, trap="expired",
    design="课程作业页：最后一次作业 11-23 23:59 已截止且已提交，没有新作业")


def w_training_list(now):
    rng = random.Random(18640)
    om = {"from": "人力资源部 · 培训组", "from_addr": "training@qingshi.example", "to": "全体员工 <all@qingshi.example>", "subject": "【通知】新任主管管理培训（名单内同事参加）",
          "time": "2026年11月24日 09:05", "list_time": "09:05",
          "body": "各位同事：\n\n公司定于 11月27日（周五）9:00–17:00 在 A座 3 楼 培训教室 举办新任主管管理培训。\n\n参训名单（共 8 人）：\n"
                  "王敏（销售二部）、陈佳（品牌部）、郑浩（品牌部）、黄立（运营部）、周婷（市场部）、刘洋（研发中心）、何睿（财务部）、孙雅琴（客服中心）\n\n"
                  "请以上同事安排好当天工作，准时参加。名单以外的同事无需参加，照常上班。\n\n人力资源部 · 培训组"}
    return web(webmail(rng, now, om, account=WORK, site="青岚企业邮"), rng, "mail.qinglan.example/inbox/read?id=50284", now, 1600)


add("meeting", w_training_list, trap="others",
    design="全员邮件里的培训，名单 8 人里没有我（林舟），写明名单外无需参加")
