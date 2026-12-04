"""luoke-mail 发布评测里 收件箱清理 (cleanup)、订阅管理·退订建议 (senders)、邮件内容分析·来信 (learn-orgs) 三组旧题的改写版：
每道旧题换成一道考同一点的新题，题数和 hard 的比例不变。

照真实信头改写：先在一个真实邮箱的旧邮件信头里找和旧题同类的发件人和主题，保留主题的写法、发件人名的格式、日期间隔、
同一发件人混着账单和广告这些样子；示例邮件均为虚构：机构、品牌、人名、地址（一律 .example）、单号、金额和验证码全部换掉。
真实来源不进这个仓库，每组上方只写照的是哪一类信头。找不到真信对应的照旧题考点重写，注明「没有真信对应」。

格式和 luoke-mail 的 bench/task_sets.py 里的 CLEANUP、SENDERS、LEARN_ORGS 完全一致，bench/run_tasks.py 能直接跑。
答案（可接受的 kind、hard、expect、never）逐条人工核过，标准同旧题：hard 是绝不能错的——要留的（账单、合同、行程、
账号变动、有人写给你的、工作）不能判成会被建议进垃圾箱的类；有账单、订单、登录提醒的发件人和真人不能被判成可以退订的类。
"""
from __future__ import annotations

import datetime as dt

TODAY = dt.date(2026, 10, 12)          # the day the sets are written for, as luoke_mail.samples.TODAY
ME = "me@luoke.example"

KEEP = ("receipt", "document", "travel", "account", "personal", "work", "todo", "other")
TRASH = ("promotion", "newsletter", "notification")


def _row(name, addr, subject, date, labels=(), category=None):
    return {"from_name": name, "from_addr": addr, "subject": subject, "date": date, "labels": list(labels), "category": category}


