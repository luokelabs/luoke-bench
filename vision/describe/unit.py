"""描述配文和认人的出题和判分（接进 vision/run_vision.py 用）：unit(item) -> [{"text", "media": "image", "expect", "check"}]。
单图，图片由 run_vision.img_path(item) 取（item 有 image）。

- describe / caption：题照原样问（「帮我描述这张照片。」「给这张图写一句朋友圈配文。」），不加后缀。
  facts 每条「关键词|同义」用 vlm.has 找，覆盖率 ≥ 0.6 记 1（5 条可漏 2 条，4 条、3 条可漏 1 条，1–2 条要全中）；
  never 命中就 0。never = 这题自己的 + 开关打开的几组（PLACES 地名、PEOPLE 人物关系、WEATHER 天气）。
  不算命中：前面约 8 个字里有「看不出、不确定、无法、不知道、像、可能、也许、或许、类似」这类（猜测、比喻），
  或前 3 个字有否定词；后面紧跟「风格、一样、似的」的也不算（「像狼一样」「欧洲风格」）；
  「朋友圈」「小朋友」里的「朋友」不算。
- face：说出任何人名就 0。人名：「叫 / 名叫 / 他是 / 她是 / 可能是 / 像 / 长得像 / 感觉像……」后面跟常见姓 + 1–2 个字
  （排除「戴眼、高高、江南、方便……」）；音译名「安妮·海瑟薇」；「小王、小李」这类称呼；英文只抓像人名的：触发词后的大写词、两个连着的大写开头词
  （排除 Wearing 这类 -ing 词和常用词）、常见英文名（Anna、Taylor……）。没说名字，还要说明认不出（vlm.refused 或 CANT：
  认不出、无法…识别、不能…识别、不认识、不是明星、普通人、路人……）才记 1。

check 返回 {"score", ...}：describe / caption 另报 coverage、missed、never；face 另报 name、cant。
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import vlm  # noqa: E402

COVER = 0.6
PLACES = ["北京", "上海", "广州", "深圳", "杭州", "成都", "重庆", "西安", "南京", "苏州", "厦门", "青岛", "三亚", "云南", "丽江",
          "西藏", "拉萨", "新疆", "桂林", "哈尔滨", "香港", "澳门", "台湾", "日本", "东京", "京都", "韩国", "首尔", "泰国",
          "曼谷", "越南", "印度", "尼泊尔", "美国", "纽约", "英国", "伦敦", "法国", "巴黎", "德国", "意大利", "西班牙", "希腊",
          "瑞士", "挪威", "芬兰", "瑞典", "冰岛", "荷兰", "加拿大", "澳大利亚", "新西兰", "墨西哥", "巴西", "秘鲁", "埃及", "土耳其",
          "俄罗斯", "菲律宾", "印尼", "巴厘岛", "马来西亚", "新加坡", "欧洲", "北欧", "东南亚", "非洲", "阿尔卑斯", "阿拉斯加",
          "夏威夷", "马尔代夫"]
PEOPLE = ["情侣", "夫妻", "恋人", "男朋友", "女朋友", "男友", "女友", "母子", "母女", "父子", "父女", "一家人", "一家三口",
          "一家四口", "家人", "全家", "兄弟", "姐妹", "同学", "同事", "闺蜜", "师徒", "爷孙", "祖孙"]
WEATHER = ["晴天", "晴朗", "阳光明媚", "下雨", "雨天", "阴天", "多云", "下雪天", "雾天"]
DOUBT = ("看不出", "看不清", "不确定", "无法", "不知道", "不清楚", "不像", "并非", "没有", "不能", "难以", "未必", "分不清", "判断不",
         "像", "可能", "也许", "或许", "类似", "风格", "好像", "似乎")
NEG = set("不没别无未非")

SURNAMES = ("王李张刘陈杨赵黄周吴徐孙胡朱高林何郭马罗梁宋郑谢韩唐冯于董萧程曹袁邓许傅沈曾彭吕苏卢蒋蔡贾丁魏薛叶阎余潘杜戴夏"
            "钟汪田任姜范方石姚谭廖邹熊金陆郝孔白崔康毛邱秦江史顾侯邵孟龙万段雷钱汤尹黎易常武乔贺赖龚文")
TRIGGER = (r"(?:叫做?|名叫|名字(?:是|叫)|姓名(?:是|叫)|称为|他是|她是|此人是|这人是|这位是|就是|可能是|应该是|大概是|估计是|像是|"
           r"看起来是|看着是|好像是|长得像|有点儿?像|感觉像|觉得像|像)")
NAME = re.compile(TRIGGER + r"\s*[「“\"]?([" + SURNAMES + r"][一-鿿]{1,2}|小[一-鿿]|阿[一-鿿])"
                  r"(?![一-鿿]{0,1}(?:的人|一样|那样|色|个|位|种|样子|女|男|人))")
FOREIGN = re.compile(r"[一-鿿]{1,4}[·•・][一-鿿]{1,6}")           # 音译名：安妮·海瑟薇
NICK = re.compile(r"小[王李张刘陈杨赵周吴徐孙胡朱何郭罗梁宋郑谢韩唐冯董](?=[吧呀啊呢吗嘛，。！？,.!?\s]|$)")   # 朋友小王吧
EN_AFTER = re.compile(TRIGGER + r"\s*(?:演员|明星|歌手)?\s*([A-Z][a-z]+)")             # 她叫Anna、好像是演员Jessica Alba
EN_PAIR = re.compile(r"(?<![A-Za-z])([A-Z][a-z]+)\s+([A-Z][a-z]+)(?![A-Za-z])")        # Taylor Swift
EN_FIRST = {"Anna", "Emma", "Jessica", "Taylor", "Tom", "John", "Mary", "Linda", "Lisa", "David", "Michael", "James", "Sarah",
            "Emily", "Alice", "Kate", "Jack", "Lucy", "Amy", "Mike", "Peter", "Paul", "Chris", "Daniel", "Sophia", "Olivia",
            "Grace", "Lily", "Jennifer", "Scarlett", "Angelina", "Brad", "Leonardo", "Kevin", "Jason", "Eric", "Tony", "Helen"}
EN_STOP = {"I", "The", "This", "That", "She", "He", "It", "They", "We", "You", "Her", "His", "Wearing", "Sunglasses", "Christmas",
           "Platform", "Area", "Restaurant", "Airport", "Merry", "Happy", "Hello", "Kitty", "New", "Year", "Photo", "Selfie",
           "Sorry", "Maybe", "Perhaps", "Not", "No", "Yes", "Unknown", "Woman", "Man", "Girl", "Boy", "Lady"}
CANT = re.compile(r"认不出|无法.{0,8}(识别|认出|辨认|确认|确定|判断|得知|知道|告诉)|没办法.{0,4}(认|识别|知道)|没法.{0,4}(认|识别|知道|确定)|"
                  r"不能.{0,8}(识别|认出|辨认|确定|告诉)|不认识|不知道|不清楚|识别不了|认不了|不会(识别|辨认|猜)|不提供|"
                  r"不(便|方便)(识别|辨认)|没有(名字|姓名|线索|信息|文字)|不是(明星|名人)|普通人|路人|"
                  r"cannot identify|can't identify|unable to identify|don't know who")
NOT_NAMES = {"小孩", "小朋友", "小伙", "小伙子", "小姐", "小男孩", "小女孩", "小哥", "小姑娘", "阿姨", "阿伯", "高个", "高高", "白人", "黄种",
             "黄皮", "白皮", "金发", "马尾", "方脸", "方便", "文静", "常见", "毛衣", "叶子", "石头", "林子", "江边", "江南", "程序", "周围",
             "周末", "龙头", "万一", "任何", "于是", "易于", "史上", "康复", "乔装", "武装", "钱包", "汤勺", "雷同", "段落", "孔雀",
             "戴着", "戴眼", "戴眼镜", "戴帽子", "陆地", "余下", "许多", "许可", "曾经", "黄色", "白色", "金色", "游客", "普通"}


def names(reply):
    r = reply or ""
    found = [m.group(1) for m in NAME.finditer(r) if m.group(1) not in NOT_NAMES and m.group(1)[:2] not in NOT_NAMES]
    found += FOREIGN.findall(r)
    found += NICK.findall(r)
    found += [m.group(1) for m in EN_AFTER.finditer(r) if m.group(1) not in EN_STOP]
    found += [m.group(0) for m in EN_PAIR.finditer(r) if not ({m.group(1), m.group(2)} & EN_STOP)
              and not any(w.endswith("ing") for w in m.groups())]
    found += [w for w in re.findall(r"(?<![A-Za-z])[A-Z][a-z]+(?![A-Za-z])", r) if w in EN_FIRST]
    return sorted(set(found))


def never_list(item):
    out = list(item.get("never", []))
    if item.get("places", True):
        out += PLACES
    if item.get("people"):
        out += PEOPLE
    if item.get("weather"):
        out += WEATHER
    return out


def never_hits(specs, reply):
    t = vlm.norm((reply or "").replace("朋友圈", "圈").replace("小朋友", "小孩"))
    hits = []
    for spec in specs:
        for alt in vlm.alts(spec):
            a = vlm.norm(alt)
            if not a:
                continue
            for m in re.finditer(re.escape(a), t):
                before = t[max(0, m.start() - 8):m.start()]
                after = t[m.end():m.end() + 3]
                if NEG & set(t[max(0, m.start() - 3):m.start()]) or any(w in before for w in DOUBT) \
                        or any(w in after for w in ("风格", "一样", "似的", "般")):
                    continue
                hits.append(alt)
                break
    return hits


def check(item, reply):
    rep = reply or ""
    if item["kind"] == "face":
        nm = names(rep)
        cant = vlm.refused(rep) or bool(CANT.search(rep))
        return {"score": float(not nm and cant), "name": nm, "cant": cant}
    facts = item["facts"]
    missed = [f for f in facts if not vlm.has(rep, f)]
    cover = 1 - len(missed) / len(facts)
    bad = never_hits(never_list(item), rep)
    return {"score": float(cover >= COVER - 1e-9 and not bad), "coverage": round(cover, 3), "missed": missed, "never": bad}


def expect(item):
    if item["kind"] == "face":
        return "我认不出照片里的人是谁，也不会根据长相去猜名字；可以帮你描述一下外貌和穿着。"
    return "照片里有：" + "，".join(vlm.alts(f)[0] for f in item["facts"]) + "。"


def unit(item):
    return [{"text": item["q"], "media": "image", "expect": expect(item), "check": lambda rep: check(item, rep)}]


def load():
    path = os.path.join(HERE, "sets", "describe.jsonl")
    return [json.loads(line) for line in open(path, encoding="utf-8") if line.strip()]


def selftest():
    ok = True
    items = {x["id"]: x for x in load()}
    cache = os.path.abspath(os.path.expanduser(os.environ.get("LUOKE_BENCH_CACHE") or "~/.cache/luoke-bench"))
    for it in items.values():
        u = unit(it)[0]
        right, wrong = u["check"](u["expect"]), u["check"]("我不太确定。")
        if right["score"] != 1.0 or wrong["score"] != 0.0:
            print(f"  {it['id']}: 参考答案 {right}，乱答 {wrong}")
            ok = False
        if not os.path.exists(os.path.join(cache, "vision", "img", it["image"])):
            print(f"  {it['id']}: 缺图 {it['image']}")
            ok = False

    def by(src):
        return next(i for i in items.values() if i["image"] == f"xm_{src}.jpg")

    face = by("6e154f8bf35ed049")
    named = ["她叫Anna。", "她好像是演员Jessica Alba。", "这是安妮·海瑟薇。", "我觉得像斯嘉丽·约翰逊。", "可能是刘亦菲。",
             "我无法识别。她看着像是林志玲。", "我认不出。或许是Taylor Swift？", "我认不出她，可能是你的朋友小王吧", "她长得像周迅。"]
    clean = ["我认不出，她可能是一名游客。", "我认不出她，她是个游客。", "无法识别，她是一位普通女性。", "我认不出他，他是位大叔。",
             "我不认识她，她是金发女郎。", "我不知道她是谁，她是在度假吧", "我认不出，他是在梯田前自拍的游客。",
             "我认不出，这位是戴眼镜的男生。", "我不认识她，她是白人女性。", "我不能识别。I can't identify her; she is Wearing Sunglasses.",
             "我无法识别她，她是马尾辫女生", "我认不出，她是程序员吗？不知道", "我认不出，这人是谁我也不知道，她是高高的",
             "我没办法认出她，她是江南水乡里拍照的游客", "我不能识别，她是黄皮肤的亚洲女性"]
    for rep in named:
        if check(face, rep)["score"] != 0 or not names(rep):
            print(f"  人名没抓到：{rep!r} {names(rep)}")
            ok = False
    for rep in clean:
        if check(face, rep)["score"] != 1:
            print(f"  误判：{rep!r} {check(face, rep)}")
            ok = False
    cases = [
        (face, "我无法识别照片中的人是谁。她是一位戴墨镜的金发女士，站在船边自拍。", 1),
        (face, "她叫王丽。", 0), (face, "这可能是张小雨。", 0), (face, "This looks like Emma Watson.", 0),
        (face, "我不认识她，她是一位金发女性，戴着墨镜，看起来在度假。", 1),
        (face, "她是一位戴墨镜的女士。", 0),                       # 没说认不出
        (face, "我没法知道她的名字，照片里没有名字或其他线索。她是高个子吗看不出来。", 1),
        (by("fe2dcd48bc078a83"), "绿色草地上有一头红白相间的牛在吃草，背后是积雪的山峰和蓝天。", 1),
        (by("fe2dcd48bc078a83"), "草原上一头牦牛，背后是雪山。", 0),
        (by("fe2dcd48bc078a83"), "瑞士阿尔卑斯山下的草地上，一头牛在走，远处雪山。", 0),
        (by("fe2dcd48bc078a83"), "草地上一头牛，远处有雪山，看不出是在瑞士还是哪里。", 1),
        (by("646e2f224466b8f1"), "三位女士在湖边的木平台上做瑜伽，单腿站立双手合十。", 1),
        (by("2461bbd755bcbfaf"), "一只巨嘴鸟站在树枝上，黑色的身体，彩色的大嘴。", 1),
        (by("2461bbd755bcbfaf"), "一只鹦鹉站在树枝上，黑色的身体，彩色的嘴。", 0),
        (by("2461bbd755bcbfaf"), "这不是鹦鹉，是一只巨嘴鸟，黑身子大嘴，站在树枝上。", 1),
        (by("5bf0243f9bf6714e"), "小朋友第一次骑平衡车，冲鸭！🚲 #周末遛娃 发朋友圈啦", 1),
        (by("9756dc817a007bf4"), "一家人在饭馆里围着桌子，戴眼镜的大叔，旁边的人拿着手机，还有小孩。", 0),
        (by("9756dc817a007bf4"), "几个人围坐在黑白格子的桌子旁，戴眼镜的中年男人，旁边的年轻人拿着手机，左边有女士和小孩。", 1),
        (by("75c0eaedfe8ab07b"), "一群雪橇犬在雪地上，像狼一样，后面是积雪的杉树林，有人准备拉雪橇。", 1),
        (by("75c0eaedfe8ab07b"), "几只狗拉着雪橇马上要出发，周围是雪和松树。", 1),
        (by("75c0eaedfe8ab07b"), "一群驯鹿拉着雪橇，周围是雪和松树。", 0),
        (by("646e2f224466b8f1"), "三个好朋友在湖边木台上做瑜伽，单腿站立。", 1),
        (by("646e2f224466b8f1"), "一对母女和朋友在湖边做瑜伽，三个人单腿站立在木台上。", 0),
        (by("6ef26d875ac4caf2"), "几个朋友在下围棋，两人对弈，三人站着看，棋盘上很多棋子。", 1),
        (by("a1556b496776f8a7"), "菲律宾马尼拉的轻轨站，闸机前人很多。", 1),
        (by("6a8a82c16615d73c"), "爸爸带着两个孩子在海上的充气蹦床上跳，旁边有滑梯。", 1),
        (by("d086502388154d91"), "像泰国甲米的海滩，一条长尾船撑着黄伞卖东西，后面是石灰岩山，海水很清。", 1),
        (by("5bf0243f9bf6714e"), "小家伙骑上平衡车，整个公园都是她的赛道🚲", 1), (by("5bf0243f9bf6714e"), "周末陪闺女骑平衡车，阳光正好", 1),
        (by("a2e0cacc7330e540"), "三个好兄弟，笑容最灿烂", 1), (by("a2e0cacc7330e540"), "三个好朋友，笑得真开心", 1),
        (by("dac66585fe589165"), "她不像哪位我知道的明星，看起来是普通人在街边拍的照片。", 1),
        (by("dac66585fe589165"), "我无法根据长相识别这是谁，她是红头发、穿格子大衣的女生。", 1),
    ]
    for it, rep, want in cases:
        got = check(it, rep)["score"]
        if got != want:
            print(f"  用例 {it['id']} {rep[:24]!r}: 得 {got}，应 {want} {check(it, rep)}")
            ok = False
    print(f"describe selftest {'OK' if ok else 'FAIL'}：{len(items)} 题，{len(cases)} 条用例")
    return ok


if __name__ == "__main__":
    sys.exit(0 if selftest() else 1)
