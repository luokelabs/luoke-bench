"""Set `media`: spoken Chinese in recordings and films (macOS `say` voices): a team meeting with five speakers, voice
memos (新录音 12.m4a), a parents' talk, a book podcast, one English memo, a screen recording with narration, a
child's recital, a renovation diary and a spreadsheet tutorial (pictures with a sound track). Answers in a long
recording point at the seconds where it's said (`@31-47`, from this build's timing)."""
from . import screens as S
from .render import when

REC = "Documents/录音/"
MEET = REC + "产品周会 1103.m4a"
TALK = "Documents/学习/家长课堂_专注力.m4a"
POD = "Music/播客/读书电台 第8期.mp3"
SCR = "Movies/屏幕录制2026-10-21 下午4.05.12.mov"
POEM = "Movies/朗诵_秋天的信.mp4"
VLOG = "Movies/装修记录.mp4"
XL = "Movies/Excel 教程_透视表.mp4"


def build(c):
    c.audio(MEET, [
        ("m_open", "Eddy", "好，我们开始。先说模板市场，这周首页和搜索都做完了，购买流程还差支付回调没接好。"),
        ("m_design", "Flo", "设计这边，首页横幅出了三个方案，我倾向第二个，深蓝底色加手写字体，周五前大家给个反馈。"),
        ("m_test", "Reed", "测试发现一个问题，支付成功以后偶尔收不到回调，订单一直显示待支付，大概百分之二的概率。"),
        ("m_decide", "Eddy", "那这样，回调的问题周三前修好，周五先灰度百分之五的用户，没问题下周全量。"),
        ("m_other", "Sandy", "还有一件事，年会每个组要出一个节目，我们组想报名的同学来找我。"),
    ], when("2026-11-03 16:00"))
    c.audio(REC + "新录音 12.m4a", [(None, "Tingting", "车停在银泰地下三层，C 区四十二号，下了电梯右手边。")], when("2026-10-24 19:10"))
    c.audio(REC + "新录音 13.m4a", [(None, "Eddy", "突然想到，模板市场可以加一个教师备课专区，老师自己做的表格可以拿来卖，平台抽成少一点。")],
            when("2026-08-11 23:40"))
    c.audio(REC + "新录音 15.m4a", [(None, "Eddy", "周敏的生日是十月十二号，她上次说想要那款象牙白的保温杯，再订一束向日葵。")],
            when("2026-09-28 12:30"))
    c.audio(REC + "新录音 17.m4a", [(None, "Tingting", "小满的药：阿莫西林早中晚各一袋，饭后吃。退烧药超过三十八度五才吃，两次之间至少隔六个小时。")],
            when("2026-11-03 19:00"))
    c.audio(TALK, [
        ("f_intro", "Shelley", "各位家长晚上好，今天聊孩子的专注力。七岁左右的孩子，能专心做一件事的时间大约是十五到二十分钟，这很正常，不用着急。"),
        ("f_tomato", "Shelley", "写作业可以试试番茄钟，二十分钟学习，休息五分钟，休息的时候不要看屏幕，可以喝口水、走一走。"),
        ("f_env", "Shelley", "书桌上只放这门作业要用的东西，橡皮和尺子提前准备好，减少孩子起身找东西的次数。"),
        ("f_praise", "Shelley", "表扬要具体，比如说你今天读题很仔细，而不是只说你真棒。"),
    ], when("2026-10-15 20:30"))
    c.audio(POD, [
        ("r_intro", "Reed", "欢迎收听读书电台第八期，今天聊《城市的骨骼》，一本讲城市基础设施的书。"),
        ("r_bridge", "Reed", "书里说，斜拉桥的拉索每隔几年要检测一次，工程师靠测拉索振动的频率来算它的受力。"),
        ("r_metro", "Reed", "第二部分讲地铁。作者说，地铁站的通风比你想象的复杂，夏天站台上的热，主要来自列车刹车。"),
        ("r_water", "Reed", "最后一章讲排水，老城区的雨水管道很多是一百年前修的，暴雨的时候容易倒灌。"),
    ], when("2026-06-28 08:00"), fmt="mp3")
    c.audio(REC + "memo 0915.m4a", [(None, "Samantha", "Reminder: renew the domain name for the template market before September thirtieth, "
                                                       "and ask Jia for the logo files.")], when("2026-09-15 09:05"))
    c.audio(REC + "新录音 19.m4a", [(None, "Grandpa", "老家院子里种了三棵柿子树，今年结得特别多，国庆回来摘。")], when("2026-07-08 20:15"))
    c.audio(REC + "新录音 21.m4a", [(None, "Tingting", "跟吴老师沟通了：小满上课爱和同桌说话，老师把她的同桌换成了安静一点的同学，下周再看看。")],
            when("2026-10-11 17:50"))
    c.audio(REC + "新录音 23.m4a", [(None, "Eddy", "答辩的时候评委问了两个问题：一个是模板怎么防止被抄袭，一个是同步失败率是怎么算的。")],
            when("2026-11-06 22:00"))

    c.video(SCR, [
        ("v_home", S.slide("模板市场", ["编辑推荐", "按用途分类：周报、读书笔记、旅行计划"]),
         "这是模板市场的首页，上面是编辑推荐，下面按用途分类，比如周报、读书笔记、旅行计划。", "Eddy", 3),
        ("v_search", S.slide("搜索", ["输入：zb", "结果：周报模板 36 个"]),
         "搜索支持拼音首字母，比如输入 z b，就能找到周报模板。", "Eddy", 3),
        ("v_buy", S.slide("购买", ["支付后立即可用", "24 小时内未下载可退"]),
         "点购买以后弹出支付，付完马上可以用，二十四小时内没下载的可以退。", "Eddy", 3),
    ], when("2026-10-21 16:06"))
    c.video(POEM, [
        (None, S.slide("秋天的信", ["朗诵：二(3)班"], bg=(250, 235, 220), accent=(190, 80, 40)),
         "秋天给我写了一封信，信纸是一片红红的枫叶。它说，大雁要去南方了，桂花要开了，请你记得穿上外套。", "Sandy", 4),
    ], when("2026-10-12 19:00"))
    c.video(VLOG, [
        ("z_demo", S.slide("第一天", ["9 月 21 日"]), "第一天拆除，厨房和卫生间的墙砖全部敲掉，垃圾清运装了两车。", "Reed", 3),
        ("z_wire", S.slide("第二周", ["9 月 28 日"]), "水电开槽，强电和弱电分开走，间距三十厘米，插座比原来多了十二个。", "Reed", 3),
        ("z_tile", S.slide("第五周", ["10 月 26 日"]), "铺砖用了十二天，客厅是七百五乘一千五的大板，留缝一毫米。", "Reed", 3),
    ], when("2026-01-05 21:00"))
    c.video(XL, [
        ("x_make", S.slide("第一步", ["插入 → 数据透视表"]), "选中数据，插入数据透视表，把月份拖到行，把金额拖到值。", "Flo", 3),
        ("x_group", S.slide("第二步", ["右键 → 组合 → 月"]), "日期可以按月分组，在日期上点右键，选组合，勾选月。", "Flo", 3),
        ("x_refresh", S.slide("注意", ["源数据变了要刷新"]), "源数据改了以后，透视表不会自己变，要点右键刷新。", "Flo", 3),
    ], when("2026-05-30 22:00"))


