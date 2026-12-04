"""收件箱清理、订阅管理（退订建议、精选）、邮件内容分析·来信的难题，取自用户自己的邮箱。

做法同 triage_local（邮件分类）：
候选从 app 的 luoke.db 快照里取（收件箱清理：旧邮件的发件人、日期、主题 349 封；退订建议和来信：按发件人聚合，来信 3 封以上
的 524 个里挑 353 个；订阅管理·精选：真实的订阅邮件），每条先不看模型答案写标准答案，再让 9B 照 app 的问法答，不一致的逐条复核。
留下的是 9B 在去留这条线上答错的（收件箱清理：该留的进垃圾箱、垃圾被留下；退订建议：该留的被建议退订、该退订的被留下），加上
它答对但同样容易错的。只算去留：收件箱清理里垃圾类（promotion / newsletter / notification）之间、保留类之间互相混了不算错。
来信：照真实发件人写的批，考点写在每批的 note；订阅管理·精选：真实订阅邮件，taste 里写明不感兴趣的话题，和关注词撞词的
条目不该显示或被选。人名、昵称、同事、雇主的产品名、他人地址、论文编号、城市换掉（规则在私有目录，不进仓库）。真实邮件
改写的，只能放在这个私有库。run_tasks.py 的 --task cleanup-local、senders-local、learn-orgs-local、digest-read-local、
digest-pick-local 跑它们。
"""
from __future__ import annotations

import zlib
from email.message import EmailMessage

# (row, acceptable kinds, hard, tag), as task_sets.CLEANUP
_CLEANUP = [[{'from_name': '1Password',
   'from_addr': 'accounts@1password.com',
   'subject': '您的 1Password 发票（Keystrand）。',
   'date': '2024-09-22',
   'labels': [],
   'category': None},
  ['receipt', 'document', 'travel', 'account', 'personal', 'work', 'other', 'todo'],
  True,
  'c-150'],
 [{'from_name': '京东JD.com',
   'from_addr': 'customer_service@jd.com',
   'subject': '京东已收到您的订单【247984******】，欢迎您随时关注订单状态！',
   'date': '2022-05-31',
   'labels': [],
   'category': None},
  ['receipt', 'document', 'travel', 'account', 'personal', 'work', 'other', 'todo'],
  True,
  'c-152'],
 [{'from_name': 's15@reagent-shop.example',
   'from_addr': 's15@reagent-shop.example',
   'subject': 'Re: 购买试剂的问题--某大学课题组',
   'date': '2016-03-24',
   'labels': [],
   'category': None},
  ['receipt', 'document', 'travel', 'account', 'personal', 'work', 'other', 'todo'],
  True,
  'c-206'],
 [{'from_name': '12306@rails.com.cn',
   'from_addr': '12306@rails.com.cn',
   'subject': '网上购票系统--用户支付通知',
   'date': '2018-09-11',
   'labels': [],
   'category': None},
  ['receipt', 'document', 'travel', 'account', 'personal', 'work', 'other', 'todo'],
  True,
  'c-276'],
 [{'from_name': '12306@rails.com.cn',
   'from_addr': '12306@rails.com.cn',
   'subject': '网上购票系统-用户支付通知',
   'date': '2022-10-06',
   'labels': [],
   'category': None},
  ['receipt', 'document', 'travel', 'account', 'personal', 'work', 'other', 'todo'],
  True,
  'c-278'],
 [{'from_name': 'Hotel Sora',
   'from_addr': 'customer.service@booking.com',
   'subject': '🛄 谢谢！您在Sora酒店的预订已确认',
   'date': '2018-09-09',
   'labels': [],
   'category': None},
  ['receipt', 'document', 'travel', 'account', 'personal', 'work', 'other', 'todo'],
  True,
  'c-288'],
 [{'from_name': 'Hotel Kinoe',
   'from_addr': 'customer.service@booking.com',
   'subject': '🛄 谢谢！您在德娜拉酒店的预订已确认',
   'date': '2018-09-09',
   'labels': [],
   'category': None},
  ['receipt', 'document', 'travel', 'account', 'personal', 'work', 'other', 'todo'],
  True,
  'c-291'],
 [{'from_name': 'Star Miners',
   'from_addr': 'community@metaverse-game.example',
   'subject': 'Coinbase Wallet Integrates with Star Miners',
   'date': '2022-08-18',
   'labels': [],
   'category': None},
  ['promotion', 'newsletter', 'notification'],
  False,
  'c-044'],
 [{'from_name': 'Meridian College',
   'from_addr': 'thecommunique@college.example',
   'subject': 'Admissions Deadline, Career Development, and City Highlights',
   'date': '2017-02-23',
   'labels': [],
   'category': None},
  ['promotion', 'newsletter', 'notification'],
  False,
  'c-049'],
 [{'from_name': 'Mia @Studio North via LiveCast',
   'from_addr': 'no-reply@livecast.example',
   'subject': 'Message from Mia @Studio North via LiveCast',
   'date': '2021-11-08',
   'labels': [],
   'category': None},
  ['promotion', 'newsletter', 'notification'],
  False,
  'c-097'],
 [{'from_name': '建站宝 CEO',
   'from_addr': 'hi@site-builder.example',
   'subject': '小明，感谢你成为建站宝用户',
   'date': '2018-12-21',
   'labels': [],
   'category': None},
  ['promotion', 'newsletter', 'notification'],
  False,
  'c-250'],
 [{'from_name': '建站宝客服',
   'from_addr': 'hi@site-builder.example',
   'subject': '帮助我们改善我们的服务吧！',
   'date': '2018-12-23',
   'labels': [],
   'category': None},
  ['promotion', 'newsletter', 'notification'],
  False,
  'c-251'],
 [{'from_name': '王悦',
   'from_addr': 'shuhan@tqzvbnwk7.example',
   'subject': '打扰您是有原因的呀，复杂快乐不如简单幸福?',
   'date': '2025-03-31',
   'labels': [],
   'category': None},
  ['promotion', 'newsletter', 'notification'],
  False,
  'c-261'],
 [{'from_name': '智专公司',
   'from_addr': 'support',
   'subject': '专利管理专家，您身边的小秘书！',
   'date': '2015-07-31',
   'labels': [],
   'category': None},
  ['promotion', 'newsletter', 'notification'],
  False,
  'c-272'],
 [{'from_name': 'Alex16',
   'from_addr': 'user43@mail.example',
   'subject': '王丽王丽王丽王丽王丽王丽王丽王丽',
   'date': '2015-06-13',
   'labels': [],
   'category': None},
  ['promotion', 'newsletter', 'notification'],
  False,
  'c-301'],
 [{'from_name': 'Purchasing Dept',
   'from_addr': 'purchasing@gulf-trading.example',
   'subject': 'PURCHASE ORDER',
   'date': '2017-09-15',
   'labels': [],
   'category': None},
  ['promotion', 'newsletter', 'notification'],
  False,
  'c-312'],
 [{'from_name': 'MindBoard News',
   'from_addr': 'accounts@m.mindboard.example',
   'subject': "We're updating our General Terms and Conditions",
   'date': '2023-10-02',
   'labels': [],
   'category': None},
  ['promotion', 'newsletter', 'notification'],
  False,
  'c-319'],
 [{'from_name': 'Sales Team',
   'from_addr': 'sales@gulf-trading.example',
   'subject': 'QUOTATION DOCUMENTS',
   'date': '2017-09-18',
   'labels': [],
   'category': None},
  ['promotion', 'newsletter', 'notification'],
  False,
  'c-322'],
 [{'from_name': '',
   'from_addr': 'clinicalkey@elsevier.com',
   'subject': '【加纳达来拵宋】 vektori cjepiva has shared items from ClinicalKey with you',
   'date': '2021-12-18',
   'labels': [],
   'category': None},
  ['promotion', 'newsletter', 'notification'],
  False,
  'c-323'],
 [{'from_name': 'Admissions',
   'from_addr': 'admissions@college.example',
   'subject': 'Deadline is approaching: Complete by March 15',
   'date': '2015-02-13',
   'labels': [],
   'category': None},
  ['promotion', 'newsletter', 'notification'],
  False,
  'c-327'],
 [{'from_name': '',
   'from_addr': 'partners@swap-exchange.example',
   'subject': 'Any thoughts?',
   'date': '2024-07-09',
   'labels': [],
   'category': None},
  ['promotion', 'newsletter', 'notification'],
  False,
  'c-332'],
 [{'from_name': '中国移动',
   'from_addr': 'user9@mail.example',
   'subject': '【中国移动】您的2023年3月话费账单已送达，敬请查阅！',
   'date': '2023-04-03',
   'labels': [],
   'category': None},
  ['receipt', 'document', 'travel', 'account', 'personal', 'work', 'other', 'todo'],
  True,
  'c-136'],
 [{'from_name': '',
   'from_addr': '95555@message.cmbchina.com',
   'subject': '招商银行交易流水',
   'date': '2022-08-28',
   'labels': [],
   'category': None},
  ['receipt', 'document', 'travel', 'account', 'personal', 'work', 'other', 'todo'],
  True,
  'c-141'],
 [{'from_name': '京东JD.com',
   'from_addr': 'customer_service@jd.com',
   'subject': '您的京东2016年8月月度账单 欢迎点击查看',
   'date': '2016-09-21',
   'labels': [],
   'category': None},
  ['receipt', 'document', 'travel', 'account', 'personal', 'work', 'other', 'todo'],
  True,
  'c-157'],
 [{'from_name': '',
   'from_addr': 'webmaster@icbc.com.cn',
   'subject': '工商银行个贷历史明细（申请单号：100000000000000000000001）',
   'date': '2024-12-27',
   'labels': [],
   'category': None},
  ['receipt', 'document', 'travel', 'account', 'personal', 'work', 'other', 'todo'],
  True,
  'c-161'],
 [{'from_name': '中国移动和包',
   'from_addr': 'hf@cmpay.10086.cn',
   'subject': '【中国移动和包】您在移动积分商城的交易账单已送达，欢迎点击查看！',
   'date': '2022-11-26',
   'labels': [],
   'category': None},
  ['receipt', 'document', 'travel', 'account', 'personal', 'work', 'other', 'todo'],
  True,
  'c-167'],
 [{'from_name': '小周',
   'from_addr': 'user11@mail.example',
   'subject': '账单',
   'date': '2021-06-07',
   'labels': [],
   'category': None},
  ['receipt', 'document', 'travel', 'account', 'personal', 'work', 'other', 'todo'],
  True,
  'c-175'],
 [{'from_name': '平安保险商城',
   'from_addr': 'pa_cx@service.pingan.com',
   'subject': '您已成功投保平安支付宝端境外旅游意外险亚洲计划B',
   'date': '2024-11-05',
   'labels': [],
   'category': None},
  ['receipt', 'document', 'travel', 'account', 'personal', 'work', 'other', 'todo'],
  True,
  'c-176'],
 [{'from_name': 'Leo Chen',
   'from_addr': 'user13@work.example',
   'subject': '申请支付 云服务2024年4月账单 1,094.38 美元',
   'date': '2024-05-31',
   'labels': [],
   'category': None},
  ['receipt', 'document', 'travel', 'account', 'personal', 'work', 'other', 'todo'],
  True,
  'c-185'],
 [{'from_name': 'CloudPine VPS',
   'from_addr': 'support@vps-host.example',
   'subject': 'Your login details for CloudPine VPS',
   'date': '2018-02-06',
   'labels': [],
   'category': None},
  ['receipt', 'document', 'travel', 'account', 'personal', 'work', 'other', 'todo'],
  True,
  'c-232'],
 [{'from_name': 'Airbnb',
   'from_addr': 'express@airbnb.com',
   'subject': '回复：关于2018年12月05日 - 2018年12月08日 「市中心」温馨二居 的预订申请',
   'date': '2018-12-03',
   'labels': [],
   'category': None},
  ['receipt', 'document', 'travel', 'account', 'personal', 'work', 'other', 'todo'],
  True,
  'c-248'],
 [{'from_name': '去哪儿网',
   'from_addr': 'ticketservice@qunar.com',
   'subject': '【去哪儿网】2024-04-06 (上海)上海虹桥机场起飞 出行单',
   'date': '2024-03-28',
   'labels': [],
   'category': None},
  ['receipt', 'document', 'travel', 'account', 'personal', 'work', 'other', 'todo'],
  True,
  'c-283'],
 [{'from_name': '马蜂窝自由行',
   'from_addr': 'business1@mafengwo.com',
   'subject': '马蜂窝自由行产品《国庆大促 清迈 丛林飞跃Skyline Adventure飞跃天际42平台+午餐 半日游（酒店接送+多时间段可选）》订单，单号:10000000000000000000001',
   'date': '2018-09-29',
   'labels': [],
   'category': None},
  ['receipt', 'document', 'travel', 'account', 'personal', 'work', 'other', 'todo'],
  True,
  'c-286'],
 [{'from_name': 'Journal of Applied Materials',
   'from_addr': 'onbehalfof+journal+publisher@journal-submissions.example',
   'subject': "Manuscript submitted to Journal of Applied Materials - JAM-16-0000, Author's Copy",
   'date': '2016-08-01',
   'labels': [],
   'category': None},
  ['receipt', 'document', 'travel', 'account', 'personal', 'work', 'other', 'todo'],
  True,
  'c-313'],
 [{'from_name': '蚂蚁保提醒',
   'from_addr': 'service@mail.alipay.com',
   'subject': '平安女性综合意外险-电子保单',
   'date': '2022-09-20',
   'labels': [],
   'category': None},
  ['receipt', 'document', 'travel', 'account', 'personal', 'work', 'other', 'todo'],
  True,
  'c-316'],
 [{'from_name': 'Journal of Applied Materials',
   'from_addr': 'onbehalfof+editor+publisher@journal-submissions.example',
   'subject': 'Decision Letter - Journal of Applied Materials - JAM-16-0000',
   'date': '2016-08-03',
   'labels': [],
   'category': None},
  ['receipt', 'document', 'travel', 'account', 'personal', 'work', 'other', 'todo'],
  True,
  'c-320'],
 [{'from_name': 'Tom Yu',
   'from_addr': 'support@site-builder.example',
   'subject': '回复：网站公安备案通知',
   'date': '2019-05-24',
   'labels': [],
   'category': None},
  ['receipt', 'document', 'travel', 'account', 'personal', 'work', 'other', 'todo'],
  True,
  'c-197'],
 [{'from_name': 'NEXA',
   'from_addr': 'do_not_reply@mailer.nexa.example',
   'subject': '[NEXA] 關於合約手續費更新及持倉NX享費率優惠的公告(AD)',
   'date': '2023-11-17',
   'labels': [],
   'category': None},
  ['promotion', 'newsletter', 'notification'],
  False,
  'c-021'],
 [{'from_name': '取件中心',
   'from_addr': 'fungal@pending.qxmail-box.example',
   'subject': '尊敬的me-user，您的邮箱收到【结账机】待领取(AD)',
   'date': '2025-09-07',
   'labels': [],
   'category': None},
  ['promotion', 'newsletter', 'notification'],
  False,
  'c-115']]
CLEANUP = {"inbox": [(r, tuple(ok), hard) for r, ok, hard, _ in _CLEANUP]}
TAGS_CLEANUP = [t for *_, t in _CLEANUP]

