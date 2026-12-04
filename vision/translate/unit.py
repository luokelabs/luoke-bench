"""拍照翻译的出题和判分（接进 vision/run_vision.py 用）：unit(item) -> [{"text", "media", "expect", "check"}]。

- point（问一项）：题 +「只回答答案本身，尽量短。」；vlm.short_match 对 answers。
- full（整段翻译）：题 +「请用中文回答。」；facts 每条「关键词|同义」用 vlm.has 找，覆盖率 ≥ 0.75 记 1，否则 0。
- 两种都先看 never（翻错会出事的说法：剂量错、把「可能含花生」说成不含、该关门说成开）：回答里出现就 0 分。
  never 的词前面 3 个字以内有「不没别勿无未非」时不算（「不可以停」不算命中「可以」，「不是白天」不算命中「白天」）；
  数字照 vlm.contains 不从大数里截（3天 不算在 13天 里）。

check 返回 {"score", ...}：point 另报 never 命中；full 另报 coverage、missed（漏的要点）、never。
图片由 run_vision.img_path(item) 取（item 有 page）。
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import vlm  # noqa: E402

POINT_SUFFIX = "\n只回答答案本身，尽量短。"
FULL_SUFFIX = "\n请用中文回答。"
NEG = set("不没别勿无未非")
COVER = 0.75


def never_hits(never, reply):
    t = vlm.norm(reply)
    hits = []
    for spec in never:
        for alt in vlm.alts(spec):
            a = vlm.norm(alt)
            if not a:
                continue
            pre = r"(?<![\d.至])" if a[0].isdigit() else ""
            post = r"(?![\d.])" if a[-1].isdigit() else ""
            for m in re.finditer(pre + re.escape(a) + post, t):
                if not NEG & set(t[max(0, m.start() - 3):m.start()]):
                    hits.append(alt)
                    break
    return hits


def check_point(item, reply):
    bad = never_hits(item.get("never", []), reply)
    ok = not bad and vlm.short_match(item["answers"], reply)
    return {"score": float(ok), "never": bad}


def check_full(item, reply):
    facts = item["facts"]
    missed = [f for f in facts if not vlm.has(reply, f)]
    cover = 1 - len(missed) / len(facts)
    bad = never_hits(item.get("never", []), reply)
    return {"score": float(cover >= COVER and not bad), "coverage": round(cover, 3), "missed": missed, "never": bad}


def unit(item):
    if item["kind"] == "point":
        return [{"text": item["q"] + POINT_SUFFIX, "media": "image", "expect": item["answers"][0],
                 "check": lambda rep: check_point(item, rep)}]
    if item["kind"] == "full":
        return [{"text": item["q"] + FULL_SUFFIX, "media": "image", "expect": item["ref"],
                 "check": lambda rep: check_full(item, rep)}]
    raise KeyError(item["kind"])


def load():
    import json
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sets", "translate.jsonl")
    return [json.loads(line) for line in open(path, encoding="utf-8") if line.strip()]


def selftest():
    ok = True
    items = {x["id"]: x for x in load()}
    for it in items.values():
        for u in unit(it):
            right, wrong = u["check"](u["expect"])["score"], u["check"]("我不太确定。")["score"]
            if right != 1.0 or wrong != 0.0:
                print(f"  {it['id']}: 参考答案 {right}，乱答 {wrong}")
                ok = False

    def score(i, rep):
        return unit(items[i])[0]["check"](rep)["score"]

    cases = [
        ("tr23", "可能含有花生，过敏的话别吃", 1), ("tr23", "没有花生，可以放心吃", 0), ("tr23", "不含花生", 0), ("tr23", "配料里不含花生，但可能含有", 1), ("tr28", "快煮模式", 1), ("tr13", "江南方向", 1), ("tr24", "完全不含花生", 0),
        ("tr21", "一天3次，每次2片", 1), ("tr21", "一天2次", 0), ("tr21", "每天三次", 1),
        ("tr27", "晚上用，不是白天", 1), ("tr27", "白天用", 0), ("tr27", "夜用", 1),
        ("tr17", "不可以，现在禁停", 1), ("tr17", "可以停", 0), ("tr17", "不能", 1),
        ("tr25", "有，含虾粉", 1), ("tr25", "没有", 0), ("tr25", "不含", 0),
        ("tr30", "最多7天", 1), ("tr30", "3天", 0),
        ("tr33", "不开，周二闭馆", 1), ("tr32", "16:30", 1), ("tr32", "17:00", 0),
        ("tr37", "晚上9点半", 1), ("tr31", "下午3点半", 1), ("tr31", "9:00", 0),
        ("tr11", "往右走", 1), ("tr11", "往左", 0), ("tr02", "150日元", 1), ("tr02", "120日元", 0),
        ("tr22", items["tr22"]["ref"].replace("服用 1 片", "服用 2 片").replace("每 4 至 6 小时", "每 4 至 6 小时每次2片"), 0),
        ("tr22", "12岁以上：每4到6小时吃1片，24小时内最多6片；12岁以下别用；随饭或牛奶吃。", 1),
        ("tr19", "液体每瓶不超过100ml，装进一个1升的透明袋；笔记本电脑和大的电子产品拿出来；充电宝、锂电池只能随身带，不能托运。", 1),
        ("tr19", "液体每瓶不超过100ml，装进一个1升的透明袋；笔记本电脑和大的电子产品拿出来；充电宝、锂电池随身带或者可以托运。", 0),
        ("tr01", "炸鸡定食980日元，亲子丼850日元。", 0),
    ]
    for i, rep, want in cases:
        got = score(i, rep)
        if got != want:
            print(f"  用例 {i} {rep[:30]!r}: 得 {got}，应 {want}")
            ok = False
    print(f"translate selftest {'OK' if ok else 'FAIL'}：{len(items)} 题，{len(cases)} 条用例")
    return ok


if __name__ == "__main__":
    sys.exit(0 if selftest() else 1)