Q = [
    ("开会说先灰度多少用户", [f"{MEET}@seg:m_decide"], "audio-moment"),
    ("支付成功收不到回调的那段", [f"{MEET}@seg:m_test"], "audio-moment"),
    ("测试说出问题的概率多大", [f"{MEET}@seg:m_test"], "audio-moment"),
    ("设计说首页横幅倾向哪个方案", [f"{MEET}@seg:m_design"], "audio-moment"),
    ("年会节目找谁报名", [f"{MEET}@seg:m_other"], "audio-moment"),
    ("开会说模板市场还差什么没做完", [f"{MEET}@seg:m_open"], "audio-moment"),
    ("录音里说车停在哪", [REC + "新录音 12.m4a"], "audio"),
    ("想到加个教师备课专区的那段录音", [REC + "新录音 13.m4a"], "audio"),
    ("老婆想要什么生日礼物", [REC + "新录音 15.m4a"], "audio"),
    ("周敏生日是哪天", [REC + "新录音 15.m4a"], "audio"),
    ("退烧药两次要隔多久", [REC + "新录音 17.m4a"], "audio"),
    ("七岁的孩子能专心多长时间", [f"{TALK}@seg:f_intro"], "audio-moment"),
    ("写作业用番茄钟怎么安排", [f"{TALK}@seg:f_tomato"], "audio-moment"),
    ("书桌上只放什么东西", [f"{TALK}@seg:f_env"], "audio-moment"),
    ("表扬孩子要怎么说", [f"{TALK}@seg:f_praise"], "audio-moment"),
    ("播客这期聊的哪本书", [f"{POD}@seg:r_intro", POD], "audio"),
    ("讲斜拉桥拉索怎么检测的那段", [f"{POD}@seg:r_bridge"], "audio-moment"),
    ("地铁站台上的热是从哪来的", [f"{POD}@seg:r_metro"], "audio-moment"),
    ("老城区暴雨倒灌", [f"{POD}@seg:r_water"], "audio-moment"),
    ("提醒续费域名的英文录音", [REC + "memo 0915.m4a"], "zh→en-audio"),
    ("老家院子里种了什么树", [REC + "新录音 19.m4a"], "audio"),
    ("吴老师说小满上课的问题", [REC + "新录音 21.m4a"], "audio"),
    ("晋升答辩评委问了什么", [REC + "新录音 23.m4a"], "audio"),
    ("演示拼音首字母搜索的那段", [f"{SCR}@seg:v_search"], "video-moment"),
    ("输入 zb 能搜到什么", [f"{SCR}@seg:v_search"], "video-moment"),
    ("录屏里讲购买和退款的地方", [f"{SCR}@seg:v_buy"], "video-moment"),
    ("模板市场首页的演示视频", [f"{SCR}@seg:v_home", SCR], "video"),
    ("小满在台上念诗的视频", [POEM], "video"),
    ("用枫叶当信纸的那首诗", [POEM], "video"),
    ("铺砖用了几天的那段视频", [f"{VLOG}@seg:z_tile"], "video-moment"),
    ("插座比原来多了几个", [f"{VLOG}@seg:z_wire"], "video-moment"),
    ("拆除的垃圾装了几车", [f"{VLOG}@seg:z_demo"], "video-moment"),
    ("日期按月分组怎么弄", [f"{XL}@seg:x_group"], "video-moment"),
    ("源数据改了汇总表不跟着变", [f"{XL}@seg:x_refresh"], "video-moment"),
    ("把月份拖到行金额拖到值的那步", [f"{XL}@seg:x_make"], "video-moment"),
    ("小满吃药的录音", [REC + "新录音 17.m4a"], "audio"),
    # no answer here
    ("周会上讨论年终奖的那段", [], "none-near"),
    ("录音里讲怎么学游泳", [], "none-near"),
    ("家长课堂讲近视的那段", [], "none-near"),
    ("装修视频里讲吊顶的那段", [], "none-near"),
]