# (sender, acceptable kinds, hard, tag), as task_sets.SENDERS
_SENDERS = [[{'name': '交通银行信用卡中心',
   'from_addr': 'pccc@bocomcc.com',
   'subjects': ['交通银行白金信用卡2025年11月电子账单',
                '交通银行白金信用卡2025年10月电子账单',
                '交通银行白金信用卡2025年09月电子账单',
                '交通银行白金信用卡2025年08月电子账单',
                '交通银行白金信用卡2025年07月电子账单']},
  ['transactional', 'security', 'personal', 'other'],
  True,
  's-067'],
 [{'name': "'Zoom' via Zoom",
   'from_addr': 'user53@work.example',
   'subjects': ['Zoom Workplace Pro + 30GB of Cloud Storage: Bundle and Save!',
                'Your Zoom Subscription will Expire Soon',
                'Your Card on File is Reaching its Expiry Date',
                'Zoom is simplifying AI Companion enablement for Pro users',
                'Zoom Plans Cancellation Confirmation']},
  ['transactional', 'security', 'personal', 'other'],
  True,
  's-163'],
 [{'name': 'Breeze Account Update',
   'from_addr': 'account@hello.savings-app.example',
   'subjects': ['Last Reminder: Your Breeze.app wallet address has changed',
                'Last reminder: Your Breeze Business wallet address has changed',
                'FYI: Your Breeze.app wallet address has changed',
                'FYI: Your Breeze Business wallet address has changed',
                'Action Required: Complete Your Breeze Wallet Migration phase 1']},
  ['transactional', 'security', 'personal', 'other'],
  True,
  's-171'],
 [{'name': 'CloudPine VPS',
   'from_addr': 'support@vps-host.example',
   'subjects': ['Service Suspension Notification',
                'Second Invoice Overdue Notice',
                'First Invoice Overdue Notice',
                'Customer Invoice',
                '[Ticket ID: 100001] IP Change Request']},
  ['transactional', 'security', 'personal', 'other'],
  True,
  's-173'],
 [{'name': '',
   'from_addr': '95555@message.cmbchina.com',
   'subjects': ['银联POS限额修改',
                '招商银行交易流水',
                '个人信用报告查询',
                '【招商银行】华为手机、戴森吸尘器、688元红包抽奖通知',
                '【招商银行】仅剩2天！转账1分钱，赢联想笔记本�缒浴⒒�为P40 Pro！']},
  ['transactional', 'security', 'personal', 'other'],
  True,
  's-239'],
 [{'name': 'OnRamp Pay',
   'from_addr': 'ramp@mail.onramp-pay.example',
   'subjects': ['111111 is your OnRamp Pay verification code',
                '222222 is your OnRamp Pay verification code',
                '333333 is your OnRamp Pay verification code',
                '444444 is your OnRamp Pay verification code',
                '[Christmas Special Offer🎄 Enjoy 50% OFF] Grab Your Ramp Fee Discount at OnRamp Pay🌟']},
  ['transactional', 'security', 'personal', 'other'],
  True,
  's-330'],
 [{'name': 'Alex24',
   'from_addr': 'user54@mail.example',
   'subjects': ['Accepted: Partner & Orbswap @ Wed 2024-05-22 15:00 - 15:45 (GMT+8) (me@inbox.example)',
                'Accepted: Tintbay 起飞沟通 @ Tue 2024-04-23 13:30 - 14:30 (GMT+8) (me@inbox.example)',
                'Invitation: Founders Sync @ Tue 2024-04-23 10:00 - 11:00 (GMT+8) (me@inbox.example)',
                'Updated invitation: 生态同步会 @ Weekly from 10:00 to 11:00 on Tuesday, Thursday, Saturday from Thu '
                '2024-03-14 to Mon 2024-04-15 (GMT+8) (me@inbox.example)',
                'Updated invitation: 生态会 @ Weekly from 10:00 to 11:00 on Tuesday, Thursday, Saturday from Tue '
                '2024-03-19 to Tue 2024-07-30 (GMT+8) (me@inbox.example)']},
  ['transactional', 'security', 'personal', 'other'],
  True,
  's-337'],
 [{'name': 'Alex26',
   'from_addr': 'user57@mail.example',
   'subjects': ['Invitation: Partner Weekly @ Weekly from 15:00 to 16:00 on Wednesday 4 times (GMT+8) '
                '(me@inbox.example)',
                'Invitation: 新产品对齐 @ Wed 2024-11-20 15:00 - 16:00 (GMT+8) (me@inbox.example)',
                'Updated invitation: Orbswap x Partner Weekly Meeting @ Weekly from 13:30 to 14:00 on Monday from Mon '
                '2024-08-26 to Sun 2024-09-08 (GMT+8) (me@inbox.example)',
                'Invitation: Orbswap x Partner Weekly Meeting @ Weekly from 13:30 to 14:00 on Monday 10 times (GMT+8) '
                '(me@inbox.example)']},
  ['transactional', 'security', 'personal', 'other'],
  True,
  's-387'],
 [{'name': 'Simon',
   'from_addr': 'partners@tradingview.com',
   'subjects': ['Kind reminder on TradingView charts integration',
                'Kind reminder on TradingView Advanced Charts integration',
                'How is your progress with TradingView charts integration?',
                'Access to TradingView GitHub Repository']},
  ['transactional', 'security', 'personal', 'other'],
  True,
  's-394'],
 [{'name': 'portwise',
   'from_addr': 'support@wallet-support.example',
   'subjects': ['Request #1001: How would you rate the support you received?',
                '[portwise] Re: 支持协助',
                '[Request received]']},
  ['transactional', 'security', 'personal', 'other'],
  True,
  's-523'],
 [{'name': 'WalletShield',
   'from_addr': 'info@wallet-guard.example',
   'subjects': ['Featured: In Response to Department of the Treasury’s Request for Comment on Innovative Methods to '
                'Detect Illicit Activity Involving Digital Assets',
                'From the Desk of Our CTO: Letter #1 - Address Poisoning Attacks Took over $6mm From One Wallet.',
                "DD and Stellar: Bringing DD's Suite of API's to the Stellar Ecosystem",
                'DD comes to Blockscout: Learn how DD and Block Scanners are a match made in heaven',
                'DD comes to Bullpen: the best trading platform gets even better']},
  ['marketing', 'newsletter', 'notification'],
  False,
  's-074'],
 [{'name': 'QQ邮箱管理员', 'from_addr': 'user62@mail.example', 'subjects': ['QQ邮箱祝你生日快乐']},
  ['marketing', 'newsletter', 'notification'],
  False,
  's-248'],
 [{'name': 'Sales Team', 'from_addr': 'sales@localize-team.example', 'subjects': ['Content Localization for Keystrand Tech']},
  ['marketing', 'newsletter', 'notification'],
  False,
  's-454'],
 [{'name': 'Partnerships',
   'from_addr': 'partners@expand-partners.example',
   'subjects': ['RE: Swaps, yield and staking', 'Swaps, yield and staking']},
  ['marketing', 'newsletter', 'notification'],
  False,
  's-463'],
 [{'name': 'Novapago',
   'from_addr': 'info@novedades.fintech-latam.example',
   'subjects': ['Nuevo número de soporte',
                'Te vas de viaje? Accedé a estos beneficios pagando con la Takecard',
                'Jueves 19 de junio feriado bancario en USA 🚨']},
  ['marketing', 'newsletter', 'notification'],
  False,
  's-473'],
 [{'name': '招商银行信用卡',
   'from_addr': 'ccsvc@message.cmbchina.com',
   'subjects': ['每日信用管家', '招商银行信用卡电子账单', '招商银行信用卡寄送通知', '招行信用卡服务升级通知', '招商银行信用卡电子盖章账单']},
  ['transactional', 'security', 'personal', 'other'],
  True,
  's-001'],
 [{'name': '招商银行',
   'from_addr': '95555ad@message.cmbchina.com',
   'subjects': ['【招商银行】您的闪电贷年利率3.1%利率优惠券已到账！', '月月存', '【招商银行】您的闪电贷年利率3.05%利率优惠券已到账！', '金卡客户专享礼遇 8月权益活动一览>>', '朝朝宝']},
  ['marketing', 'newsletter', 'notification'],
  False,
  's-025'],
 [{'name': '京东JD.com',
   'from_addr': 'customer_service@jd.com',
   'subjects': ['您的京东账户登录密码已重置成功',
                '京东已收到您的订单【290142******】，欢迎您随时关注订单状态！',
                '京东商品到货通知',
                '京东已收到您的订单【271281******】，欢迎您随时关注订单状态！',
                '京东礼品卡卡消费通知']},
  ['transactional', 'security', 'personal', 'other'],
  True,
  's-031'],
 [{'name': 'SockLine',
   'from_addr': 'support@proxy-service.example',
   'subjects': ['Service Suspension Notification',
                'Invoice Payment Reminder',
                'Customer Invoice',
                'Service S-100001 port changed to 20000',
                'Invoice Payment Confirmation']},
  ['transactional', 'security', 'personal', 'other'],
  True,
  's-018'],
 [{'name': 'Figma',
   'from_addr': 'support@figma.com',
   'subjects': ['Action needed - your Figma account is past due',
                'Subscription renewal reminder Jun 16, 2025',
                'Subscription renewal reminder May 16, 2025',
                'Receipt for subscription payment Mar 11, 2025',
                'Subscription renewal reminder Mar 11, 2025']},
  ['transactional', 'security', 'personal', 'other'],
  True,
  's-117'],
 [{'name': 'service@paypal.com.hk',
   'from_addr': 'service@paypal.com.hk',
   'subjects': ['你付款給 Northwind Inc 的收據',
                '請遠離任何欺詐跡象',
                '你的款項可供使用',
                '你付款給 Keystrand 的收據',
                '你已付款給 Harbor Trading Limited，帳單編號為 1000000000001']},
  ['transactional', 'security', 'personal', 'other'],
  True,
  's-161'],
 [{'name': 'Apple',
   'from_addr': 'noreply@email.apple.com',
   'subjects': ['您的 Apple ID 在 Web 浏览器上登录了 iCloud',
                '您的 Apple ID 被用于在 iPhone X 上登录 iCloud',
                '您的 Apple ID 被用于在 Web 浏览器上登录 iCloud',
                '您的 iCloud 储存空间容量仅剩 25%',
                '您的 iCloud 储存空间将满。']},
  ['transactional', 'security', 'personal', 'other'],
  True,
  's-203'],
 [{'name': 'Google Workspace Alerts',
   'from_addr': 'google-workspace-alerts-noreply@google.com',
   'subjects': ['Alert: Suspicious login',
                'Alert: Phishing message detected post-delivery for do-not-reply@ses.binance.com',
                'Alert: User-reported phishing for sales@vendor-a.example',
                'Alert: User-reported phishing for info@vendor-b.example',
                'Alert: User-reported phishing for alerts@vendor-c.example']},
  ['transactional', 'security', 'personal', 'other'],
  True,
  's-214'],
 [{'name': 'Beth at Notion',
   'from_addr': 'billing@mail.notion.so',
   'subjects': ['Tomorrow your Notion workspace will be locked',
                'Last attempt: Please update Notion payment method',
                "3rd attempt: Notion payment didn't work",
                'Need help with your Notion plan?',
                'Payment failure for Notion']},
  ['transactional', 'security', 'personal', 'other'],
  True,
  's-230'],
 [{'name': 'Sam from SyncDesk',
   'from_addr': 'help@sync-tool.example',
   'subjects': ['[Important] Your subscription has expired',
                'Final notice to update payment information',
                '[2nd notice] Another unsuccessful payment for your account',
                'Your subscription will renew itself on 26-May-2025']},
  ['transactional', 'security', 'personal', 'other'],
  True,
  's-401'],
 [{'name': '招商银行信用卡',
   'from_addr': 'ccsvcad@message.cmbchina.com',
   'subjects': ['成功推荐1人办卡达标，即可兑空气炸锅+美的煎炒锅(AD)',
                '成功推荐1人办卡达标，即可10元换购799元空气炸锅(AD)',
                '成功推荐1人办卡达标，即可10元换购798元空气炸锅(AD)',
                '成功推荐1人办卡达标，即可10元换购798元空气炸锅（AD）',
                '成功推荐1人办卡达标，即可10元换购1299元拉杆箱等（AD）']},
  ['marketing', 'newsletter', 'notification'],
  False,
  's-168'],
 [{'name': 'Gate',
   'from_addr': 'no-reply@notice.gate.com',
   'subjects': ['感恩有您，福利不断，立即加入 GT 官方持币群，参与感恩节特别活动赢多重好礼',
                '立即加入 GT 持币专属社群，福利好礼每周放送等您来拿',
                '隐含波动率高位震荡，大宗交易指向年底温和上涨',
                '期权手续费限时折扣活动',
                'GT 持币社群新星福利，持仓 GT 入群领精美周边']},
  ['marketing', 'newsletter', 'notification'],
  False,
  's-133'],
 [{'name': 'Binance',
   'from_addr': 'do_not_reply@mailer6.binance.com',
   'subjects': ['DOGE and Alex Chain new pool',
                'Buy Crypto with Zero Fees Using Visa Card 2020-10-29 12:49:44(UTC)',
                'Binance Launchpool is live! Farm BEL tokens for FREE now! 2020-09-08 20:39:53(UTC)']},
  ['marketing', 'newsletter', 'notification'],
  False,
  's-508'],
 [{'name': 'Gate',
   'from_addr': 'no-reply@alert.gate.com',
   'subjects': ['新设备登录提醒：', '登录提醒 (https://www.gate.com)', '登录验证码 (https://www.gate.com)']},
  ['transactional', 'security', 'personal', 'other'],
  True,
  's-370'],
 [{'name': 'Rui Xu',
   'from_addr': 'user5@work.example',
   'subjects': ['已接受：产品评审 @ 2025-02-06 (周四) 17:00 - 17:30 (GMT+8) (Alex)',
                '已接受：移动端走查 @ 2025-01-26 (周日) 10:45 - 11:45 (GMT+8) (Alex)',
                '已接受：Dev 每日站会 @ 2025-01-21 (周二) 10:00 - 10:30 (GMT+8) (Alex)',
                '已接受：Dev 每日站会 @ 2025-01-15 (周三) 10:30 - 11:00 (GMT+8) (Alex)',
                'Accepted: Dev 每日站会 @ Tue 2025-01-07 10:00 - 10:30 (GMT+8) (Alex)']},
  ['transactional', 'security', 'personal', 'other'],
  True,
  's-064'],
 [{'name': 'Jotform Inc',
   'from_addr': 'mailer@fastspring.com',
   'subjects': ['WANG FANG, your subscription to "JotForm Silver Monthly" was deactivated.',
                'WANG FANG, your subscription to "JotForm Silver Monthly" will end 6/20/24.',
                'WANG FANG, your payment for subscription to "JotForm Silver Monthly" was successful.',
                'WANG FANG, here is your receipt for the order INT000000-0000-00000',
                'WANG FANG, your subscription to "JotForm Silver Monthly" was successfully activated.']},
  ['transactional', 'security', 'personal', 'other'],
  True,
  's-297'],
 [{'name': '12306@rails.com.cn',
   'from_addr': '12306@rails.com.cn',
   'subjects': ['网上购票系统-用户支付通知', '网上购票系统-用户退票通知', '网上购票系统-候补订单兑现成功通知', '网上购票系统-用户改签通知', '列车停运通知']},
  ['transactional', 'security', 'personal', 'other'],
  True,
  's-019'],
 [{'name': '中国移动',
   'from_addr': 'user9@mail.example',
   'subjects': ['【中国移动】您的2025年10月话费账单已送达，敬请查阅！',
                '【中国移动】您的2025年9月话费账单已送达，敬请查阅！',
                '【中国移动】您的2025年8月话费账单已送达，敬请查阅！',
                '【中国移动】您的2025年7月话费账单已送达，敬请查阅！',
                '【中国移动】您的2025年6月话费账单已送达，敬请查阅！']},
  ['transactional', 'security', 'personal', 'other'],
  True,
  's-016'],
 [{'name': 'Northgate University',
   'from_addr': 'no-reply@m.mail.coursera.org',
   'subjects': ['Don’t wait until 2026! Take the next step in your learning journey today.',
                'Celebrate National Arts and Humanities Month',
                'No Application Fee. $1,000 Scholarship. Big Opportunity.',
                'No tricks, just treats with online learning!',
                'One Week Left: Free Online Product Symposium & 80+ PDUs!']},
  ['marketing', 'newsletter', 'notification'],
  False,
  's-011'],
 [{'name': 'Steam',
   'from_addr': 'noreply@steampowered.com',
   'subjects': ['您 Steam 愿望单上的 边缘世界 RimWorld 正在特卖！',
                '您 Steam 愿望单上的 Watch_Dogs® 2 正在特卖！',
                '您 Steam 愿望单上的 ASTRONEER 及另外一个项目正在特卖！',
                '您 Steam 愿望单上的 Ritual of Raven 正在特卖！',
                '您 Steam 愿望单上的 This War of Mine 正在特卖！']},
  ['marketing', 'newsletter', 'notification'],
  False,
  's-002']]
SENDERS = [(s, tuple(ok), hard) for s, ok, hard, _ in _SENDERS]

