#!/usr/bin/env python3
"""Three sample desktop screenshots built with screen/desktop.py.

    python3 -I screen/desktop_demo/gen.py && python3 -I screen/render.py screen/desktop_demo --out <dir>
"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import desktop as D  # noqa: E402


def demo1():
    rng = random.Random(101)
    page = D.portal_page(rng, site="东方快讯", domain="dongfang.example", city="上海",
                         headline="上海今冬首场寒潮今夜抵达 明晨最低气温跌至2℃",
                         news=[("09:41", "地铁14号线今晚起延长运营至23:30"), ("09:12", "徐汇区宛平南路今晚22点起封闭施工三天")],
                         hot=["浦东机场新航站楼启用"])
    br = D.browser(page, rng=rng, url="news.dongfang.example/index.html", ntabs=12)
    chat = D.chat_app(rng, chat_name="周末爬山小分队", members=8, messages=[
        ("time", "昨天 21:30"), ("陈思远", "这周六天气不错，去不去香山？"), ("周婷", "去！几点集合"), ("time", "09:20"),
        ("陈思远", "周六早上 7:40 北宫门地铁站 B 口集合，别迟到"), ("刘洋", "我开车，能带 3 个人"), ("林晓", "我坐刘洋的车，带点热水和面包"),
        ("周婷", "[文件] 香山路线图.pdf|1.2 MB"), ("陈思远", "AA 制，门票我先垫，一人 10 块")])
    cal = D.calendar_app(rng, events=[
        {"day": 1, "start": "10:30", "end": "11:30", "title": "需求对齐会", "place": "3楼 大会议室"},
        {"day": 2, "start": "14:00", "end": "15:30", "title": "产品评审", "place": "A座 1206"},
        {"day": 5, "start": "07:40", "end": "12:00", "title": "香山爬山", "place": "北宫门", "cal": "个人"}],
        hours=(7, 20), nfill=24, all_day=[(4, "部门团建报名截止", "工作"), (6, "妈妈生日", "家庭")])
    note = D.notification("日历", "需求对齐会", "10:30–11:30 · 3楼 大会议室 · 30 分钟后开始", time="现在")
    return D.desktop([D.at(br, 36, 34, 1130, 900), D.at(chat, 960, 48, 700, 560), D.at(cal, 880, 560, 780, 420)],
                     notifications=[note], rng=rng, wallpaper=D.WALLS[0], title="样例1 浏览器新闻门户")


def demo2():
    rng = random.Random(202)
    mail = {"from": "孙雅琴", "from_addr": "sun.yaqin@beichen.example", "to": "林晓 <lin.xiao@qinglan.example> 等 9 人",
            "cc": "王敏 <wang.min@qinglan.example>", "subject": "【会议邀请】2027年度预算评审会", "time": "2026年11月24日（星期二）上午 9:47",
            "list_time": "09:47",
            "invite": {"month": "11月", "day": "27", "title": "2027年度预算评审会", "when": "11月27日 星期五 14:00 – 16:30",
                       "where": "静安区南京西路 1266 号 恒隆广场二座 12F 第一会议室（线上会议号 000 812 345）"},
            "body": "各位好：\n\n定于本周五（11月27日）下午 14:00–16:30 召开 2027 年度预算评审会，请各部门负责人准时参加。\n\n"
                    "议程：\n1. 各部门 2027 年预算初稿汇报（每部门 10 分钟）\n2. 财务部汇总意见\n3. 讨论差旅与市场费用上限\n\n"
                    "请于 11 月 26 日（周四）18:00 前把预算表发给我，模板见附件。无法到场的同事请提前告知并安排代理人。\n\n"
                    "谢谢！\n孙雅琴\n北辰数据 · 财务部\n电话：021-0000 5521",
            "attachments": [("2027预算模板.xlsx", "86 KB"), ("会议议程.pdf", "214 KB")], "pos": 0}
    page = D.webmail_page(rng, open_mail=mail, nmails=24)
    br = D.browser(page, rng=rng, url="mail.qinglan.example/inbox/read?id=88213", ntabs=11)
    sheet = D.spreadsheet(rng, name="11月销售明细.xlsx", nrows=34, selected=(3, 6))
    term = D.terminal(rng, cwd="~/work/admin-web", ncmds=4, lines=[("$", "npm run deploy -- --env staging"), "上传 dist/ 到 staging.qinghe.example ... 完成",
                                                                  "部署编号 #4127，耗时 41 秒"])
    return D.desktop([D.at(br, 420, 36, 1236, 890), D.at(sheet, 18, 52, 780, 520), D.at(term, 24, 596, 820, 370)],
                     rng=rng, wallpaper=D.WALLS[1], title="样例2 网页邮箱会议邀请")


def demo3():
    rng = random.Random(303)
    page = D.account_page(rng, site="回声音乐", nickname="林间小鹿", uid="80231675", level="SVIP 年卡", expire="2027-03-15",
                          fields={"所在地": "上海 徐汇区", "生日": "1996-08-19"})
    br = D.browser(page, rng=rng, url="www.huisheng.example/account/profile", ntabs=10)
    mu = D.music_player(rng, playlist="冬日午后", now_playing={"title": "第七个冬天", "artist": "林知夏", "album": "第七个冬天", "pos": "01:52", "dur": "04:16"},
                        tracks=[("第七个冬天", "林知夏", "第七个冬天", "04:16")])
    fd = D.finder(rng, folder="下载", files=[("回声音乐_电子发票_202603.pdf", "今天 09:51", "182 KB", "PDF 文稿")], selected="回声音乐_电子发票_202603.pdf")
    return D.desktop([D.at(br, 480, 34, 1170, 900), D.at(mu, 18, 40, 720, 560), D.at(fd, 30, 560, 740, 410)],
                     rng=rng, wallpaper=D.WALLS[2], title="样例3 账号设置")


def main():
    for name, f in [("d1", demo1), ("d2", demo2), ("d3", demo3)]:
        with open(os.path.join(HERE, name + ".html"), "w", encoding="utf-8") as fh:
            fh.write(f())
    print("wrote d1-d3")


if __name__ == "__main__":
    main()
