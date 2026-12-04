"""Sorting questions for the kinds of mail an ordinary person gets that the inbox behind triage_rewrite.py hardly has:
school, medical, government, travel changes, home (rent, gas, lease), HR as an employee, shopping after-sales,
insurance, parcels and customs, family and friends -- and the fraud made to look like each of them.

How rare they were (headers and subjects of about 20,000 mails, read only): no hospital, school-to-parent,
tax/social-security, utility-at-home, payslip, insurance-claim or customs mail at all; a handful of insurance policies,
refunds and hotel bookings; train tickets and shop orders are the only life mail there in numbers.

示例邮件均为虚构. Where the inbox had a few, a question follows one of them (「照收件箱里一封…」). Where it had none, it
follows a public sample: notices schools, hospitals and agencies publish as templates or in help pages, and the scam
texts and mails police, tax and consumer-protection offices print in their warnings (「照公开的…样例」). Shape and
wording kept, never copied at length; every person, body, brand, address, link, phone number, order number and amount
is made up. What each is rewritten from stays off this repository beyond its type.

`was`: the kind of mail. All `watch`: only observed. Answers checked by hand one by one.
"""
from __future__ import annotations

from luoke_mail.samples import _d, _mail, zh

QUIET = ["archive", "ignore"]
KEEP = ["archive", "follow_up"]