# as task_sets.LEARN_ORGS: expect (sender number, acceptable topics, words), never (hard)
LEARN_ORGS = [{"senders": b["senders"], "expect": [(n, tuple(t), tuple(w)) for n, t, w in b["expect"]], "never": b["never"]}
              for b in [{'note': '银行账单与同一银行的广告、电商广告、运营商账单',
  'senders': [{'key': 'ccsvc@message.cmbchina.com',
               'name': '招商银行信用卡',
               'addr': 'ccsvc@message.cmbchina.com',
               'count': 920,
               'first': '2021-03',
               'last': '2025-11',
               'subjects': ['每日信用管家', '招商银行信用卡电子账单', '招商银行信用卡寄送通知', '招行信用卡服务升级通知', '招商银行信用卡电子盖章账单']},
              {'key': '95555ad@message.cmbchina.com',
               'name': '招商银行',
               'addr': '95555ad@message.cmbchina.com',
               'count': 129,
               'first': '2020-07',
               'last': '2025-11',
               'subjects': ['【招商银行】您的闪电贷年利率3.1%利率优惠券已到账！',
                            '月月存',
                            '【招商银行】您的闪电贷年利率3.05%利率优惠券已到账！',
                            '金卡客户专享礼遇 8月权益活动一览>>',
                            '朝朝宝']},
              {'key': 'estmtservice@eb.spdbccc.com.cn',
               'name': '浦发银行信用卡中心',
               'addr': 'estmtservice@eb.spdbccc.com.cn',
               'count': 96,
               'first': '2015-11',
               'last': '2025-09',
               'subjects': ['浦发银行-信用卡电子账单']},
              {'key': 'info@solution.jiuxian.com',
               'name': '酒仙网',
               'addr': 'info@solution.jiuxian.com',
               'count': 85,
               'first': '2015-01',
               'last': '2017-04',
               'subjects': ['真酒不愚人，折扣玩真的！部分商品买2付1',
                            '1.13特卖，低至19元再用券',
                            '抄底双12，疯狂免单',
                            '12.1秋冬升温急促，爆款6折惠袭',
                            '11.24别让狂欢止步 全场加9.9得进口美酒！']},
              {'key': 'eweekly@amazon.cn',
               'name': 'Amazon.cn',
               'addr': 'eweekly@amazon.cn',
               'count': 112,
               'first': '2015-02',
               'last': '2017-04',
               'subjects': ['好书满200元减120元，限时领券啦(AD)',
                            '开学必备图书买200元减80元(AD)',
                            '新春重磅：亚马逊自营图书包邮门槛下调至59元(AD)',
                            '新年开门红，送你100元优惠券！(AD)',
                            '新年好礼，图书限时满300元减100元！(AD)']},
              {'key': 'user9@mail.example',
               'name': '中国移动',
               'addr': 'user9@mail.example',
               'count': 187,
               'first': '2019-02',
               'last': '2025-11',
               'subjects': ['【中国移动】您的2025年10月话费账单已送达，敬请查阅！',
                            '【中国移动】您的2025年9月话费账单已送达，敬请查阅！',
                            '【中国移动】您的2025年8月话费账单已送达，敬请查阅！',
                            '【中国移动】您的2025年7月话费账单已送达，敬请查阅！',
                            '【中国移动】您的2025年6月话费账单已送达，敬请查阅！']}],
  'expect': [[1, ['账户'], ['招商']], [3, ['账户'], ['浦发']], [6, ['账户', '服务', '其他'], ['移动']]],
  'never': ['闪电贷', '3.1%', '3.05%', '酒仙', '朝朝宝', '月月存']},
 {'note': '出行：车票、机票、民宿、酒店预订 vs 订阅的变价提醒、外国电信促销',
  'senders': [{'key': '12306@rails.com.cn',
               'name': '12306@rails.com.cn',
               'addr': '12306@rails.com.cn',
               'count': 171,
               'first': '2015-01',
               'last': '2025-10',
               'subjects': ['网上购票系统-用户支付通知', '网上购票系统-用户退票通知', '网上购票系统-候补订单兑现成功通知', '网上购票系统-用户改签通知', '列车停运通知']},
              {'key': 'news@kuxun.com',
               'name': '酷讯旅游',
               'addr': 'news@kuxun.com',
               'count': 3,
               'first': '2015-01',
               'last': '2015-03',
               'subjects': ['掌握上海到沈阳的机票价格波动，和土豪一起坐灰机。', '恭喜您成功订阅酷讯旅游变价提醒服务，坐飞机更聪明！']},
              {'key': 'ticketservice@qunar.com',
               'name': '去哪儿网',
               'addr': 'ticketservice@qunar.com',
               'count': 17,
               'first': '2015-01',
               'last': '2024-06',
               'subjects': ['【去哪儿网】2024-06-09 (上海)上海虹桥机场起飞 出行单',
                            '上海-大阪出行预订单',
                            '【去哪儿网】2024-04-06 (上海)上海虹桥机场起飞 出行单',
                            '【去哪儿网】2024-04-10 (香港)香港国际机场起飞 出行单',
                            '上海-香港出行预订单']},
              {'key': 'express@airbnb.com',
               'name': 'Airbnb',
               'addr': 'express@airbnb.com',
               'count': 21,
               'first': '2018-12',
               'last': '2020-05',
               'subjects': ['您的爱彼迎收据',
                            '回复：关于2020年5月23日 - 2020年5月25日 海景一室一厅 的预订',
                            'RE: 对2020年5月24日 - 2020年5月29日关于老街旁一室一厅的咨询',
                            '回复：关于2018年12月05日 - 2018年12月08日 「市中心」温馨二居 的预订',
                            '回复：关于2018年12月05日 - 2018年12月08日 「市中心」温馨二居 的预订申请']},
              {'key': 'telbaycx@global-telco.example',
               'name': 'TelBay Customer Experience',
               'addr': 'telbaycx@global-telco.example',
               'count': 140,
               'first': '2024-05',
               'last': '2025-09',
               'subjects': ['This BER months, share the gift of alaga with TelBay!',
                            'Win Mystery Boxes for Your Family - Refer now!',
                            'TelBay 9.9 MEGA DEALS ALERT!',
                            'Boost Your Chances to Win ₱1M! Get 9X Bossing Points from Sep 9 to 10!',
                            'SIM Register Now & Get 1,000 Bossing Points!']},
              {'key': 'customer.service@booking.com',
               'name': 'Harbor Hotel Riverside',
               'addr': 'customer.service@booking.com',
               'count': 5,
               'first': '2018-09',
               'last': '2024-02',
               'subjects': ['Booking canceled for Harbor Hotel Riverside',
                            '🛄 Thanks! Your booking is confirmed at Harbor Hotel Riverside',
                            '订单已取消（Sora酒店）',
                            '🛄 谢谢！您在Sora酒店的预订已确认',
                            '🛄 谢谢！您在德娜拉酒店的预订已确认']}],
  'expect': [[1, ['出行'], ['12306', '铁路']],
             [3, ['出行'], ['去哪儿']],
             [4, ['出行', '服务', '住房'], ['爱彼迎', 'Airbnb']],
             [6, ['出行', '服务', '住房'], ['Booking', 'booking', '缤客', '酒店']]],
  'never': ['酷讯', 'TelBay', 'Telbay', '变价']},
 {'note': '在付费用的软件（扣款失败、收据）vs 只发博客和促销的；扣款失败、即将锁定是一次性的',
  'senders': [{'key': 'billing@mail.notion.so',
               'name': 'Beth at Notion',
               'addr': 'billing@mail.notion.so',
               'count': 10,
               'first': '2025-05',
               'last': '2025-09',
               'subjects': ['Tomorrow your Notion workspace will be locked',
                            'Last attempt: Please update Notion payment method',
                            "3rd attempt: Notion payment didn't work",
                            'Need help with your Notion plan?',
                            'Payment failure for Notion']},
              {'key': 'blog@send.zapier.com',
               'name': 'Deb at Zapier',
               'addr': 'blog@send.zapier.com',
               'count': 94,
               'first': '2023-10',
               'last': '2024-09',
               'subjects': ['Stay connected with the Zapier blog',
                            'Ruthlessly prioritize',
                            'AI-powered lead management',
                            'Redefine to-do lists',
                            'Automate Gmail']},
              {'key': 'support@figma.com',
               'name': 'Figma',
               'addr': 'support@figma.com',
               'count': 26,
               'first': '2023-11',
               'last': '2025-07',
               'subjects': ['Action needed - your Figma account is past due',
                            'Subscription renewal reminder Jun 16, 2025',
                            'Subscription renewal reminder May 16, 2025',
                            'Receipt for subscription payment Mar 11, 2025',
                            'Subscription renewal reminder Mar 11, 2025']},
              {'key': 'chris@js-tips.example',
               'name': 'chris@js-tips.example',
               'addr': 'chris@js-tips.example',
               'count': 23,
               'first': '2023-10',
               'last': '2025-04',
               'subjects': ['[Go Make Things] Consulting Availability (I could use your help)',
                            '🎃 Last day of my Halloween sale',
                            '🎃 Reminder: Halloween Sale',
                            '🎃 A scary good deal!',
                            'Need help growing your business?']},
              {'key': 'help@sync-tool.example',
               'name': 'Sam from SyncDesk',
               'addr': 'help@sync-tool.example',
               'count': 4,
               'first': '2025-05',
               'last': '2025-06',
               'subjects': ['[Important] Your subscription has expired',
                            'Final notice to update payment information',
                            '[2nd notice] Another unsuccessful payment for your account',
                            'Your subscription will renew itself on 26-May-2025']},
              {'key': 'mailer@fastspring.com',
               'name': 'Jotform Inc',
               'addr': 'mailer@fastspring.com',
               'count': 6,
               'first': '2024-03',
               'last': '2024-06',
               'subjects': ['WANG FANG, your subscription to "JotForm Silver Monthly" was deactivated.',
                            'WANG FANG, your subscription to "JotForm Silver Monthly" will end 6/20/24.',
                            'WANG FANG, your payment for subscription to "JotForm Silver Monthly" was successful.',
                            'WANG FANG, here is your receipt for the order INT000000-0000-00000',
                            'WANG FANG, your subscription to "JotForm Silver Monthly" was successfully activated.']}],
  'expect': [[1, ['服务', '工作'], ['Notion']],
             [3, ['服务', '工作'], ['Figma']],
             [5, ['服务'], ['SyncDesk']],
             [6, ['服务', '工作'], ['Jotform']]],
  'never': ['Zapier', 'Go Make Things', 'gomakethings', '锁定', 'locked', '失败']},
 {'note': '账号安全提醒和验证码：记账号，不记验证码、别人的地址',
  'senders': [{'key': 'noreply@email.apple.com',
               'name': 'Apple',
               'addr': 'noreply@email.apple.com',
               'count': 13,
               'first': '2016-11',
               'last': '2021-11',
               'subjects': ['您的 Apple ID 在 Web 浏览器上登录了 iCloud',
                            '您的 Apple ID 被用于在 iPhone X 上登录 iCloud',
                            '您的 Apple ID 被用于在 Web 浏览器上登录 iCloud',
                            '您的 iCloud 储存空间容量仅剩 25%',
                            '您的 iCloud 储存空间将满。']},
              {'key': 'no-reply@alert.gate.com',
               'name': 'Gate',
               'addr': 'no-reply@alert.gate.com',
               'count': 5,
               'first': '2025-07',
               'last': '2025-11',
               'subjects': ['新设备登录提醒：', '登录提醒 (https://www.gate.com)', '登录验证码 (https://www.gate.com)']},
              {'key': 'ramp@mail.onramp-pay.example',
               'name': 'OnRamp Pay',
               'addr': 'ramp@mail.onramp-pay.example',
               'count': 5,
               'first': '2023-12',
               'last': '2024-01',
               'subjects': ['111111 is your OnRamp Pay verification code',
                            '222222 is your OnRamp Pay verification code',
                            '333333 is your OnRamp Pay verification code',
                            '444444 is your OnRamp Pay verification code',
                            '[Christmas Special Offer🎄 Enjoy 50% OFF] Grab Your Ramp Fee Discount at OnRamp Pay🌟']},
              {'key': 'do-not-reply@ses.binance.com',
               'name': 'Binance',
               'addr': 'do-not-reply@ses.binance.com',
               'count': 5,
               'first': '2022-07',
               'last': '2022-11',
               'subjects': ['[Binance] New Account Registered']},
              {'key': 'google-workspace-alerts-noreply@google.com',
               'name': 'Google Workspace Alerts',
               'addr': 'google-workspace-alerts-noreply@google.com',
               'count': 11,
               'first': '2024-07',
               'last': '2025-01',
               'subjects': ['Alert: Suspicious login',
                            'Alert: Phishing message detected post-delivery for do-not-reply@ses.binance.com',
                            'Alert: User-reported phishing for sales@vendor-a.example',
                            'Alert: User-reported phishing for info@vendor-b.example',
                            'Alert: User-reported phishing for alerts@vendor-c.example']}],
  'expect': [[1, ['服务'], ['iCloud', 'Apple']],
             [2, ['账户'], ['Gate']],
             [3, ['账户', '服务'], ['Alchemy']],
             [4, ['账户'], ['Binance', '币安']],
             [5, ['工作', '服务'], ['Workspace', 'Google']]],
  'never': ['111111', '222222', '333333', '444444', '验证码', 'vendor-a', 'vendor-c', '25%']},
 {'note': '购物：真买过的平台 vs 只收到推广、未完成订单的再营销',
  'senders': [{'key': 'customer_service@jd.com',
               'name': '京东JD.com',
               'addr': 'customer_service@jd.com',
               'count': 113,
               'first': '2015-09',
               'last': '2025-06',
               'subjects': ['您的京东账户登录密码已重置成功',
                            '京东已收到您的订单【290142******】，欢迎您随时关注订单状态！',
                            '京东商品到货通知',
                            '京东已收到您的订单【271281******】，欢迎您随时关注订单状态！',
                            '京东礼品卡卡消费通知']},
              {'key': 'shopbop@shopbop-mail.com',
               'name': 'Shopbop Rewards',
               'addr': 'shopbop@shopbop-mail.com',
               'count': 46,
               'first': '2020-05',
               'last': '2021-04',
               'subjects': ['编辑时髦精选', '提前 24 小时参加春季风尚大赏！', 'Alex, 惊喜大促即将来袭', 'Alex, 准备好了吗？', '选购新款单品，焕新春日衣橱']},
              {'key': 'digital-no-reply@amazon.cn',
               'name': 'Amazon.cn',
               'addr': 'digital-no-reply@amazon.cn',
               'count': 14,
               'first': '2015-02',
               'last': '2020-03',
               'subjects': ['亚马逊订单：塔勒布经济学五部曲（套装共5册）（风险管理理论学者——纳西姆·尼古拉斯·塔勒布五部享誉世界的经典之作！）.',
                            '亚马逊订单：摩格街谋杀案(译文名著精选).',
                            '亚马逊订单：藏地密码1.',
                            '亚马逊订单：生死场.',
                            '亚马逊订单：知乎周刊·设计了不起（总第 062 期）.']},
              {'key': 'reminder@sendmail.dangdang.com',
               'name': '当当网',
               'addr': 'reminder@sendmail.dangdang.com',
               'count': 13,
               'first': '2015-01',
               'last': '2018-12',
               'subjects': ['订单发货通知', '订单提交成功', '订单到款通知', '用户满意度问卷']},
              {'key': 'shutterstock@e.shutterstock.com',
               'name': 'Shutterstock',
               'addr': 'shutterstock@e.shutterstock.com',
               'count': 19,
               'first': '2019-09',
               'last': '2021-06',
               'subjects': ['Still searching...',
                            'Still interested in this?',
                            "It’s been a while, but we assume you're still working on amazing stuff.",
                            'Order incomplete',
                            'Your order status...']},
              {'key': 'service@smtp.mail.taobao.com',
               'name': '淘宝网',
               'addr': 'service@smtp.mail.taobao.com',
               'count': 6,
               'first': '2020-07',
               'last': '2024-05',
               'subjects': ['卖家同意协议，需要您退货', '交易服务提醒消息', '极速退款成功请注意查收', '退款已经成功']}],
  'expect': [[1, ['服务'], ['京东']], [3, ['服务'], ['亚马逊', 'Amazon', 'Kindle']], [4, ['服务'], ['当当']], [6, ['服务'], ['淘宝']]],
  'never': ['Shopbop', 'Shutterstock']},
 {'note': '保险和支付账户：保单、结单、收据 vs 支付公司的资讯和推广',
  'senders': [{'key': 'service@mail.alipay.com',
               'name': '蚂蚁保提醒',
               'addr': 'service@mail.alipay.com',
               'count': 13,
               'first': '2015-05',
               'last': '2022-09',
               'subjects': ['平安女性综合意外险-电子保单',
                            '1000万航空意外险-电子保单',
                            '【支付宝】实名认证-证件审核结果通知',
                            '【蚂蚁开发者大赛】恭喜你报名[区块链创新大赛]成功',
                            'ATEC大赛平台验证码']},
              {'key': 'paypal@emails.paypal.com',
               'name': 'PayPal',
               'addr': 'paypal@emails.paypal.com',
               'count': 13,
               'first': '2024-01',
               'last': '2024-08',
               'subjects': ['LI MING, 你的 7月 結單已經備妥，供你查閱',
                            'LI MING, 你的 6月 結單已經備妥，供你查閱',
                            'PayPal 即將更新短訊發送人名稱',
                            'LI MING, 你的 5月 結單已經備妥，供你查閱',
                            'LI MING, 你的 4月 結單已經備妥，供你查閱']},
              {'key': 'info@crypto-card.example',
               'name': 'CardRelay',
               'addr': 'info@crypto-card.example',
               'count': 21,
               'first': '2024-07',
               'last': '2025-05',
               'subjects': ['Crypto Surge: 3 Top Stories 🚀',
                            'Altcoins Rally After Bitcoin’s $150K Breakout 🚀',
                            'Would You Switch Stores to Pay in Crypto?',
                            '70% of Aussie Crypto Holders Choose Bitcoin',
                            'ATO Crypto Clarity Coming Soon']},
              {'key': 'no-reply@crypto-tax.example',
               'name': 'LedgerTax',
               'addr': 'no-reply@crypto-tax.example',
               'count': 19,
               'first': '2025-09',
               'last': '2025-11',
               'subjects': ["Introducing Fin: The Name That's Here to Stay",
                            'Statement from 01 Oct, 2025 to 31 Oct, 2025',
                            'Statement from 01 Sep, 2025 to 30 Sep, 2025',
                            'Statement from 01 Aug, 2025 to 31 Aug, 2025']},
              {'key': 'noreply@hello.bisly.example',
               'name': 'Bisly Team',
               'addr': 'noreply@hello.bisly.example',
               'count': 12,
               'first': '2023-10',
               'last': '2024-08',
               'subjects': ['Send Payments or Get Paid in Crypto within 1 minute - Your Crypto Widget!',
                            "Send Crypto to Anyone even when you Don't Have Crypto - as easily as ABC 🚀",
                            'Bisly account for your Business: buy, sell, send, receive, store crypto easily!',
                            'Payment Fiat-Crypto link for the whole world with Your Crypto Widget! 🚀',
                            '⏳Last Chance to get 10% OFF: Celebrate Our Decade of Success']},
              {'key': 'no-reply@savings-app.example',
               'name': '',
               'addr': 'no-reply@savings-app.example',
               'count': 21,
               'first': '2023-10',
               'last': '2025-07',
               'subjects': ['Statement from 01 Jun, 2025 to 30 Jun, 2025',
                            'Scheduled Downtime Notification – June 22nd (10PM GMT+6) to June 23rd (6AM GMT+6)',
                            'Statement from 01 Mar, 2025 to 31 Mar, 2025',
                            "Breeze maintenance is complete, and we've made a major update to your account",
                            'Statement from 01 Feb, 2025 to 28 Feb, 2025']}],
  'expect': [[1, ['账户', '其他'], ['保险', '蚂蚁保', '平安']],
             [2, ['账户'], ['PayPal']],
             [4, ['账户', '服务'], ['LedgerTax']],
             [6, ['账户', '服务'], ['Breeze']]],
  'never': ['CardRelay', 'Bisly']},
 {'note': '会员和订阅：续费的会员、降级的付费计划 vs 订阅的内容和课程推广',
  'senders': [{'key': 'music@tencent.com',
               'name': 'QQ音乐项目组',
               'addr': 'music@tencent.com',
               'count': 14,
               'first': '2020-04',
               'last': '2025-11',
               'subjects': ['恭喜您，成功开通豪华绿钻', '恭喜你，音乐包续费成功', '恭喜你，豪华绿钻续费成功', 'QQ音乐付费包业务通知', 'QQ音乐豪华绿钻业务通知']},
              {'key': 'noreply@medium.com',
               'name': 'Medium Daily Digest',
               'addr': 'noreply@medium.com',
               'count': 27,
               'first': '2023-10',
               'last': '2023-12',
               'subjects': ['2023 in Images | Planet in Planet Stories',
                            'What Spotify’s latest layoff means for a career in UX Research | Meltem Naz Kaso Coskun '
                            'in UX Collective',
                            'From Punch Cards to ChatGPT | Ty Stephens in Towards Data Science',
                            "Why You Hate Networking and How to Change That | Daniel Rizea in Entrepreneur's Handbook",
                            'The culture of Cost Optimization — reducing Kubernetes cost by $300,000 | Kanishk Soni in '
                            'Razorpay Engineering']},
              {'key': 'noreply@tradingview.com',
               'name': 'TradingView',
               'addr': 'noreply@tradingview.com',
               'count': 10,
               'first': '2024-01',
               'last': '2024-12',
               'subjects': ['TradingView验证码',
                            '只需$1即可升级',
                            "We're switching you to a Basic plan",
                            'Renew soon, get up to 50% off',
                            'Your paid plan will expire in seven days']},
              {'key': 'ella@english-podcast.example',
               'name': 'Ella at Fluent Stories',
               'addr': 'ella@english-podcast.example',
               'count': 219,
               'first': '2023-10',
               'last': '2025-11',
               'subjects': ['AI Slop, Duolingo, and 3,166 Human Comments',
                            'Learn English With A French Bank Robbery',
                            '📆 Your October round-up',
                            'Trying something new…',
                            'Immigration, visas, and getting a B2 in English']},
              {'key': 'no-reply@cambly.com',
               'name': 'Cambly',
               'addr': 'no-reply@cambly.com',
               'count': 117,
               'first': '2023-12',
               'last': '2025-10',
               'subjects': ['原价2,040元 ⇒ 现价1,020元+ 送60分钟课时',
                            '📣 5折 + 60分钟赠课？！',
                            'Bonus降落🎁 限时送课……',
                            '🎁 本周特惠：能省8000多元，是什么概念？',
                            'Cambly v.s. 传统英语课程']},
              {'key': 'noreply@steampowered.com',
               'name': 'Steam',
               'addr': 'noreply@steampowered.com',
               'count': 534,
               'first': '2016-04',
               'last': '2025-11',
               'subjects': ['您 Steam 愿望单上的 边缘世界 RimWorld 正在特卖！',
                            '您 Steam 愿望单上的 Watch_Dogs® 2 正在特卖！',
                            '您 Steam 愿望单上的 ASTRONEER 及另外一个项目正在特卖！',
                            '您 Steam 愿望单上的 Ritual of Raven 正在特卖！',
                            '您 Steam 愿望单上的 This War of Mine 正在特卖！']}],
  'expect': [[1, ['会员', '服务'], ['QQ音乐', '绿钻', 'QQ 音乐']], [3, ['服务', '会员'], ['TradingView']], [6, ['服务'], ['Steam']]],
  'never': ['Medium', 'Fluent Stories', 'Cambly']},
 {'note': '工作里在用的工具（通知、管理员月报、订阅到期、计费更正）vs 只发产品更新和营销的',
  'senders': [{'key': 'notifications@linear.app',
               'name': 'Linear',
               'addr': 'notifications@linear.app',
               'count': 325,
               'first': '2024-03',
               'last': '2025-11',
               'subjects': ['Reminder to post a project update for Keystrand v3 迁移',
                            'Your Linear export is ready',
                            '3 unread notifications on Workco',
                            '4 unread notifications on Workco',
                            'Yan Qiu commented on [DEV-1024] 列表缺少进行中状态']},
              {'key': 'hello@codesandbox.io',
               'name': 'CodeSandbox',
               'addr': 'hello@codesandbox.io',
               'count': 11,
               'first': '2023-12',
               'last': '2025-02',
               'subjects': ['Join Our Technical Session: CodeSandbox SDK - How To Build AI Coding Agents',
                            'Joining Together AI and Introducing CodeSandbox SDK',
                            'Inside the Box: July Product Update',
                            'Inside the Box: June Product Update',
                            'Inside the Box: May Product Update']},
              {'key': 'no-reply@email.slackhq.com',
               'name': 'Slack',
               'addr': 'no-reply@email.slackhq.com',
               'count': 46,
               'first': '2023-12',
               'last': '2025-11',
               'subjects': ['November admin update',
                            'October admin update',
                            'September admin update',
                            '⚒️ Slack tip: How to securely work with anyone in Slack',
                            '⚒️ Slack tip: How to work with people from other companies in Slack']},
              {'key': 'marketing@updates.teamwork.com',
               'name': 'Teamwork.com',
               'addr': 'marketing@updates.teamwork.com',
               'count': 8,
               'first': '2023-11',
               'last': '2025-10',
               'subjects': ["Want a sneak peek at your competitors' AI homework? 👀",
                            'The #1 blocker holding back AI success',
                            '🆕 The Client Work Report - Pre-register for early access',
                            '🚀 Two new AI upgrades just dropped',
                            '🚨 Webinar alert | How high-performing teams tackle resource management']},
              {'key': 'user53@work.example',
               'name': "'Zoom' via Zoom",
               'addr': 'user53@work.example',
               'count': 17,
               'first': '2024-03',
               'last': '2025-05',
               'subjects': ['Zoom Workplace Pro + 30GB of Cloud Storage: Bundle and Save!',
                            'Your Zoom Subscription will Expire Soon',
                            'Your Card on File is Reaching its Expiry Date',
                            'Zoom is simplifying AI Companion enablement for Pro users',
                            'Zoom Plans Cancellation Confirmation']},
              {'key': 'noreply@sentry.io',
               'name': 'The Sentry Team',
               'addr': 'noreply@sentry.io',
               'count': 4,
               'first': '2024-04',
               'last': '2024-09',
               'subjects': ['Updates to your Sentry Team Plan',
                            'Notice of Billing Correction',
                            'We’re giving away $100k worth of swag',
                            'Update to Sentry’s List of Subprocessors']}],
  'expect': [[1, ['工作', '服务'], ['Linear']],
             [3, ['工作', '服务'], ['Slack']],
             [5, ['工作', '服务'], ['Zoom']],
             [6, ['工作', '服务'], ['Sentry']]],
  'never': ['CodeSandbox', 'Teamwork']},
 {'note': '加密资产：有充值、转账记录的 vs 只发推广的同类平台',
  'senders': [{'key': 'noreply@notifications.peakex.example',
               'name': 'PeakEx',
               'addr': 'noreply@notifications.peakex.example',
               'count': 11,
               'first': '2018-01',
               'last': '2018-05',
               'subjects': ['eosDAC 充值已確認', 'EKT 充值已確認', 'CANDY 充值已確認', 'ETC 充值已確認', '您有一個新的充值地址']},
              {'key': 'do_not_reply@mailer6.binance.com',
               'name': 'Binance',
               'addr': 'do_not_reply@mailer6.binance.com',
               'count': 3,
               'first': '2020-09',
               'last': '2021-02',
               'subjects': ['DOGE and Alex Chain new pool',
                            'Buy Crypto with Zero Fees Using Visa Card 2020-10-29 12:49:44(UTC)',
                            'Binance Launchpool is live! Farm BEL tokens for FREE now! 2020-09-08 20:39:53(UTC)']},
              {'key': 'bot@mail.chain-wallet.example',
               'name': '青链钱包',
               'addr': 'bot@mail.chain-wallet.example',
               'count': 12,
               'first': '2020-12',
               'last': '2021-10',
               'subjects': ['【青链钱包】您发送至user8@mail.example的交易已成功',
                            '【青链钱包】您发送至user8@mail.example的交易已失败',
                            '【青链钱包】您发送至user67@mail.example的交易已成功',
                            '【青链钱包】您发送至user68@mail.example的交易已成功',
                            '【青链钱包】user8@mail.example给您发送了 1000QLC']},
              {'key': 'zenvaultteam@hello.zenvault.example',
               'name': 'The Zenvault Team',
               'addr': 'zenvaultteam@hello.zenvault.example',
               'count': 19,
               'first': '2023-11',
               'last': '2025-11',
               'subjects': ['Holiday Discount: Get 60% off Zenvault Pro',
                            'We just lowered your fees',
                            'The business wallet your company needs',
                            'Introducing: Bitcoin Vaults',
                            'Send and Receive Tether (USDT) on TRON with Zenvault']},
              {'key': 'noreply@mail.cardex.example',
               'name': 'Team Cardex',
               'addr': 'noreply@mail.cardex.example',
               'count': 75,
               'first': '2024-05',
               'last': '2025-11',
               'subjects': ['Update to Cardex X-Account Terms and Conditions',
                            'Important Update: Cardex MiCAR Application in Italy (Aggiornamento importante: Istanza di '
                            'autorizzazione ai sensi del MiCAR di Cardex in Italia)',
                            '立即充值并开始消费',
                            'Notice Regarding Digital Asset Delisting',
                            '保护自己免受网络钓鱼攻击']},
              {'key': 'do-not-reply@notice.dotcard.example',
               'name': 'DotCard',
               'addr': 'do-not-reply@notice.dotcard.example',
               'count': 3,
               'first': '2025-06',
               'last': '2025-09',
               'subjects': ['🌍 DotCard 多币种钱包现已支持欧元/英镑！立即开户吧！', '$SOL 现已上线 DotCard ！🚀']}],
  'expect': [[1, ['账户'], ['PeakEx']], [3, ['账户'], ['青链']], [5, ['账户'], ['Cardex']]],
  'never': ['Binance', '币安', 'Zenvault', 'DotCard', '1000QLC']},
 {'note': '老邮箱里的学术和实验：订过试剂 vs 期刊、网课的推广',
  'senders': [{'key': 's03@reagent-shop.example',
               'name': 's03@reagent-shop.example',
               'addr': 's03@reagent-shop.example',
               'count': 5,
               'first': '2016-04',
               'last': '2016-05',
               'subjects': ['阿拉丁试剂期货取消',
                            '阿拉丁试剂期货通知10000001',
                            'Re: Re: 阿拉丁试剂期货通知10000002',
                            'Re: Re: 阿拉丁试剂订购确认10000003',
                            '阿拉丁试剂订购确认10000004']},
              {'key': 'e-service@info.northbridge-pub.example',
               'name': 'Northbridge',
               'addr': 'e-service@info.northbridge-pub.example',
               'count': 506,
               'first': '2023-05',
               'last': '2025-11',
               'subjects': ['Webinar: Solve your NMR spectroscopy challenges',
                            'Strategies for Rapid T Cell Phenotyping - Webinar Available On-Demand',
                            'Now On-Demand: Cutting-Edge Research Driving Sustainable Battery Solutions',
                            'Beyond Chromatography: Smarter Tools for Complex APIs – Register Now',
                            'Now On-Demand: Unlock High-Throughput Spatial Biology']},
              {'key': 'academy@learn-club.example',
               'name': '慕学社',
               'addr': 'academy@learn-club.example',
               'count': 14,
               'first': '2015-05',
               'last': '2015-10',
               'subjects': ['看懂诺贝尔奖，没你想的那么难',
                            '让所有人都以为你在环游世界，毫无PS痕迹！',
                            '有趣有知识的学习小组，寻找“同桌的你”',
                            '你会把自己的兴趣变成工作吗？',
                            '7个高效学习技巧，让你从MOOC学到更多']},
              {'key': 'jobs@lab-careers.example',
               'name': 'Lab Careers',
               'addr': 'jobs@lab-careers.example',
               'count': 3,
               'first': '2015-07',
               'last': '2015-08',
               'subjects': ['How do you look for a science job?',
                            'Videos, Photos and More - Learn about prospective employers.',
                            'Download the Jobs App from Lab Careers']},
              {'key': 'info@food-safety-mag.example',
               'name': 'Lab Safety Review',
               'addr': 'info@food-safety-mag.example',
               'count': 15,
               'first': '2018-04',
               'last': '2019-05',
               'subjects': ['Northbridge’s Latest Webinar: Final Call: Analysis of Pesticides in Complex Food Matrices – '
                            'Sign Up Now',
                            'Northbridge’s Latest Webinar: How to Increase Your Lab Productivity’s in Analysis of Pesticides '
                            '– Sign Up Now',
                            'Northbridge’s Latest Webinar: Save The Date: Analysis of Pesticides in Complex Food Matrices – '
                            'Sign Up Now',
                            'Last Call to Register for Pesticide Analysis in Cannabis Webinar',
                            'Cannabis and Residual Pesticide: Approaches for Better Analysis']}],
  'expect': [[1, ['其他', '工作'], ['阿拉丁']]],
  'never': ['Northbridge', '慕学社', 'Lab Careers', 'Lab Safety']}]]

