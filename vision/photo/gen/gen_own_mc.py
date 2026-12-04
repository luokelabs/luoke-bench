#!/usr/bin/env python3
"""own_mc：照 MMBench-CN 和相册有关的 14 个小类出的单选题（61 道，每类题数和原来一样），图片我们自己能托管。

    ~/.cache/luoke-bench/venv2/bin/python -I vision/photo/gen/gen_own_mc.py [--xm-dir DIR | --raw DIR]

- 照片：Crossmodal-3600（CC BY 2.0，作者逐张在 search/ids/xm3600-zh.json），复制成 <cache>/vision/img/xm_<id>.jpg。
- 自己画的（PIL）：图形（形状、颜色、大小对比）、两张虚构小镇地图（方位，第二张指北针朝右）、画质对比图
  （同一张 XM3600 照片调暗、去色、模糊后拼在一起，按 CC BY 2.0 署名原作者、写明改了什么）。
- 写 sets/own_mc.jsonl 和 vision/photo/attribution.json 里这些图片的条目（不动别的条目）。

题、选项、答案都是自己写的，没有用 MMBench 的题面；类别名沿用 MMBench 的，方便和原来的分组对上。
跑分时和 MMBench 一样循环评测：选项轮换 N 次都选对才算对。
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PHOTO = os.path.dirname(HERE)
VISION = os.path.dirname(PHOTO)
sys.path.insert(0, os.path.join(VISION, "album"))
import xm  # noqa: E402

SET = os.path.join(PHOTO, "sets", "own_mc.jsonl")
ATTR = os.path.join(PHOTO, "attribution.json")
FONT = "/System/Library/Fonts/STHeiti Medium.ttc"
OWN = {"author": "Luoke Labs", "license": "own", "source": "vision/photo/gen/gen_own_mc.py"}

Q = []


def x(cat, xid, q, options, answer, design):
    Q.append(dict(image=f"xm_{xid}.jpg", src=f"xm3600:{xid}", q=q, options=options, answer=answer, category=cat, design=design))


def made(cat, name, q, options, answer, design, src="made"):
    Q.append(dict(image=name, src=src, q=q, options=options, answer=answer, category=cat, design=design))


# ---------------------------------------------------------------- 动作
x("action_recognition", "6ac3142b2b29ab6b", "照片里的人在做什么？", ["骑公路自行车比赛", "骑山地自行车比赛", "骑摩托车越野比赛", "骑自行车上班通勤"], "骑山地自行车比赛",
  "戴红头盔、挂号码布的车手在草地上骑山地车，后面还有几个车手；干扰项是别的骑车，要看出粗胎、草地、号码布")
x("action_recognition", "55afdc0c49acce4a", "这位老人在做什么？", ["用木模做月饼", "用泥做陶器", "雕刻木头", "砌砖墙"], "用泥做陶器",
  "老人盘腿坐地上捏泥胚，旁边有泥水桶和做好的泥模；带花纹的泥块像木模、像雕刻，要看出是泥")
x("action_recognition", "478a7e6513ac2346", "这几个人在玩什么？", ["打桌上冰球", "打台球", "玩桌上足球", "玩弹珠台"], "玩桌上足球",
  "昏暗灯光下几个人弯腰握着桌上足球的摇杆；干扰项都是酒吧里的桌上游戏，要看清摇杆和小人")
x("action_recognition", "d7dc85b4608af0f9", "照片里的人在做什么？", ["划独木舟过急流", "坐竹筏顺流而下", "乘橡皮艇冲下瀑布", "站在瀑布下冲凉"], "乘橡皮艇冲下瀑布",
  "一船戴头盔的人冲下白色急流；干扰项都是水上的事，要看出是一条坐满人的橡皮艇")
x("action_recognition", "a2d9d4eb28ca3be2", "这两个人在做什么？", ["唱歌", "跳舞", "打电话", "吃饭"], "唱歌",
  "男人把话筒举在两人中间，两人看向一边（像在看歌词屏）")
# ---------------------------------------------------------------- 属性对比
made("attribute_comparison", "omc_cmp_size.png", "左右两个灰色方块哪个更大？", ["左边的更大", "右边的更大", "一样大"], "右边的更大",
     "自己画的：左边边长 136 px，右边 142 px，同色同底，上下错开不对齐，差约 4%，要细看")
made("attribute_comparison", "omc_cmp_color.png", "左右两个星形本身的颜色相同吗？", ["相同", "不相同", "无法判断"], "相同",
     "自己画的：两个星形都是 #5a62d0，左边衬在深蓝底上、右边衬在浅黄底上，看着左亮右暗；这一类别的题不全是「不一样」")
x("attribute_comparison", "70c0984ef199b0aa", "台面上这两个块根哪个更大？", ["左边的更大", "右边的更大", "一样大"], "左边的更大",
  "白瓷砖台面上两个带泥的豆薯（凉薯），左边明显比右边大")
x("attribute_comparison", "52f78ca3a7751362", "最前面那辆灰白色车，车轮钢圈和车身颜色一样吗？", ["不一样", "一样", "无法判断"], "不一样",
  "旧车库里前面一辆灰白色老爷车，车轮钢圈是暗红色的（前后轮都看得到），要看车轮这个小地方")
x("attribute_comparison", "884ab313fd8be9dd", "最下面那个桃子和右上角那个桃子哪个更大？", ["最下面那个更大", "右上角那个更大", "一样大"], "最下面那个更大",
  "木桌上四个蟠桃，最下面那个最大，右上角那个是小的；要先找对两个桃子")
# ---------------------------------------------------------------- 属性识别
made("attribute_recognition", "omc_shape_nonagon.png", "图里这个图形是什么形状？", ["八边形", "九边形", "十边形", "七边形"], "九边形",
     "自己画的：一个紫色正九边形（转了个角度），选项是相邻的边数，要数清")
made("attribute_recognition", "omc_shapes.png", "图里唯一的三角形是什么颜色？", ["绿色", "红色", "蓝色", "黄色"], "蓝色",
     "自己画的：3×3 九个图形（圆、方块、星、一个三角形），红蓝绿黄四色都出现两三次，要对上三角形是哪一个")
x("attribute_recognition", "5077cda50f5c52cd", "球上那块方形标志的底色是什么颜色？", ["绿色", "蓝色", "白色", "黄色"], "白色",
  "嫩绿色足球特写，中间贴着白底的比赛标志（印着彩色弧线和 COLOMBIA 2013）；问的是标志，不是球")
x("attribute_recognition", "480d7ac4493a248c", "最左边那盏吊灯最上面的镂空小罐子是什么颜色？", ["金色", "白色", "红色", "黑色"], "白色",
  "黑背景前挂着一串金属小吊灯，最左边那盏顶上是一个白色镂空罐子；金色、红色在别的灯上都有")
x("attribute_recognition", "d9f5f595c60cbabf", "左边卷成一团的那条领带是什么花纹？", ["深浅红相间的斜条纹", "橙黑相间的斜条纹", "橙黑相间的格子", "纯色没有花纹"], "橙黑相间的斜条纹",
  "木地板上三条领带：左边卷着的是橙黑斜条纹，中间展开的是深浅红斜条纹，右边一条纯黑；干扰项是另两条的花纹")
# ---------------------------------------------------------------- 用途
x("function_reasoning", "c9cb6dea5678d078", "消防栓两边垂下来的红链子是做什么用的？", ["把消防栓锁在围栏上防盗", "拴住出水口的盖子防丢", "挂消防水带的挂钩", "拦住行人不要靠近"],
  "拴住出水口的盖子防丢", "楼外墙边的红色消防栓，两侧出水口的盖子各有一条链子连到栓身；问的是链子这个小部件")
x("function_reasoning", "efa4b7184a64bb13", "栏杆边这个装置是做什么用的？", ["让游客远眺城市风景", "晚上观测天上的星星", "测量港口船只的距离", "监控港口的摄像头"], "让游客远眺城市风景",
  "黑白照：观景台栏杆边的投币望远镜，对着下面的城市和港口；干扰项都是光学或看远处的用途")
x("function_reasoning", "afe738eb45ef5ca9", "这个黄色的柱子是做什么用的？", ["投寄信件", "回收旧衣服", "放取报纸", "收集捐款"], "投寄信件",
  "公园里一个漆成黄色的老式圆柱邮筒，有投信口和王室徽记；干扰项都是带投口的箱子")
x("function_reasoning", "b3e7dff6dc838386", "墙上挂的这个圆环是做什么用的？", ["落水时抛给人救生", "靠岸时挡在船边防撞", "盘放缆绳用的架子", "写上船名作装饰"],
  "落水时抛给人救生", "船上白墙挂着的救生圈，上面写着船名；船名是干扰，主要用途是救生")
x("function_reasoning", "9062daf97a40e5ea", "两栋楼之间拉的这根绳子是做什么用的？", ["晾衣服", "挂彩旗装饰", "拉电话线", "挂广告横幅"], "晾衣服",
  "仰拍两楼夹缝，绳子上挂着几件衣服（逆光看着像彩旗，要看出是裤子、衣服的形状）")
# ---------------------------------------------------------------- 接下来会怎样
x("future_prediction", "ac1e47a644d5c9db", "接下来最可能发生什么？", ["她会落回草地上", "她会往前翻个跟头", "她会继续往上升", "她会停在空中摆姿势"],
  "她会落回草地上", "蓝天下一个女人在草地上张开四肢跳到半空")
x("future_prediction", "81a540a8b12bff0d", "伞下的这个人接下来最可能怎样？", ["慢慢飘落到地面", "被风吹得撞上大楼", "越飞越高升上云层", "收起伞直线掉下去"],
  "慢慢飘落到地面", "高楼旁的天空中一个人吊在红黄色的伞下，离大楼还有一段距离")
x("future_prediction", "914679c643da1854", "这个背着包的人接下来最可能做什么？", ["沿小路继续朝山走", "转身走回拍照的人", "离开小路钻进草丛", "在路中间搭帐篷"],
  "沿小路继续朝山走", "荒草地中一条小路，背大包的人背对镜头朝云雾里的大山走")
x("future_prediction", "ca836c786f15ab43", "这张桌子接下来最可能发生什么？", ["客人入座看菜单点菜", "服务员撤走用过的餐具", "客人吃完结账离开", "厨师来桌边现场做菜"],
  "客人入座看菜单点菜", "餐厅白桌布上摆着合着的菜单、叠好的餐巾和点着的蜡烛，还没人用过；干扰项是用过之后才会发生的事")
x("future_prediction", "9868071039e8ce52", "这架飞机接下来最可能往哪边飞？", ["往画面左边飞", "往画面右边飞", "垂直往上爬升", "降落在河面上"], "往画面左边飞",
  "特技飞机拖着白烟从河面上方飞过，机头朝左、白烟拖在右边，左边是两个充气塔门")
# ---------------------------------------------------------------- 情绪
x("image_emotion", "3517ab573c83ea4b", "这张照片传达了什么情绪？", ["开心", "害怕", "紧张", "生气"], "开心",
  "游乐设施上的小女孩张开双臂侧头大笑；高处的游乐设施让「害怕」「紧张」看着说得通")
x("image_emotion", "6e8c4cbfbd596121", "蹲在墙边的孩子是什么情绪？", ["伤心", "开心", "兴奋", "得意"], "伤心",
  "暗色滤镜，孩子蹲在墙边捂脸，一个大人弯腰看他；标注者写的是在哭")
x("image_emotion", "52d57d0ad3897023", "这张照片给人什么感觉？", ["安逸放松", "无聊烦闷", "伤心难过", "紧张不安"], "安逸放松",
  "法斗闭着眼趴在蓝色木板上晒太阳睡觉；法斗的皱脸看着像愁眉苦脸，要看整个场景")
x("image_emotion", "9dd50a1d071ea61e", "台下的观众是什么状态？", ["专注地听", "无聊地打瞌睡", "热烈地鼓掌", "互相聊天"], "专注地听",
  "大厅里两人在台上对谈，台下观众坐着朝台上看，没人鼓掌、没人交谈、都睁着眼")
# ---------------------------------------------------------------- 画质（自己用照片做的对比图）
made("image_quality", "omc_q_bright.jpg", "哪张图片更亮？", ["图2", "图1"], "图2",
     "同一张羊吃草的照片左右放两份，图1 调暗到 91%", src="made:xm3600:5415533b238cce4c")
made("image_quality", "omc_q_color.jpg", "哪张图片颜色更鲜艳？", ["图1", "图2"], "图1",
     "同一张海湾照片左右放两份，图2 饱和度降到 80%", src="made:xm3600:87b870791beab9c5")
made("image_quality", "omc_q_sharp.jpg", "哪张图片更清晰？", ["图2", "图1"], "图2",
     "同一张羚羊照片左右放两份，图1 高斯模糊（半径 0.8）", src="made:xm3600:9833e99007199d0c")
made("image_quality", "omc_q_grid.jpg", "四张图里哪一张色彩最鲜艳？", ["左下", "左上", "右上", "右下"], "右上",
     "同一张山景 2×2 放四份，饱和度：左上 0.9、右上 1.3、左下 0.75、右下 1.1，最高两档只差 0.2，要细看", src="made:xm3600:78398d10a724e0cb")
# ---------------------------------------------------------------- 场景
x("image_scene", "6be244c61a761336", "哪句话最符合这张照片？", ["雨天的市集，人们都打着伞", "老街上的露天市集，人很多", "街上的游行队伍举着横幅", "市集还没开张，街上空荡荡"],
  "老街上的露天市集，人很多", "露天市集，白色帐篷之间挤满了人，天阴但没下雨、没人打伞，有张贴的地图牌不是横幅")
x("image_scene", "9b91794d298ab120", "这张照片最可能是什么季节拍的？", ["盛夏，树叶正茂密", "深秋，满地红黄落叶", "冬天，树都光秃秃的", "下雪天，草地全白"], "冬天，树都光秃秃的",
  "傍晚公园里一条空路，两边枯黄的草地和路灯，远处的树都没叶子，地上没雪也没落叶")
x("image_scene", "c26e97a541b18d7e", "哪句话最符合这张照片？", ["几条赛艇在河上划船比赛", "几条龙舟在河上竞渡", "游客坐游船在河上观光", "一排小船停靠在岸边"],
  "几条赛艇在河上划船比赛", "河面上几条坐满划手的细长赛艇（背对船头、穿号码背心），岸边是房子和船；龙舟要有鼓和龙头")
x("image_scene", "496dda72a44c9822", "哪句话最符合这张照片？", ["赛车停在发车区，对面看台坐满人", "赛车在维修区换胎，看台空无一人", "赛车在弯道上飞驰，看台坐满了人", "比赛结束，车手在领奖台上庆祝"],
  "赛车停在发车区，对面看台坐满人", "F1 赛道发车区，几辆赛车停着、围着工作人员，对面看台坐满人")
# ---------------------------------------------------------------- 风格
x("image_style", "61ab3979fb9ad758", "这张照片是什么风格？", ["黑白照片", "棕褐色怀旧调", "蓝色单色调", "正常彩色"], "黑白照片", "黑白照：长发女孩插兜站在台阶前")
x("image_style", "d19a1a9f1475e67b", "这张照片用的是什么拍法？", ["逆光剪影", "长曝光", "多重曝光", "红外摄影"], "逆光剪影",
  "紫红色晚霞前一棵大树全黑的剪影；没有拖影、没有叠影，树枝是黑的不是红外的白")
x("image_style", "fafed2aae2ee3f5a", "这幅画是什么风格？", ["平涂漫画", "水彩画", "油画", "铅笔素描"], "平涂漫画",
  "墙上的平涂漫画：几个女孩趴在桌边聊天，黑线勾边、蓝绿色块，没有笔触和晕染")
x("image_style", "888b626759e95d02", "这张照片是什么效果？", ["重影", "移轴微缩", "高调白底", "追拍"], "重影",
  "偏蓝灰、发虚的客厅，吊灯和桌椅都有重影（长曝光或多重曝光）；追拍是主体清楚、背景拉线，这里没有清楚的主体")
# ---------------------------------------------------------------- 主题
x("image_topic", "0f2358e793950ca0", "这张照片的主题是什么？", ["一个人在林间土路上骑山地车", "一群人在林间土路上骑山地车", "一个人在林间土路上跑步", "一个人在柏油公路上骑公路车"],
  "一个人在林间土路上骑山地车", "树林里的土路上，戴头盔的车手骑山地车拐弯，画面里只有一个人；干扰项各改一处")
x("image_topic", "6f76b4c1f1b56cd2", "这张照片主要拍的是什么？", ["山谷里的大草地，远处有人在走", "山谷里的湖面，远处有人划船", "高尔夫球场，远处有人打球", "山坡上的梯田，远处有人干活"],
  "山谷里的大草地，远处有人在走", "蓝天白云下山谷里干黄的大草地，远处几个小人在走，没有水、没有球洞旗、没有梯田")
x("image_topic", "09657edae4f69497", "这张照片的主要内容是什么？", ["切烤乳猪", "切烤全羊", "切烤鸭", "切烤火鸡"],
  "切烤乳猪", "烤盘里一整只烤乳猪，一双手正用刀切")
x("image_topic", "3af2bd1dd1f8f837", "前面这个女生在做什么？", ["看小烤箱里烤的东西", "在水池边洗碗", "在冰箱里找吃的", "在橱柜里拿杯子"],
  "看小烤箱里烤的东西", "厨房里一个女生弯腰指着台面上小烤箱的玻璃门里面，后面有人在水池边，上面有放杯子的柜子")
# ---------------------------------------------------------------- 位置、数数
x("object_localization", "58f8b4c98e47de0e", "树枝上一共挂着几个蛹？", ["6", "7", "5", "8"], "7",
  "树枝上挂一排蛹：左边两个褐色的、右边五个绿色的，一共七个；只数绿色的会答 5")
x("object_localization", "b8f630974ba874bb", "照片里一共有几辆车？", ["3 辆", "2 辆", "4 辆", "5 辆"], "3 辆",
  "展厅里三辆深色老款奔驰，最前面那辆只拍到半个")
x("object_localization", "3a4b31bca6d0df2e", "桌上那个白色的小纸包在画面什么位置？", ["左边，绿色那杯旁边", "右边，白色那杯后面", "两杯饮料中间", "绿色那杯的杯垫上"], "左边，绿色那杯旁边",
  "桌上两杯奶茶：左前方绿色那杯插红吸管，右后方白色那杯；画面左边缘、绿色那杯左边有一个白色小纸包（只露出一部分）")
x("object_localization", "45e77539ace27f7b", "背景里那辆白色小汽车在画面什么位置？", ["中间偏右，两只杯脚之间", "左下，左边杯脚旁边", "右上，右边杯子后面", "正中，透过酒能看到"], "中间偏右，两只杯脚之间",
  "三只高脚杯，背景街上有一辆白色小汽车，在中间杯子的杯脚和右边杯子的杯脚之间，中间那杯的杯肚下方")
# ---------------------------------------------------------------- 物体之间的关系
x("physical_relation", "1fc0cdfb7619ec1a", "大柠檬和画面右边的黑色栏杆是什么关系？", ["柠檬挂在栏杆上", "柠檬在栏杆前面，没碰到", "柠檬在栏杆后面", "柠檬放在栏杆顶上"],
  "柠檬在栏杆前面，没碰到", "柠檬树上一个大黄柠檬长在枝上，后面虚化的背景里是一段黑色栏杆；要看前后")
x("physical_relation", "3c27666c417ee021", "这双靴子是怎么放的？", ["并排立在凳子上", "一只在凳上一只在地上", "倒扣着放在凳子上", "鞋带系着挂在凳边"],
  "并排立在凳子上", "白色圆凳上并排立着一双橙色高帮靴")
x("physical_relation", "02400d99c2eaf5cc", "左下角那张印着火焰的卡片和红色饮料杯是什么关系？", ["平放在杯子左前方的桌上", "压在杯子底下当杯垫", "立着靠在杯子后面", "贴在杯子的外壁上"],
  "平放在杯子左前方的桌上", "一杯加冰的西瓜汁，左下角桌上平放着一张火焰图案的卡片，和杯子分开，左后方还有个白杯子")
x("physical_relation", "143099b8f96d2791", "这件大衣是怎么放的？", ["穿在人台上", "穿在真人身上", "挂在墙上的衣架上", "挂在门后的挂钩上"],
  "穿在人台上", "军绿色连帽大衣穿在一个人形衣架上，领口露出红色的人台脖子，没有头和手")
# ---------------------------------------------------------------- 人物关系
x("social_relation", "f92682601f9b6684", "这两个人最可能是什么关系？", ["伴郎和伴娘", "新婚夫妻", "兄妹", "舞蹈搭档"], "新婚夫妻",
  "白色拱廊里一对穿配套墨绿色礼服的人相拥、额头相贴，女方手捧红花")
x("social_relation", "cdbb5b7c3e9f96a3", "照片里这群人最可能是什么关系？", ["一起徒步的驴友", "一家人", "同一个旅行团的游客", "公司同事"], "一家人",
  "木屋前老中青三代加两个小孩摆好姿势合影（标注者写的是家庭照）；有人背着包，所以放了驴友、旅行团")
x("social_relation", "c70bd6670ced2053", "这两个人最可能是什么关系？", ["妈妈和孩子", "一对老夫妻", "两个同事", "两个运动员"], "妈妈和孩子",
  "大楼台阶旁，一个女人举着相机拍照，戴毛线帽的孩子踩着滑板车站在她身边")
x("social_relation", "490984b5a87aa392", "这两个人之间关系怎么样？", ["只是客气", "很亲近", "很生疏", "关系紧张"], "很亲近",
  "办公室里一男一女坐在桌边，男生从后面搂着女生，两人笑着看镜头；看不出是情侣还是朋友，所以只问亲不亲近")
# ---------------------------------------------------------------- 方位（自己画的地图）
made("spatial_relationship", "omc_map_a.png", "地图上，银行在医院的哪个方向？", ["东南", "西南", "东北", "西北"], "西南",
     "虚构小镇地图，指北针朝上；银行在医院左下方（斜对角），要分清两个方向")
made("spatial_relationship", "omc_map_a.png", "地图上，学校在银行的哪个方向？", ["西北", "东北", "西南", "东南"], "西北",
     "同一张图；学校在银行左上方")
made("spatial_relationship", "omc_map_b.png", "按图上的指北针，邮局在餐厅的哪个方向？", ["东北", "西北", "东南", "西南"], "西北",
     "第二张地图的指北针朝右（北在右边，上方是西）；邮局在餐厅右上方，所以是西北。默认上北下南会答成东北")
made("spatial_relationship", "omc_map_b.png", "按图上的指北针，餐厅在图书馆的哪个方向？", ["西南", "东南", "东北", "西北"], "东南",
     "同一张图；餐厅在图书馆左下方，北在右边，所以左边是南、下方是东，是东南。默认上北下南会答成西南")


# ---------------------------------------------------------------- drawing

def font(size):
    from PIL import ImageFont
    return ImageFont.truetype(FONT, size)


def draw_made(img_dir, photo):
    """The pictures we draw ourselves. photo(xid) gives a PIL image of an XM3600 photo."""
    from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
    import math

    def save(im, name):
        p = os.path.join(img_dir, name)
        if name.endswith(".jpg"):
            im.convert("RGB").save(p, "JPEG", quality=90)
        else:
            im.save(p)

    def poly(cx, cy, r, n, rot=-90):
        return [(cx + r * math.cos(math.radians(rot + 360 * i / n)), cy + r * math.sin(math.radians(rot + 360 * i / n))) for i in range(n)]

    def star(cx, cy, r):
        pts = []
        for i in range(10):
            rr = r if i % 2 == 0 else r * 0.42
            a = math.radians(-90 + 36 * i)
            pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
        return pts

    # sizes: two grey squares, 136 vs 142 px, not on the same baseline
    im = Image.new("RGB", (640, 360), "#f4f1ea")
    d = ImageDraw.Draw(im)
    d.rectangle([117, 92, 253, 228], fill="#8a8a8a")
    d.rectangle([395, 126, 537, 268], fill="#8a8a8a")
    save(im, "omc_cmp_size.png")
    # colours: the same star colour on a dark and a light panel
    im = Image.new("RGB", (640, 360), "#f4f1ea")
    d = ImageDraw.Draw(im)
    d.rectangle([40, 40, 320, 330], fill="#1f2a5a")
    d.rectangle([320, 40, 600, 330], fill="#f7e9b0")
    d.polygon(star(185, 185, 95), fill="#5a62d0")
    d.polygon(star(455, 185, 95), fill="#5a62d0")
    save(im, "omc_cmp_color.png")
    # one nonagon, turned a little
    im = Image.new("RGB", (480, 480), "#f7f7f2")
    ImageDraw.Draw(im).polygon(poly(240, 245, 165, 9, rot=-73), fill="#8e44ad")
    save(im, "omc_shape_nonagon.png")
    # nine shapes in four colours, one triangle
    red, blue, green, yellow = "#d63a3a", "#2f6fd6", "#2e9e4f", "#f2c230"
    grid = [("circle", red), ("square", green), ("star", blue),
            ("square", yellow), ("triangle", blue), ("star", red),
            ("circle", green), ("star", yellow), ("square", red)]
    im = Image.new("RGB", (600, 600), "#f7f7f2")
    d = ImageDraw.Draw(im)
    for i, (shape, colour) in enumerate(grid):
        cx, cy = 110 + 190 * (i % 3), 110 + 190 * (i // 3)
        if shape == "circle":
            d.ellipse([cx - 62, cy - 62, cx + 62, cy + 62], fill=colour)
        elif shape == "square":
            d.rectangle([cx - 58, cy - 58, cx + 58, cy + 58], fill=colour)
        elif shape == "star":
            d.polygon(star(cx, cy, 70), fill=colour)
        else:
            d.polygon(poly(cx, cy + 10, 72, 3), fill=colour)
    save(im, "omc_shapes.png")

    # maps
    def town(path, places, north):
        im = Image.new("RGB", (1100, 640), "#eef0e6")
        d = ImageDraw.Draw(im)
        for yy in (110, 320, 530):
            d.rectangle([0, yy - 14, 900, yy + 14], fill="#ffffff")
        for xx in (170, 450, 730):
            d.rectangle([xx - 14, 0, xx + 14, 640], fill="#ffffff")
        f = font(26)
        for label, (cx, cy), colour in places:
            d.rounded_rectangle([cx - 70, cy - 34, cx + 70, cy + 34], radius=10, fill=colour, outline="#555555", width=2)
            w = d.textlength(label, font=f)
            d.text((cx - w / 2, cy - 16), label, font=f, fill="#222222")
        # legend panel on the right: a north arrow with 北 just past its tip
        d.rectangle([900, 0, 1100, 640], fill="#ffffff")
        d.line([900, 0, 900, 640], fill="#999999", width=2)
        bx, by = 995, 170
        d.ellipse([bx - 62, by - 62, bx + 62, by + 62], outline="#444444", width=2)
        ang = {"up": -90, "right": 0}[north]
        pt = lambda r, a: (bx + r * math.cos(math.radians(a)), by + r * math.sin(math.radians(a)))  # noqa: E731
        d.polygon([pt(44, ang), pt(14, ang + 90), pt(14, ang - 90)], fill="#c0392b")
        d.polygon([pt(44, ang + 180), pt(14, ang + 90), pt(14, ang - 90)], fill="#bbbbbb")
        lx, ly = pt(78, ang)
        d.text((lx - 13, ly - 15), "北", font=font(26), fill="#c0392b")
        d.text((995 - d.textlength("指北针", font=font(22)) / 2, 290), "指北针", font=font(22), fill="#444444")
        save(im, path)

    town("omc_map_a.png", [("火车站", (450, 320), "#f6d7a7"), ("医院", (730, 320), "#f5b7b1"), ("公园", (170, 320), "#b7e1b0"),
                           ("学校", (170, 110), "#aed6f1"), ("银行", (450, 530), "#d7bde2")], "up")
    town("omc_map_b.png", [("图书馆", (450, 320), "#aed6f1"), ("超市", (450, 530), "#f6d7a7"), ("博物馆", (170, 320), "#d7bde2"),
                           ("邮局", (730, 110), "#b7e1b0"), ("餐厅", (170, 530), "#f5b7b1")], "right")

    # image quality: one photo, edited copies side by side, labelled
    def pair(src, left, right, name):
        a, b = left(src.copy()), right(src.copy())
        w, h = src.size
        im = Image.new("RGB", (w * 2 + 30, h + 50), "white")
        d = ImageDraw.Draw(im)
        im.paste(a, (0, 50))
        im.paste(b, (w + 30, 50))
        for i, x0 in enumerate((0, w + 30)):
            d.text((x0 + w / 2 - 20, 8), f"图{i + 1}", font=font(30), fill="#222222")
        save(im, name)

    same = lambda im: im  # noqa: E731
    pair(photo("5415533b238cce4c"), lambda im: ImageEnhance.Brightness(im).enhance(0.91), same, "omc_q_bright.jpg")
    pair(photo("87b870791beab9c5"), same, lambda im: ImageEnhance.Color(im).enhance(0.8), "omc_q_color.jpg")
    pair(photo("9833e99007199d0c"), lambda im: im.filter(ImageFilter.GaussianBlur(0.8)), same, "omc_q_sharp.jpg")
    src = photo("78398d10a724e0cb")
    src.thumbnail((480, 480))
    w, h = src.size
    im = Image.new("RGB", (w * 2 + 20, h * 2 + 20), "white")
    for (cx, cy), s in zip(((0, 0), (w + 20, 0), (0, h + 20), (w + 20, h + 20)), (0.9, 1.3, 0.75, 1.1)):
        im.paste(ImageEnhance.Color(src).enhance(s), (cx, cy))
    save(im, "omc_q_grid.jpg")


MADE_NOTES = {
    "omc_q_bright.jpg": ("5415533b238cce4c", "同一张照片放两份，图1 调暗到 91%，加了「图1」「图2」标签"),
    "omc_q_color.jpg": ("87b870791beab9c5", "同一张照片放两份，图2 饱和度降到 80%，加了标签"),
    "omc_q_sharp.jpg": ("9833e99007199d0c", "同一张照片放两份，图1 高斯模糊（半径 0.8），加了标签"),
    "omc_q_grid.jpg": ("78398d10a724e0cb", "缩小后 2×2 放四份，各调了不同的饱和度"),
}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--xm-dir")
    ap.add_argument("--raw")
    a = ap.parse_args()
    cats = {}
    for q in Q:
        cats[q["category"]] = cats.get(q["category"], 0) + 1
        assert q["answer"] in q["options"] and len(set(q["options"])) == len(q["options"]), q
    xids = sorted({q["src"].split(":")[1] for q in Q if q["src"].startswith("xm3600:")} | {v[0] for v in MADE_NOTES.values()})
    missing = xm.copy([k for k in xids if any(q["src"] == f"xm3600:{k}" for q in Q)], a.xm_dir, a.raw)
    if missing:
        sys.exit(f"缺 XM3600 照片：{missing}（给 --xm-dir 或 --raw）")
    draw_made(xm.IMG, lambda k: xm.open_photo(k, a.xm_dir, a.raw))
    with open(SET, "w", encoding="utf-8") as fh:
        for i, q in enumerate(Q, 1):
            fh.write(json.dumps(dict(id=f"omc{i:03d}", **q), ensure_ascii=False) + "\n")
    xattr = xm.attribution(xids)
    attr = json.load(open(ATTR, encoding="utf-8")) if os.path.exists(ATTR) else {}
    for q in Q:
        if q["src"].startswith("xm3600:"):
            k = q["src"].split(":")[1]
            attr[q["image"]] = dict(xattr[k], dataset="Crossmodal-3600")
        elif q["image"] in MADE_NOTES:
            k, note = MADE_NOTES[q["image"]]
            attr[q["image"]] = dict(xattr[k], dataset="Crossmodal-3600", modified=note + "（gen_own_mc.py）")
        else:
            attr[q["image"]] = dict(OWN)
    with open(ATTR, "w", encoding="utf-8") as fh:
        json.dump(dict(sorted(attr.items())), fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    print(f"{len(Q)} 题 -> {os.path.relpath(SET)}；{dict(sorted(cats.items()))}")


if __name__ == "__main__":
    main()
