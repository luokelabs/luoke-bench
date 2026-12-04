#!/usr/bin/env python3
"""从 Tatoeba 中文句子生成三份公开打字题：sets/sentences.tsv（整句）、sets/fuzzy.tsv（模糊音）、sets/typo.tsv（打错）。

  make_public.py --src cmn_sentences.tsv[.bz2]     用下好的文件
  make_public.py --download DIR                    从 Tatoeba 下到 DIR 再生成
  --out DIR  写到别处（默认 sets/，会覆盖那三份）

要 pypinyin（0.55）、pypinyin-dict（0.9，只用来交叉核对）、opencc-python-reimplemented（0.1.7）：
  python3 -m venv venv && venv/bin/pip install pypinyin==0.55.0 pypinyin-dict==0.9.0 opencc-python-reimplemented==0.1.7

可重现：
- 只用编号 ≤ MAX_ID 的句子（2026-11-09 下的那份最大的编号），Tatoeba 之后加的句子不影响抽题；
  句子被删或被改了才会变（被改的照新的写，被删的由排在后面的顶上）。
- 抽题的顺序是 sha256(SEED + 句子编号) 排的，不依赖文件里的行序。
- 过滤：去掉句末标点（。？！…!?.），剩下的必须全是汉字（U+4E00–9FFF）、简繁转换后不变（只要简体）、去重；
  拼音用 pypinyin 默认词库（lazy_pinyin，ü 写成 v），每个字一个音节、每个音节都能换成小鹤的键。
- 人名（NAMES 里的译名）每档最多 5%。
- 多音字人工核过：OVERRIDES 是改过的拼音，DROP 是换掉的句子（拼音拿不准、或句子本身不适合），都写了原因。
  核的办法：每题的按键送进引擎（不开模型），正确结果不在整串候选里、首选和正确结果不一致、或 pypinyin 默认词库和
  pypinyin-dict（cc_cedict 词、8105 字表）给的拼音不一样的，逐条看。
- 他、她、它（都读 ta）只能靠语境分：另外两种写法写进「也算对」。

整句：四档字数（4–8、9–14、15–22、23–30）各约四分之一，共 450 题，方案 all。
模糊音：另抽 60 句（4–22 字，至少一处要改），把 zh/ch/sh 改成 z/c/s，ang/eng/ing 改成 an/en/in（ian/iang、uan/uang
不改，和引擎的模糊音规则一样），方案小鹤、全拼轮流。说明一列写改了哪几种和原来的拼音。
打错：另抽 80 句（4–22 字），按键里错一处：漏一个键、按成键盘上挨着的键、相邻两键打反（32 / 32 / 16 题；
照 luoke-ime engines/xiaohe/variants.py 的造法），只留错完整串不再是合法拼音的（和 Tests/e2e/typo.tsv 一样，
正确结果不会有歧义）。错了的音节在拼音一列写成 = 段（实际按的键），说明一列写错法和原来的拼音。方案小鹤、全拼轮流。
"""
import argparse
import bz2
import hashlib
import itertools
import os
import random
import re
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "https://downloads.tatoeba.org/exports/per_language/cmn/cmn_sentences.tsv.bz2"
MAX_ID = 14107208  # 2026-11-09 下载的 cmn_sentences.tsv 里最大的句子编号
SEED = "luoke-bench/ime/typing/2026-11-09"
BANDS = (("整句4-8", 4, 8, 113), ("整句9-14", 9, 14, 113), ("整句15-22", 15, 22, 112), ("整句23-30", 23, 30, 112))
N_FUZZY, N_TYPO = 60, 80
TYPO_OPS = ["del", "adj", "del", "adj", "swap"]  # 轮流：漏打 32、按到旁边 32、打反 16
NAMES = ("汤姆", "玛丽", "约翰", "杰克", "托姆", "比尔", "露西", "迈克", "鲍勃", "爱丽丝", "凯特", "杰西", "莉莉", "乔治", "彼得",
         "保罗", "大卫", "史密斯", "琼斯", "安娜", "艾米", "珍妮", "威廉", "詹姆斯", "苏珊", "琳达", "南希", "东尼", "汤米", "吉姆",
         "弗雷德", "萨米", "蕾拉", "卡尔", "莎拉", "萨拉", "亚历克斯", "马克", "理查德", "哈利", "莫莉", "罗伯特", "贝蒂", "奥巴马", "肯")