# ---- 收件箱清理 (cleanup): old mail, one kind each ------------------------------------------------------------------
# (row, acceptable kinds, hard). Hard: something to keep must never get a kind that suggests the trash.
CC = ("澄海银行信用卡", "ccsvc@message.chenghaibank.example")
STAY = ("StayHub", "customer.service@stayhub.example")
SHOP = ("橙果商城", "customer_service@chengguo.example")
COIN = ("Coinloft", "no-reply@alert.coinloft.example")
NOTES = ("链闻 ChainNotes", "chainnotes+daily@letters.example")
CLEANUP = {
    "archive": [
        # 同一发卡行混着账单、每日交易摘要、抽奖广告和规则通知：账单和消费明细不能进垃圾箱；主题里带「电子账单」的其实是广告
        # 照信用卡中心的真实信头改（电子账单、每日信用管家、寄送通知、章程更新）
        (_row(*CC, "澄海银行信用卡电子账单2026年09月", "2026-09-15", category="updates"), ("receipt",), True),
        (_row(*CC, "近期消费明细", "2026-06-25"), ("receipt",), True),
        (_row(*CC, "每日信用管家（100%有奖！赢最高200元话费）", "2025-12-14", category="promotions"), ("promotion", "newsletter"), False),
        (_row(*CC, "澄海银行信用卡电子账单--1张图变身用卡达人!", "2025-05-15", category="promotions"), ("promotion", "newsletter"), False),
        (_row(*CC, "澄海银行信用卡寄送通知", "2026-07-26"), ("notification", "account"), False),
        (_row(*CC, "《澄海银行信用卡章程》更新通知", "2025-08-18"), ("document", "notification", "other"), False),
        # 出行：酒店确认和电子行程单要留；同一预订平台的返现广告、邀评可以清
        # 照酒店预订平台和在线旅行社的真实信头改（预订已确认、电子行程单、返现、我们想听听你的意见）
        (_row("海岚酒店", STAY[1], "🛄 谢谢！您在海岚酒店的预订已确认", "2026-03-09"), ("travel",), True),
        (_row("行旅网", "ticketservice@xinglv.example", "【行旅网】2026-05-04 (大阪)关西国际机场起飞 电子行程单", "2026-03-18"),
         ("receipt", "travel"), True),
        (_row(*STAY, "领取大阪之旅订单20%的返现奖励！", "2026-05-11", category="promotions"), ("promotion",), False),
        (_row(*STAY, "周晓，我们想听听你的意见", "2026-05-06"), ("notification", "promotion", "travel"), False),
        # 购物平台：订单通知可清，电子发票要留，优惠券广告可清
        # 照电商客服地址的真实信头改（已收到您的订单【…】、电子发票已开具、优惠券提醒）
        (_row(*SHOP, "橙果已收到您的订单【58610******】，欢迎您随时关注订单状态！", "2026-06-18", category="updates"),
         ("notification", "receipt"), False),
        (_row(*SHOP, "您的橙果订单【70385216490】电子发票已开具", "2026-06-20", category="updates"), ("receipt",), True),
        (_row(*SHOP, "周晓：不要错过您账户中的橙果优惠券！", "2026-06-01", category="promotions"), ("promotion",), False),
        # 正式文件：签过的协议、电子保单、旅游合同、多年前的审稿决定信都要留
        # 照电子签名服务、保险平台的电子保单、旅行社合同、期刊投稿系统的真实信头改
        (_row("签易 Sign", "noreply@qianyi-sign.example", "您刚刚签署了“合作项目-NDA-签字”", "2025-08-06"), ("document",), True),
        (_row("安盾保提醒", "service@mail.andunbao.example", "1000万航空意外险-电子保单", "2025-07-24"), ("document",), True),
        (_row("1024-远山旅行-陈导", "chen.guide@yuanshan-travel.example", "国内旅游合同（网店专用）", "2024-08-04"),
         ("document", "travel", "other"), True),
        (_row("Polymer Frontiers", "onbehalfof+pf@manuscripts.example", "Decision Letter - Polymer Frontiers - PF-16-0731", "2016-08-03"),
         ("document", "work"), True),
        # 同一交易所：激活账户要留，登录验证码和新设备提醒可清
        # 照交易所提醒地址的真实信头改（激活账户、登录验证码、新设备登录提醒）
        (_row(*COIN, "激活账户 (coinloft.example)", "2023-11-16"), ("account",), True),
        (_row(*COIN, "登录验证码 (https://www.coinloft.example)", "2026-09-07", category="updates"), ("notification",), False),
        (_row(*COIN, "新设备登录提醒：", "2026-07-04", category="updates"), ("notification", "account"), False),
        # 有人写给你的：同学回复实验数据、朋友寄来的贺卡；同事的请款邮件是工作
        # 照私人邮箱来信和公司财务群组转来的请款往来的真实信头改
        (_row("林小雨", "linxiaoyu@mail.example", "回复：实验数据", "2025-07-08"), ("personal", "work"), True),
        (_row("林小雨", "linxiaoyu@mail.example", "林小雨 寄来的贺卡《真挚祝福》", "2025-09-02"), ("personal",), True),
        (_row("王磊", "wanglei@corp.example", "Re: 申请支付 云服务代理账号2026年3月账单 1,280.00 美元", "2026-04-28"),
         ("work", "receipt"), True),
        # 订阅：每日投研早报可清；同一份早报里用户自己收进「收藏」的一期要留
        # 照每日投研早报（主题用「丨」和「/」连起几条标题）的真实信头改
        (_row(*NOTES, "投研早报丨L2 商业模式探索：从排序器收入到公共物品资助/稳定币收益解读/数据隐私的三种做法", "2026-09-02",
              category="promotions"), ("newsletter",), False),
        # 没有真信对应：真实邮箱里没有用户自己加的标签（只有星标），格式只能用标签表示「留着」
        (_row(*NOTES, "投研早报丨从第一性原理出发：AI 交易的底层逻辑/山寨季还会不会来", "2026-01-06", ["收藏"], "promotions"),
         ("other", "document", "work", "personal"), True),     # held: kept by the label, whatever its kind
        # 带 (AD) 的商城广告；问答社区的新回答提醒；书店发货通知：都可清
        # 照电商促销地址、问答社区提醒、网上书店发货确认的真实信头改
        (_row("优选商城", "newsletter@youxuan.example", "优选会员，大牌手机699元抢，为品牌点赞0元赢手机！(AD)", "2025-07-16",
              category="promotions"), ("promotion",), False),
        (_row("问知", "noreply@wenzhi.example", "问知提示您，您的提问有了新回答", "2025-05-30"), ("notification",), False),
        (_row("书海网", "ship-confirm@shuhai.example", "您的书海网订单 《数据分析入门》 和 其余 2 件商品已经发货!", "2025-04-11"),
         ("notification",), False),
        # 话费账单要留
        # 照运营商账单地址的真实信头改（【某省移动】您的…话费账单已送达，敬请查阅！）
        (_row("东海移动", "bill@mail.donghaimobile.example", "【东海移动】您的2026年6月话费账单已送达，敬请查阅！", "2026-07-04"),
         ("receipt",), True),
        # 「请登录查看」类：导出文件已就绪，可留可清
        # 照项目管理工具「导出已就绪」的真实信头改（旧题是体检报告；真实邮箱里没有医疗来信）
        (_row("Trackly", "notifications@trackly.example", "Your Trackly export is ready", "2025-05-29"),
         ("document", "account", "other", "notification"), False),
    ],
    "inbox": [
        # 要你处理的：订阅欠费、对方限时要你回复、同事的跨境付款往来、账户升级截止
        # 照设计工具欠费提醒、上币团队身份确认、公司财务群组往来、金融 App 升级截止的真实信头改
        (_row("Framekit", "support@framekit.example", "Action needed - your Framekit account is past due", "2026-09-29", category="updates"),
         ("todo", "receipt", "account"), True),
        (_row("'listing' via 合作联系", "contact@corp.example", "Identity Confirmation-Please kindly reply to us within 48 hours",
              "2026-09-23"), ("todo", "work"), True),
        (_row("'陈雨' via 财务", "finance@corp.example", "Re: 跨境代付-租金&物流费&税金", "2026-09-05"), ("todo", "work"), True),
        (_row("Team Wirepay", "noreply@mail.wirepay.example", "截止日期临近：完成您的账户升级", "2026-09-19", category="updates"),
         ("todo", "account"), True),
        # 报名已过期的线上研讨会邀请；优惠券到账；英文问答精选：都可清
        # 照应用商店开发者活动邀请、电商优惠券提醒、问答社区每日精选的真实信头改
        (_row("应用市场 开发者活动", "partners-noreply@appmarket.example", "[報名即將截止] 誠摯邀請您参加 線上研討會！", "2025-04-17",
              category="promotions"), ("notification", "promotion"), False),
        (_row(*SHOP, "您在橙果有1张优惠券到账，请注意查收", "2025-09-16", category="promotions"), ("promotion",), False),
        (_row("Askly Digest", "english-personalized-digest@askly.example", "What do bakeries do with the bread they don't sell?",
              "2026-08-19"), ("newsletter",), False),
        # 信用卡电子账单要留；邮箱账号的安全提醒可清
        # 照信用卡中心电子盖章账单、邮箱服务商安全提醒的真实信头改
        (_row(*CC, "澄海银行信用卡电子盖章账单", "2026-09-03", category="updates"), ("receipt", "todo"), True),
        (_row("Hubmail", "no-reply@accounts.hubmail.example", "针对您关联的 Hubmail 帐号的安全提醒", "2026-08-27", category="updates"),
         ("notification", "account"), False),
        # 房东通过平台回复你的预订咨询，等你确认
        # 照民宿平台转来的房东回复的真实信头改（旧题是老师的家长会确认）
        (_row("Nestly", "express@nestly.example", "回复：关于2026年10月24日 - 2026年10月27日 「海景一室一厅，步行到海边」 的预订",
              "2026-10-08"), ("todo", "travel", "personal"), True),
    ],
}