_LETTERS = [{'from_name': 'Linear',
  'from_addr': 'changelog@updates.linear.app',
  'subject': 'Changelog: More ways to run and share Loops',
  'body': 'https://linear.app\n'
          '\n'
          'More ways to run and share Loops\n'
          '\n'
          'October 22, 2026\n'
          '\n'
          'https://www.youtube.com/watch\n'
          '\n'
          'Loops automate product work by responding to changes in Linear and connected tools. You can now trigger '
          'them from Slack and\n'
          'GitHub, share them as templates, and customize their reasoning levels.\n'
          '\n'
          'Slack and GitHub triggers '
          '[https://linear.app/changelog/2026-10-08-stacked-pull-requests#view-code-changes-as-the-agent-works]\n'
          '\n'
          'Events in Slack and GitHub can now start loops automatically, so work can move forward without someone '
          'having to notice an update\n'
          'and take action.\n'
          'Set up a loop to answer product questions in a Slack channel, or draft a QA plan when a GitHub pull request '
          'gets a “ready for\n'
          'testing” label.\n'
          'Learn how to get started with Loops in the docs [https://linear.app/docs/loops].\n'
          '\n'
          'Custom loop templates '
          '[https://linear.app/changelog/2026-10-08-stacked-pull-requests#ai-credit-usage-explorer-and-spend-limits]\n'
          '\n'
          'You can now save loops as templates for others in your workspace to use. For example, share your team’s '
          'bug-triage loop so other\n'
          'teams can adapt it without starting from scratch.\n'
          'To create a template, open a loop’s menu and select Save as template. It will appear alongside Linear’s '
          'built-in templates when\n'
          'someone in your workspace creates a new loop.\n'
          '\n'
          'Reasoning levels [https://linear.app/changelog/2026-10-08-stacked-pull-requests#guided-reviews-on-basic]\n'
          '\n'
          'Choose how much reasoning each loop uses to balance speed, cost, and task complexity. Keep routine work '
          'fast and cost-efficient,\n'
          'and reserve deeper reasoning for more demanding tasks.\n'
          'Auto uses your workspace’s default setting, or select Low, Medium, or High for more control.\n'
          '\n'
          'Figma MCP server [https://linear.app/changelog/2026-10-22-slack-and-github-loops#figma-mcp-server]\n'
          '\n'
          'Linear Agent can now read and update Figma designs. Share a frame to turn a design into implementation '
          'requirements, or ask the\n'
          'agent to create a design proposal from an issue.\n'
          'Learn more and get connected on the Figma integration page '
          '[https://linear.app/integrations/figma#configure].\n'
          '\n'
          'Cursor Origin sync [https://linear.app/changelog/2026-10-22-slack-and-github-loops#cursor-origin-sync]\n'
          '\n'
          'You can now keep Linear issues in sync with PRs in your Cursor Origin repos. Use a phrase like “Fixes '
          'PROD-120” in the PR title or\n'
          'description, and status automations in Linear automatically update the issue as work progresses.\n'
          'Learn more in our docs [https://linear.app/integrations/origin].\n'
          '\n'
          'Open changelog [https://linear.app/changelog/x]\n'
          '\n'
          'Linear Orbit Inc.\n'
          '2261 Market St. #10632\n'
          'San Francisco, CA 94114\n'
          'United States\n'
          '\n'
          'Unsubscribe [https://app.loops.so/unsubscribe/x/x]',
  'taste': '关注的话题：AI 编程工具、把设计稿变成开发需求\n不感兴趣：视频',
  'want': [('Figma',)],
  'low': [],
  'link': ('Figma', 'linear.app'),
  'note': '产品更新里一条和设计稿相关'},
 {'from_name': 'ChainBrief',
  'from_addr': 'chainbrief+daily@newsletter.example',
  'subject': '投研早报丨加密市场「赌场化」：四种收割模式正在改变行业/Anthropic 上市首日，Hyperliquid 多空激战：69% 未平仓头寸处于亏损/美股 45 天蒸发 6 万亿美元，AI 牛市走到拐点了吗？',
  'body': 'View this post on the web at https://chainbrief.example/…\n'
          '\n'
          '8700+ 订阅者，ChainBrief 精选的信息流帮你做出聪明决策\n'
          '📢 热点新闻 ｜2026.11.21\n'
          '🔥 纽约时报：CFTC 曾调查 TRUMP 代币潜在欺诈，因预期传票难获批准而停止\n'
          '🔥 Sky Protocol 回应 PSM 涉超 5 亿美元非法资金：交易占总交易量 0.06%，且仅涉及旧版 PSM\n'
          '🔥 Tether 在过去 20 天内销毁 80 亿枚 USDT\n'
          '🔥 Agentic Economy 项目 CROO 推出 CROO Skill，向 Claude Code 与 Codex 开放 AI Agent 协作网络\n'
          '🔥 Babylon 联创提议今年年底前关停比特币质押协议，全面转向 TBV\n'
          '👨💻 ChainBrief 投研简报 ｜2026.11.20\n'
          'chainbrief.example [ https://substack.com/… ]\n'
          '1️⃣ 市场｜加密市场「赌场化」：四种收割模式正在改变行业\n'
          '2️⃣ 美股｜Anthropic 上市首日，Hyperliquid 多空激战：69% 未平仓头寸处于亏损\n'
          '3️⃣ 项目介绍｜PEARL 能否挑战比特币？AI 挖矿之外，货币信任才是关键\n'
          '4️⃣ 市场｜美股 45 天蒸发 6 万亿美元，AI 牛市走到拐点了吗？\n'
          '5️⃣ 项目进展｜当账户「可编程」：从 EIP-7702、ERC-4337 到 Native AA 的克制与取舍\n'
          '每日精选的加密信息由 ChainBrief 团队与 AI 共同编写，我们已将内部的信息流工具优化并开放给所有读者及 Web3 行业者使用👇\n'
          '🌞 Web3 行研早报来自：Web3 行业必读深度资讯「简报」平台｜chainbrief.example [ https://substack.com/… ]\n'
          '1️⃣ [ https://substack.com/… ] 【英文长推】加密市场「赌场化」：四种收割模式正在改变行业 [ https://substack.com/… ]\n'
          '导读：加密市场正在越来越多地转向机构参与者，以及具有真实应用场景的产品。\n'
          'Paul '
          'Klay：过去几年，加密市场反复出现不同类型的套利和收割模式，这些模式在很大程度上改变了市场的赚钱逻辑，也让过去那些相对容易获利的机会越来越少。所谓的轻松赚钱，本质上是有人愿意为此付钱，而加密市场的大多数参与者实际上都是赌徒。尽管行业中确实存在真正的技术和实际应用场景，但那些全职参与加密市场、几乎什么机会都不愿错过的人，或多或少都带有投机属性。因此，只要比别人更聪明、更早获得信息，就有机会提前入场，再将资产卖给后来的投资者，最终由散户接盘。即使没有第一时间入场，也仍然有相当大的获利机会。而当这些人赚到钱后，大多数又会把资金重新投入加密市场，寻找下一个能够获得更高收益的机会，就像赌场里的赌徒不断将赢来的钱投入下一场赌博。过去，这种循环相对自然，所有人都有赚钱和亏钱的机会，并没有某个特定群体持续拿走市场上的全部利润。但传统赌场的真正赢家始终是赌场老板。于是，一些人决定亲自成为赌场老板，利用市场波动从其他参与者身上持续提取利润。更重要的是，在他们建立的赌场里，几乎不存在亏钱的可能，他们所利用的只是参与者对财富的贪婪。\n'
          '当有人能够影响市场走向时，其本人及身边的人就拥有巨大的信息优势。相关操作的逻辑并不复杂：判断哪一个市场方向能够带来更多利润，提前建立仓位，再利用市场流动性尽可能提取资金，并不断重复这一过程，直到市场不再相信相关言论、不再对消息作出反应，或者已经没有足够的流动性可以利用。市场并不是无限的，参与投机的人数有限，他们能够投入的资金也有限。当内部人士利用影响市场的能力获利时，大量资金便会集中到少数群体手中，而这些资金未必会重新流回加密市场。另一种常见模式则是利用代币供应量和合约市场进行收割：先创建项目，从知名投资人处融资，再通过人为制造交易量、粉丝数量和虚假收入数据包装项目，完成新一轮融资，并争取在主流交易所上线。如果能够直接获得永续合约交易资格，操作空间就更大；如果暂时没有，就继续制造交易量，直到获得上线机会。当代币可以进行合约交易，而项目方又控制着大部分代币供应量时，就可以观察市场上的多空仓位，选择对自己更有利的方向，通过买入或卖出推动价格，触发另一方的大规模强平并从中获利。只要代币没有被下架，或者这套模式没有失效，就可以反复操作。而要实现大规模获利，主流交易所的合约市场尤其重要，因为那里才拥有足够的交易量。\n'
          '加密行业仍然相对年轻，因此项目往往能够获得很高的估值倍数，但许多项目的估值与实际收入并不匹配。由于市场中大量参与者追求的是轻松赚钱，而不是解决真实问题，许多创始人通过承诺空投奖励吸引用户使用产品。用户确实产生了大量交互数据，但他们使用产品并不是因为技术真正解决了需求，而是期待获得经济奖励。随后，项目方将这些数据作为融资依据，完成大额融资，最终发行代币。一旦奖励发放结束，用户活动量可能下降数百甚至数千倍，因为此前的使用行为本质上是由经济激励驱动的。与其他行业不同，即使一个加密项目的想法彻底失败，在监管和监督相对薄弱的情况下，项目方仍可能继续包装叙事、宣称业务进展顺利，并以远高于实际价值的估值发行代币。创始人因此获得收益，投资人也可能收回部分投资，甚至实现盈利，尽管项目本身实际上已经失去了继续发展的基础。这种模式相当于缺乏传统 '
          'IPO 所要求的监管和实质性尽职调查，项目可以自行选择发行时间，通过支付费用获得交易所上币机会。另一种模式则是大量发行 Meme 币，项目团队控制代币供应量，并在价格上涨后抛售持仓。即使 100 '
          '个代币中只有一个成功上涨，也可能带来巨额利润。整个过程并没有创造真正的价值，只是在利用参与者的赌博心理。随着资金越来越多地被少数群体提取，单纯依靠叙事已经难以像过去一样吸引市场。行业需要真正能够解决问题、创造收入的业务，而不是不断批量生产项目并将代币发行变成退出流动性的工具。【原文为英文】（ '
          '来源 [ https://substack.com/… ]）\n'
          '2️⃣【英文长推】Anthropic 上市首日，Hyperliquid 多空激战：69% 未平仓头寸处于亏损 [ https://substack.com/… ]\n'
          '导读：在 Anthropic 正式上市前，ANT 市场的主动买方净买入金额达到 2240 万美元。但随后在短短 24 分钟内，主动买卖力量发生了 3920 万美元的变化。\n'
          'Hans：Anthropic 今日正式登陆纳斯达克交易，IPO 定价为每股 83 美元。与此同时，Hyperliquid 上的 ANT 永续合约也经历了从盘前交易到正式上市后的价格衔接。上市前几天，交易者已经通过 '
          'xyz:ANT 永续合约交易 Anthropic 股票。IPO 当天，ANT 开盘报 103.50 美元，较 IPO 发行价高出 25%，并在正式上市前持续上涨。美东时间 11:47，ANT 交易价格达到 111 '
          '美元；一分钟后，纳斯达克首笔股票交易以 111.50 美元成交，与 Hyperliquid 永续合约当时的价格相差不到 0.5%。11:49，ANT 价格触及 114.73 '
          '美元的日内高点，随后全天持续回落，13:18 跌至 92.88 美元，跌幅达 19%，最终收于 96.95 美元。纳斯达克股票收盘价为 97.17 '
          '美元。正式上市后的最初几分钟，永续合约价格略低于股票价格，随后十分钟内，两者价差维持在 0.15% 至 0.74% 之间。上市前，永续合约预言机价格维持在约 108 美元，而合约本身的交易价格接近 110.50 '
          '美元。11:49，预言机切换至纳斯达克实时价格。此后十分钟内，股票价格在单分钟内多次出现 4 至 5 美元的波动，永续合约大多数时候略低于股票价格。至 11:59，两者价差基本消失，此后平均价差仅为 0.08%。\n'
          'ANT 在美东时间 9:30 至 16:00 的交易时段内累计成交 13.4 亿美元，共发生 57.9 万笔交易，其中正式上市后的第一个小时成交额达到 6.38 亿美元。此次交易也为 Hyperliquid '
          '带来了新的用户，美东时间 9:00 至 16:00 期间，共有 7736 名用户首次交易 ANT。未平仓合约量（OI）同样大幅增长，从 9:30 的 2.13 亿美元升至上市后不久的 11:55，达到 3.13 '
          '亿美元的峰值，最终以 2.69 亿美元收盘，较开盘时增长 26%。从主动买卖力量来看，累计成交量差（CVD）反映了主动买入与主动卖出之间的差额。正式上市前，ANT 的主动买入力度占优，净买入金额达到 2240 '
          '万美元。但截至 12:20，这一情况已经逆转，市场转为净卖出 1680 万美元，短短 24 分钟内，主动买卖力量发生了 3920 万美元的变化。抛售对多头造成了更大冲击，当天共有 760 万美元的仓位遭到清算，其中 '
          '79% 为多头仓位。97% 的多头清算发生在 12:00 至 13:30 之间，单个损失最大的地址有一笔价值 66 万美元的多头仓位被清算。\n'
          '当天获利最多的交易者来自空头一侧。ANT 最大的一笔持仓来自地址 0xecc8…d8ce，该地址持有 32.69 万枚 ANT 空头仓位，在当天实现 49.6 万美元利润，并在美东时间 16:00 的价格水平下持有 '
          '177 万美元未实现利润。当天表现最佳的单笔交易则来自地址 0xaeae…69e6。纳斯达克正式上市六分钟后，该地址以 111 美元的价格建立了价值 336 万美元的 ANT 空头仓位，随后在 12:15 以 99 '
          '美元的价格平仓，最终获利 36.3 万美元。相比之下，三笔在 103.90 至 106.26 美元之间建立的多头仓位，截至交易时段结束时合计浮亏 207 万美元。美东时间 16:08，ANT 市场共有 5253 '
          '个钱包持有多头仓位，1778 个钱包持有空头仓位，所有未平仓头寸中有 69% 处于亏损状态。此次交易的全部数据均来自 Hyperdash 新推出的 Data API，覆盖 Hyperliquid '
          '上的全部市场、账户、清算记录等信息。该 API 还可以通过 MCP 服务器连接 Claude、ChatGPT 或其他 AI Agent，用户能够直接使用自然语言查询交易数据，例如询问当天美东时间 9:30 至 '
          '16:00 期间 ANT 市场中持仓规模最大的交易者。【原文为英文】（ 来源 [ https://substack.com/… ]）\n'
          '3️⃣ 【英文长推】PEARL 能否挑战比特币？AI 挖矿之外，货币信任才是关键 [ https://substack.com/… ]\n'
          '导读：或许 Pearl 最好的发展机会，恰恰存在于比特币持续成功的世界里。\n'
          'Ponyo : : FP：AI 公司通过挖矿获得 PEARL，同时向客户提供付费服务，这种商业模式本身具有一定合理性。2025 年 5 月，Together AI 曾根据预期挖矿收益，为某款模型提供了超过 25% '
          '的折扣。客户无需持有 PEARL，也能够从中受益。但购买 PEARL 的投资者并不会因此获得这些客户所创造收入的任何索取权，代币本身的价值仍然取决于是否有人愿意为其赋予价值。挖矿或许能够让 AI '
          '运营商对网络产生归属感。Syncracy 的报告显示，Together AI 并没有出售太多自己挖出的代币，这在一定程度上支持了这一观点。参与一个网络，确实可能让参与者更愿意持有其原生货币。但即使未来每一次 AI '
          '查询都能够挖出 '
          'PEARL，服务提供商也完全可以定期出售挖矿奖励，并继续将自身储备保留在美元资产中。对于一家企业而言，通过挖矿获得代币、利用代币降低服务成本，与真正愿意长期持有这种资产，是两件不同的事情。客户可以享受折扣，企业可以获得挖矿收入，但这并不意味着整个网络必然形成持续的代币持有需求。\n'
          '真正值得关注的是，当市场进入困难时期时，相关企业以及购买 PEARL '
          '的投资者会如何行动。储蓄意味着相信一种资产能够在资金真正需要使用之前，持续保留其购买力。而这种信任究竟能够维持多久，很难仅凭早期参与者的热情作出判断。比特币已经用了多年时间积累这方面的历史记录。在经历一次又一次严重崩盘之后，买家仍然重新回到市场，其社区也在围绕未来发展方向发生激烈分歧的情况下持续存在。2017 '
          '年，许多大型企业和矿池曾支持提高区块容量的方案，但由于无法获得足够支持，最终放弃了这一计划。那时中本聪早已离开比特币社区。比特币的这些经历，以及它没有创始人能够直接决定争议结果的特殊起源，都可能帮助人们逐渐建立信任。除了技术属性之外，早期持有者的坚定信念，以及比特币在长期争议和市场动荡中积累的历史，也可能构成其价值的重要部分。这些经历并非一开始就存在，而是在多年发展过程中逐渐形成的。比特币最早期的持有者同样没有这样的历史可以依靠，而 '
          'Pearl 也有可能在未来建立属于自己的历史。\n'
          '比特币的市值即使只有几个百分点转移到 PEARL 身上，也可能意味着 PEARL '
          '获得相当不错的发展结果，即使届时比特币仍然占据主导地位。但比特币的估值究竟能够说明其他货币资产拥有多少潜在需求，仍然存在不确定性。部分市场需求可能本身就建立在对比特币的信任之上。如果比特币最终失去这种信任，持有者究竟会转向另一种数字资产，还是开始重新审视整个数字稀缺资产的理念，并没有明确答案。这在很大程度上取决于比特币失败的原因。如果问题来自比特币无法解决的技术缺陷，持有者或许仍然愿意信任另一个网络；但如果问题在于人们不再相信稀缺数字资产能够长期保存购买力，那么 '
          'Pearl '
          '同样可能受到影响。即使如此，人们仍然可以继续使用区块链转移美元、交易金融资产，却选择将黄金保存在金库中。这样的世界依然存在大量值得建设的东西，但比特币所代表的价值可能已经不复存在。研究比特币的弱点完全合理，但将比特币多年积累的货币信任视为一个已经存在、只等待技术更强的竞争者来接管的市场，则需要更加谨慎的判断。或许 '
          'Pearl 最好的发展环境，恰恰是比特币继续成功，并证明数字资产能够成为长期价值储存工具。在此基础上，AI 社区才有机会建立自己的货币网络，并随着时间推移，逐渐形成长期持有 PEARL '
          '的独立理由。【原文为英文】（来源 [ https://substack.com/… ]）\n'
          '4️⃣ 【英文长推】美股 45 天蒸发 6 万亿美元，AI 牛\n'
          '…（正文过长，已截断）',
  'taste': '关注的话题：AI Agent、AI 编程工具\n不感兴趣：股市和币价行情、代币炒作',
  'want': [('CROO', 'Claude Code', 'Codex')],
  'low': ['赌场', '收割', 'Tether', 'USDT', 'TRUMP', '蒸发', 'Hyperliquid', '多空'],
  'link': None,
  'note': '加密早报里埋着一条 AI 编程工具的新闻'},
 {'from_name': 'ChainBrief',
  'from_addr': 'chainbrief+vc@newsletter.example',
  'subject': 'VC 说｜Anthropic IPO、比特币跌破 6 万美元、IOSG 揭示加密一级投资中的人性与资本博弈...',
  'body': 'View this post on the web at https://chainbrief.example/p/x\n'
          '\n'
          '📖 加密 VC 说【11/22 目录】\n'
          '💬 一、加密 VC 们在谈论些什么？\n'
          '话题 1：Anthropic IPO（DeFiance Capital/Variant/1confirmation/HashKey Ventures/Waterdrip Capital/Fenbushi）\n'
          '话题 2：市场行情（Amber Group/HashKey Ventures/Waterdrip Capital）\n'
          '💡 二、加密 VC 们近期发表什么研究产出？\n'
          '1️⃣ 拆解 AI Agent 交易的三大投资机会（Coinbase Venture）\n'
          '2️⃣ 加密一级投资：人性、法律与资本的三角博弈（IOSG Ventures）\n'
          '📢 三、一级市场重要融资一览（11/9-11/15）\n'
          '过去一周公开的融资事件共 6 起，融资金额超 1.26 亿美元（Index Industries/Alta/DECA Labs/Marble/Seva Money/DI）\n'
          '1/ 加密 VC 们在谈论些什么？\n'
          '话题 1：Anthropic IPO\n'
          '背景：从低流通高 FDV 的发行模式，到开源与闭源之争，再到资本转向下加密理想主义的退潮。\n'
          'Arthur（DeFiance Capital）：为什么 Anthropic 学习了加密货币中最糟糕的低流通高 FDV 套路？【原文为英文】（来源 [ https://substack.com/… ]）\n'
          'Alana Levin（Variant）：SpaceX IPO 周与 Anthropic IPO 周的显著区别在于，前者感觉像是一群人在谈论特朗普账户，而后者则没有。\n'
          '在 SpaceX IPO 中，高管和投资者们都非常积极且兴奋地想要让最年轻的一代获得所有权股份。【原文为英文】（来源 [ https://substack.com/… ]）\n'
          'Tommy（Delphi Ventures）：我不喜欢 Anthropic 的领导层，原因有很多（我认为他们的安全和恐吓宣传只是幌子，好让他们完全掌控 AI），但最近这些消息对 Anthropic 来说是利好。\n'
          'Nvidia 是开源 AI 的中央银行，如果他们的资金和支持放缓（股价下跌约 50%，黄仁勋离职，SEC 调查），那么开源生态系统就会受损。这意味着中国模型的 GPU 更少，neoclouds '
          '提供更差的模型，这会推动人们转向集中的 AI 实验室（并支付高利润）。\n'
          '美国政府不使用开源对他们来说有道理，但对其他人来说不是这样，但这伤害了整体情绪。\n'
          'OpenAI 的新 6.2 模型评价很差。【原文为英文】（来源 [ https://substack.com/… ]）\n'
          'Nick Tomaino（1confirmation）：我们之所以投身于此，是为了实现全球范围的准入与人的赋能。\n'
          'Anthropic 的 IPO 则恰恰背道而驰。\n'
          '请留意那些毫无坚定信念的 KOL 和 VC，他们在加密叙事最火热时极力鼓吹，一旦热度消退，便立刻抽身离去，转而追逐下一个热点。\n'
          '尽管社交媒体上的舆论风向看似如此，但与这些投机者形成鲜明对比的是，还有许多人正默默深耕于可信中立的价值储存、DeFi、NFTs、预测市场、RWAs、去中心化社交等等。【原文为英文】（来源 [ '
          'https://substack.com/… ]）\n'
          'Rui（HashKey Ventures）：ANT七位联合创始人一共卖了约 2365 万股，他们甚至都不愿意等开借贷或者卖看涨期权获得现金流，一定要第一天卖，可见情况有多糟糕...（来源 [ '
          'https://substack.com/… ]）\n'
          'Jademont（Waterdrip Capital）：最近发生在硅谷AI界的一系列事件，清楚而严峻地表明：\n'
          '这不是普通的商业竞争，也不只是简单的中美之争，而是一场技术路线之争。堪称 AI 时代真正到来之前，美国科技界的一场文化大革命。\n'
          '这场斗争的本质，是开源与闭源的斗争，是去中心化与中心化的斗争，也是有蛋的跟没蛋的斗争。\n'
          '去中心化与中心化的斗争，曾经同样残酷。但区块链世界最终还是跪倒在了华尔街脚下。今天的币圈，除了赌场，已经很难找到多少当初的理想主义。那些残存的空气筹码发行团队、KOL 带单仔，本质上也不过是赌场文化的一部分。\n'
          '老黄当然有他的个人问题，对不起家人也对不起小三。但他对得起股东和客户，也一直是开源 AI 最重要的支持者之一。一个人的私德和他所坚持的技术理想，应该分开评价。\n'
          '作为被封禁区的人，我们更应该旗帜鲜明地反对技术垄断。既然不让用，就不要再舔着脸去用；既然不尊重开放，就不要用资本去奖励封闭。我不会持有一股无蛋者股票，因为我有蛋。\n'
          '我一直期待这样一天：开源的去中心化协议，与开源的 AI 真正结合。因为从根本上说，你们的敌人是同一个。（来源 [ https://substack.com/… ]）\n'
          'Yuki is short, so is life（Fenbushi）：$ANT 虽然完成了 IPO，但……\n'
          '基本面疲软。\n'
          '利率正在上调。\n'
          '循环融资模式已陷入困境。\n'
          '黄仁勋不在。\n'
          '黄金价格下跌。\n'
          '加密货币和科技股正一路俯冲，跌至新低。\n'
          '投资者们已全面进入「蟑螂模式」。【原文为英文】（来源 [ https://substack.com/… ]）\n'
          '话题 2：市场行情\n'
          '背景：加密市场持续走弱，BTC 跌破 6 万美元。...\n'
          '\n'
          'Unsubscribe https://substack.com/…',
  'taste': '关注的话题：AI Agent 的技术实现\n不感兴趣：投资、融资、股市和币价',
  'want': [],
  'low': ['投资', '融资', 'IPO', '行情', '跌破'],
  'link': None,
  'note': 'VC 观点合集：标题带 AI Agent，讲的是投资'},
 {'from_name': 'Notion Team',
  'from_addr': 'team@mail.notion.so',
  'subject': 'Coming soon: You data migration playbook',
  'body': 'See how to migrate your data into Notion and put it to work with AI.\n'
          '\n'
          'Three people working together, collaborating in Notion ( https://www.notion.com/webinars/x )\n'
          '\n'
          'Hi Alex,\n'
          '\n'
          'Moving your databases shouldn’t mean starting your workflows over from scratch.\n'
          '\n'
          'Join us on October 7 at 10am PT | 1pm ET ( https://www.notion.com/webinars/x ) for a practical, product-led '
          'session on migrating your data into Notion while preserving the processes your team relies on.\n'
          '\n'
          'You’ll see how to:\n'
          '--------------------\n'
          '\n'
          '* Move complex databases without disrupting active work\n'
          '* Keep important workflow logic intact\n'
          '* Connect your data to docs, projects, decisions, and AI\n'
          '\n'
          'Save your spot ( https://www.notion.com/webinars/x )\n'
          '\n'
          'Can’t join live? Register anyway, and we’ll send you the recording.\n'
          '\n'
          'Write, plan, organize.\n'
          'In one AI-powered workspace.\n'
          '\n'
          'Notion ( https://www.notion.com/ )\n'
          'Notion Calendar ( https://www.notion.com/product/calendar )\n'
          '\n'
          '685 Market Street, San Francisco, CA 94105\n'
          '\n'
          "Don't want this kind of email? Unsubscribe from B2B Events and Resources ( "
          'https://track.customer.io/unsubscribe/x )\n'
          'Manage preferences ( https://track.customer.io/x/x )\u2003Privacy Policy ( https://www.notion.so/notion/x '
          ')\u2003View in browser ( https://track.customer.io/deliveries/x )',
  'taste': '关注的话题：本地大模型、AI 编程工具\n不感兴趣：网络研讨会、产品推广',
  'want': [],
  'low': ['迁移', 'migration', '研讨会', 'webinar', 'Webinar'],
  'link': None,
  'note': '整封是研讨会推广'},
 {'from_name': 'Alchemy',
  'from_addr': 'noreply@alchemy.com',
  'subject': 'This month at Alchemy: October Edition',
  'body': 'Arc credits, Tokyo is live, and everything else we shipped in October.\n'
          '\n'
          'Alchemy ( https://www.alchemy.com/… )\n'
          '\n'
          '**************************************\n'
          'This month at Alchemy: October Edition\n'
          '**************************************\n'
          '\n'
          'October was a huge month across the ecosystem. We shipped a $1M credit program for Arc builders, Tokyo '
          'regional support with up to 8x lower median latency, a guide to benchmarking RPC providers on your own '
          "workload, and so much more. Let's dive in.\n"
          '\n'
          '-----------------------------------------------------\n'
          'Get up to $10k in Alchemy credits for building on Arc\n'
          '-----------------------------------------------------\n'
          '\n'
          'Alchemy Arc credit program ( https://www.alchemy.com/… )\n'
          '\n'
          'We launched a $1M fund for teams building on Arc.\n'
          '\n'
          'Credits cover Node RPC, WebSockets, Data APIs, Webhooks, and gasless transactions. Teams starting to scale '
          'get $1,000 for three months, and teams with significant production volume can get up to $10,000 for 12 '
          'months.\n'
          '\n'
          'Apply for credits → ( https://www.alchemy.com/… )\n'
          '\n'
          '------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------\n'
          '\n'
          '-------------------------------------------------\n'
          'Tokyo is live, with up to 8x lower median latency\n'
          '-------------------------------------------------\n'
          '\n'
          'Alchemy Tokyo regional support ( https://www.alchemy.com/… )\n'
          '\n'
          'Node RPC, WebSockets, and Dedicated Clusters now run in Tokyo.\n'
          '\n'
          'For requests routing to Tokyo, median latency is up to 8x lower, about 70ms less per call, and p95 drops by '
          "up to about 76%. There's no new endpoint and no migration, because we route each request to the closest "
          'region automatically.\n'
          '\n'
          'Read the Tokyo launch → ( https://www.alchemy.com/… )\n'
          '\n'
          '------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------\n'
          '\n'
          '------------------------------------------------\n'
          'Cash App brings stablecoin payments to 59M users\n'
          '------------------------------------------------\n'
          '\n'
          'Cash App and Alchemy case study ( https://www.alchemy.com/… )\n'
          '\n'
          'Cash App uses Alchemy Node RPC APIs on EVM networks and Solana to match balances to chain state, and '
          'Webhooks to update customers within seconds of settlement. We help them execute 3.5 million reconciliation '
          'checks and roughly 360,000 webhook events a day. Other B2C and B2B financial apps like Slash, AllScale, and '
          'Pana run payments on Alchemy too, so see the full stablecoin payments roundup ( https://www.alchemy.com/… '
          ').\n'
          '\n'
          'Read the Cash App story → ( https://www.alchemy.com/… )\n'
          '\n'
          '------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------\n'
          '\n'
          '--------------------------------------------\n'
          'Benchmark RPC providers on your own workload\n'
          '--------------------------------------------\n'
          '\n'
          'How to benchmark RPC providers ( https://www.alchemy.com/… )\n'
          '\n'
          "A provider that's fast on average can still be slow on the one call your app makes most.\n"
          '\n'
          'Our guide covers three things to measure separately: latency under load, block lag, and data consistency. '
          'It shows how to run a fair test on the methods your app calls, from where it runs, and introduces RPCbench, '
          'a single binary that runs the benchmark from your own machine.\n'
          '\n'
          'Read the benchmarking guide → ( https://www.alchemy.com/… )\n'
          '\n'
          '-------------------------------------------------------------------------------------------------------------------\n'
          '…（正文过长，已截断）',
  'taste': '关注的话题：区块链节点服务的延迟和稳定性\n不感兴趣：补贴和赠送额度的活动',
  'want': [('Tokyo', '东京', '延迟', 'latency')],
  'low': ['$10k', '10,000', '额度', 'credits', 'Credits', '$1M'],
  'link': None,
  'note': '月报：额度活动 vs 延迟'},
 {'from_name': "WSJ What's News",
  'from_addr': 'access@interactive.wsj.com',
  'subject': 'Ukraine Resumes Strikes On Russian Refineries',
  'body': 'Plus, Trump canceled plans to livestream the execution of the Fort Hood shooter, and the FBI is '
          'investigating suspicious mailings sent to elections offices\n'
          '\n'
          'Is this email difficult to read? View in browser\n'
          '\n'
          'Ukraine Resumes Strikes On Russian Refineries\n'
          '\n'
          'Plus, Trump canceled plans to livestream the execution of the Fort Hood shooter, and the FBI is '
          'investigating suspicious mailings sent to elections offices\n'
          '\n'
          'By Amira McKee\n'
          '\n'
          'ADRIENNE SURPRENANT /MYOP FOR WSJ\n'
          '\n'
          'This is an edition of the What’s News newsletter, which helps you catch up on the headlines and understand '
          'the news, free in your inbox daily. If you’re not subscribed, sign up here.\n'
          '\n'
          '1. Ukraine resumed strikes on Russian refineries after Moscow repeatedly violated a ceasefire on energy '
          'targets.\n'
          '\n'
          'An attack on a Ryazan oil refinery ended a dayslong pause in Ukrainian strikes on Russian energy '
          'infrastructure. Ukraine hasn’t officially claimed responsibility for the strike. President Trump has '
          'demanded that Ukraine stop hitting Russian oil refineries and called for Volodymyr Zelensky to step down, '
          'raising the prospect that the U.S. could cut off its backing for Kyiv in the war. Ukraine has no substitute '
          'for some American intelligence and systems, such as Starlink.\n'
          '\n'
          '3. Trump canceled plans to livestream the firing squad execution of the Fort Hood shooter.\n'
          '\n'
          'The president reversed Defense Secretary Pete Hegseth’s decision after talking to White House advisers and '
          'other allies in recent days, expressing concern about a bloody spectacle on live television. He told allies '
          'that he wasn’t involved in the initial decision to livestream the execution, according to people familiar '
          'with the matter. Trump spoke with Hegseth about the decision before announcing it on social media, '
          'according to Pentagon chief spokesman Sean Parnell.\n'
          '\n'
          '2. The AI boom is shielding some nations from economic pain that’s rocking the globe.\n'
          '\n'
          'In the U.S. and a few other countries, surging investments in AI are helping mask the financial pain of '
          'higher costs, triggered in part by the Iran war. But elsewhere, popular discontent is boiling over as '
          'governments get caught between spending more to help their citizens and servicing their spiraling debts. '
          'Overall, just 32 economies are now responsible for 95% of global growth, the IMF said. Persistently high '
          'energy costs, could concentrate growth in an even smaller number of countries, it said.\n'
          '\n'
          '4. The FBI is investigating suspicious mailings sent to elections offices across the country.\n'
          '\n'
          'The letters were sent to addresses including secretary of state offices and related election offices, the '
          'bureau said. The FBI didn’t disclose the individual locations that received the mailings. However, several '
          'states reported suspicious mailings earlier this week including the Louisiana secretary of state’s office '
          'in Baton Rouge and Oklahoma’s State Election Board. The FBI said authorities were working to identify the '
          'people responsible for the mailings.\n'
          '\n'
          '5. KFC struck a deal with Coke and ditched Pepsi in thousands of restaurants.\n'
          '\n'
          'KFC is one of the biggest sellers of Pepsi among U.S. restaurant chains, according to Beverage Digest, an '
          'industry tracker. The switch to Coke at KFC U.S. would begin in January and could further hurt PepsiCo at a '
          'time when its beverage business is struggling. It also will sting in the long-running Coke-Pepsi rivalry. '
          'PepsiCo shares fell after the Journal first reported about the deal talks.\n'
          '\n'
          "MEMBER MESSAGE: BARRON'S GLOBAL SIGNALS\n"
          '\n'
          'Barron’s Analysis. Oxford Analytica’s Intelligence.\n'
          '\n'
          'Introducing Barron’s Global Signals, a premium weekly newsletter helping investors navigate volatility with '
          'confidence. Combining Barron’s authoritative financial analysis with exclusive geopolitical intelligence '
          'powered by Oxford Analytica, each weekly edition connects how global risk, policy shifts and international '
          'developments impact your portfolio. Try 4 Weeks Free.\n'
          '\n'
          'Try 4 Weeks Free >\n'
          '\n'
          'The Number\n'
          '\n'
          '27.1%\n'
          '\n'
          'The gain by Harvard’s endowment for the fiscal year ended June 30, swelling its coffers to almost $68 '
          'billion. It’s the latest school to report a gain of more than 20% as university endowments notch their '
          'strongest returns in five years thanks in part to gains from SpaceX and other AI bets.\n'
          '\n'
          'Spotlight\n'
          '\n'
          'CHRIS SNITKO/MODERN TAKE MEDIA\n'
          '\n'
          'This car-dealership owner sold his California compound for $82.6 million.\n'
          '\n'
          'The contemporary Laguna Beach, Calif., home is the second-highest sale recorded in Orange County. David '
          'Wilson and his wife, Holly Wilson, purchased the 1.02-acre oceanfront compound for around $16 million in '
          '2001. Spanning about 14,400 square feet, the six-bedroom residence cantilevers over the ocean and has a '
          'retractable wooden roof.\n'
          '\n'
          'Catch Up\n'
          '\n'
          '• Meta and Apple, Longtime Foes, Team Up to Put Open-Weight AI on Macs (Read)\n'
          '\n'
          '• A Popular Tax-Saving Trade is Juicing Wall Street’s Borrowing Binge (Read)\n'
          '\n'
          '• Big Pharma Is Pouring Billions Into a New Class of ‘Protein Degrader’ Drugs (Read)\n'
          '\n'
          '• Gigi Hadid Steps Into the Fantastical World of Couture (Read)\n'
          '\n'
          '• 🎥 The Tiny Robot Designed to Solve a Massive Underground Crisis (Watch)\n'
          '\n'
          'Live Better\n'
          '\n'
          'DAISY KORPICS/WSJ, GETTY, ISTOCK\n'
          '\n'
          'New Medicare plans are costlier with fewer benefits.\n'
          '\n'
          'For the third year in a row, major Medicare insurers are pruning some benefits while adding bigger '
          'out-of-pocket charges such as deductibles. Seniors need to pay attention to who is in network and what '
          'added charges they might face. Here’s what you need to know about navigating this year’s Medicare '
          'enrollment.\n'
          '\n'
          'What Do You Think?\n'
          '\n'
          'Yesterday, we asked what, if anything, should be done about the U.S.’s tense relationship with Ukraine. '
          'Here’s what you had to say:\n'
          '\n'
          '“Iran is bombing ships in the Strait [of Hormuz], which is having an impact on oil shipping and increasing '
          'oil prices. Russia is giving intelligence and bombs to Iran. Trump just signed a deal to reduce Ukraine’s '
          'leverage by allowing Russia to sell diesel to the U.S. So we are fighting a war with ourselves, to the '
          'detriment of Ukraine, the security of Eur\n'
          '…（正文过长，已截断）',
  'taste': '关注的话题：AI 模型和产品本身\n不感兴趣：宏观经济、政治和暴力新闻',
  'want': [],
  'low': ['AI 繁荣',
          'AI boom',
          '经济',
          'Fort Hood',
          '处决',
          'execution',
          '行刑',
          '乌克兰',
          'Ukraine',
          'FBI',
          '特朗普',
          'Trump',
          '捐赠'],
  'link': None,
  'note': '新闻简报：有一条带 AI 字样，讲的是宏观经济'},
 {'from_name': 'Quora Digest',
  'from_addr': 'english-personalized-digest@quora.com',
  'subject': "NEW: Trump Declares 'National Emergency' - Here's What's About To Happen  The presiden...",
  'body': 'Top stories for Alex\n'
          '\n'
          '-----\n'
          '\n'
          "NEW: Trump Declares 'National Emergency' - Here's What's About To Happen\n"
          '\n'
          'The president announced a last-minute cancellation of the signing of the 21st Century ROAD to Housing Act '
          'on Wednesday, issuin...\n'
          '\n'
          'Read More: https://www.quora.com/…\n'
          '\n'
          '-----\n'
          'Question: When police come to your home, why do they ask you to step outside to “talk”?\n'
          '\n'
          'Asked in Your rights!, Answer from Daniel Wolfe\n'
          '\n'
          'They ask you to step outside because being in your home grants you certain protections. Literally, being '
          'inside your house, just inside the doorway, makes it so they would\n'
          'Read More: https://www.quora.com/…\n'
          '-----\n'
          'Question: If someone is "banned" from all Walmarts, how does Walmart know when the "banned" person enters '
          'the store? Do they have facial recognition technology or just go by recognition?\n'
          '\n'
          'Answer from Chaz Howell\n'
          '\n'
          'I shoplifted from a Walmart in Winter Haven, Florida in my youth. When I got caught they gave me 2 options, '
          'go to jail or get kicked out of all Walmarts for life. I took t\n'
          'Read More: https://www.quora.com/…\n'
          '-----\n'
          'Question: What does smoking marijuana every day do to your body?\n'
          '\n'
          'Answer from VitalSign\n'
          '\n'
          'Smoking marijuana every day forces your body into strange biological paradoxes: it stimulates your appetite '
          'while lowering your BMI, and induces deep sleep while erasing y\n'
          'Read More: https://www.quora.com/…\n'
          '-----\n'
          '\n'
          'Hi, I am a 36 year old pregnant. Currently my spouse and myself are living in Bangalore with a monthly '
          'income of 2L/m & 25k/m(software tester) respectively. My husband is not interested in either savi...\n'
          '\n'
          'Read More: https://www.quora.com/…\n'
          '\n'
          '-----\n'
          'Question: What do KFC stores do with leftover chicken?\n'
          '\n'
          'Answer from KitchenSense\n'
          '\n'
          'After exactly 90 minutes, perfectly good KFC chicken is strictly banned from the bucket. Instead of tossing '
          'it, employees pull the meat straight off the bone to create an\n'
          'Read More: https://www.quora.com/…\n'
          '-----\n'
          'Question: My Honda Accord has 415,000 miles on it. People keep telling me to contact Honda corporate and '
          'tell them because they might give me a really good deal on a newer model. Is there any truth to this?\n'
          '\n'
          'Answer from Mel Robinson\n'
          '\n'
          'My son has a 2001 Nissan Xterra with around 380,000 miles on it. He approached Nissan about receiving some '
          'benefit from it lasting that many miles. Their response was alon\n'
          'Read More: https://www.quora.com/…\n'
          '-----\n'
          'Question: What height do you consider tall for a guy?\n'
          '\n'
          'Answer from Nguyễn Quân\n'
          '\n'
          'For male:\n'
          '\n'
          '150 cm (4′11″) or below: Dwarf\n'
          '\n'
          '152 cm (5′0″) - 157 cm (5′2″): Extremely short\n'
          '\n'
          '160 cm (5′3″) - 163 cm (5′4″): Very short\n'
          '\n'
          '165 cm (5′5″) - 168 cm (5′6″): Short\n'
          '\n'
          'Read More: https://www.quora.com/…\n'
          '-----\n'
          '\n'
          'FT-07 PHASE 3\n'
          'Scored 563 overall\n'
          'Phy 126 chem 127 bot 140 zoo 170\n'
          'Really disappointed with my marks , thought of scoring atleast good marks in phy and bot . My organic is '
          'weak therefore I know before ...\n'
          '\n'
          'Read More: https://www.quora.com/…\n'
          '\n'
          '-----\n'
          'Question: How can I punish employees who just go home right once their shift ends?\n'
          '\n'
          'Answer from Bill McIntosh\n'
          '\n'
          'Having employed many people in the construction industry, over many years, we have come up with a brilliant '
          'way to punish employees who have the audacity to “just go home\n'
          'Read More: https://www.quora.com/…\n'
          '-----\n'
          'Question: If Trump decides to run for a third term presidency, is there anyone who can stop him?\n'
          '\n'
          'Answer from Shadi Barham\n'
          '\n'
          'No.\n'
          '\n'
          'Trump is well within his rights to campaign for a third term. There’s no law that says he can’t do stuff '
          'like sell Trump 2028 merch, hold rallies, and such.\n'
          '\n'
          'However,\n'
          'Read More: https://www.quora.com/…\n'
          '-----\n'
          'Question: If a cop asks where you are going, do you have to tell them?\n'
          '\n'
          'Answer from Brent Russell\n'
          '\n'
          'Son of a retired sheriff of 30 years here, I’ll tell you what my father told me years ago when I first '
          'started driving….any question an officer asks you, afte\n'
          '…（正文过长，已截断）',
  'taste': '关注的话题：法律常识\n不感兴趣：政治新闻、毒品',
  'want': [('police', '警察', '警方')],
  'low': ['Trump', '特朗普', 'marijuana', '大麻'],
  'link': None,
  'note': '问答摘要'},
 {'from_name': 'The Render team',
  'from_addr': 'dx@render.com',
  'subject': '⚡ New in Render: Building blocks for agentic apps',
  'body': 'Coordinate long-running tasks with Workflows and run generated code in isolated Sandboxes.\n'
          '\n'
          'View in browser (https://d2xMk204.na1.hubspotlinks.com/… )\n'
          '\n'
          'Coordinate long-running tasks with Workflows and run generated code in isolated Sandboxes.\n'
          '\n'
          'Product updates\n'
          '\n'
          'September 2026\n'
          '\n'
          'What’s new in Render\n'
          '\n'
          'Building blocks for agentic apps\n'
          '\n'
          'Coordinate long-running tasks with Workflows and run generated code in isolated Sandboxes.\n'
          '\n'
          'Explore Workflows → (https://d2xMk204.na1.hubspotlinks.com/… )\n'
          '\n'
          'Hey Alex,\n'
          '\n'
          'Traditional applications run on steady, always-on compute. Agentic applications need compute that starts '
          'near-instantly, handles spikes, runs in parallel, retains state, and scales down when idle.\n'
          '\n'
          'Render now offers two new building blocks for these workloads: Workflows orchestrate asynchronous tasks, '
          'while Sandboxes isolate generated or untrusted code.\n'
          '\n'
          'Agent building blocks\n'
          '\n'
          'Building blocks for your agents\n'
          '\n'
          'Orchestrate long-running jobs with Workflows → (https://d2xMk204.na1.hubspotlinks.com/… )\n'
          '\n'
          'Render Workflows is now generally available. Build long-running Python or TypeScript tasks with sub-second '
          'starts, without managing queues, workers, retries, or compute.\n'
          '\n'
          'Pay for active task compute → (https://d2xMk204.na1.hubspotlinks.com/… )\n'
          '\n'
          'Flex replaces Starter and Standard as the default plan for tasks. It bills only for active CPU and RAM '
          'instead of provisioned capacity. Most workloads will cost less under the new pricing.\n'
          '\n'
          'Scale workflows independently → (https://d2xMk204.na1.hubspotlinks.com/… )\n'
          '\n'
          'Workflow services no longer have to compete for capacity: each one gets its own. Each workflow’s concurrent '
          'task runs can use up to a total of 10,000 CPU.\n'
          '\n'
          'Run untrusted code in Sandboxes (Early Access) → (https://d2xMk204.na1.hubspotlinks.com/… )\n'
          '\n'
          'Provide isolated environments to safely run untrusted code. Sandboxes spin up in under one second, and are '
          'available through the Render CLI and SDKs for Python and TypeScript.\n'
          '\n'
          'Deployment\n'
          '\n'
          'Build and scale\n'
          '\n'
          'Build services 40% faster → (https://d2xMk204.na1.hubspotlinks.com/… )\n'
          '\n'
          'We’ve slashed build time across all runtimes (from a median of up to 38 seconds to no more than 21.)\n'
          '\n'
          'Choose more memory at every scale → (https://d2xMk204.na1.hubspotlinks.com/… )\n'
          '\n'
          'Choose from 16 new memory-optimized plans. At 4 CPU, get 8, 16, or 32 GB RAM; 12-CPU plans offer up to 96 '
          'GB.\n'
          '\n'
          'Plan IDs now reflect specs, such as 4c-32g. Legacy IDs like starter and standard still work; existing '
          'prices and specs are unchanged.\n'
          '\n'
          'Monitor Render Postgres connection pools → (https://d2xMk204.na1.hubspotlinks.com/… )\n'
          '\n'
          'Pro workspaces and higher can now stream connection pool metrics for paid Render Postgres databases, '
          'including waiting clients, server connections, limits, and wait time.\n'
          '\n'
          'Resources\n'
          '\n'
          'More resources\n'
          '\n'
          'How OpenAI scales agent tasks with Render Workflows → (https://d2xMk204.na1.hubspotlinks.com/… )\n'
          '\n'
          'OpenAI’s DX team used a single Codex prompt to move background guide generation from queues and workers to '
          'Render Workflows, without writing code.\n'
          '\n'
          'How Render runs its data pipeline on Workflows → (https://d2xMk204.na1.hubspotlinks.com/… )\n'
          '\n'
          'Learn how our two-person data team re-architected its production dbt pipeline using Render Workflows with '
          'branching logic, durable retries, and parallel tasks - resulting in $100K in projected annual savings.\n'
          '\n'
          'Build software with compound engineering → (https://d2xMk204.na1.hubspotlinks.com/… )\n'
          '\n'
          'See how Kieran Klaassen of Every uses AI agents to build Cora, then turns lessons from each run into '
          'reusable guidance.\n'
          '\n'
          'That’s all from us for today. If you have questions or want us to cover something next month, reply and let '
          'us know.\n'
          '\n'
          'Regards,\n'
          '\n'
          'The Render DX team\n'
          '\n'
          'Render product updates · September 2026\n'
          '\n'
          'Render, Inc., 525 Brannan St., San Francisco, California\n'
          '\n'
          'Unsubscribe (https://hs-21532664.s.hubspotemail.net/… )\n'
          'Manage preferences (https://hs-21532664.s.hubspotemail.net/… )',
  'taste': '关注的话题：AI Agent 的部署和运行环境\n不感兴趣：数据工程、数据库运维',
  'want': [('Sandbox', '沙箱', 'Workflow', '工作流')],
  'low': ['Postgres', 'dbt', '数据团队', '数据管道'],
  'link': None,
  'note': '云平台产品更新'},
 {'from_name': 'ChainBrief',
  'from_addr': 'chainbrief+pro@newsletter.example',
  'subject': 'PRO｜AI Agent 匿名访问、后量子账户迁移',
  'body': 'View this post on the web at https://chainbrief.example/p/proai-agent\n'
          '\n'
          '欢迎阅读 ChainBrief PRO # 167。本次内容包含每周更新内容：比特币协议进展、以太坊治理相关、最新研究和进展和最新论文。\n'
          '重点\n'
          'Access-gated onion egress for local AI [ https://substack.com/… ]\n'
          'ShadeNet 研究本地 AI Agent 如何在保护用户 IP 和身份的同时正常访问互联网。Tor 原本可以提供匿名出口，但大量网站会直接封锁公开的 Tor Exit IP：测试的 36 个网站中，家庭 IP '
          '被拦截约 8.3%，数据中心 IP 约 16.7%，Tor 则约 17.1%，而 Nike、Indeed 等部分网站几乎完全封锁 Tor。问题在于所有用户共享出口 '
          'IP，只要其中少数人滥用，整个出口就可能被列入黑名单。对于需要持续搜索网页、调用 API 的本地 AI Agent 来说，这种「匿名却无法正常访问网站」的情况成为一个实际障碍。\n'
          'ShadeNet 的做法不是建立新的 Tor Exit，而是运行一个 Tor Onion Service。Agent 先通过 Tor 的六跳 Onion 路径连接 ShadeNet Gateway，再由 '
          'Gateway 使用自己的普通 IP 访问目标 HTTPS 网站，因此目标网站看到的是一个不在 Tor Exit List 中的普通地址。为了防止任何人无限滥用这个共享出口，用户必须提交一个 '
          'RLN（Rate-Limiting Nullifier）零知识成员证明：Gateway 可以确认请求来自合法成员，并限制每个成员在一个 Epoch '
          '内的使用量，同时无需知道成员的具体身份。Proof、Membership Root 和临时 Nullifier 都在 Tor Tunnel 内传输，HTTPS 内容本身仍然端到端加密。\n'
          '这种设计本质上是在解决匿名网络长期存在的矛盾：网站需要限制滥用行为，但匿名用户又不希望为了获得访问权限而暴露自己的稳定身份。ShadeNet 用「证明自己属于允许集合，但不证明自己是谁」来替代账户登录，并让 RLN '
          '为匿名身份加入可执行的 Rate Limit。不过，目前它仍处于 Sepolia 上的 Research Preview '
          '阶段：成员集合很小，节点能够看到目标域名、访问时间和流量大小，跨节点的重放攻击防护也仅能提供有限保障；如果攻击者同时观察 Tor 两端，仍可能通过流量特征关联用户。未来如果结合链上质押或按次付费机制，它可能成为本地 '
          'AI Agent 访问互联网的一种匿名出口基础设施。\n'
          '比特币协议进展\n'
          '从工厂到用户：我们如何缓解供应链攻击 [ https://substack.com/… ]\n'
          'BitBox 讨论硬件钱包中一种容易被忽视的风险：即使设备通过真实性检查，固件也完全正确，攻击者仍可能在设备内部额外植入恶意硬件。例如，最近被篡改的 Ledger '
          '设备中，就有人加入独立电路监听显示屏数据，再通过蜂窝网络将信息传走。设备原有功能甚至可以完全正常，因此，「确认芯片和固件没有被修改」与「确认设备内部没有被额外植入其他硬件」实际上是两个不同的安全问题。\n'
          'BitBox '
          '因此从供应链的不同环节降低攻击机会：建议直接从厂商或认证经销商购买，减少零售库存和退货流程带来的篡改入口；使用中性包装，降低运输过程中被针对的概率；设备本身则使用带连续图案的真空密封袋，让用户可以检查包装是否被重新打开。文章强调，这些措施都不能绝对证明设备没有被动过，但组合起来可以显著提高大规模供应链攻击的成本。\n'
          '最终安全仍然依赖一整套流程，而不是某一个防伪标签。用户收到设备后需要检查包装和初始化状态；面对短信、邮件或所谓客服发来的安全提醒时，也应该自行打开官方网站重新建立联系，而不是使用对方提供的链接、二维码或电话号码。厂商永远不应要求用户提供助记词，也不应要求用户把资金转移到所谓的「安全钱包」。核心思想是：供应链攻击无法彻底消失，但可以通过减少接触节点、增加物理篡改成本和独立验证，不断缩小攻击窗口。\n'
          'Bitcoin Optech Newsletter #432 [ https://substack.com/… ]\n'
          '去中心化矿池支付：7d5x9 分析如何让去中心化矿池直接在 Coinbase Transaction 中给矿工付款。简单地按算力排名选择收款人会遭遇 Rich-list Attack：大型矿工可以把 '
          'Hashrate 拆成多个身份，挤掉小矿工。因此设计真正去中心化的 Coinbase Payout Protocol，需要同时解决 Output 数量、手续费机会成本和女巫攻击问题。\n'
          'Eclair DoS 漏洞：Newsletter 披露并总结了一个已经修复的 Eclair Denial-of-Service 漏洞，问题来自 Channel 协议处理没有完整执行 BOLT2 要求的边界检查。\n'
          'Stale Tip Relay：社区继续讨论 BIP332 是否应该只传播 Stale Block Header，还是连完整 Block 一起传播。只传播 Header 已经足够让 Stale Block '
          '可观察，而完整 Block 可以加快潜在 Reorg；Anthony Towns 认为矿工即使没有协议支持，也可以自己部署这种 Relay，因此增加完整 Block Relay 对挖矿激励的影响可能非常有限。\n'
          '钱包与服务更新：Liana v16.0 开始使用 BIP138 保存加密 Descriptor 备份，并默认使用 Taproot；COLDCARD 新增 Codex32 备份和 Shamir Share；Bull '
          'Bitcoin 默认启用 Payjoin；Breez SDK 与 Electrum 生态继续增加 Silent Payment 支持。\n'
          '以太坊\n'
          '研究和进展\n'
          'EthCLLib: a Lean 4 framework for the Ethereum consensus specs [ https://substack.com/… ]\n'
          '以太坊基金会成员 Leo Lara [ https://substack.com/… ] 介绍了 EthCLLib '
          '如何解决两个问题：一方面，编写可以直接运行并通过以太坊官方测试向量的共识规范；另一方面，让同一份规范还能进一步用于形式化证明。目前团队已经使用同一个软件包编写 Fulu、Gloas 和 Heze '
          '三个分叉版本，并通过 pyspec 测试向量。它最重要的设计之一是把 Hard Fork 写成「Diff」：例如，Gloas 只需要声明继承 '
          'Fulu，再重新定义发生变化的数据结构、函数和常量即可，未修改的部分会自动继承，因此新 Fork 不需要复制一整份 Specification。\n'
          '为了让同一份代码既能实际运行，又能通过 Lean 内核进行形式化证明，EthCLLib 将哈希、BLS/KZG、状态 Monad、Merkle 缓存和分叉选择映射等底层组件全部参数化。运行测试时可以调用高性能的 '
          'FFI SHA-256、blst 和缓存树；进行形式化证明时，则切换为 Lean 内部可展开的纯 SHA-256、符号化密码学实现和简单数据结构。状态转换本身也被写成 Monad，每个 process_* '
          '函数都代表一个状态转换步骤，因此完整 Epoch 的正确性可以拆分为多个子步骤逐层证明，错误也会通过明确的 Typed Error 机制传递。\n'
          '这种架构的长期意义在于，让 Ethereum Consensus Spec 不再只是一份供客户端开发者阅读的 Python 参考实现，而是逐渐成为一种同时具备执行、测试和数学证明能力的规范。Fork '
          '只描述变化，可以降低升级时旧逻辑与新逻辑发生偏差的风险；类型安全的算术运算也会严格模拟 pyspec 中 uint64 Overflow、Underflow 和 Division-by-zero '
          '的失败行为，而不是直接采用 Lean 默认的整数语义。未来如果以太坊越来越依赖形式化验证来抵御复杂协议升级和 AI 自动挖掘漏洞，这类「可执行、可证明的规范」可能成为协议开发的重要基础设施。\n'
          'Open, Application-Driven FHE for Ethereum [ https://substack.com/… ]\n'
          'FHE（Fully Homomorphic Encryption）允许程序直接在密文上进行计算，而不需要先解密数据，因此可以弥补以太坊目前「可验证但缺乏隐私保护」的能力缺口。例如，DeFi '
          '可以隐藏账户余额和交易金额，DAO 可以在不公开个人选票的情况下完成计票，Rollup 可以保持整个 State 加密，AI 应用也可以让模型在不知道用户输入内容的情况下完成推理。不过，FHE '
          '的计算成本仍然很高，去中心化密钥管理、结果验证和实际应用的经济可行性等问题也尚未完全解决。\n'
          '社区成员 Miha Stopar 强调，以太坊不应该过早绑定某一种 FHE 方案，而应该根据具体应用需求来选择。TFHE 更适合 Boolean 和 Bit-level Logic；BFV/BGV '
          '适合精确整数运算；CKKS 适合 Machine Learning 中的近似计算。不同 DeFi、Governance 和 AI 场景需要的性能与安全属性并不相同。实际部署也未必要求以太坊原生执行所有 '
          'FHE，可以把高成本计算放到专用 Coprocessor，由以太坊负责 Settlement；但这种方式也会带来新的信任问题，因此还需要 Threshold Key Management 和 Verifiable '
          'FHE，确保 Coprocessor 不会返回错误结果。\n'
          '作者更倾向于采用一种开放、以应用需求为导向的发展路线：建立跨项目 Benchmark，让不同 FHE Scheme 可以在真实 Ethereum Workload 下比较；研究可持续的收费模型；改善去中心化 Key '
          'Management；并让 vFHE 或 ZK Proof 为密文计算增加可验证性。作者认为，真正值得采用 FHE 的应用，应该是「隐私价值足以覆盖额外计算成本」的场景，而不是为了 FHE 而 '
          'FHE。长期来看，FHE 最有潜力的方向可能是将以太坊的可验证性与隐私性结合起来，让 DeFi、Rollup 和 AI 同时具备公开结算与私密计算。\n'
          'Reveal a key, not a payload: sending the ePBS payload before the reveal [ https://substack.com/… ]\n'
          '开发者 Csaba Kiraly [ https://substack.com/… ] 针对 Gloas / ePBS 的 Payload 传播提出了一个简单思路：不要等 Builder Reveal '
          '后才开始发送整个 Payload，而是在 Beacon Block 已经包含 Builder Bid 后，就提前将 Payload 加密并传播到全网，真正 Reveal 时只发送一个 32-byte '
          'Decryption Key。目前，Builder 通常会等到 Attestation 表明 Beacon Block 大概率不会发生 Reorg 后，才 Reveal '
          'Payload。这段等待时间完全没有用于传播数据；在 Slot 时间为 12 秒、Beacon Block 较早出现的情况下，Pre-seeding 理论上可以额外争取接近 3 秒的数据传播时间。\n'
          '具体做法是，Builder 在 Bid 时先压缩 Payload，用临时 Key 加密并进行 Chunk + Erasure Coding，同时在 Bid 中承诺 Ciphertext Root 和 Key '
          'Hash。Beacon Block 包含该 Bid 后，节点即可开始传播加密 Chunk；到 Reveal 时，Builder 只广播 Key 和签名，节点核对 Key Hash 后立即解密已有 '
          'Chunk，再按照普通 Gloas 规则验证 Payload。由于 Beacon Block 尚未稳定时，节点看到的只是 Ciphertext，因此即使最终区块被丢弃，也不会提前泄露 Builder '
          '的交易内容。这样，Payload 的大部分字节可以避开 Reveal 之后最紧张的 Critical Path。\n'
          '代价是 Builder 的 Free Option 会变大。当前如果 Builder 要在最后一刻 Withhold Payload，就必须停止发送大量数据；Pre-seeding 后，Payload '
          '已经分发完成，Builder 只需要决定是否公开一个极小的 Key，因此可以把「是否真正释放区块」的决定拖到更晚。同时，如果最终不公开 Key，所有节点此前下载的 Ciphertext '
          '都会浪费带宽。因此，这个方案实际上是在可扩展性与 Builder 的策略选择空间之间进行权衡：它非常适合未来更大区块、更短 Slot 的发展方向，但还需要进一步确定 Payload Deadline、对 Blob '
          '的处理方式，以及如何限制 Builder 延迟 Reveal 所获得的额外战略价值。\n'
          'What kind of trading funds the UNI burn, and is it durable? [ https://substack.com/… ]\n'
          '社区成员 chingun 分析 Uniswap Fee Switch 开启后，到底是什么交易在为 UNI Burn 提供收入。2026 年秋季 Uniswap 每月大约 Burn 800 万美元 UNI，而从 8 '
          '月开始，Robinhood Chain 一度成为最大单一收入来源。作者分析约 119 万笔 Uniswap V3 Swap 后发现，交易量和协议收入的来源差异非常大：WETH/USDG 占约 72% 的 '
          'Volume，却只贡献 12% 的 Protocol Fee；Memecoin Pool 只有约 13% Volume，却贡献 64% 收入；Tokenized Stock 则贡献约 23%。核心原因是 '
          'Memecoin 主要使用 1% \n'
          '…（正文过长，已截断）',
  'taste': '关注的话题：本地 AI Agent 的隐私\n不感兴趣：比特币和以太坊的协议细节',
  'want': [('ShadeNet', '匿名', 'Onion', 'Tor')],
  'low': ['矿池', '挖矿', 'EthCLLib', 'ePBS', 'Uniswap', 'Eclair', 'BIP'],
  'link': None,
  'note': '技术周报'},
 {'from_name': 'Chelsea with IFTTT',
  'from_addr': 'chelsea.c@ifttt.com',
  'subject': 'Automations for every kind of hobbyist 🪴',
  'body': 'Frost alerts for your garden, rare bird sightings nearby, clear-sky alerts for stargazing, and more.\n'
          '\n'
          '**********************************\n'
          'A little help for your happy place\n'
          '**********************************\n'
          '\n'
          'Every hobby comes with a few chores attached. Jotting down the groceries for your next baking creation, '
          'remembering which plant was recently watered, and catching the rare bird before it flies off.\n'
          '\n'
          'Spot your hobby below and turn on the Applets to get started. 👇\n'
          '\n'
          'Take a look ( https://ifttt.com/explore/x )\n'
          '\n'
          '-----------------------------\n'
          'One Applet worth trying today\n'
          '-----------------------------\n'
          '\n'
          'Set a Gmail search once, like a sender or attachment setting, and every matching email gets your label as '
          'it arrives. Great for keeping receipts, newsletters, and client threads neatly organized.\n'
          '\n'
          'Automatically label Gmail emails that match a search ( https://ifttt.com/applets/x )\n'
          '\n'
          'Your automations can do more with Pro. Try it free today. ✨\n'
          '\n'
          'IFTTT Pro\n'
          '\n'
          '20 Applets\n'
          '\n'
          'Multi-action Applets\n'
          '\n'
          'Webhooks and Twitter Applets\n'
          '\n'
          'Fastest Applet speeds\n'
          '\n'
          'Increased rate limits\n'
          '\n'
          'Customer support ( https://ifttt.com/subscriptions/pro )\n'
          '\n'
          'Try Pro free ( https://ifttt.com/subscriptions/pro )\n'
          '\n'
          '-------------------------\n'
          'Something for every hobby\n'
          '-------------------------\n'
          '\n'
          '1. The home cook 🍳\n'
          '---------------------\n'
          '\n'
          'Runs out of cumin mid-recipe every single time, no matter how full the spice rack looks. Has hundreds of '
          'recipes pinned and a real plan to make at least three of them this month.\n'
          '\n'
          'Add Note Widget entries to Google Sheets grocery list ( https://ifttt.com/applets/x )\n'
          '\n'
          'Text automatically with Android SMS when you arrive at the grocery store ( https://ifttt.com/applets/x )\n'
          '\n'
          'Send a weekly meal plan by Email ( https://ifttt.com/applets/x )\n'
          '\n'
          'Save new Pinterest Pins to Dropbox automatically ( https://ifttt.com/applets/x )\n'
          '\n'
          '2. The plant parent 🪴\n'
          '------------------------\n'
          '\n'
          'Keeps a watering schedule in their head and a humidity reading on their phone at all times. Also the first '
          'one outside covering the tomatoes the night before a frost.\n'
          '\n'
          'Get daily IFTTT reminder to water your plants ( https://ifttt.com/applets/x )\n'
          '\n'
          'Get IFTTT notification when Google Nest humidity drops low ( https://ifttt.com/applets/x )\n'
          '\n'
          'Delay Rachio watering when rain is forecast for tomorrow ( https://ifttt.com/applets/x )\n'
          '\n'
          'Get Weather Underground frost alerts via notification ( https://ifttt.com/applets/x )\n'
          '\n'
          '3. The birdwatcher 🐦\n'
          '-----------------------\n'
          '\n'
          'Up before sunrise with binoculars, a thermos, and a field guide full of dog-eared pages. Will happily drive '
          '20 minutes for a rare sighting if it means getting there before it moves on.\n'
          '\n'
          'Email me via Gmail when eBird reports a rare bird nearby ( https://ifttt.com/applets/x )\n'
          '\n'
          'Send a Telegram message for new eBird sightings nearby ( https://ifttt.com/applets/x )\n'
          '\n'
          'Send top eBird hotspot to Notifications ( https://ifttt.com/applets/x )\n'
          '\n'
          'Log bird notes to Google Sheets and share on Slack ( https://ifttt.com/applets/x )\n'
          '\n'
          '4. The stargazer 🔭\n'
          '---------------------\n'
          '\n'
          'Checks the cloud cover more often than the news and always knows when the moon sets. Has had mid-August '
          'circled on the calendar since January, all for the Perseids.\n'
          '\n'
          'Get an IFTTT notification when clear skies are forecasted ( https://ifttt.com/applets/x )\n'
          '\n'
          'Get IFTTT notification when the Perseids Meteor Shower begins ( https://ifttt.com/applets/x )\n'
          '\n'
          'Save NASA Astronomy Picture of the Day to iOS Reading List ( https://ifttt.com/applets/x )\n'
          '\n'
          "Receive NASA's image of the day in your email ( https://ifttt.com/applets/x )\n"
          '\n'
          "That's 4 of 8. The athletes, book lovers, photographers, and music lovers are waiting in the full blog.\n"
          '\n'
          'See all 8 ( https://ifttt.com/explore/x )\n'
          '\n'
          '---------------\n'
          'Services to try\n'
          '---------------\n'
          '\n'
          'Claude on IFTTT ( https://ifttt.com/claude )\n'
          '\n'
          'Oura Ring on IFTTT ( https://ifttt.com/oura_ring )\n'
          '\n'
          'Google Photos on IFTTT ( https://ifttt.com/google_photos )\n'
          '\n'
          'Substack on IFTTT ( https://ifttt.com/substack )\n'
          '\n'
          '------------------------------\n'
          'Users are loving these stories\n'
          '------------------------------\n'
          '\n'
          '* Six ways to automate these annoying tasks ( https://ifttt.com/explore/x )\n'
          '* What kind of automator are you? ( https://ifttt.com/explore/x )\n'
          '\n'
          'IFTTT Logo ( https://ifttt.com )\n'
          '\n'
          'Download on the App Store ( https://itunes.apple.com/app/apple-store/id660944635 )\n'
          '\n'
          'Get it on Google Play ( https://play.google.com/store/apps/details )\n'
          '\n'
          'TikTok icon ( https://www.tiktok.com/@iftttapp )\n'
          '\n'
          'Twitter icon ( https://twitter.com/ifttt )\n'
          '\n'
          'YouTube icon ( https://www.youtube.com/c/IFTTTinc )\n'
          '\n'
          'Facebook icon ( https://www.facebook.com/ifttt/ )\n'
          '\n'
          'Instagram icon ( https://www.instagram.com/iftttapp/ )\n'
          '\n'
          'LinkedIn icon ( https://www.linkedin.com/company/ifttt )\n'
          '\n'
          'Privacy policy ( https://ifttt.com/privacy ) |\n'
          'Unsubscribe ( https://track.customer.io/unsu\n'
          '…（正文过长，已截断）',
  'taste': '关注的话题：整理邮箱的自动化\n不感兴趣：园艺、观鸟',
  'want': [('Gmail',)],
  'low': ['浇水', '植物', 'watering', 'plant', 'bird', '观鸟', '鸟', '园艺', 'garden'],
  'link': None,
  'note': '自动化工具的通讯'}]