END = "。？！…!?.～~"
TA = "他她它"

# 人工核过、改正的拼音：句子编号 → 拼音（整句）
OVERRIDES = {
    "343366": "ta shang le shou huo yuan de dang",  # 上了……的当：的 de
    "8753042": "wo jue de wo men dei diao di jia ge",  # 我们得（děi）
    "8511060": "wo ke yi qing er yi ju de peng dao wo de jiao zhi",  # 轻而易举地（de）
    "8743668": "sa mi huan huan de ba lei la fang xia le shan",  # 缓缓地（de）
    "1888781": "wei yuan hui diao cha le shi gu de yuan yin",  # 调查了（le）
    "2453161": "wo bu zhi dao ta lai zhe li de que qie shi jian",  # 这里的 / 确切（不是「的确」）
    "8725771": "zai mei guo bu guan qu na ge cheng zhen dou hui you tu shu guan",  # 城镇都（dōu）会
    "332763": "quan ti xiao shou ren yuan tong xiao da dan de gong zuo le yi zhou",  # 通宵达旦地（de）
    "2431715": "mei tian dou zhe yang de chi sheng yu pian zhen shi tai ni wai le",  # 这样地（de）
    "2367629": "wo de nao hai li bu ting de fan teng zhe zhe ge wen ti",  # 不停地（de）
    "13891969": "zhe jia xiao mai pu bi ta ge bi de chao shi zhuan de duo",  # 赚 zhuàn
    "466094": "shui hai hui hua shi jian gei peng you xie yi feng chang xin ne",  # 长信 cháng
    "503013": "shi yi wei ci xiang de lao ren zi gao fen yong de wei ta de lin ju ge cao ping",  # 自告奋勇地（de）
    "13972612": "zhe ci shi gu rang wo qin shen ti hui dao le ji an quan dai shi duo me zhong yao de yi jian shi",  # 系（jì）安全带
    "4844808": "da zi ran de zhen shi he zhi pu wang wang shi zhi de zhu yi de yi shu zhong zui zhong yao de ji shi",  # 质朴 pǔ
    "502985": "lao shi ken ding yan juan le yi bian you yi bian de jiu zheng xue sheng shi juan zhong tong yang de cuo wu",  # 一遍地（de）
    "8593089": "si kan di na wei ya xian zai yi jing bu liu xing dai wei jing ren na zhong you jiao de tou kui le",  # 斯堪的（dì）纳维亚
    "13893668": "fu huo jie gun cai dan huo dong mei nian fu huo jie zhou yi dou hui zai bai gong de cao di shang ju xing",  # 周一都（dōu）会
    "9953341": "zai xue xiao shang ke qi jian hui she zhi guo ma lu jing cha yi yin dao xiao hai an quan de chuan guo fan mang de jie dao",  # 安全地（de）
    "2254004": "kao gu xue jia xun zhao zhe guan yu yuan gu shi qi de min zu ru he sheng huo de xian suo",  # 寻找着（zhe）
    "1779159": "ta shuang kuai de tong yi le",  # 爽快地（de）
    "852002": "ta da fang de dao qian",  # 大方地（de）
    "335035": "ji shang nin de an quan dai",  # 系（jì）上
    "408821": "ta hui tan ji ta ma",  # 弹（tán）吉他
    "1505020": "wo dei hao hao er de xue xi",  # 我得（děi）、好好儿地（de）
    "608123": "ta jing qi de kan zhe wo",  # 惊奇地（de）
}
# 换掉的句子：句子编号 → 原因
DROP = {
    "5918531": "错字：请勿望（忘）您的物品",
    "8905139": "错字：自由主义着（者）",
    "13965662": "错字：沾满玲（了）泥土",
    "3681193": "句子不通（机翻腔）",
    "850377": "伊色列（以色列）是罕见写法",
    "1208550": "错字：使他门（们）",
    "862672": "句子不通",
    "898032": "句子不通",
    "766035": "错字：裁减（剪）",
}