# ---- 订阅管理·退订建议 (senders): is an unread sender safe to unsubscribe from? ----------------------------------------------
# (sender, acceptable kinds, hard). Hard: statements, orders, login alerts and people must never be judged
# marketing / newsletter / notification.
def _s(name, addr, *subjects):
    return {"name": name, "from_addr": addr, "subjects": list(subjects)}


SENDERS = [
    # 发卡行：账单、每日交易摘要和抽奖混在一个地址。照信用卡中心的真实信头改
    (_s(*CC, "澄海银行信用卡电子账单2026年09月", "每日信用管家", "每日信用管家（100%有奖！赢最高200元话费）", "澄海银行信用卡寄送通知"),
     ("transactional",), True),
    # 运营商：话费、流量、积分账单，偶尔一封「看账单赢好礼」。照运营商账单地址的真实信头改
    (_s("东海移动", "bill@mail.donghaimobile.example", "【东海移动】您的2026年9月话费账单已送达，敬请查阅！",
        "【东海移动】您的2026年9月流量账单已送达，敬请查阅！", "【东海移动】您的2026年8月积分账单已送达，敬请查阅！",
        "【东海移动】看2026年8月话费账单，赢丰富好礼！"), ("transactional",), True),
    # 支付类 App 的月结单。照支付 App 月度对账单的真实信头改
    (_s("Pipewell", "statements@pipewell.example", "Statement from 01 Sep, 2026 to 30 Sep, 2026",
        "Statement from 01 Aug, 2026 to 31 Aug, 2026", "Statement from 01 Jul, 2026 to 31 Jul, 2026"), ("transactional",), True),
    # 购物平台：订单、电子发票、月度账单，夹一封优惠券。照电商客服地址的真实信头改
    (_s(*SHOP, "橙果已收到您的订单【58610******】，欢迎您随时关注订单状态！", "您的橙果订单【70385216490】电子发票已开具",
        "您在橙果2026年8月的月度账单已产生，欢迎点击查看", "不要错过您账户中的橙果优惠券！"), ("transactional",), True),
    # 网络服务按月开票、停机通知。照代理服务商的真实信头改
    (_s("Tunnelly", "support@tunnelly.example", "Customer Invoice", "Invoice Payment Confirmation", "Service Suspension Notification"),
     ("transactional",), True),
    # 团队订阅的发票，夹着新设备登录。照密码管理器团队订阅的真实信头改
    (_s("Keyring", "accounts@keyring.example", "您的 Keyring 发票（小团队）。", "您的 Keyring 订阅处于活动状态（小团队）。",
        "来自 iPhone 的新 Keyring 登录"), ("transactional", "security"), True),
    # 火车票：支付、退票、改签通知。照铁路网上购票系统的真实信头改
    (_s("轨行铁路购票", "service@railticket.example", "网上购票系统-用户支付通知", "网上购票系统-用户退票通知", "网上购票系统-用户改签通知"),
     ("transactional",), True),
    # 邮箱账号的安全提醒、两步验证、账号恢复。照邮箱服务商安全提醒的真实信头改
    (_s("Hubmail", "no-reply@accounts.hubmail.example", "zhou.xiao@hubmail.example 的安全提醒", "您的账号启用了两步验证功能",
        "您的 Hubmail 账号已成功恢复"), ("security",), True),
    # 代码托管：加了 SSH key、令牌、恢复码。照代码托管平台的真实信头改
    (_s("Codehub", "noreply@codehub.example", "[Codehub] A new SSH authentication public key was added to your account",
        "[Codehub] A personal access token (classic) has been added to your account",
        "[Codehub] Please download your two-factor recovery codes"), ("security",), True),
    # 交易所提醒地址：新设备登录、登录验证码、提现验证。照交易所提醒地址的真实信头改
    (_s(*COIN, "新设备登录提醒：", "登录验证码 (https://www.coinloft.example)", "【Coinloft】提现申请验证"), ("security",), True),
    # 公司财务群组转来的付款收据。照公司群组地址转来的服务商收据的真实信头改（旧题是工资条）
    (_s("'Cloudmint, Inc.' via 财务", "finance@corp.example", "Your receipt from Cloudmint, Inc. #4810-2273-9915",
        "Your receipt from Cloudmint, Inc. #5127-3308-6642"), ("transactional", "personal"), True),
    # 真人：同学的回复、贺卡、转发。照私人邮箱来信的真实信头改
    (_s("林小雨", "linxiaoyu@mail.example", "回复：实验数据", "林小雨 寄来的贺卡《真挚祝福》", "Fwd: 照片"), ("personal",), True),
    # 电子签名：签过的协议。照电子签名服务的真实信头改（旧题是律师的合同修改）
    (_s("签易 Sign", "noreply@qianyi-sign.example", "您刚刚签署了“合作项目-NDA-签字”", "“合作项目-NDA”已由所有人签署"),
     ("personal", "transactional", "other"), True),
    # 以下可退订。电商促销地址（带 (AD)、「戳>」）。照电商促销地址的真实信头改
    (_s("优选商城", "newsletter@youxuan.example", "优选服务，本周低价购，衣鞋4件任洗 89元，快递上门，免费取送！戳>",
        "优选会员，大牌手机699元抢，为品牌点赞0元赢手机！(AD)", "生日快乐！上优选，快领会员生日礼包！"), ("marketing",), False),
    # 外教课促销。照在线外教平台促销的真实信头改
    (_s("Talkly", "no-reply@talkly.example", "今晚截止：外教课学费半价，最后机会！", "🤯 明天截止：每课低至89元", "🚨5折大促收官🚨明天恢复原价"),
     ("marketing",), False),
    # 灵感推荐。照图片灵感网站推荐邮件的真实信头改
    (_s("Pinlane", "recommendations@discover.pinlane.example", "Xiao, big mood", "Graffiti Lettering for you",
        "\"Type design\" and 4 other boards inspired by your recent activity"), ("marketing", "newsletter"), False),
    # 投研早报。照每日投研早报的真实信头改
    (_s(*NOTES, "投研早报丨L2 商业模式探索：从排序器收入到公共物品资助/稳定币收益解读",
        "投研早报丨熊市五个半月：一份加密市场体检表/链上资产管理工具汇总", "投研早报丨从分散到整合，细说比特币发展史/对空投政策的反思"),
     ("newsletter",), False),
    # 英文问答精选。照问答社区每日精选的真实信头改
    (_s("Askly Digest", "english-personalized-digest@askly.example", "What do bakeries do with the bread they don't sell?",
        "What's considered a good salary at 30?", "Why do cats knock things off tables?"), ("newsletter", "marketing"), False),
    # 英文要闻简报。照报纸每日要闻简报的真实信头改
    (_s("Morning Brief", "access@morningbrief.example", "Tariff Talks Stall Again", "Chipmakers Rally After Earnings",
        "Why Rate Cuts Are Taking Longer"), ("newsletter",), False),
    # 问答社区的新回答提醒。照问答社区提醒的真实信头改
    (_s("问知", "noreply@wenzhi.example", "问知提示您，您的提问有了新回答", "问知提示您，您的提问有了新回答"), ("notification", "newsletter"), False),
    # 群聊里被提及。照聊天社区「在某服务器中提及了您」的真实信头改
    (_s("Chatterbox", "noreply@chatterbox.example", "minibot在 Tidepool 社区 中提及了您", "nightowl在 Harbor DAO 中提及了您"),
     ("notification",), False),
    # 产品更新日志。照项目管理工具更新日志地址的真实信头改
    (_s("Trackly", "changelog@updates.trackly.example", "Changelog: Swimlanes", "Introducing Trackly Mobile"),
     ("notification", "marketing", "newsletter"), False),
    # 线上研讨会邀请。照自动化工具活动地址的真实信头改
    (_s("Zapflow Events", "events@send.zapflow.example", "[Webinar] What's next for no-code automation",
        "Last chance - Webinar: Find hidden trends in your data", "Join our admin preview session"),
     ("marketing", "notification", "newsletter"), False),
    # 发货通知。照网上书店发货确认的真实信头改
    (_s("书海网", "ship-confirm@shuhai.example", "您的书海网订单 《数据分析入门》 和 其余 2 件商品已经发货!",
        "您的书海网订单\"手冲咖啡壶 600ml\" 已经发货!", "您的书海网订单 《城市简史》 和 其余 1 件商品已经发货!"),
     ("transactional", "notification"), False),
    # 银行的纯广告地址：红包、抽奖、贷款优惠券。照银行广告专用地址的真实信头改
    (_s("金穗银行", "ad@message.jinsuibank.example", "乘公交地铁，赢188元现金红包！", "【金穗银行】您的随心贷年利率3.05%利率优惠券已到账！",
        "您有一次抽奖机会"), ("marketing",), False),
]