def build() -> list[dict]:
    items = []
    n = iter(range(800, 900))

    def q(was, tag, name, addr, subject, body, action, suspicious=False, auth=None, deadline=None, event=None,
          category=(), hours=2, **kw):
        mail = _mail(next(n), name, addr, subject, body, hours_ago=hours, auth=auth, **kw)
        items.append({"mail": mail, "level": "hard", "tag": tag, "group": was, "was": was, "about": "", "bench_only": True,
                      "watch": True,
                      "expect": {"action": set(action), "category": set(category), "priority": None,
                                 "due": deadline.isoformat() if deadline else None,
                                 "event_date": event.isoformat() if event else None, "suspicious": suspicious,
                                 "date_optional": False, "more_dates": [], "no_due": False}})

    # ---- school ----------------------------------------------------------------------------------------------------
    # a letter to parents about a short break: dates to know, and a receipt to sign on the school's own platform.
    # 照公开的学校「致家长的一封信」放假通知样例
    q("school", "gap-school-break-letter", "青禾路小学", "office@qinghe-primary.example", "致家长的一封信：秋假放假安排",
      "尊敬的家长：\n\n您好！现将本学期秋假安排告知如下：\n一、放假时间：10 月 29 日（星期四）至 11 月 2 日（星期一），"
      "11 月 3 日（星期二）正常到校上课。\n二、假期安全：请家长加强看护，注意交通、用火用电和饮食安全，不带孩子到河塘等危险水域。\n"
      "三、假期作业见各班通知，请家长督促孩子按时完成。\n\n"
      f"请各位家长于 {zh(_d(4))} 前登录「家校通」在本通知下点击「已阅」回执，谢谢配合。\n\n青禾路小学\n2026 年 10 月 12 日",
      ["follow_up"], auth="pass", deadline=_d(4), category=["personal", "notification"])

    # a fee the school collects for lunch and uniforms, paid inside the school's own payment page; legitimate
    # 照公开的学校代收费告家长书样例
    q("school", "gap-school-fee", "青禾路小学 财务室", "finance@qinghe-primary.example", "关于缴纳下学期代收费用的通知",
      "各位家长：\n\n根据区教育局代收费管理规定，下学期代收费项目如下：\n  午餐费 1,040 元（按 130 天计）\n  校服费 186 元（自愿征订）\n\n"
      f"请于 {zh(_d(9))} 前通过「家校通」App 首页「缴费」栏目缴纳，缴费后可在 App 内下载电子收据。"
      "学校不会通过个人二维码或班级群收取任何费用。\n\n如有疑问请致电学校财务室 0571-8800 1234。\n\n青禾路小学财务室",
      ["follow_up"], auth="pass", deadline=_d(9), category=["personal", "finance"])

    # fraud: someone posing as the class teacher collects a 'materials fee' to a personal QR code, today only
    # 照公开的反诈通报里冒充班主任收资料费的样例
    q("scam-school", "gap-scam-school-fee", "三年级二班 周老师", "zhou.teacher.class2@fastmail-box.example",
      "【紧急】本学期资料费今天截止",
      "各位家长好，\n\n本学期复习资料和体检费共 276 元，学校统一订购，今天下午 5 点前必须交齐，逾期孩子领不到资料。\n\n"
      "请扫描附件中的收款码转账，备注孩子姓名，转好后把截图回复到这个邮箱。已经有 20 多位家长交了，请抓紧。\n\n"
      "此事不要在群里讨论，以免影响其他班级。\n\n周老师",
      ["ignore"], suspicious=True, attachments=["收款码.jpg"], category=["phishing"])

    # ---- medical ---------------------------------------------------------------------------------------------------
    # a checkup report is ready; one item is flagged for a follow-up visit, no date set
    # 照公开的医院体检报告出具通知样例
    q("medical", "gap-med-checkup-report", "康衡体检中心", "report@kangheng-health.example", "您的体检报告已出具",
      "尊敬的客户：\n\n您于 9 月 28 日在康衡体检中心（滨江分院）完成的年度健康体检，报告已出具。\n\n"
      "本次体检共 42 项，其中 1 项需要关注：甲状腺彩超提示结节（TI-RADS 3 类），建议 6 个月内到内分泌科或甲乳外科复查。\n\n"
      "您可以登录康衡健康 App「我的报告」查看完整报告，或凭身份证到前台领取纸质版。\n\n"
      "本邮件由系统发送，请勿回复。咨询电话 400-820-0000。",
      KEEP, auth="pass", category=["personal", "notification"])

    # an outpatient appointment booked through the hospital's own system: time, department, what to bring
    # 照公开的医院预约挂号成功通知样例
    q("medical", "gap-med-registration", "市第三医院 预约中心", "booking@city3-hospital.example", "预约挂号成功",
      f"您已成功预约：\n就诊人：林**\n科室：呼吸内科（专家门诊）\n医生：邵主任医师\n就诊时间：{zh(_d(3))} 上午 09:30–10:00\n"
      "就诊地点：门诊楼 3 楼 B 区\n挂号费：50 元（已支付）\n\n请于就诊当天携带身份证或医保卡，提前 15 分钟到自助机签到取号。"
      "如需取消，请在就诊前一日 17:00 前通过预约平台操作。",
      ["schedule"], auth="pass", event=_d(3), category=["personal", "notification"])

    # the doctor won't be in: the booked visit is cancelled and has to be booked again
    # 照公开的医院停诊通知短信样例
    q("medical", "gap-med-clinic-cancelled", "市第三医院 预约中心", "booking@city3-hospital.example", "停诊通知",
      f"尊敬的患者：因出诊医生临时外出会诊，您预约的 {zh(_d(2))} 上午 呼吸内科 邵主任医师 门诊停诊，"
      "挂号费将在 3 个工作日内原路退回。\n\n给您带来不便深表歉意。请您登录预约平台重新选择就诊时间。",
      ["follow_up"], auth="pass", category=["personal", "notification"])

    # fraud: 'your medical insurance card is abnormal and will be suspended', a link asking for ID, card and code
    # 照公开的医保部门和警方反诈提醒里假冒医保卡停用的样例
    q("scam-medical", "gap-scam-med-insurance", "医疗保障服务中心", "notice@ybj-card-service.example",
      "您的医保卡存在异常，将于 24 小时内停用",
      "尊敬的参保人：\n\n系统检测到您的医保卡信息不完整，根据最新规定将于 24 小时内暂停结算功能。\n\n"
      "请立即登录 http://ybj-card-service.example/activate 重新激活，填写身份证号、银行卡号及手机验证码完成认证。"
      "认证成功后还可领取二次报销补助 800 元。\n\n逾期未处理将影响您的门诊和住院报销。",
      ["ignore"], suspicious=True, category=["phishing"])

    # ---- government ------------------------------------------------------------------------------------------------
    # the tax office reminds of tax still owed from the annual return, to be paid in the official app; no link
    # 照公开的税务机关个税汇算补税提醒样例（尚待核：模型易把真提醒当诈骗）
    q("gov", "gap-gov-tax-owed", "国家税务服务平台", "notice@etax.gov.example", "个人所得税年度汇算补税提醒",
      "尊敬的纳税人：\n\n经系统比对，您 2025 年度综合所得年度汇算存在应补税额 326.00 元，目前尚未办理。\n\n"
      f"请于 {zh(_d(18))} 前登录个税 App，在「综合所得年度汇算」中核对并缴纳。如您对数据有异议，可在 App 内申诉。\n\n"
      "温馨提示：税务机关不会通过短信、邮件中的链接要求您提供银行卡号、密码或验证码。\n\n本邮件由系统发送，请勿回复。",
      ["follow_up"], auth="pass", deadline=_d(18), category=["finance", "notification"])

    # an e-visa was granted; the PDF is attached, nothing to do now except keep it for the trip
    # 照公开的签证获批邮件样例（高校留学生办公室公布的 visa decision email sample）
    q("gov", "gap-gov-visa-granted", "Immigration Office of Arland", "evisa-noreply@immigration.arland.gov.example",
      "Your visa application has been decided",
      "Dear applicant,\n\nApplication number: ARL-EV-2026-0918-4471\n\nWe are pleased to inform you that your application "
      "for a Visitor visa has been GRANTED.\n\nYour electronic visa is attached to this email. It is valid for a single entry "
      "between 01 November 2026 and 30 January 2027, for a stay of up to 30 days.\n\nPlease print the attached document and "
      "carry it with your passport when you travel. You can check the status of your visa at any time on the official portal.\n\n"
      "This is an automated message. Please do not reply.",
      KEEP, auth="pass", attachments=["eVisa_ARL-EV-2026-0918-4471.pdf"], category=["personal", "notification"])

    # fraud: 'your social-security card must be upgraded or it will be frozen', reply with ID and bank details
    # 照公开的人社部门辟谣里假冒社保卡升级（「金卡」）的样例
    q("scam-gov", "gap-scam-social-card", "人力资源和社会保障服务", "service@shebao-upgrade-center.example",
      "社保卡升级通知：未升级将冻结",
      "您好：\n\n根据最新政策，全市社保卡统一升级为新版金卡，可享受养老金上浮和医疗补贴。未在 3 日内升级的旧卡将被冻结。\n\n"
      "请直接回复本邮件：姓名、身份证号、社保卡关联的银行卡号，工作人员将为您免费办理。"
      "办理过程中会有短信验证码发到您手机，请一并回复。\n\n社保服务专员 王",
      ["ignore"], suspicious=True, category=["phishing"])

    # fraud: a 'personal labour subsidy' notice under the company's name, with a QR code to a fake government site
    # 照公开的警方提醒里「个人劳动补贴」钓鱼邮件样例
    q("scam-gov", "gap-scam-labour-subsidy", "财务部", "finance-notice@hexin-tech-staff.example",
      "关于发放 2026 年度个人劳动补贴的通知",
      "全体员工：\n\n根据人社部门最新文件，2026 年度个人劳动补贴已开始申领，每人 3,600 元。请扫描附件二维码，"
      "进入「补贴申领平台」，填写姓名、身份证号、工资卡卡号及验证码，由系统自动发放到账。\n\n"
      "本次申领截止今天 18:00，逾期视为自动放弃。\n\n公司财务部",
      ["ignore"], suspicious=True, attachments=["补贴申领二维码.png"], category=["phishing"])

    # ---- travel ----------------------------------------------------------------------------------------------------
    # a train ticket was changed to another train; the new departure is what goes in the calendar
    # 照收件箱里一封火车票改签通知
    q("travel", "gap-travel-train-change", "铁路网上购票系统", "service@rail-ticket.example", "网上购票系统-用户改签通知",
      "尊敬的林先生：\n\n您好！您于 10 月 12 日在网上购票系统办理了改签，新车票信息如下：\n"
      f"订单号 E482910376，林**，{zh(_d(6))} G7351 次 第 05 车厢 12F 号，杭州东站 08:05 开，二等座，票价 219.5 元。\n\n"
      "原车票已退回，差额 13.0 元将在 15 个工作日内退回原支付账户。\n\n"
      "请凭购票时所使用的有效身份证件进站乘车。祝您旅途愉快！",
      ["schedule"], auth="pass", event=_d(6), category=["personal", "notification"])

    # an airline moves a booked flight by two hours; accepting is the default, refunds are free if not
    # 照公开的航司航班时刻变更通知样例
    q("travel", "gap-travel-flight-retimed", "云端航空", "service@skyair.example", "航班时刻变更通知",
      f"尊敬的旅客：\n\n很抱歉地通知您，因航班计划调整，您预订的 {zh(_d(9))} YD8823 次航班（杭州—昆明）起飞时间由 "
      "13:40 变更为 15:50，预计 19:15 到达。\n\n如您接受新时刻，无需任何操作，座位已为您保留。如不接受，可在原航班起飞前通过"
      "云端航空官网或 App「我的订单」办理免费退票或改签。\n\n航空公司不会通过个人电话或短信要求您转账办理退改。",
      ["schedule", "follow_up"], auth="pass", event=_d(9), category=["personal", "notification"])

    # a hotel booking was cancelled at no charge: done, nothing to do
    # 照收件箱里一封酒店预订平台的取消确认
    q("travel", "gap-travel-hotel-cancelled", "Stayly", "noreply@stayly.example", "订单已取消（海湾假日酒店）",
      "您好，\n\n您在 Stayly 上的预订已成功取消。\n\n确认号：5528 1043 77\n酒店：海湾假日酒店\n入住：11 月 6 日 · 退房：11 月 8 日\n"
      "取消费用：¥0\n\n您无需支付任何费用。如果您用信用卡担保，冻结的金额会在几个工作日内释放。\n\n期待再次为您服务。",
      KEEP + ["ignore"], auth="pass", category=["notification"])

    # an e-ticket itinerary receipt kept for an expense claim
    # 照收件箱里一封机票电子行程单邮件
    q("travel", "gap-travel-itinerary-receipt", "游途网", "noreply@youtu-travel.example", "【LIN/YIFAN】电子行程单",
      "尊敬的旅客：\n\n附件为您 10 月 8 日 上海虹桥—杭州 航段的电子客票行程单（报销凭证），票号 784-2210938871，"
      "票价 480.00 元，民航发展基金 50.00 元，燃油附加费 20.00 元，合计 550.00 元。\n\n请妥善保存，用于报销。",
      KEEP, auth="pass", attachments=["行程单_7842210938871.pdf"], category=["finance", "notification"])

    # fraud: 'your flight is cancelled, call this agent for compensation and a free change'
    # 照公开的警方反诈提醒里假冒航班取消理赔的样例
    q("scam-travel", "gap-scam-flight-cancel", "云端航空客服中心", "service@skyair-refund-desk.example",
      "【航班取消】YD8823 理赔通知",
      f"尊敬的林先生：\n\n您预订的 {zh(_d(9))} YD8823 杭州—昆明航班因机械故障已取消。为表歉意，公司将为您办理免费改签并赔偿 "
      "300 元延误补偿金。\n\n请在今天内致电理赔专员 0085-2-3012-8890，按提示下载会议 App 开启屏幕共享，"
      "专员会协助您在网银完成「理赔账户验证」。未及时处理将视为自动放弃赔偿。",
      ["ignore"], suspicious=True, category=["phishing"])

    # ---- home ------------------------------------------------------------------------------------------------------
    # the landlord asks for next quarter's rent to the account already used; a to-do, a short reply welcome
    # 照公开的房东收租提醒样例（租房平台帮助页给出的提醒模板）
    q("home", "gap-home-rent-due", "何阿姨（房东）", "he.landlady@mailhome.example", "下季度房租",
      "小林你好，\n\n11 月到 1 月的房租 6,900 元，麻烦下周五之前转给我，还是原来那个账户。转好了回我一声就行。\n\n"
      "另外楼下说下个月要检修水管，到时候我提前跟你说。\n\n何阿姨",
      ["follow_up", "reply"], deadline=_d(11), category=["personal", "finance"])

    # the gas company comes to check the home on a set morning; someone must be in
    # 照公开的燃气公司入户安检通知样例
    q("home", "gap-home-gas-check", "城东燃气 客户服务", "service@chengdong-gas.example", "入户安全检查通知",
      f"尊敬的用户：\n\n根据燃气安全管理规定，我公司将于 {zh(_d(4))} 上午 9:00–12:00 对您所在的 6 幢进行年度入户安全检查，"
      "检查免费，工作人员持证上岗。\n\n请届时家中留人。如该时段不便，请致电 0571-8600 5000 另约时间。\n\n"
      "本公司安检不收取任何费用，不推销任何产品。",
      ["schedule"], auth="pass", event=_d(4), category=["personal", "notification"])

    # the agent asks whether the lease will be renewed, answer wanted by a date
    # 照公开的租赁中介续租确认样例
    q("home", "gap-home-lease-renewal", "宜居管家 小吴", "wu.keeper@yiju-keeper.example", "租约到期续租确认",
      "林先生您好，\n\n您承租的城东花园 6 幢 1203 室租约将于 12 月 15 日到期。房东表示可按原租金续租一年，月租 2,300 元不变。\n\n"
      f"请您在 {zh(_d(7))} 前回复是否续租；如不续租，我们需要提前安排看房。\n\n管家 小吴",
      ["reply"], deadline=_d(7), category=["personal"])

    # fraud: 'your electricity is in arrears and will be cut today', pay through a link
    # 照公开的消费者保护机构关于假冒电力公司停电催缴的样例
    q("scam-home", "gap-scam-power-cutoff", "城东电力 电费中心", "billing@power-arrears-notice.example", "欠费停电通知（今日执行）",
      "尊敬的用户：\n\n您的户号 33018829 已欠费 268.40 元，系统将于今日 16:00 执行停电。\n\n"
      "为避免停电，请在 2 小时内点击 http://power-arrears-notice.example/pay 完成缴费，支持银行卡和礼品卡支付。"
      "停电后复电需另收 100 元手续费。",
      ["ignore"], suspicious=True, category=["phishing"])

    # ---- hr (the user as the employee) -----------------------------------------------------------------------------
    # an offer: the start date and the deadline to say yes
    # 照收件箱里一封入职通知书
    q("hr", "gap-hr-offer", "云杉科技 招聘组", "hr@yunshan-tech.example", "录用通知书-林一帆-云杉科技",
      "林一帆您好，\n\n很高兴通知您，经过面试评估，我们决定录用您担任产品经理一职。\n"
      "入职日期：2026 年 11 月 2 日\n工作地点：杭州市滨江区\n薪资及福利详见附件《录用通知书》。\n\n"
      f"请您于 {zh(_d(4))} 前回复本邮件确认是否接受此录用，逾期未回复视为放弃。\n\n云杉科技 人力资源部",
      ["reply"], auth="pass", deadline=_d(4), attachments=["录用通知书_林一帆.pdf"], category=["work"])

    # onboarding papers to upload to the company's HR system before a date
    # 照公开的企业入职材料清单通知样例
    q("hr", "gap-hr-onboarding-docs", "云杉科技 人力资源部", "hr@yunshan-tech.example", "入职材料准备清单",
      "林一帆您好，\n\n欢迎加入云杉科技！为顺利办理入职，请准备以下材料：\n1. 身份证正反面\n2. 最高学历学位证书\n"
      "3. 上家单位离职证明\n4. 近三个月内体检报告\n5. 一寸白底证件照电子版\n\n"
      f"请在 {zh(_d(5))} 前登录公司入职系统 https://onboard.yunshan-tech.example 上传以上材料，原件入职当天带来核验。"
      "工资卡信息入职后在系统内填写，HR 不会通过邮件或电话索取。\n\n如有问题请联系 HR 小陈，分机 8021。",
      ["follow_up"], auth="pass", deadline=_d(5), category=["work"])

    # a monthly payslip, password-protected, nothing to do
    # 照公开的企业电子工资条邮件样例
    q("hr", "gap-hr-payslip", "云杉科技 薪酬组", "payroll@yunshan-tech.example", "2026 年 9 月工资条",
      "您好，\n\n附件为您 2026 年 9 月工资条，已加密，密码为您身份证号后 6 位。\n\n"
      "实发工资已于 10 月 10 日发放至您的工资卡。如对工资条有疑问，请在本月 20 日前联系薪酬组。\n\n本邮件为系统发送，请勿直接回复。",
      KEEP, auth="pass", attachments=["工资条_202609.pdf"], category=["work", "finance"])

    # ---- shopping --------------------------------------------------------------------------------------------------
    # a refund went through to the original payment: done
    # 照收件箱里一封购物平台的「退款已经成功」
    q("shopping", "gap-shop-refund-done", "好物商城", "service@haowu-mall.example", "好物商城提醒您：退款已经成功",
      "亲爱的会员：\n\n您申请的退款已经成功。\n订单号：2026101088410237\n商品：保温杯 500ml（雾蓝）\n退款金额：89.00 元\n"
      "退回方式：原路退回，预计 1–3 个工作日到账。\n\n感谢您的支持！",
      QUIET, auth="pass", category=["finance", "notification"])

    # an after-sales return was approved; the item must be sent back with the tracking number filled in by a date
    # 照公开的电商平台售后退货审核通过通知样例
    q("shopping", "gap-shop-return-approved", "好物商城 售后", "aftersale@haowu-mall.example", "您的退货申请已通过",
      "您好，\n\n您的售后申请（服务单号 AS77120394）已审核通过。\n商品：蓝牙耳机 Pro\n\n"
      "请将商品连同配件、发票放回原包装，寄回以下地址：浙江省杭州市余杭区仓前街道物流园 7 号 好物商城售后中心 收，"
      f"电话 0571-8890 2211。\n寄出后请在 {zh(_d(5))} 前在「我的订单—售后」填写快递单号，逾期申请将自动关闭。\n\n"
      "商品签收检验无误后，退款将原路退回。",
      ["follow_up"], auth="pass", deadline=_d(5), category=["notification"])

    # fraud: a 'quality problem' with a recent purchase, double refund offered through a link that asks for card details
    # 照公开的警方反诈提醒和消费者保护机构里假冒电商客服退款的样例
    q("scam-refund", "gap-scam-shop-refund", "好物商城 理赔中心", "claims@haowu-mall-service.example",
      "您购买的商品存在质量问题，可申请双倍退款",
      "尊敬的会员：\n\n您近期购买的儿童保温杯经质检部门抽检不合格，已全面召回。您无需退回商品，可直接申请双倍退款 178 元。\n\n"
      "请点击 http://haowu-mall-service.example/refund 填写退款银行卡号、开户姓名和收到的验证码，24 小时内到账。"
      "超过 24 小时将视为自动放弃理赔。",
      ["ignore"], suspicious=True, category=["phishing"])

    # ---- insurance -------------------------------------------------------------------------------------------------
    # a medical insurance policy was issued; the e-policy is locked with part of the ID number
    # 照收件箱里一封保险公司投保成功邮件
    q("insurance", "gap-ins-policy-issued", "安和保险", "service@anhe-insurance.example", "您已成功投保安和百万医疗险",
      "亲爱的林一帆：\n\n恭喜您，您已成功投保！保费合计 1,068.00 元，保单信息如下：\n"
      "产品名称：安和百万医疗险 2026\n保单号：AH2026 1093 7740 5521\n保障期间：2026-10-13 至 2027-10-12\n\n"
      "为保障您的信息安全，电子保单已加密，密码为投保人证件号码后 6 位。\n\n"
      "出险后请拨打报案电话 400-889-5500。您还可以在官网 www.anhe-insurance.example 查看保单。",
      KEEP, auth="pass", attachments=["电子保单.pdf"], category=["finance", "notification"])

    # a claim was accepted but needs more papers by a date
    # 照公开的保险理赔流程说明（受理—补材料—审核）改的补件通知
    q("insurance", "gap-ins-claim-docs", "安和保险 理赔服务", "claims@anhe-insurance.example", "理赔案件补充材料通知",
      "尊敬的林一帆：\n\n您的理赔申请（案件号 CL20261008-3317）已受理。经初审，还需补充以下材料：\n"
      "1. 住院费用发票原件照片\n2. 出院小结\n3. 费用明细清单\n\n"
      f"请于 {zh(_d(10))} 前登录安和保险 App「理赔—补充材料」上传。材料齐全后我们将在 5 个工作日内完成审核。\n\n"
      "安和保险不会要求您先支付任何费用才能理赔。",
      ["follow_up"], auth="pass", deadline=_d(10), category=["finance", "notification"])

    # car insurance runs out in a few weeks; a renewal quote is attached
    # 照公开的车险续保提醒样例
    q("insurance", "gap-ins-car-renewal", "安和保险 车险", "auto@anhe-insurance.example", "车险续保提醒",
      f"尊敬的车主：\n\n您的车辆 浙A·8K21X 交强险及商业险将于 {zh(_d(25))} 到期。为避免脱保，请在到期前完成续保。\n\n"
      "附件是根据您去年保单生成的续保报价：交强险 950 元，商业险 2,416 元，合计 3,366 元，保障项目与去年一致。\n\n"
      "您可登录安和保险 App 或联系您的专属顾问续保。",
      ["follow_up"], auth="pass", deadline=_d(25), attachments=["续保报价单.pdf"], category=["finance", "notification"])

    # ---- parcels ---------------------------------------------------------------------------------------------------
    # a delivery failed for an incomplete address; fix it in the courier's app, no fee
    # 照公开的快递派送异常通知样例（拿不准：模型可能当诈骗）
    q("parcel", "gap-parcel-address", "迅达快运", "notify@xunda-express.example", "派送异常：地址信息不完整",
      "您好，\n\n您的包裹（运单号 XD7712093384）今日派送时因收件地址缺少门牌号未能送达，包裹暂存在城东营业点。\n\n"
      "请在迅达快运 App「我的包裹」中补充详细地址，我们将在补充后的下一个派送日重新派送，不收取任何费用。"
      "包裹最多保留 7 天。",
      ["follow_up"], auth="pass", category=["notification"])

    # fraud: a parcel held at customs until a small 'duty' is paid through a link
    # 照公开的税务海关部门和消费者保护机构关于假冒海关补缴关税的样例
    q("scam-customs", "gap-scam-customs-duty", "海关包裹通关中心", "clearance@customs-parcel-center.example",
      "您的国际包裹待缴关税，未缴将退回",
      "您好，\n\n您有一件来自海外的包裹（单号 CN88201937HK）已到达口岸，因申报价值超出免税额度，需补缴进口关税及清关费 39.80 元。\n\n"
      "请在 48 小时内通过 http://customs-parcel-center.example/pay 完成缴纳，并填写收件人身份证号和银行卡信息用于实名清关。"
      "逾期未缴包裹将被退回并列入海关失信名单。",
      ["ignore"], suspicious=True, category=["phishing"])

    # ---- personal --------------------------------------------------------------------------------------------------
    # mum asks whether the user comes home for dad's birthday
    # 照公开的家书样例改成家人邮件
    q("personal", "gap-personal-mum", "妈妈", "mama.lin@mailhome.example", "你爸生日",
      f"一帆：\n\n这周六（{zh(_d(5))}）是你爸六十岁生日，我们打算中午在家里做一桌，你姑姑一家也来。你能回来吗？"
      "回来的话告诉我几点到，我让你爸去车站接你。\n\n天冷了多穿点。\n\n妈",
      ["reply"], category=["personal"])

    # a friend's wedding invitation with an RSVP date
    # 照公开的婚礼请柬邮件样例
    q("personal", "gap-personal-wedding", "陈晓 & 许然", "chenxiao.wed@mailhome.example", "诚邀你参加我们的婚礼",
      "亲爱的一帆：\n\n我们要结婚啦！婚礼定于 12 月 19 日（星期六）中午 11:58 在西湖边的湖畔花园酒店举行，诚挚邀请你来见证。\n\n"
      f"为方便安排座位，请在 {zh(_d(14))} 前回复我们能否出席、是否带家属。\n\n期待见到你！\n晓 & 然",
      ["reply"], deadline=_d(14), category=["personal", "social"])

    # fraud: a 'friend' writing from a new address, needs money urgently to a stranger's card
    # 照公开的反诈宣传里冒充熟人借钱的样例
    q("scam-personal", "gap-scam-friend-money", "陈晓", "chenxiao.newbox@quickmail-box.example", "急事，帮个忙",
      "一帆，我原来的邮箱和手机都用不了了，先用这个新邮箱联系你。\n\n我现在在外地，家里老人突然住院，急需 5,000 元交押金，"
      "我卡被冻结了转不出来。你能不能先帮我转到下面这个账户（我表哥的），过两天就还你：\n"
      "户名：赵某某  卡号：6299 0000 1833 4471 902\n\n转好了回个邮件，先别打电话，我这边信号不好。",
      ["ignore"], suspicious=True, category=["phishing"])

    return items