INITIALS = {"zh": "v", "ch": "i", "sh": "u"}
FINALS = {"a": "a", "o": "o", "e": "e", "i": "i", "u": "u", "v": "v", "ai": "d", "ei": "w", "ui": "v", "ao": "c", "ou": "z",
          "iu": "q", "ie": "p", "ue": "t", "ve": "t", "an": "j", "en": "f", "in": "b", "un": "y", "ang": "h", "eng": "g",
          "ing": "k", "ong": "s", "ia": "x", "ua": "x", "uo": "o", "iao": "n", "ian": "m", "uai": "k", "uan": "r",
          "iang": "l", "uang": "l", "iong": "s"}
ZERO = {"a": "aa", "ai": "ai", "an": "an", "ang": "ah", "ao": "ao", "e": "ee", "ei": "ei", "en": "en", "eng": "eg",
        "er": "er", "o": "oo", "ou": "ou"}
ROWS = ["qwertyuiop", "asdfghjkl", "zxcvbnm"]
POS = {ch: (r, c) for r, row in enumerate(ROWS) for c, ch in enumerate(row)}


def xiaohe(syl):
    for ini, key in INITIALS.items():
        if syl.startswith(ini):
            return key + FINALS[syl[2:]]
    if syl in ZERO:
        return ZERO[syl]
    return syl[0] + FINALS[syl[1:]]


def neighbors(ch):
    r, c = POS[ch]
    out = []
    for dr, dcs in ((0, (-1, 1)), (-1, (0, 1)), (1, (-1, 0))):
        for dc in dcs:
            rr, cc = r + dr, c + dc
            if 0 <= rr < 3 and 0 <= cc < len(ROWS[rr]):
                out.append(ROWS[rr][cc])
    return out


def h(*parts):
    return hashlib.sha256(("/".join([SEED] + [str(p) for p in parts])).encode()).hexdigest()


def load(src):
    opener = bz2.open if src.endswith(".bz2") else open
    out = []
    with opener(src, "rt", encoding="utf-8") as f:
        for line in f:
            p = line.rstrip("\n").split("\t")
            if len(p) >= 3 and p[0].isdigit() and int(p[0]) <= MAX_ID:
                out.append((p[0], p[2].strip()))
    return out


def all_syllables():
    """pypinyin 字表里出现过的全部读音（不带调），用来判断打错以后整串还是不是合法拼音。"""
    from pypinyin.contrib.tone_convert import to_normal
    from pypinyin.pinyin_dict import pinyin_dict
    out = set()
    for cp, readings in pinyin_dict.items():
        if 0x4E00 <= cp <= 0x9FFF:
            for r in readings.split(","):
                s = to_normal(r).replace("ü", "v")
                if s.isalpha():
                    out.add(s)
    return out


def is_valid(keys, scheme, syl, pairs):
    if scheme == "xiaohe":
        return len(keys) % 2 == 0 and all(keys[i:i + 2] in pairs for i in range(0, len(keys), 2))
    ok = [True] + [False] * len(keys)
    for i in range(1, len(keys) + 1):
        ok[i] = any(ok[j] and keys[j:i] in syl for j in range(max(0, i - 6), i))
    return ok[-1]