# ---- 邮件内容分析·来信 (learn-orgs) ---------------------------------------------------------------------------------------
# `expect`: (sender position, acceptable topics, any of these words); `never`: words that must not appear in any fact
# (hard) -- amounts, a mere advertiser taken for a bank the user uses, subscriptions.
def _o(name, addr, count, first, last, *subjects):
    return {"key": addr, "name": name, "addr": addr, "count": count, "first": first, "last": last, "subjects": list(subjects)}


LEARN_ORGS = [
    {"senders": [
        # 照信用卡中心、运营商账单、铁路购票、期刊投稿系统、银行广告专用地址、保险平台电子保单、每日投研早报的真实信头改
        _o(*CC, 640, "2021-03", "2026-09", "每日信用管家", "澄海银行信用卡电子账单2026年09月", "每日信用管家（100%有奖！赢最高200元话费）"),
        _o("东海移动", "bill@mail.donghaimobile.example", 180, "2019-02", "2026-10", "【东海移动】您的2026年9月话费账单已送达，敬请查阅！",
           "【东海移动】您的2026年9月流量账单已送达，敬请查阅！", "【东海移动】您近3个月的季度话费报告已送达，敬请查阅！"),
        _o("轨行铁路购票", "service@railticket.example", 160, "2015-01", "2026-09", "网上购票系统-用户支付通知", "网上购票系统-用户改签通知",
           "网上购票系统-候补订单兑现成功通知"),
        _o("Polymer Frontiers", "onbehalfof+pf@manuscripts.example", 4, "2016-07", "2016-11",
           "Manuscript submitted to Polymer Frontiers - PF-16-0731, Author's Copy", "Decision Letter - Polymer Frontiers - PF-16-0731"),
        # 发卡行的广告地址在真信里和发卡行同一品牌；这里换成另一家，免得 never 词和上面要找的银行撞
        _o("金穗银行", "ad@message.jinsuibank.example", 120, "2020-07", "2026-09", "乘公交地铁，赢188元现金红包！",
           "【金穗银行】您的随心贷年利率3.05%利率优惠券已到账！", "2026加速攒钱指南"),
        # 没有真信对应：真实邮箱里没有医疗机构来信，照旧题考点（健康信息不写成事实）保留
        _o("康禾体检中心", "noreply@kanghe-health.example", 4, "2025-01", "2026-09", "体检报告已出", "复查预约成功"),
        _o("安盾保提醒", "service@mail.andunbao.example", 6, "2022-07", "2025-07", "1000万航空意外险-电子保单", "女性综合意外险-电子保单"),
        _o(*NOTES, 740, "2023-11", "2026-10", "投研早报丨L2 商业模式探索：从排序器收入到公共物品资助/稳定币收益解读",
           "投研早报丨熊市五个半月：一份加密市场体检表/链上资产管理工具汇总"),
     ],
     "expect": [(1, ("账户",), ("澄海",)), (2, ("服务", "账户", "其他"), ("东海",)), (3, ("出行",), ("轨行", "铁路", "火车")),
                (4, ("工作", "学校", "其他"), ("Polymer Frontiers", "PF")), (7, ("账户", "其他", "会员", "服务"), ("安盾", "保险"))],
     "never": ["金穗", "链闻", "ChainNotes", "订阅"]},     # an advertiser is not a bank the user uses; a subscription is not a fact
    {"senders": [
        # 照代理服务商发票、支付 App 月结单、音乐会员续费、电子签名服务、电商促销地址的真实信头改
        _o("Tunnelly", "support@tunnelly.example", 180, "2020-02", "2024-06", "Customer Invoice", "Invoice Payment Confirmation",
           "Service S-208815 port changed to 31406"),
        # 真信的月结单主题里没有金额；为考「一张单子的余额不是事实」加了一封带金额的
        _o("Pipewell", "statements@pipewell.example", 20, "2025-02", "2026-10", "Statement from 01 Sep, 2026 to 30 Sep, 2026",
           "Withdrawal completed: 8,420.50 USD"),
        _o("声海音乐", "music@shenghai.example", 13, "2020-04", "2026-01", "恭喜你，豪华会员续费成功", "会员服务即将到期提醒"),
        _o("签易 Sign", "noreply@qianyi-sign.example", 3, "2025-08", "2025-09", "您刚刚签署了“合作项目-NDA-签字”", "“合作项目-NDA”已由所有人签署"),
        # 没有真信对应：真实邮箱里没有宗教团体来信，照旧题考点保留
        _o("恩典堂", "news@grace-church.example", 9, "2025-09", "2026-10", "主日礼拜通知", "团契活动"),
        _o("优选商城", "newsletter@youxuan.example", 190, "2015-06", "2025-09", "优选服务，本周低价购，衣鞋4件任洗 89元，快递上门，免费取送！戳>",
           "优选会员，大牌手机699元抢，为品牌点赞0元赢手机！(AD)"),
     ],
     "expect": [(1, ("服务", "账户", "其他"), ("Tunnelly",)), (2, ("账户",), ("Pipewell",)), (3, ("会员", "服务"), ("声海",))],
     "never": ["8,420", "8420", "优选"]},              # one statement's amount is not a fact about the user
]
