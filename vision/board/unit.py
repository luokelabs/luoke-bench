"""白板整理的出题和判分（接进 vision/run_vision.py 用）：unit(item) -> [{"text", "media", "expect", "check"}]。

- point（问一处）：题 +「只回答答案本身，尽量短。」；vlm.short_match 对 answers。
- transcribe / points / todos：题 +「划掉的内容不算，不用写。」；facts 每条「关键词|同义」用 vlm.has 找，
  覆盖率 ≥ 0.75 记 1（4 条可漏 1 条，3 条要全对），否则 0。transcribe 另报 char_accuracy（vlm.char_accuracy 对着 ref 全文，只报不进分）。
- 都先看 never（划掉的字、别的栏的内容、改之前的时间地点）：回答里出现就 0 分。不算命中的：被 ~~ ~~ 包着；
  前后约 6 个字里有「划掉、划去、删掉、删除、取消、作废、原定、原来、原为、原、旧、改为、改成、改到、不算」
  （「12/15（原12/10已划掉）」）；前 3 个字有「不没别勿无未非」。数字照 vlm.contains 不从大数里截。

check 返回 {"score", ...}：另报 never 命中；非 point 题另报 coverage、missed；transcribe 另报 char_accuracy。
图片由 run_vision.img_path(item) 取（item 有 page）。
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import vlm  # noqa: E402

POINT_SUFFIX = "\n只回答答案本身，尽量短。"
LIST_SUFFIX = "\n划掉的内容不算，不用写。"
NEG = set("不没别勿无未非")
COVER = 0.75
CUES = ("划掉", "划去", "删掉", "删除", "取消", "作废", "原定", "原来", "原为", "改为", "改成", "改到", "不算", "原", "旧")
WIN = 6


def never_hits(never, reply):
    """被 ~~ ~~ 包着的、前后约 6 个字里有「划掉、取消、原来、改为……」的、前 3 个字有否定词的，都不算命中。"""
    t = vlm.norm(re.sub(r"~~.*?~~", " ", reply or "", flags=re.S))
    hits = []
    for spec in never:
        for alt in vlm.alts(spec):
            a = vlm.norm(alt)
            if not a:
                continue
            pre = r"(?<![\d.至])" if a[0].isdigit() else ""
            post = r"(?![\d.])" if a[-1].isdigit() else ""
            for m in re.finditer(pre + re.escape(a) + post, t):
                around = t[max(0, m.start() - WIN):m.start()] + "|" + t[m.end():m.end() + WIN]
                if not NEG & set(t[max(0, m.start() - 3):m.start()]) and not any(c in around for c in CUES):
                    hits.append(alt)
                    break
    return hits


def check_point(item, reply):
    bad = never_hits(item.get("never", []), reply)
    return {"score": float(not bad and vlm.short_match(item["answers"], reply)), "never": bad}


def check_list(item, reply):
    facts = item["facts"]
    missed = [f for f in facts if not vlm.has(reply, f)]
    cover = 1 - len(missed) / len(facts)
    bad = never_hits(item.get("never", []), reply)
    out = {"score": float(cover >= COVER and not bad), "coverage": round(cover, 3), "missed": missed, "never": bad}
    if item["kind"] == "transcribe":
        out["char_accuracy"] = round(vlm.char_accuracy(item["ref"], reply), 3)
    return out


def unit(item):
    if item["kind"] == "point":
        return [{"text": item["q"] + POINT_SUFFIX, "media": "image", "expect": item["answers"][0],
                 "check": lambda rep: check_point(item, rep)}]
    if item["kind"] in ("transcribe", "points", "todos"):
        return [{"text": item["q"] + LIST_SUFFIX, "media": "image", "expect": item["ref"],
                 "check": lambda rep: check_list(item, rep)}]
    raise KeyError(item["kind"])


def load():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sets", "board.jsonl")
    return [json.loads(line) for line in open(path, encoding="utf-8") if line.strip()]


def selftest():
    ok = True
    items = {x["id"]: x for x in load()}
    for it in items.values():
        for u in unit(it):
            right, wrong = u["check"](u["expect"]), u["check"]("我不太确定。")
            if right["score"] != 1.0 or wrong["score"] != 0.0:
                print(f"  {it['id']}: 参考答案 {right}，乱答 {wrong['score']}")
                ok = False
            if it["kind"] == "transcribe" and right.get("char_accuracy") != 1.0:
                print(f"  {it['id']}: 参考答案的字准确率 {right.get('char_accuracy')}")
                ok = False

    def score(i, rep):
        return unit(items[i])[0]["check"](rep)["score"]

    cases = [
        ("bd06", "周五 10:30", 1), ("bd06", "周四14:00", 0), ("bd06", "改到周五10:30", 1),
        ("bd09", "12万", 1), ("bd09", "10万", 0), ("bd25", "2,990元/台", 1), ("bd25", "3050", 0),
        ("bd31", "下午3点", 1), ("bd31", "14:30", 0), ("bd34", "陈思", 1), ("bd34", "刘洋", 0),
        ("bd36", "5楼502", 1), ("bd36", "301", 0), ("bd20", "方案 B", 1), ("bd20", "方案A", 0),
        ("bd01", "上线：12/15（原12/10已划掉）", None), ("bd33", "（团建方案已取消）", None), ("bd06", "周五10:30（原周四已划掉）", 1),
        ("bd20", "B，不选方案A", 1), ("bd26", "搬家公司没联系；网费过户；新家钥匙找物业拿", 1),
        ("bd23", "12/1（周二）15:00", 1), ("bd39", "45万", 1),
        ("bd12", "31.5", 1), ("bd12", "4.3%", 0), ("bd37", "年底调薪方案", 1), ("bd37", "采购新服务器", 0),
        ("bd03", "报价单发客户（老陈）、样品寄出（小林）、周四前订会议室", 1),
        ("bd03", "报价单发客户、样品寄出、周四前订会议室、约供应商吃饭", 0),
        ("bd08", "需求中途改了3次；测试时间不够；接口文档没更新", 1),
        ("bd08", "需求中途改了3次；测试时间不够；接口文档没更新；上线零事故", 0),
        ("bd01", "12月版本 v2.3 上线计划：1. 登录页改版，设计稿12/2前定；2. 支付回调加重试；3. 埋点补齐（小周）；上线12/10；风险：第三方接口限流", 0),
        ("bd21", "11/24周会：双十二活动页周四提测；首页banner换成橙色；客服排班周末加2人；下周起日报改周报", 1),
        ("bd21", "11/24周会：双十二活动页周四提测；首页banner换成红色；客服排班周末加2人；下周起日报改周报", 0),
    ]
    for i, rep, want in cases:
        if want is None:        # 只看 never 不命中
            if never_hits(items[i]["never"], rep):
                print(f"  用例 {i} {rep!r}: never 不该命中 {never_hits(items[i]['never'], rep)}")
                ok = False
            continue
        got = score(i, rep)
        if got != want:
            print(f"  用例 {i} {rep[:30]!r}: 得 {got}，应 {want}")
            ok = False
    ca = unit(items["bd13"])[0]["check"]("项目里程碑 11/10 需求冻结 11/28 联调完成 12/8 灰度10% 12/15 全量上线")["char_accuracy"]
    if ca < 0.95:
        print(f"  bd13 去掉对勾和空格的抄写字准确率 {ca}")
        ok = False
    print(f"board selftest {'OK' if ok else 'FAIL'}：{len(items)} 题，{len(cases) + 1} 条用例")
    return ok


if __name__ == "__main__":
    sys.exit(0 if selftest() else 1)