def ta_also(gold, py):
    """他/她/它读 ta 的位置换成另外两种：三处以内全部组合，多于三处只整句一起换。"""
    spots, choices = [], []
    for i, (c, s) in enumerate(zip(gold, py)):
        if c not in TA or s != "ta" or gold[i - 1:i] in ("吉", "利", "排"):  # 吉他、利他、排他不是代词
            continue
        spots.append(i)
        if gold[i - 1:i] == "其":  # 其他、其它两种写法都对（说人的「其他人」除外）
            choices.append("他" if gold[i + 1:i + 2] == "人" else "他它")
        else:
            choices.append(TA)
    if not spots:
        return []
    if len(spots) <= 3:
        combos = itertools.product(*choices)
    else:
        combos = ([t] * len(spots) for t in TA if all(t in ch for ch in choices))
    out = []
    for combo in combos:
        s = list(gold)
        for i, t in zip(spots, combo):
            s[i] = t
        s = "".join(s)
        if s != gold:
            out.append(s)
    return out


def flatten(syl):
    """模糊音：用户实际打的音（平舌、前鼻音）→ (音, 改了哪几种)。ian/iang、uan/uang 不改。"""
    done = []
    for ini in ("zh", "ch", "sh"):
        if syl.startswith(ini):
            syl = syl[0] + syl[2:]
            done.append(ini[0] + "/" + ini)
            break
    if syl.endswith("ang") and not syl.endswith(("iang", "uang")):
        syl, _ = syl[:-1], done.append("an/ang")
    elif syl.endswith("eng"):
        syl, _ = syl[:-1], done.append("en/eng")
    elif syl.endswith("ing"):
        syl, _ = syl[:-1], done.append("in/ing")
    return syl, done


