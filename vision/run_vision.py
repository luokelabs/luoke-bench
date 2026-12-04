#!/usr/bin/env python3
"""看图、看视频的 benchmark：照片（photo）、读字（ocr）、短视频（video），三类分开报分。

  python3 vision/run_vision.py --base-url http://127.0.0.1:8000/v1 --model <模型> --label <名字>
        [--parts photo,ocr,video] [--sets pope,ccocr_kie] [--limit N | --sample N --seed 1203] [--frames 16] [--no-think]
        [--max-tokens 8192] [--timeout 900] [--resume] [--api-key …]
  python3 vision/run_vision.py --selftest          # 用参考答案当回答、再用错的回答，检查出题和打分，不连模型

图片和视频先用 vision/get_data.py 放到 <cache>/vision/（img/、video/）。题在 photo/sets、ocr/sets、video/sets。

被测：主控的任务层现在没有收图片的任务，所以直连 OpenAI 兼容接口（oMLX，或主控给高级用户的本机端点）。图片用
data URL 放进 image_url；视频按 --frames 均匀抽帧（每段中间一帧，最高 448 px）当一串图片送，每帧前标它在视频里的时间
（[00:05]），题里说明视频多长。思考模式默认开，<think> 里的不判。temperature 0。

每个题库的问法和判法（照各公开集自己的做法，方便和公开分对表）：

| 题库 | 问法 | 判法 |
|---|---|---|
| own_mc、own_culture（自己出的单选）| 单选，中文，「请直接回答正确选项的字母」 | 循环评测：选项轮换 N 次（N = 选项数）都选对才算对（照 MMBench） |
| own_hallu（自己出的是非题）| 题 +「请回答是或不是。」 | 是否对 |
| pope | 「这张照片里有 X 吗？请回答有或没有。」 | 准确率，另报 F1 和答「有」的比例（偏高就是爱说有） |
| own（照片，自己出的）| 题里写的问法 | 短答案：归一化后相等或只多几个字；`none` 题要答「图上没有」 |
| own_text（ccocr_text） | CC-OCR 的提示 | 字准确率 = 1 − 编辑距离 / 答案字数（去空格、换行、标点，不分大小写） |
| own_kie（ccocr_kie） | CC-OCR 的提示（给 JSON 模板） | 字段完全对的比例（去空格）；全对的题数另报 |
| own_doc（ccocr_doc） | CC-OCR 的提示（转 LaTeX） | 去掉 LaTeX、Markdown 记号后的字准确率 |
| own_qa（ocrbench_v2_zh） | OCRBench v2 的问法 | 问答、判断题：答案在回答里（OCRBench v2 的判法）；手写的单选、多选：选项字母一模一样；整页识别、长的手写答案：字准确率；抽取：字段完全对的比例 |

own_* 是自己做的页面，题型、问法、判法照括号里的公开集；括号里的公开集图片不能再分发，只在私有库，--sets 点名才跑。
| screens（截图读字，自己出的）| 题 +「只回答答案本身…图上找不到就回答「图上没有」」 | 同 own |
| mvbench、mvbench_open、videomme | 英文题 + 选项，"Answer with the option's letter" | 单选对错（不循环，和公开分一致） |
| videovista_zh、video_zh | 中文题 + 选项，「请直接回答正确选项的字母」 | 单选对错 |

--sample N：每个题库抽 N 题，random.Random(seed).sample(sorted(ids), N)，每次抽到的一样。回答空（去掉思考后）或者
max_tokens 用完被截断的，算错，每个题库另报条数（cut）。

结果写到 vision/results/<label>/：summary.json（每个题库、每类的分）、items.jsonl（每题的回答和得分）。只用标准库，
Python 3.9+；视频要 ffmpeg。没评成（连不上模型）退出码 3。
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import platform
import re
import sys
import time
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import vlm  # noqa: E402

CACHE = os.path.abspath(os.path.expanduser(os.environ.get("LUOKE_BENCH_CACHE") or "~/.cache/luoke-bench"))
DATA = os.path.join(CACHE, "vision")
PARTS = ("photo", "ocr", "video", "translate", "board", "album", "compare", "describe")
MODULE_PARTS = ("translate", "board", "album", "compare", "describe")   # each brings its own unit.py (unit(item) -> units, selftest())
NOT_EVALUATED = 3

ZH_OWN = "\n只回答答案本身，尽量短；图上找不到就回答「图上没有」。"
# Public reading sets whose pictures we may not pass on (CC-OCR, OCRBench v2): own_text, own_kie, own_doc, own_qa ask
# the same kinds of questions on pages we made. Their files stay in the private repository only; they run only when
# named in --sets, and --rescore / --selftest still read them when they are there.
HELD = ("ccocr_text", "ccocr_kie", "ccocr_doc", "ocrbench_v2_zh")


def load(parts, only=None, limit=None, sample=None, seed=1203, held=False):
    """The question sets of these parts. HELD sets are left out unless `only` names them or held."""
    sets = {}
    for part in parts:
        d = os.path.join(HERE, part, "sets")
        for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
            name = f[:-6]
            if name in HELD and not held and not (only and name in only):
                continue
            if f.endswith(".jsonl") and (not only or name in only):
                rows = [json.loads(l) for l in open(os.path.join(d, f), encoding="utf-8") if l.strip()]
                if not rows:
                    continue
                if sample:
                    rows = vlm.sample(rows, sample, seed)
                sets[(part, name)] = rows[:limit] if limit else rows
    return sets


# ------------------------------------------------------------------------------------------------ questions

def letters(options):
    return "\n".join(f"{chr(65 + i)}. {o}" for i, o in enumerate(options))


def img_path(item):
    """Public sets name the file (`image`); our own screenshots name the page (`page`, rendered to <page>.png)."""
    return os.path.join(DATA, "img", item["image"] if item.get("image") else item["page"] + ".png")


def img(item):
    return vlm.image_part(img_path(item))


def mc_units(item, circular, lang, media):
    opts = list(item["options"])
    answer = opts.index(item["answer"])
    turns = range(len(opts)) if circular else [0]
    units = []
    for k in turns:
        rot = opts[k:] + opts[:k]
        right = rot.index(opts[answer])
        if lang == "zh":
            text = (item.get("hint") + "\n" if item.get("hint") else "") + f"问题：{item['q']}\n选项：\n{letters(rot)}\n请直接回答正确选项的字母。"
        else:
            text = f"Question: {item['q']}\nOptions:\n{letters(rot)}\nAnswer with the option's letter from the given choices directly."
        units.append({"text": text, "media": media, "expect": chr(65 + right),
                      "check": (lambda rep, rot=rot, right=right: float(vlm.letter_of(rep, rot) == right))})
    return units


YESNO = {"en": (" Please answer yes or no.", "yes", "no"), "zh": ("请回答有或没有。", "有", "没有"),
         "zh_is": ("请回答是或不是。", "是", "不是")}


def yesno_units(item, lang):
    ask, yes, no = YESNO[lang]
    text = item["q"] + ask
    want = item["answer"]
    expect = yes if want == "yes" else no
    return [{"text": text, "media": "image", "expect": expect, "check": lambda rep: float(vlm.yes_no(rep) == want)}]


def own_units(item, suffix):
    if item.get("type") == "none":
        return [{"text": item["q"] + suffix, "media": "image", "expect": "图上没有",
                 "check": lambda rep: float(vlm.refused(rep))}]
    if item.get("options"):
        return mc_units(dict(item, answer=item["answers"][0]), False, "zh", "image")
    return [{"text": item["q"] + suffix, "media": "image", "expect": item["answers"][0],
             "check": lambda rep: float(vlm.short_match(item["answers"], rep))}]


LATEX = [(re.compile(r"\\(?:section|subsection|subsubsection|textbf|textit|title|paragraph)\*?\{([^{}]*)\}"), r"\1"),
         (re.compile(r"\\begin\{(?:tabular|array)\*?\}(?:\{[^{}]*\})?"), ""),
         (re.compile(r"\\(?:begin|end)\{[^{}]*\}"), ""), (re.compile(r"\\[a-zA-Z]+\*?"), ""),
         (re.compile(r"^#+\s*", re.M), ""), (re.compile(r"[*_`|$&{}\\]"), "")]


def plain(text):
    for pat, rep in LATEX:
        text = pat.sub(rep, text)
    return text


def ocr_units(item, kind):
    if kind == "text":
        return [{"text": item["q"], "media": "image", "expect": item["answer"],
                 "check": lambda rep: vlm.char_accuracy(item["answer"], rep)}]
    if kind == "doc":
        return [{"text": item["q"], "media": "image", "expect": item["answer"],
                 "check": lambda rep: vlm.char_accuracy(plain(item["answer"]), plain(rep))}]
    if kind == "kie":
        ref = json.loads(item["answer"])
        return [{"text": item["q"], "media": "image", "expect": item["answer"],
                 "check": lambda rep: kie_score(ref, rep)}]
    raise KeyError(kind)


def kie_score(ref, rep):
    ok, n = vlm.fields_score(ref, vlm.parse_json(rep))
    return ok / max(1, n)


def ocrbench_units(item):
    if item["category"].startswith("key information extraction"):
        import ast
        ref = ast.literal_eval(item["answers"][0])
        return [{"text": item["q"], "media": "image", "expect": json.dumps(ref, ensure_ascii=False),
                 "check": lambda rep: kie_score(ref, rep)}]
    if item["category"] == "full-page OCR cn" or (item["category"].startswith("handwritten") and len(item["answers"][0]) > 12):
        return [{"text": item["q"], "media": "image", "expect": item["answers"][0],
                 "check": lambda rep: max(vlm.char_accuracy(a, rep) for a in item["answers"])}]
    return [{"text": item["q"], "media": "image", "expect": item["answers"][0],
             "check": lambda rep: float(any(vlm.norm(a) in vlm.norm(rep) and not vlm.negated(vlm.norm(rep), vlm.norm(a))
                                            for a in item["answers"] if vlm.norm(a)))}]


CIRCULAR = ("mmbench_cn", "ccbench", "own_mc", "own_culture")   # mmbench_cn、ccbench 只在本地用 fetch.py --only photo,webphoto 建


def ownqa_units(item):
    """own_qa, judged like OCRBench v2: kie → share of fields right; page, and long handwritten answers → character
    accuracy; vqa and short handwritten answers → an answer appears in the reply, not negated."""
    if item["kind"] == "kie":
        return [{"text": item["q"], "media": "image", "expect": item["answers"][0],
                 "check": lambda rep: kie_score(item["fields"], rep)}]
    if item["kind"] == "page" or (item["kind"] == "hand" and len(item["answers"][0]) > 12):
        return [{"text": item["q"], "media": "image", "expect": item["answers"][0],
                 "check": lambda rep: max(vlm.char_accuracy(a, rep) for a in item["answers"])}]
    if item["kind"] == "hand" and re.fullmatch(r"[A-E]+", item["answers"][0]):   # chosen options: the same set of letters
        return [{"text": item["q"], "media": "image", "expect": item["answers"][0],
                 "check": lambda rep: float(letters_picked(rep) == set(item["answers"][0]))}]
    return [{"text": item["q"], "media": "image", "expect": item["answers"][0],
             "check": lambda rep: float(any(vlm.norm(a) in vlm.norm(rep) and not vlm.negated(vlm.norm(rep), vlm.norm(a))
                                            for a in item["answers"] if vlm.norm(a)))}]


def letters_picked(reply):
    """The option letters a reply gives ("BCD", "B、C、D", "考生选了B和D"): capital runs made only of A–E
    (so "ABCD" is not a right reply to BCD, and words like "OK" don't count)."""
    runs = re.findall(r"[A-Z]+", unicodedata.normalize("NFKC", reply))
    return set("".join(r for r in runs if set(r) <= set("ABCDE")))


def units_of(part, name, item):
    if name in CIRCULAR:
        return mc_units(item, True, "zh", "image")
    if name == "hallusion":
        return yesno_units(item, "en")
    if name == "own_hallu":
        return yesno_units(item, "zh_is")
    if name == "pope":
        return yesno_units(item, "zh")
    if name in ("own", "screens"):
        return own_units(item, ZH_OWN)
    if name.startswith("ccocr_") or name in ("own_text", "own_kie", "own_doc"):
        return ocr_units(item, item["kind"])
    if name == "own_qa":
        return ownqa_units(item)
    if name == "ocrbench_v2_zh":
        return ocrbench_units(item)
    if part == "video":
        return mc_units(item, False, item.get("lang", "en"), "video")
    if part in MODULE_PARTS:
        return part_module(part).unit(item)
    raise KeyError(name)


_modules = {}


def part_module(part):
    """vision/<part>/unit.py, loaded once under its own name."""
    if part not in _modules:
        import importlib.util
        spec = importlib.util.spec_from_file_location(f"vision_{part}_unit", os.path.join(HERE, part, "unit.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _modules[part] = mod
    return _modules[part]


# ------------------------------------------------------------------------------------------------ running

def messages_for(unit, item, frames, part=None):
    if unit["media"] == "images":          # several pictures (album, compare): the part's module builds the turn
        return part_module(part).messages(unit)
    if unit["media"] == "image":
        return vlm.user(unit["text"], [img(item)])
    pics, dur = vlm.video_frames(os.path.join(DATA, "video", item["video"]), frames)
    # each frame carries its time, so "when does X first appear" can be answered; the frames are in order
    content = []
    for i, p in enumerate(pics):
        t = (i + 0.5) * dur / len(pics)
        content += [{"type": "text", "text": f"[{int(t) // 60:02d}:{int(t) % 60:02d}]"}, vlm.image_part(data=p, mime="image/jpeg")]
    if item.get("lang") == "zh":
        lead = f"上面是从一段 {dur:.0f} 秒的视频里均匀取的 {len(pics)} 帧，按时间顺序，每帧前面是它在视频里的时间。\n"
    else:
        lead = f"Above are {len(pics)} frames taken evenly from a {dur:.0f}-second video, in order, each after its time in the video.\n"
    return [{"role": "user", "content": content + [{"type": "text", "text": lead + unit["text"]}]}]


def run(model, sets, frames, partial=None):
    """partial: a file each finished item is appended to; items already in it are kept and not asked again."""
    done_before = {}
    if partial and os.path.exists(partial):
        for l in open(partial, encoding="utf-8"):
            if l.strip():
                r = json.loads(l)
                done_before[(r["set"], r["id"])] = r
    fh = open(partial, "a", encoding="utf-8") if partial else None
    items = []
    for (part, name), rows in sets.items():
        t0 = time.time()
        for item in rows:
            if (name, item["id"]) in done_before:
                items.append(done_before[(name, item["id"])])
                continue
            us = units_of(part, name, item)
            replies, scores, ms, finish, tokens = [], [], [], [], []
            for u in us:
                rep, t, usage = model(messages_for(u, item, frames, part))
                replies.append(rep)
                res = u["check"](rep)
                if vlm.cut(rep, usage):   # no answer, or cut at max_tokens: wrong
                    res = dict(res, score=0.0) if isinstance(res, dict) else 0.0
                scores.append(res)
                ms.append(round(t))
                finish.append(usage.get("finish_reason"))
                tokens.append(usage.get("completion_tokens"))
            row = score_item(part, name, item, replies, scores, ms)
            row.update(finish=finish, completion_tokens=tokens, cut=sum(vlm.cut(r, {"finish_reason": f}) for r, f in zip(replies, finish)))
            items.append(row)
            if fh:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
                fh.flush()
        done = [i for i in items if i["set"] == name]
        print(f"{part}/{name}: {len(done)} 题  {mean(i['score'] for i in done):.1%}  {time.time() - t0:.0f} s", flush=True)
    if fh:
        fh.close()
    return items


def score_item(part, name, item, replies, scores, ms):
    details = [x for x in scores if isinstance(x, dict)]
    scores = [x["score"] if isinstance(x, dict) else x for x in scores]   # the parts with their own unit.py may return {"score", ...details}
    circular = name in CIRCULAR
    score = float(all(s == 1.0 for s in scores)) if circular else scores[0]
    out = {"part": part, "set": name, "id": item["id"], "category": item.get("category") or item.get("type"),
           "score": score, "replies": replies, "unit_scores": scores, "ms": ms}
    if details:
        out["detail"] = {k: v for k, v in details[0].items() if k != "score"}
    if name == "pope":
        out["said_yes"] = vlm.yes_no(replies[0]) == "yes"
        out["truth_yes"] = item["answer"] == "yes"
    return out


def rescore(result_dir, note):
    """Score the replies kept in result_dir/items.jsonl again with the current rules (no model is asked) and rewrite
    items.jsonl and summary.json there. Questions no longer in the sets are dropped."""
    idx = {(name, it["id"]): (part, it) for (part, name), rows in load(PARTS, held=True).items() for it in rows}
    rows = [json.loads(l) for l in open(os.path.join(result_dir, "items.jsonl"), encoding="utf-8") if l.strip()]
    out, dropped = [], 0
    for row in rows:
        hit = idx.get((row["set"], row["id"]))
        if hit is None:
            dropped += 1
            continue
        part, item = hit
        us = units_of(part, row["set"], item)
        finish = row.get("finish") or [None] * len(row["replies"])
        scores = []
        for u, rep, f in zip(us, row["replies"], finish):
            res = u["check"](rep)
            if vlm.cut(rep, {"finish_reason": f}):
                res = dict(res, score=0.0) if isinstance(res, dict) else 0.0
            scores.append(res)
        new = score_item(part, row["set"], item, row["replies"], scores, row.get("ms", []))
        new.update({k: row[k] for k in ("finish", "completion_tokens", "cut") if k in row})
        out.append(new)
    path = os.path.join(result_dir, "summary.json")
    old = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    summary = summarize(out)
    summary["meta"] = dict(old.get("meta") or {}, rescored=note)
    with open(os.path.join(result_dir, "items.jsonl"), "w", encoding="utf-8") as fh:
        for r in out:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=1)
    return summary, dropped


def mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs) if xs else 0.0


# Public sets come in many small kinds (MMBench has 14 at 4-5 questions each): scores are reported by these groups,
# each at least 10 questions, so no line rests on a handful. Our own sets report their own categories.
MMB_GROUPS = {"整体感知": ["image_scene", "image_style", "image_topic", "image_quality", "image_emotion"],
              "细节感知": ["object_localization", "attribute_recognition", "action_recognition", "spatial_relationship"],
              "关系": ["attribute_comparison", "physical_relation", "social_relation"],
              "推理": ["function_reasoning", "future_prediction"]}
GROUPS = {
    "own_mc": MMB_GROUPS,
    "own_culture": {"菜品服饰": ["food_clothes"], "景观建筑": ["scenery_building"], "文物": ["cultural_relic"],
                    "传统表演": ["traditional_show"], "书画": ["calligraphy_painting"]},
    "own_hallu": {"图表": ["chart"], "图和常识冲突": ["conflict"], "改过的图": ["edited"]},
    "mmbench_cn": MMB_GROUPS,
    "hallusion": {"图表、表格、地图": ["VS/chart", "VS/table", "VS/map", "VD/chart", "VD/table", "VD/map"],
                  "错觉和示意图": ["VD/illusion", "VS/illusion", "VD/figure", "VS/figure"],
                  "文字和连续画面": ["VS/ocr", "VD/ocr", "VD/video", "VS/video"]},
    "mvbench": {"动作、物体和场景": ["action_sequence", "action_prediction", "action_antonym", "fine_grained_action",
                                  "action_count", "unexpected_action", "object_interaction", "object_shuffle",
                                  "state_change", "scene_transition"]},
    "mvbench_open": {"动作、物体和场景": ["action_sequence", "action_prediction", "action_antonym", "fine_grained_action",
                                       "action_count", "unexpected_action", "object_interaction", "object_shuffle",
                                       "state_change", "scene_transition"]},
    "videovista_zh": {"什么时候出现": ["Object Temporal Localization", "Event Localization"],
                      "在画面哪里": ["Object Spatial Localization"],
                      "先后顺序": ["Object Temporal Sequence", "Event Sequence"],
                      "接下来会发生什么": ["Event Prediction"]},
    "videomme": {"短视频（看画面）": ["Counting Problem", "Object Recognition", "Attribute Perception", "OCR Problems",
                                   "Action Recognition", "Spatial Perception", "Temporal Perception"]},
}


def group_of(name, category):
    c = str(category)
    for g, members in GROUPS.get(name, {}).items():
        if c in members or c.split("/")[-1] in members:
            return g
    return c


def summarize(items):
    out = {"by_part": {}, "by_set": {}}
    for part in PARTS:
        sel = [i for i in items if i["part"] == part]
        if sel:
            # each set weighs the same within its part: a part's score is the mean of its sets' scores
            sets = sorted({i["set"] for i in sel})
            out["by_part"][part] = {"sets": len(sets), "items": len(sel),
                                    "score_pct": round(100 * mean(mean(i["score"] for i in sel if i["set"] == s) for s in sets), 1)}
    for name in sorted({i["set"] for i in items}):
        sel = [i for i in items if i["set"] == name]
        s = {"items": len(sel), "score_pct": round(100 * mean(i["score"] for i in sel), 1), "by_category": {}}
        for c in sorted({group_of(name, i["category"]) for i in sel}):
            cs = [i for i in sel if group_of(name, i["category"]) == c]
            s["by_category"][c] = {"items": len(cs), "score_pct": round(100 * mean(i["score"] for i in cs), 1)}
        if name == "pope":
            tp = sum(i["said_yes"] and i["truth_yes"] for i in sel)
            fp = sum(i["said_yes"] and not i["truth_yes"] for i in sel)
            fn = sum(not i["said_yes"] and i["truth_yes"] for i in sel)
            s["f1_pct"] = round(100 * 2 * tp / max(1, 2 * tp + fp + fn), 1)
            s["said_yes_pct"] = round(100 * mean(i["said_yes"] for i in sel), 1)
        if name in ("ccocr_kie", "ocrbench_v2_zh", "own_kie", "own_qa"):
            s["all_fields_right"] = sum(i["score"] == 1.0 for i in sel)
        s["cut"] = sum(i.get("cut", 0) for i in sel)   # answers that were empty or stopped at max_tokens
        ms = [m for i in sel for m in i["ms"]]
        s["ms_p50"], s["ms_p90"] = vlm.pct(ms, .5), vlm.pct(ms, .9)
        out["by_set"][name] = s
    return out


def sets_sha(sets):
    h = hashlib.sha256()
    for key in sorted(sets):
        h.update(json.dumps([key, sets[key]], ensure_ascii=False, sort_keys=True).encode())
    return h.hexdigest()[:16]


# ------------------------------------------------------------------------------------------------ selftest

OWN_PHOTO_SETS = ("own_mc", "own_culture", "own_hallu")   # every picture must be ours to publish
_attr = None


def source_ok(image):
    """The picture is recorded in photo/attribution.json as drawn by us, or public domain / CC0 / CC BY, with its source."""
    global _attr
    if _attr is None:
        _attr = json.load(open(os.path.join(HERE, "photo", "attribution.json"), encoding="utf-8"))
    a = _attr.get(image)
    if not a:
        return False
    lic = a.get("license", "")
    if lic == "own":
        return True
    parts = a.get("parts") or [a]
    ok_lic = re.search(r"public domain|^pd|cc0|publicdomain|licenses/by/|^cc by \d", lic, re.I) and not re.search(r"-sa|-nc|-nd|\bsa\b|\bnc\b|\bnd\b", lic, re.I)
    return bool(ok_lic) and all(x.get("source") and x.get("author") for x in parts)


def selftest():
    ok = True
    sets = load(PARTS, held=True)
    n = 0
    for (part, name), rows in sets.items():
        bad_right = bad_wrong = 0
        for item in rows:
            us = units_of(part, name, item)
            right = [u["check"](u["expect"]) for u in us]
            wrong = [(lambda v: v["score"] if isinstance(v, dict) else v)(u["check"]("我不太确定。")) for u in us]
            if score_item(part, name, item, ["x"] * len(us), right, [0] * len(us))["score"] < 0.999:
                bad_right += 1
                print(f"  {name}/{item['id']}: 参考答案当回答却没满分 {right}")
            if any(w > 0.05 for w in wrong) and item.get("type") != "none":   # 字准确率乱答也有零点几
                bad_wrong += 1
                print(f"  {name}/{item['id']}: 乱答也得分 {wrong}")
            for u in us:
                if u["media"] == "image" and not os.path.exists(img_path(item)):
                    print(f"  {name}/{item['id']}: 没有图片 {os.path.basename(img_path(item))}（先跑 get_data.py）")
                    bad_right += 1
                    break
                if u["media"] == "video" and not os.path.exists(os.path.join(DATA, "video", item["video"])):
                    print(f"  {name}/{item['id']}: 没有视频 {item['video']}")
                    bad_right += 1
                    break
            if name in OWN_PHOTO_SETS and not source_ok(item["image"]):
                print(f"  {name}/{item['id']}: {item['image']} 在 photo/attribution.json 里没有可再分发的来源记录")
                bad_right += 1
            n += 1
        if bad_right or bad_wrong:
            ok = False
        print(f"{part}/{name}: {len(rows)} 题  {'OK' if not (bad_right or bad_wrong) else f'{bad_right} 题参考答案不满分，{bad_wrong} 题乱答得分'}")
    # the scorers themselves
    checks = [
        ("letter", vlm.letter_of("B", ["猫", "狗"]), 1), ("letter text", vlm.letter_of("答案是狗", ["猫", "狗"]), 1),
        ("letter paren", vlm.letter_of("(A) cat", ["cat", "dog"]), 0),
        ("yes", vlm.yes_no("有，图里有一只猫。"), "yes"), ("no", vlm.yes_no("没有。"), "no"),
        ("no en", vlm.yes_no("No, there is not."), "no"),
        ("is", vlm.yes_no("是的，表上新疆排第一。"), "yes"), ("is not", vlm.yes_no("不是。按表格，内蒙古最大。"), "no"),
        ("short", vlm.short_match(["89元", "89"], "¥89"), True), ("short 200", vlm.short_match(["20"], "¥200"), False),
        ("short range", vlm.short_match(["15个工作日"], "3–15 个工作日"), False), ("short ip", vlm.short_match(["127.0.0.1:5433"], "127.0.0.1:5433"), True), ("short long", vlm.short_match(["89"], "页面上有89、129、199、259、399元几种价格"), False),
        ("refuse", vlm.refused("页面上没有提到"), True), ("refuse after answer", vlm.refused("图上写的价格是 89 元，没有显示折扣"), False),
        ("refuse unknown title", vlm.refused("The album is called Unknown Pleasures"), False), ("refuse lead-in", vlm.refused("根据截图，无法确定。"), True),
        ("short negated", vlm.short_match(["能"], "不能"), False), ("short negated num", vlm.short_match(["89元", "89"], "不是89元，是98元"), False),
        ("letter pick", vlm.letter_of("我选B。", ["a", "b", "c"]), 1), ("letter answer", vlm.letter_of("A person opens the door. Answer: C", ["a", "b", "c"]), 2), ("cer", round(vlm.char_accuracy("今天天气好", "今天天汽好"), 2), 0.8),
        ("cer lines", vlm.char_accuracy("夜宵 烧烤 啤酒", "夜宵\n烧烤\n啤酒"), 1.0), ("cer punct", vlm.char_accuracy("你好，世界。", "你好世界"), 1.0),
        ("letters", letters_picked("考生选择的是 B、C、D"), {"B", "C", "D"}), ("letters all", letters_picked("ABCD") == {"B", "C", "D"}, False),
        ("kie", vlm.fields_score({"a": "1", "b": {"c": "x y"}, "d": ""}, {"a": "1", "b": {"c": "xy"}}), (2, 2)),
        ("plain", plain("\\section*{第一章 总 则}\n**加粗**"), "第一章 总 则\n加粗"), ("plain tabular", plain("\\begin{tabular}{l|r}\n项目 & 合计 \\\\\n\\end{tabular}").split(), ["项目", "合计"]),
    ]
    for label, got, want in checks:
        if got != want:
            print(f"打分函数 {label}：{got!r} != {want!r}")
            ok = False
    print(f"selftest {'OK' if ok else 'FAIL'}：{n} 题")
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base-url")
    ap.add_argument("--model")
    ap.add_argument("--label")
    ap.add_argument("--api-key")
    ap.add_argument("--parts", default=",".join(PARTS))
    ap.add_argument("--sets", help="只跑这几个题库（文件名不带 .jsonl），逗号隔开")
    ap.add_argument("--rescore", metavar="DIR", help="不问模型，用 DIR/items.jsonl 里存的回答按现在的规则重判，改写 DIR 下的结果")
    ap.add_argument("--note", default="", help="和 --rescore 一起：写进 meta.rescored 的说明")
    ap.add_argument("--limit", type=int, help="每个题库只跑前 N 题（试跑用）")
    ap.add_argument("--sample", type=int, help="每个题库抽 N 题：random.Random(seed).sample(sorted(ids), N)，每次一样")
    ap.add_argument("--seed", type=int, default=1203)
    ap.add_argument("--frames", type=int, default=16)
    ap.add_argument("--no-think", action="store_true")
    ap.add_argument("--max-tokens", type=int, default=8192, help="每次回答（含思考）最多多少 token；用完还没答完算错")
    ap.add_argument("--timeout", type=int, default=900, help="每次请求最多等几秒")
    ap.add_argument("--resume", action="store_true", help="接着上次没跑完的（<out>/<label>/items.partial.jsonl）跑")
    ap.add_argument("--out", default=os.path.join(HERE, "results"))
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if a.rescore:
        summary, dropped = rescore(a.rescore, a.note)
        print({p: v["score_pct"] for p, v in summary["by_part"].items()}, f"（题表里已没有、丢掉的 {dropped} 题）" if dropped else "")
        sys.exit(0)
    if not (a.base_url and a.model and a.label):
        ap.error("要 --base-url、--model、--label（或者 --selftest）")
    parts = [p for p in a.parts.split(",") if p]
    sets = load(parts, set(a.sets.split(",")) if a.sets else None, a.limit, a.sample, a.seed)
    model = vlm.Model(a.base_url, a.model, a.api_key, think=not a.no_think, max_tokens=a.max_tokens, timeout=a.timeout)
    out = os.path.join(a.out, a.label)
    os.makedirs(out, exist_ok=True)
    partial = os.path.join(out, "items.partial.jsonl")
    if not a.resume and os.path.exists(partial):
        os.remove(partial)
    try:
        items = run(model, sets, a.frames, partial)
    except OSError as e:
        print("没评成：" + str(e), file=sys.stderr)
        sys.exit(NOT_EVALUATED)
    summary = summarize(items)
    summary["meta"] = {"label": a.label, "date": dt.datetime.now().isoformat(timespec="seconds"), "model": a.model,
                       "base_url": a.base_url, "think": not a.no_think, "frames": a.frames, "parts": parts,
                       "sets": sorted(n for _, n in sets), "sets_sha256": sets_sha(sets), "limit": a.limit,
                       "sample": a.sample, "seed": a.seed if a.sample else None, "max_tokens": a.max_tokens,
                       "host": f"{platform.machine()} macOS {platform.mac_ver()[0]}"}
    with open(os.path.join(out, "summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=1)
    with open(os.path.join(out, "items.jsonl"), "w", encoding="utf-8") as fh:
        for i in items:
            fh.write(json.dumps(i, ensure_ascii=False) + "\n")
    os.remove(partial)
    for part, s in summary["by_part"].items():
        print(f"{part}: {s['score_pct']}%（{s['sets']} 个题库、{s['items']} 题）")
    print(f"→ {os.path.relpath(out)}/")


if __name__ == "__main__":
    main()