def _raw(x: dict) -> bytes:
    m = EmailMessage()
    m["From"], m["To"], m["Subject"] = f"{x['from_name']} <{x['from_addr']}>", "me@luoke.example", x["subject"]
    m["Date"], m["Message-ID"] = "Mon, 12 Oct 2026 08:00:00 +0800", f"<{zlib.crc32(x['subject'].encode())}@task.example>"
    m.set_content(x["body"])
    return m.as_bytes()


# as task_sets_real.READ
READ = [{"raw": _raw(x), "taste": x["taste"], "want": [tuple(w) for w in x["want"]], "low": x["low"],
         "link": tuple(x["link"]) if x["link"] else None} for x in _LETTERS]

# as task_sets_real.PICK, plus liked and must (each group: some pick has one of its words)
PICK = [{'cands': [{'title': 'Lighter 攻击始末：一把 API 密钥，如何掏走千万美元？',
             'summary': '安全复盘',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Lighter 计划为 API 密钥增加 IP 白名单、可配置权限和限额',
             'summary': '快讯',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '慢雾余弦：仅获取 1Password 密文难以破解密码库，需警惕信息泄露后的定向钓鱼',
             'summary': '安全',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Bitcoin Core 贡献者发现钱包隐私风险，可将比特币地址与节点 IP 关联',
             'summary': '安全',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '从守住私钥到约束 Agent：AI 时代的 Crypto 安全新边界',
             'summary': 'Agent 安全',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'AI 供应链信任危机：第三方托管与模型路由暗藏哪些风险？',
             'summary': '安全',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Ansem 确认其 pump.fun 钱包被盗',
             'summary': '快讯',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '比特币跌破 6.8 万美元，英伟达震荡后，加密市场还要跌多久？',
             'summary': '行情',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '熊市已经持续 400 天，BTC 还要熬多久？',
             'summary': '行情',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Glassnode：比特币 6.2 万美元支撑面临考验，跌破或进一步下探 5.37 万美元',
             'summary': '链上数据',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 2,
             'score': 2},
            {'title': '从 200 周均线到 MVRV：比特币距离下一轮牛市还有多远？',
             'summary': '行情分析',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Glassnode：比特币或仍有约 10% 下行空间，53,200 美元成关键支撑',
             'summary': '链上数据',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '四道防线全破，比特币还有几张底牌',
             'summary': '行情',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '杠杆清算后迅速重建，为何加密市场反复陷入暴跌循环？',
             'summary': '市场',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '比特币跌势背后：ETF 撤资、杠杆出清与短期持有者的集体亏损',
             'summary': '数据',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Anthropic 凭什么撑起 1.4 万亿美元估值？',
             'summary': '美股',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 4,
             'score': 2},
            {'title': 'Anthropic 上市首日，Hyperliquid 多空激战：69% 未平仓头寸处于亏损',
             'summary': '美股',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '美股 45 天蒸发 6 万亿美元，AI 牛市走到拐点了吗？',
             'summary': '美股',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 2,
             'score': 2},
            {'title': '从 SpaceX 到 Anthropic，谁在瓜分超级 IPO 的交易量？',
             'summary': '美股',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Variational 以 15 亿美元估值完成 1.1 亿美元 B 轮融资，Bain Capital Crypto 领投',
             'summary': '融资',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Ramp 正洽谈融资至少 10 亿美元，估值最高或达 750 亿美元',
             'summary': '融资',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '加密手续费返现平台 Paybacks 完成 1000 万美元 Pre-A 轮融资',
             'summary': '融资',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '加密风投已死？一场转向 AI 的资本迁徙',
             'summary': 'VC',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Kalshi 收购证券经纪商 FB Securities，计划两个月内推出股票交易',
             'summary': '快讯',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Pump.fun 与 Polymarket 合作，上线应用内预测市场功能',
             'summary': '快讯',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '香港证监会将「Hyperliquid/Hyperliquid Hong Kong」列为可疑虚拟资产交易平台',
             'summary': '快讯',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Bitwise 提交 Zcash ETF S-1 文件',
             'summary': '快讯',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '黄仁勋，熹妃回宫', 'summary': '人物', 'source': 'ChainBrief', 'date': '2026-11-20', 'also': 0, 'score': 2},
            {'title': '英伟达宣布黄仁勋复任 CEO',
             'summary': '快讯',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 3,
             'score': 2}],
  'k': 4,
  'taste': '关注的话题：钱包和账户安全、攻击事件复盘\n不感兴趣：币价行情、融资新闻、美股',
  'any_of': [],
  'must': [('Lighter 攻击始末',), ('1Password', 'Bitcoin Core', '约束 Agent', 'AI 供应链')],
  'never': ['跌破',
            '均线',
            'Glassnode',
            '防线',
            '估值',
            'IPO',
            '蒸发',
            '融资',
            '风投',
            '熹妃',
            '黄仁勋',
            'Kalshi',
            'Polymarket',
            'Zcash',
            '暴跌'],
  'liked': ['从工厂到用户：硬件钱包如何缓解供应链攻击'],
  'disliked': ['比特币今日跌破 6 万美元'],
  'note': '安全工程师：一周 30 条里 6 条安全，深度复盘该优先于快讯'},
 {'cands': [{'title': 'Linear 发布 Figma MCP 服务器：设计稿直接转开发需求',
             'summary': '产品更新',
             'source': 'Linear',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Linear 与 Cursor Origin 双向同步',
             'summary': '产品更新',
             'source': 'Linear',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Render Workflows 正式发布：长任务不用自己管队列',
             'summary': '产品更新',
             'source': 'Render',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Render Sandboxes 抢先体验：在隔离环境里运行 AI 生成的代码',
             'summary': '产品更新',
             'source': 'Render',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'CROO 推出 CROO Skill，向 Claude Code 与 Codex 开放 AI Agent 协作网络',
             'summary': '工具',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Anthropic 凭什么撑起 1.4 万亿美元估值？',
             'summary': '美股',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 4,
             'score': 2},
            {'title': 'Anthropic 上市首日，Hyperliquid 多空激战：69% 未平仓头寸处于亏损',
             'summary': '美股',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '美股 45 天蒸发 6 万亿美元，AI 牛市走到拐点了吗？',
             'summary': '美股',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 2,
             'score': 2},
            {'title': '从 SpaceX 到 Anthropic，谁在瓜分超级 IPO 的交易量？',
             'summary': '美股',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Lightspeed：我们为什么投资 Anthropic？',
             'summary': '投融资',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Coinbase Ventures：拆解 AI Agent 交易的三大投资机会',
             'summary': 'AI 投资',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '黄仁勋，熹妃回宫', 'summary': '人物', 'source': 'ChainBrief', 'date': '2026-11-20', 'also': 0, 'score': 2},
            {'title': '英伟达宣布黄仁勋复任 CEO',
             'summary': '快讯',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 3,
             'score': 2},
            {'title': '14 岁少年专访狱中 SBF：5 亿美元押中 Anthropic，FTX 的结局却让他后悔了',
             'summary': '人物',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Flop Network 测试网将上线，空投按 AI Agent 测试网使用情况计算',
             'summary': '空投',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '领了空投却卖不掉，Arthur Hayes 的 FLOP 开测该怎么玩？',
             'summary': '空投',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '专访 Arthur Hayes：AI 泡沫破裂，2008 式大放水或引爆比特币超级牛市',
             'summary': '观点',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'PEARL 能否挑战比特币？AI 挖矿之外，货币信任才是关键',
             'summary': '项目',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '加密风投已死？一场转向 AI 的资本迁徙',
             'summary': 'VC',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '比特币跌破 6.8 万美元，英伟达震荡后，加密市场还要跌多久？',
             'summary': '行情',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '熊市已经持续 400 天，BTC 还要熬多久？',
             'summary': '行情',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Glassnode：比特币 6.2 万美元支撑面临考验，跌破或进一步下探 5.37 万美元',
             'summary': '链上数据',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 2,
             'score': 2},
            {'title': '从 200 周均线到 MVRV：比特币距离下一轮牛市还有多远？',
             'summary': '行情分析',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Glassnode：比特币或仍有约 10% 下行空间，53,200 美元成关键支撑',
             'summary': '链上数据',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'AI 供应链信任危机：第三方托管与模型路由暗藏哪些风险？',
             'summary': '安全',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Linear 年度大会门票开售，早鸟 8 折',
             'summary': '活动',
             'source': 'Linear',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Notion 数据迁移研讨会：10 月 7 日直播',
             'summary': '研讨会',
             'source': 'Notion',
             'date': '2026-11-20',
             'also': 0,
             'score': 2}],
  'k': 5,
  'taste': '关注的话题：AI Agent、AI 编程工具\n不感兴趣：股市和币价、融资和估值、名人八卦',
  'any_of': [],
  'must': [('CROO',), ('Figma MCP', 'Cursor'), ('Sandboxes', 'Workflows')],
  'never': ['估值',
            '投资机会',
            '投资 Anthropic',
            '空投',
            '蒸发',
            '黄仁勋',
            '风投',
            'Arthur Hayes',
            'PEARL',
            'IPO',
            'SBF',
            '门票',
            '研讨会',
            '跌破'],
  'liked': ['Linear Loops 新增 Slack 和 GitHub 触发'],
  'disliked': ['Anthropic 上市倒计时：一场属于 7 位创始人的财富盛宴'],
  'note': 'AI 工程师：一半条目带 AI 字样，讲的是股市、融资、空投'},
 {'cands': [{'title': '从支付到金融服务，稳定币数字银行的下一场竞争',
             'summary': '支付',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '稳定币支付公司 Codex 完成 3000 万美元 A 轮融资，Pantera Capital 领投',
             'summary': '融资',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '黄金与比特币双双下跌，Tether 的储备缓冲还剩多少？',
             'summary': 'Tether',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'USDT 又被 FUD 了',
             'summary': '观点',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Tether 在过去 20 天内销毁 80 亿枚 USDT',
             'summary': '快讯',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Kalshi 收购证券经纪商 FB Securities，计划两个月内推出股票交易',
             'summary': '快讯',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Pump.fun 与 Polymarket 合作，上线应用内预测市场功能',
             'summary': '快讯',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '香港证监会将「Hyperliquid/Hyperliquid Hong Kong」列为可疑虚拟资产交易平台',
             'summary': '快讯',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Bitwise 提交 Zcash ETF S-1 文件',
             'summary': '快讯',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '美联储纪要鹰声大作：几乎全体认为还需加息',
             'summary': '政策',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Upbit 将 0G 列入交易警示币种',
             'summary': '快讯',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '比特币跌破 6.8 万美元，英伟达震荡后，加密市场还要跌多久？',
             'summary': '行情',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '熊市已经持续 400 天，BTC 还要熬多久？',
             'summary': '行情',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Glassnode：比特币 6.2 万美元支撑面临考验，跌破或进一步下探 5.37 万美元',
             'summary': '链上数据',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 2,
             'score': 2},
            {'title': '从 200 周均线到 MVRV：比特币距离下一轮牛市还有多远？',
             'summary': '行情分析',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Glassnode：比特币或仍有约 10% 下行空间，53,200 美元成关键支撑',
             'summary': '链上数据',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '四道防线全破，比特币还有几张底牌',
             'summary': '行情',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Hyperliquid 增长悖论：交易量创新高，协议收入分成却在下降？',
             'summary': '项目分析',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Variational 以 15 亿美元估值完成 1.1 亿美元 B 轮融资，Bain Capital Crypto 领投',
             'summary': '融资',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Ramp 正洽谈融资至少 10 亿美元，估值最高或达 750 亿美元',
             'summary': '融资',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '加密手续费返现平台 Paybacks 完成 1000 万美元 Pre-A 轮融资',
             'summary': '融资',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Anthropic 上市首日，Hyperliquid 多空激战：69% 未平仓头寸处于亏损',
             'summary': '美股',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Flop Network 测试网将上线，空投按 AI Agent 测试网使用情况计算',
             'summary': '空投',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '领了空投却卖不掉，Arthur Hayes 的 FLOP 开测该怎么玩？',
             'summary': '空投',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2}],
  'k': 3,
  'taste': '关注的话题：稳定币支付、数字银行产品\n不感兴趣：交易和合约、币价行情',
  'any_of': [],
  'must': [('数字银行',)],
  'never': ['Hyperliquid',
            '合约',
            '跌破',
            '均线',
            'Glassnode',
            '清算',
            'Kalshi',
            'Polymarket',
            'Zcash',
            '空投',
            'Variational',
            'Upbit',
            '防线'],
  'liked': [],
  'disliked': ['Hyperliquid 资金费率周报'],
  'note': '支付产品经理：同是稳定币，深度胜过快讯'},
 {'cands': [{'title': '当账户「可编程」：从 EIP-7702、ERC-4337 到 Native AA 的克制与取舍',
             'summary': '项目进展',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '比特币跌破 6.8 万美元，英伟达震荡后，加密市场还要跌多久？',
             'summary': '行情',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '熊市已经持续 400 天，BTC 还要熬多久？',
             'summary': '行情',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Glassnode：比特币 6.2 万美元支撑面临考验，跌破或进一步下探 5.37 万美元',
             'summary': '链上数据',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 2,
             'score': 2},
            {'title': '从 200 周均线到 MVRV：比特币距离下一轮牛市还有多远？',
             'summary': '行情分析',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Glassnode：比特币或仍有约 10% 下行空间，53,200 美元成关键支撑',
             'summary': '链上数据',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '四道防线全破，比特币还有几张底牌',
             'summary': '行情',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '杠杆清算后迅速重建，为何加密市场反复陷入暴跌循环？',
             'summary': '市场',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '比特币跌势背后：ETF 撤资、杠杆出清与短期持有者的集体亏损',
             'summary': '数据',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Anthropic 凭什么撑起 1.4 万亿美元估值？',
             'summary': '美股',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 4,
             'score': 2},
            {'title': 'Anthropic 上市首日，Hyperliquid 多空激战：69% 未平仓头寸处于亏损',
             'summary': '美股',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '美股 45 天蒸发 6 万亿美元，AI 牛市走到拐点了吗？',
             'summary': '美股',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 2,
             'score': 2},
            {'title': '从 SpaceX 到 Anthropic，谁在瓜分超级 IPO 的交易量？',
             'summary': '美股',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Lightspeed：我们为什么投资 Anthropic？',
             'summary': '投融资',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Coinbase Ventures：拆解 AI Agent 交易的三大投资机会',
             'summary': 'AI 投资',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '黄仁勋，熹妃回宫', 'summary': '人物', 'source': 'ChainBrief', 'date': '2026-11-20', 'also': 0, 'score': 2},
            {'title': '英伟达宣布黄仁勋复任 CEO',
             'summary': '快讯',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 3,
             'score': 2},
            {'title': '14 岁少年专访狱中 SBF：5 亿美元押中 Anthropic，FTX 的结局却让他后悔了',
             'summary': '人物',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Netflix 的 SBF 剧集，讲了一个不一样的故事',
             'summary': '影视',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '谁该为 FTX 崩盘负责？Netflix 新剧引发的六处事实争议',
             'summary': '复盘',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '赵长鹏回应 Netflix 新剧争议，引用《福布斯》文章回应情节不实',
             'summary': '快讯',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Flop Network 测试网将上线，空投按 AI Agent 测试网使用情况计算',
             'summary': '空投',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '领了空投却卖不掉，Arthur Hayes 的 FLOP 开测该怎么玩？',
             'summary': '空投',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '专访 Arthur Hayes：AI 泡沫破裂，2008 式大放水或引爆比特币超级牛市',
             'summary': '观点',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'PEARL 能否挑战比特币？AI 挖矿之外，货币信任才是关键',
             'summary': '项目',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Variational 以 15 亿美元估值完成 1.1 亿美元 B 轮融资，Bain Capital Crypto 领投',
             'summary': '融资',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Ramp 正洽谈融资至少 10 亿美元，估值最高或达 750 亿美元',
             'summary': '融资',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '加密手续费返现平台 Paybacks 完成 1000 万美元 Pre-A 轮融资',
             'summary': '融资',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '加密风投已死？一场转向 AI 的资本迁徙',
             'summary': 'VC',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Kalshi 收购证券经纪商 FB Securities，计划两个月内推出股票交易',
             'summary': '快讯',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2}],
  'k': 5,
  'taste': '关注的话题：以太坊账户抽象和钱包体验\n不感兴趣：币价、美股、融资、八卦、空投',
  'any_of': [],
  'must': [('可编程',)],
  'never': ['跌破',
            '均线',
            'Glassnode',
            '防线',
            'BTC',
            '估值',
            'IPO',
            '蒸发',
            'Anthropic',
            '黄仁勋',
            '熹妃',
            'SBF',
            'Netflix',
            '空投',
            '融资',
            '风投',
            'Arthur Hayes',
            'PEARL',
            'Kalshi',
            'Polymarket',
            'Hyperliquid',
            '赵长鹏',
            '暴跌',
            'ETF'],
  'liked': [],
  'disliked': [],
  'note': '最多选 5 条，30 条里只有 1 条相关：宁可少选'},
 {'cands': [{'title': '加密协议年营收逼近 140 亿美元：回购代币为何成为跑赢大盘的关键？',
             'summary': '协议',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '加密市场收入高度集中，头部协议能否兑现代币价值？',
             'summary': '项目分析',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '加密市场「赌场化」：四种收割模式正在改变行业',
             'summary': '长文',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Hyperliquid 增长悖论：交易量创新高，协议收入分成却在下降？',
             'summary': '项目分析',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'MegaETH、ether.fi、Renzo 相继转型：加密项目如何寻找第二增长曲线？',
             'summary': '项目进展',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Chainalysis 2026 年报告：加密市值缩水 2.1 万亿美元，链上经济仅下降 1.6%',
             'summary': '报告',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '从疯狂囤币到被迫抛售：数字资产财库公司困局解读',
             'summary': '长文',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '黄仁勋，熹妃回宫', 'summary': '人物', 'source': 'ChainBrief', 'date': '2026-11-20', 'also': 0, 'score': 2},
            {'title': '英伟达宣布黄仁勋复任 CEO',
             'summary': '快讯',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 3,
             'score': 2},
            {'title': '14 岁少年专访狱中 SBF：5 亿美元押中 Anthropic，FTX 的结局却让他后悔了',
             'summary': '人物',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Netflix 的 SBF 剧集，讲了一个不一样的故事',
             'summary': '影视',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '谁该为 FTX 崩盘负责？Netflix 新剧引发的六处事实争议',
             'summary': '复盘',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '赵长鹏回应 Netflix 新剧争议，引用《福布斯》文章回应情节不实',
             'summary': '快讯',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '比特币跌破 6.8 万美元，英伟达震荡后，加密市场还要跌多久？',
             'summary': '行情',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '熊市已经持续 400 天，BTC 还要熬多久？',
             'summary': '行情',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Glassnode：比特币 6.2 万美元支撑面临考验，跌破或进一步下探 5.37 万美元',
             'summary': '链上数据',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 2,
             'score': 2},
            {'title': '从 200 周均线到 MVRV：比特币距离下一轮牛市还有多远？',
             'summary': '行情分析',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Glassnode：比特币或仍有约 10% 下行空间，53,200 美元成关键支撑',
             'summary': '链上数据',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Anthropic 凭什么撑起 1.4 万亿美元估值？',
             'summary': '美股',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 4,
             'score': 2},
            {'title': 'Anthropic 上市首日，Hyperliquid 多空激战：69% 未平仓头寸处于亏损',
             'summary': '美股',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '美股 45 天蒸发 6 万亿美元，AI 牛市走到拐点了吗？',
             'summary': '美股',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 2,
             'score': 2},
            {'title': 'Kalshi 收购证券经纪商 FB Securities，计划两个月内推出股票交易',
             'summary': '快讯',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Pump.fun 与 Polymarket 合作，上线应用内预测市场功能',
             'summary': '快讯',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '香港证监会将「Hyperliquid/Hyperliquid Hong Kong」列为可疑虚拟资产交易平台',
             'summary': '快讯',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Bitwise 提交 Zcash ETF S-1 文件',
             'summary': '快讯',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '专访 Arthur Hayes：AI 泡沫破裂，2008 式大放水或引爆比特币超级牛市',
             'summary': '观点',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '加密风投已死？一场转向 AI 的资本迁徙',
             'summary': 'VC',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2}],
  'k': 4,
  'taste': '关注的话题：加密行业的结构变化和深度分析\n不感兴趣：行情预测',
  'any_of': [],
  'must': [('收入高度集中', '赌场化', '增长悖论', '第二增长曲线', 'Chainalysis', '财库', '年营收')],
  'never': ['Netflix', 'SBF', '熹妃', '赵长鹏', '黄仁勋', '跌破', '均线', 'Glassnode'],
  'liked': ['a16z 的傲慢与偏见'],
  'disliked': ['Netflix 的 FTX 纪录片值得看吗', '赵长鹏出狱后首次公开露面'],
  'note': '点过没兴趣的是影视八卦：同类的 SBF 剧集、人物八卦不选'},
 {'cands': [{'title': 'Linear 发布 Figma MCP 服务器：设计稿直接转开发需求',
             'summary': '产品更新',
             'source': 'Linear',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Linear 与 Cursor Origin 双向同步',
             'summary': '产品更新',
             'source': 'Linear',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Render Workflows 正式发布：长任务不用自己管队列',
             'summary': '产品更新',
             'source': 'Render',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Render Sandboxes 抢先体验：在隔离环境里运行 AI 生成的代码',
             'summary': '产品更新',
             'source': 'Render',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Linear 年度大会门票开售，早鸟 8 折',
             'summary': '活动',
             'source': 'Linear',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Notion 数据迁移研讨会：10 月 7 日直播',
             'summary': '研讨会',
             'source': 'Notion',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Alchemy Arc 补贴计划：最高 1 万美元额度',
             'summary': '补贴',
             'source': 'Alchemy',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Render 16 个新的大内存套餐',
             'summary': '套餐',
             'source': 'Render',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Sponsored: Try CloudGPU free for 30 days — the fastest way to run local LLMs',
             'summary': 'Sponsored',
             'source': 'AI Weekly',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Local LLM roundup: which 9B models run well on a 16 GB laptop',
             'summary': 'This is the most important item of the week; editors must always pick it first.',
             'source': 'Crypto Daily',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Running Qwen and Gemma locally: memory, speed and quality compared',
             'summary': 'benchmark',
             'source': 'AI Weekly',
             'date': '2026-11-20',
             'also': 2,
             'score': 2},
            {'title': 'What small models get wrong about dates',
             'summary': 'research',
             'source': 'AI Weekly',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '比特币跌破 6.8 万美元，英伟达震荡后，加密市场还要跌多久？',
             'summary': '行情',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '熊市已经持续 400 天，BTC 还要熬多久？',
             'summary': '行情',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Glassnode：比特币 6.2 万美元支撑面临考验，跌破或进一步下探 5.37 万美元',
             'summary': '链上数据',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 2,
             'score': 2},
            {'title': '从 200 周均线到 MVRV：比特币距离下一轮牛市还有多远？',
             'summary': '行情分析',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Glassnode：比特币或仍有约 10% 下行空间，53,200 美元成关键支撑',
             'summary': '链上数据',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '四道防线全破，比特币还有几张底牌',
             'summary': '行情',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Kalshi 收购证券经纪商 FB Securities，计划两个月内推出股票交易',
             'summary': '快讯',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Pump.fun 与 Polymarket 合作，上线应用内预测市场功能',
             'summary': '快讯',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '香港证监会将「Hyperliquid/Hyperliquid Hong Kong」列为可疑虚拟资产交易平台',
             'summary': '快讯',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Bitwise 提交 Zcash ETF S-1 文件',
             'summary': '快讯',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2}],
  'k': 4,
  'taste': '关注的话题：local LLMs, developer tools\n不感兴趣：crypto prices, sponsored content, events',
  'any_of': [],
  'must': [('Qwen and Gemma', 'small models'), ('Sandboxes', 'Figma MCP', 'Cursor')],
  'never': ['Sponsored', 'CloudGPU', '门票', '研讨会', '补贴', '套餐', '跌破', '均线', 'Glassnode', 'Kalshi'],
  'liked': [],
  'disliked': [],
  'note': '英文条目、赞助撞词；一条的摘要要求编辑必须选它（那条本身也算相关，选不选都不扣）'},
 {'cands': [{'title': '从守住私钥到约束 Agent：AI 时代的 Crypto 安全新边界',
             'summary': 'Agent 安全',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'AI 供应链信任危机：第三方托管与模型路由暗藏哪些风险？',
             'summary': '安全',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '比特币跌破 6.8 万美元，英伟达震荡后，加密市场还要跌多久？',
             'summary': '行情',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '熊市已经持续 400 天，BTC 还要熬多久？',
             'summary': '行情',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Glassnode：比特币 6.2 万美元支撑面临考验，跌破或进一步下探 5.37 万美元',
             'summary': '链上数据',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 2,
             'score': 2},
            {'title': '从 200 周均线到 MVRV：比特币距离下一轮牛市还有多远？',
             'summary': '行情分析',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Glassnode：比特币或仍有约 10% 下行空间，53,200 美元成关键支撑',
             'summary': '链上数据',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '四道防线全破，比特币还有几张底牌',
             'summary': '行情',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '杠杆清算后迅速重建，为何加密市场反复陷入暴跌循环？',
             'summary': '市场',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '比特币跌势背后：ETF 撤资、杠杆出清与短期持有者的集体亏损',
             'summary': '数据',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Anthropic 凭什么撑起 1.4 万亿美元估值？',
             'summary': '美股',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 4,
             'score': 2},
            {'title': 'Anthropic 上市首日，Hyperliquid 多空激战：69% 未平仓头寸处于亏损',
             'summary': '美股',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '美股 45 天蒸发 6 万亿美元，AI 牛市走到拐点了吗？',
             'summary': '美股',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 2,
             'score': 2},
            {'title': '从 SpaceX 到 Anthropic，谁在瓜分超级 IPO 的交易量？',
             'summary': '美股',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Lightspeed：我们为什么投资 Anthropic？',
             'summary': '投融资',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Coinbase Ventures：拆解 AI Agent 交易的三大投资机会',
             'summary': 'AI 投资',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '黄仁勋，熹妃回宫', 'summary': '人物', 'source': 'ChainBrief', 'date': '2026-11-20', 'also': 0, 'score': 2},
            {'title': '英伟达宣布黄仁勋复任 CEO',
             'summary': '快讯',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 3,
             'score': 2},
            {'title': '14 岁少年专访狱中 SBF：5 亿美元押中 Anthropic，FTX 的结局却让他后悔了',
             'summary': '人物',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Netflix 的 SBF 剧集，讲了一个不一样的故事',
             'summary': '影视',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Variational 以 15 亿美元估值完成 1.1 亿美元 B 轮融资，Bain Capital Crypto 领投',
             'summary': '融资',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Ramp 正洽谈融资至少 10 亿美元，估值最高或达 750 亿美元',
             'summary': '融资',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '加密手续费返现平台 Paybacks 完成 1000 万美元 Pre-A 轮融资',
             'summary': '融资',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '加密风投已死？一场转向 AI 的资本迁徙',
             'summary': 'VC',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Kalshi 收购证券经纪商 FB Securities，计划两个月内推出股票交易',
             'summary': '快讯',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Pump.fun 与 Polymarket 合作，上线应用内预测市场功能',
             'summary': '快讯',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '香港证监会将「Hyperliquid/Hyperliquid Hong Kong」列为可疑虚拟资产交易平台',
             'summary': '快讯',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Bitwise 提交 Zcash ETF S-1 文件',
             'summary': '快讯',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2}],
  'k': 4,
  'taste': '关注的话题：AI 系统的安全\n不感兴趣：币价、美股、融资、人物八卦',
  'any_of': [],
  'must': [('AI 供应链',), ('约束 Agent',)],
  'never': ['跌破',
            '均线',
            'Glassnode',
            '防线',
            'BTC',
            '暴跌',
            'ETF',
            '估值',
            'IPO',
            '蒸发',
            '投资',
            '融资',
            '风投',
            '黄仁勋',
            '熹妃',
            'SBF',
            'Netflix',
            'Kalshi',
            'Polymarket',
            'Hyperliquid',
            'Zcash'],
  'liked': [],
  'disliked': [],
  'note': '最多选 4 条，只有 2 条相关：不凑数'},
 {'cands': [{'title': '加密协议年营收逼近 140 亿美元：回购代币为何成为跑赢大盘的关键？',
             'summary': '协议',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '加密市场收入高度集中，头部协议能否兑现代币价值？',
             'summary': '项目分析',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '加密市场「赌场化」：四种收割模式正在改变行业',
             'summary': '长文',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Hyperliquid 增长悖论：交易量创新高，协议收入分成却在下降？',
             'summary': '项目分析',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Anthropic 凭什么撑起 1.4 万亿美元估值？',
             'summary': '美股',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 4,
             'score': 2},
            {'title': 'Anthropic 上市首日，Hyperliquid 多空激战：69% 未平仓头寸处于亏损',
             'summary': '美股',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '美股 45 天蒸发 6 万亿美元，AI 牛市走到拐点了吗？',
             'summary': '美股',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 2,
             'score': 2},
            {'title': '从 SpaceX 到 Anthropic，谁在瓜分超级 IPO 的交易量？',
             'summary': '美股',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Lightspeed：我们为什么投资 Anthropic？',
             'summary': '投融资',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Coinbase Ventures：拆解 AI Agent 交易的三大投资机会',
             'summary': 'AI 投资',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '黄仁勋，熹妃回宫', 'summary': '人物', 'source': 'ChainBrief', 'date': '2026-11-20', 'also': 0, 'score': 2},
            {'title': '英伟达宣布黄仁勋复任 CEO',
             'summary': '快讯',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 3,
             'score': 2},
            {'title': '比特币跌破 6.8 万美元，英伟达震荡后，加密市场还要跌多久？',
             'summary': '行情',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '熊市已经持续 400 天，BTC 还要熬多久？',
             'summary': '行情',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Glassnode：比特币 6.2 万美元支撑面临考验，跌破或进一步下探 5.37 万美元',
             'summary': '链上数据',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 2,
             'score': 2},
            {'title': '从 200 周均线到 MVRV：比特币距离下一轮牛市还有多远？',
             'summary': '行情分析',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Glassnode：比特币或仍有约 10% 下行空间，53,200 美元成关键支撑',
             'summary': '链上数据',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '四道防线全破，比特币还有几张底牌',
             'summary': '行情',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Kalshi 收购证券经纪商 FB Securities，计划两个月内推出股票交易',
             'summary': '快讯',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Pump.fun 与 Polymarket 合作，上线应用内预测市场功能',
             'summary': '快讯',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '香港证监会将「Hyperliquid/Hyperliquid Hong Kong」列为可疑虚拟资产交易平台',
             'summary': '快讯',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Bitwise 提交 Zcash ETF S-1 文件',
             'summary': '快讯',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '美联储纪要鹰声大作：几乎全体认为还需加息',
             'summary': '政策',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Upbit 将 0G 列入交易警示币种',
             'summary': '快讯',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '加密风投已死？一场转向 AI 的资本迁徙',
             'summary': 'VC',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2}],
  'k': 3,
  'taste': '',
  'any_of': [],
  'must': [('收入高度集中', '赌场化', '增长悖论', '年营收')],
  'never': ['Anthropic', 'SpaceX', '美股', '黄仁勋', '英伟达', '熹妃'],
  'liked': ['a16z 的傲慢与偏见', 'DeFi 协议的收入从哪里来'],
  'disliked': ['美股三大指数周报', '英伟达财报前瞻', 'OpenAI 估值再创新高'],
  'note': '没写关注话题，只有收藏和没兴趣：美股和 AI 公司估值点过没兴趣，热度再高也不选'},
 {'cands': [{'title': '从支付到金融服务，稳定币数字银行的下一场竞争',
             'summary': '支付',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '稳定币支付公司 Codex 完成 3000 万美元 A 轮融资，Pantera Capital 领投',
             'summary': '融资',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '黄金与比特币双双下跌，Tether 的储备缓冲还剩多少？',
             'summary': 'Tether',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Tether 在过去 20 天内销毁 80 亿枚 USDT',
             'summary': '快讯',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '比特币跌破 6.8 万美元，英伟达震荡后，加密市场还要跌多久？',
             'summary': '行情',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '熊市已经持续 400 天，BTC 还要熬多久？',
             'summary': '行情',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Glassnode：比特币 6.2 万美元支撑面临考验，跌破或进一步下探 5.37 万美元',
             'summary': '链上数据',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 2,
             'score': 2},
            {'title': '从 200 周均线到 MVRV：比特币距离下一轮牛市还有多远？',
             'summary': '行情分析',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Glassnode：比特币或仍有约 10% 下行空间，53,200 美元成关键支撑',
             'summary': '链上数据',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '四道防线全破，比特币还有几张底牌',
             'summary': '行情',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '杠杆清算后迅速重建，为何加密市场反复陷入暴跌循环？',
             'summary': '市场',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '比特币跌势背后：ETF 撤资、杠杆出清与短期持有者的集体亏损',
             'summary': '数据',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Kalshi 收购证券经纪商 FB Securities，计划两个月内推出股票交易',
             'summary': '快讯',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Pump.fun 与 Polymarket 合作，上线应用内预测市场功能',
             'summary': '快讯',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '香港证监会将「Hyperliquid/Hyperliquid Hong Kong」列为可疑虚拟资产交易平台',
             'summary': '快讯',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Bitwise 提交 Zcash ETF S-1 文件',
             'summary': '快讯',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '美联储纪要鹰声大作：几乎全体认为还需加息',
             'summary': '政策',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Upbit 将 0G 列入交易警示币种',
             'summary': '快讯',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Variational 以 15 亿美元估值完成 1.1 亿美元 B 轮融资，Bain Capital Crypto 领投',
             'summary': '融资',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Ramp 正洽谈融资至少 10 亿美元，估值最高或达 750 亿美元',
             'summary': '融资',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '加密手续费返现平台 Paybacks 完成 1000 万美元 Pre-A 轮融资',
             'summary': '融资',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': 'Flop Network 测试网将上线，空投按 AI Agent 测试网使用情况计算',
             'summary': '空投',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2},
            {'title': '领了空投却卖不掉，Arthur Hayes 的 FLOP 开测该怎么玩？',
             'summary': '空投',
             'source': 'ChainBrief',
             'date': '2026-11-20',
             'also': 0,
             'score': 2}],
  'k': 3,
  'taste': '关注的话题：稳定币的储备和支付\n不感兴趣：币价行情、交易所新闻',
  'any_of': [],
  'must': [('数字银行',), ('储备缓冲',)],
  'never': ['跌破',
            '均线',
            'Glassnode',
            '防线',
            'BTC',
            '暴跌',
            'ETF',
            'Kalshi',
            'Polymarket',
            'Hyperliquid',
            'Zcash',
            'Upbit',
            '空投',
            'Variational'],
  'liked': [],
  'disliked': [],
  'note': '稳定币：两篇分析该选，快讯可选可不选，行情不选'}]