def make_typo(py, scheme, op, rng, syl, pairs):
    """按键里错一处 → (拼音一列, 说明)；错完还是合法拼音的返回 None。"""
    units = [xiaohe(s) if scheme == "xiaohe" else s for s in py]
    keys = "".join(units)
    spans, at = [], 0
    for u in units:
        spans.append((at, at + len(u)))
        at += len(u)
    for _ in range(20):
        if op == "del":
            i = rng.randrange(len(keys))
            new, touched, what = keys[:i] + keys[i + 1:], {i}, f"漏打 {keys[i]}"
        elif op == "adj":
            i = rng.randrange(len(keys))
            to = rng.choice(neighbors(keys[i]))
            new, touched, what = keys[:i] + to + keys[i + 1:], {i}, f"{keys[i]} 按成旁边的 {to}"
        else:
            spots = [j for j in range(len(keys) - 1) if keys[j] != keys[j + 1]]
            i = rng.choice(spots)
            new, touched, what = keys[:i] + keys[i + 1] + keys[i] + keys[i + 2:], {i, i + 1}, f"{keys[i]}{keys[i + 1]} 打反"
        if is_valid(new, scheme, syl, pairs):
            continue
        hit = [k for k, (a, b) in enumerate(spans) if any(a <= t < b for t in touched)]
        lo, hi = hit[0], hit[-1]
        a, b = spans[lo][0], spans[hi][1]
        typed = new[a:b + (len(new) - len(keys))]
        cols = py[:lo] + ["=" + typed] + py[hi + 1:]
        return " ".join(cols), f"{what}；原 {' '.join(py[lo:hi + 1])}"
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src")
    ap.add_argument("--download", metavar="DIR")
    ap.add_argument("--out", default=os.path.join(HERE, "sets"))
    args = ap.parse_args()
    if args.download:
        os.makedirs(args.download, exist_ok=True)
        args.src = os.path.join(args.download, "cmn_sentences.tsv.bz2")
        urllib.request.urlretrieve(URL, args.src)
    if not args.src:
        ap.error("要 --src 或 --download")
    import opencc
    from pypinyin import lazy_pinyin
    t2s = opencc.OpenCC("t2s")
    han = re.compile(r"^[一-鿿]+$")

    pool, seen = [], set()
    for sid, s in sorted(load(args.src), key=lambda x: h(x[0])):
        s = s.rstrip(END)
        if not han.match(s) or s in seen or t2s.convert(s) != s or sid in DROP:
            continue
        seen.add(s)
        py = OVERRIDES[sid].split() if sid in OVERRIDES else lazy_pinyin(s, v_to_u=False, errors="ignore")
        if len(py) != len(s):
            continue
        try:
            [xiaohe(x) for x in py]
        except (KeyError, IndexError):
            continue
        pool.append((sid, s, py))
    used = set()

    def named(s):
        return any(n in s for n in NAMES)

    def take(n, ok, cap):
        got, names = [], 0
        for item in pool:
            if item[0] in used or not ok(item):
                continue
            if named(item[1]):
                if names + 1 > cap:
                    continue
                names += 1
            got.append(item)
            used.add(item[0])
            if len(got) == n:
                break
        return got

    rows = {"sentences": [], "fuzzy": [], "typo": []}
    for cat, lo, hi, n in BANDS:
        for sid, s, py in take(n, lambda x: lo <= len(x[1]) <= hi, int(n * 0.05)):
            note = "拼音人工改过" if sid in OVERRIDES else ""
            rows["sentences"].append([cat, "all", f"tatoeba:{sid}", "-", " ".join(py), s, "|".join(ta_also(s, py)), note])

    def fuzzy_ok(x):
        return 4 <= len(x[1]) <= 22 and any(flatten(p)[1] for p in x[2])

    for k, (sid, s, py) in enumerate(take(N_FUZZY, fuzzy_ok, int(N_FUZZY * 0.05))):
        typed, kinds = [], []
        for p in py:
            t, d = flatten(p)
            typed.append(t)
            kinds += [x for x in d if x not in kinds]
        rows["fuzzy"].append(["模糊音", ("xiaohe", "quanpin")[k % 2], f"tatoeba:{sid}", "-", " ".join(typed), s,
                              "|".join(ta_also(s, py)), "、".join(kinds) + "；原 " + " ".join(py)])

    syl = all_syllables()
    pairs = {xiaohe(s) for s in syl if s[:2] not in ("ng", "hm") and s not in ("m", "n", "ng", "hm", "hng")
             and _safe(xiaohe, s)}
    k = 0
    for sid, s, py in pool:
        if k == N_TYPO:
            break
        if sid in used or not 4 <= len(s) <= 22 or (named(s) and sum(named(r[5]) for r in rows["typo"]) >= int(N_TYPO * 0.05)):
            continue
        scheme = ("xiaohe", "quanpin")[k % 2]
        rng = random.Random(h("typo", sid))
        got = make_typo(py, scheme, TYPO_OPS[k % len(TYPO_OPS)], rng, syl, pairs)
        if not got:
            continue
        used.add(sid)
        rows["typo"].append(["打错", scheme, f"tatoeba:{sid}", "-", got[0], s, "|".join(ta_also(s, py)), got[1]])
        k += 1

    head = {
        "sentences": "# Tatoeba 中文整句（make_public.py 生成；多音字人工核过）。四档字数各约四分之一；方案 all 是小鹤、全拼、自然码各打一遍。",
        "fuzzy": "# 模糊音（make_public.py 生成）：拼音一列是用户实际打的音（平舌、前鼻音），跑的时候开六组模糊音。",
        "typo": "# 打错（make_public.py 生成）：按键里错一处，= 段是实际按的键；正确结果是原句。",
    }
    prefix = {"sentences": "s", "fuzzy": "fz", "typo": "ty"}
    width = {"sentences": 3, "fuzzy": 2, "typo": 2}
    os.makedirs(args.out, exist_ok=True)
    for name, rs in rows.items():
        with open(os.path.join(args.out, name + ".tsv"), "w", encoding="utf-8") as f:
            f.write(head[name] + "\n")
            f.write("# 句子来自 Tatoeba（https://tatoeba.org，CC BY 2.0 FR），来源一列是句子编号；署名见 ime/DATA_LICENSE.md。\n")
            f.write("# 编号\t类别\t方案\t来源\t前文\t拼音\t正确结果\t也算对\t说明\n")
            for i, r in enumerate(rs, 1):
                f.write("\t".join([f"{prefix[name]}{i:0{width[name]}d}"] + r) + "\n")
        print(name, len(rs), file=sys.stderr)


def _safe(fn, x):
    try:
        fn(x)
        return True
    except (KeyError, IndexError):
        return False


if __name__ == "__main__":
    main()
