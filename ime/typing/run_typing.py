#!/usr/bin/python3
"""输入法打字题的跑分：读 sets/*.tsv，按 方案 × 选项 跑 luoke-ime 的 engines/xiaohe/bench.py --typing 0，算首选准确率。

  run_typing.py --check                         只核题：字段、音节能换成小鹤的键、字数 = 音节数、小鹤键换回全拼对得上
  run_typing.py --label 名字                    跑全部题：方案 xiaohe、quanpin、ziranma × 选项 off、full、small
  --sets sentences,fuzzy      只用这几份（sets/ 下的文件名，不带 .tsv；也可以写路径）
  --schemes xiaohe,quanpin    只跑这几种方案；--combos off  只跑这几种选项（off 不开模型、full、small）
  --limit N                   每份只用前 N 题
  --scorer hub --hub <主控的 socket>   经主控打分；默认本机打分（--scorer local）

被测的 luoke-ime 由环境变量 LUOKE_IME 指定，默认是本仓库旁边的 ../luoke-ime；引擎要先编好（各引擎的 build.sh）。
只调用它的 engines/xiaohe/bench.py 和引擎二进制（自然码的键、--check 的反查用引擎的 --from-xiaohe），评测逻辑都在这里，
不 import luoke-ime 里的评测脚本。只用标准库，/usr/bin/python3（3.9）能跑。

题的格式（TSV，# 开头是注释）：编号、类别、方案、来源、前文、拼音、正确结果、也算对、说明。
- 方案：all 是小鹤、全拼、自然码各打一遍；xiaohe、quanpin、ziranma 只打这一种。
- 前文：- 表示没有，⏎ 表示换行。拼音：音节空格隔开；= 开头的一段照原样打（英文、打错的键）。也算对：| 隔开。
比对：首选（最后一份答复里用掉整串按键的第一个候选）是正确结果或「也算对」之一就算对；混输类不看大小写和空格
（壳会在中英文之间补空格）；模糊音类（类别以「模糊音」开头）自动开六组模糊音跑，RIME 数据目录单独一份。

输出 results/<label>/：report.md（每份、每类、每种方案 × 选项的首选准确率，没对的题）、rows.jsonl（每题每轮打出了什么）、
summary.json（分数和这次跑的条件）。给 bench.py 的语料和它的原始输出放在临时目录（--work 可改）。
"""
import argparse
import collections
import datetime
import glob
import json
import os
import re
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SETS = os.path.join(HERE, "sets")
FIELDS = ("id", "category", "scheme", "source", "context", "pinyin", "gold", "also", "note")
SCHEMES = ("xiaohe", "quanpin", "ziranma")
COMBOS = {"off": ["rerank=false"], "full": ["budget=full"], "small": ["budget=small"]}
FUZZY = ["z_zh", "s_sh", "c_ch", "an_ang", "en_eng", "in_ing"]

# 小鹤双拼的键（和 luoke-ime engines/xiaohe/Xiaohe.swift 一样）；--check 再用引擎的 --from-xiaohe 换回全拼核对
INITIALS = {"zh": "v", "ch": "i", "sh": "u"}
FINALS = {"a": "a", "o": "o", "e": "e", "i": "i", "u": "u", "v": "v", "ai": "d", "ei": "w", "ui": "v", "ao": "c", "ou": "z",
          "iu": "q", "ie": "p", "ue": "t", "ve": "t", "an": "j", "en": "f", "in": "b", "un": "y", "ang": "h", "eng": "g",
          "ing": "k", "ong": "s", "ia": "x", "ua": "x", "uo": "o", "iao": "n", "ian": "m", "uai": "k", "uan": "r",
          "iang": "l", "uang": "l", "iong": "s"}
ZERO = {"a": "aa", "ai": "ai", "an": "an", "ang": "ah", "ao": "ao", "e": "ee", "ei": "ei", "en": "en", "eng": "eg",
        "er": "er", "o": "oo", "ou": "ou"}


def ime_root():
    root = os.path.abspath(os.environ.get("LUOKE_IME") or os.path.join(HERE, "..", "..", "..", "luoke-ime"))
    if not os.path.exists(os.path.join(root, "engines", "xiaohe", "bench.py")):
        sys.exit("luoke-ime not found at %s: set LUOKE_IME to its checkout" % root)
    return root


def set_paths(names):
    if not names:
        return sorted(glob.glob(os.path.join(SETS, "*.tsv")))
    out = []
    for n in names.split(","):
        p = n if os.sep in n or n.endswith(".tsv") else os.path.join(SETS, n + ".tsv")
        if not os.path.exists(p):
            sys.exit("没有这份题：" + p)
        out.append(p)
    return out


def load(paths, limit=None):
    rows = []
    for path in paths:
        name = os.path.splitext(os.path.basename(path))[0]
        got = []
        with open(path, encoding="utf-8") as f:
            for n, line in enumerate(f, 1):
                if line.startswith("#") or not line.strip():
                    continue
                parts = line.rstrip("\n").split("\t")
                r = dict(zip(FIELDS, parts + [""] * (len(FIELDS) - len(parts))))
                r["file"], r["line"], r["ncols"] = name, n, len(parts)
                got.append(r)
        rows += got[:limit] if limit else got
    return rows


def xiaohe(syllable):
    for initial, key in INITIALS.items():
        if syllable.startswith(initial):
            return key + FINALS[syllable[2:]]
    if syllable in ZERO:
        return ZERO[syllable]
    return syllable[0] + FINALS[syllable[1:]]


def is_fuzzy(row):
    return row["category"].startswith("模糊音")


def is_mixed(row):
    return row["category"] == "混输"


def schemes_of(row):
    return list(SCHEMES) if row["scheme"] == "all" else [row["scheme"]]


def convert(ime, engine, lines):
    """引擎的 --from-xiaohe：一批小鹤按键换成 engine 这一方案的按键（一行一条）。"""
    if not lines:
        return []
    scheme = ["--scheme", engine] if engine != "xiaohe" else []
    p = subprocess.run([os.path.join(ime, "engines", engine, engine)] + scheme + ["--from-xiaohe"],
                       input="\n".join(lines) + "\n", capture_output=True, text=True, check=True)
    return p.stdout.split("\n")[: len(lines)]


def runs(pinyin):
    """拼音一列切成段：(True, 照原样打的键) 或 (False, [连着的音节])。"""
    out = []
    for part in pinyin.split():
        if part.startswith("="):
            out.append((True, part[1:]))
        elif out and not out[-1][0]:
            out[-1][1].append(part)
        else:
            out.append((False, [part]))
    return out


def keys_for(ime, rows, scheme):
    """每题在这种方案下实际按的键。自然码：连着的音节先换成小鹤的键，再整段用引擎换，照原样打的段不动。"""
    if scheme != "ziranma":
        return [
            "".join(seg if lit else "".join(s if scheme == "quanpin" else xiaohe(s) for s in seg) for lit, seg in runs(r["pinyin"]))
            for r in rows]
    todo = sorted({"".join(xiaohe(s) for s in seg) for r in rows for lit, seg in runs(r["pinyin"]) if not lit})
    table = dict(zip(todo, convert(ime, "ziranma", todo)))
    return ["".join(seg if lit else table["".join(xiaohe(s) for s in seg)] for lit, seg in runs(r["pinyin"])) for r in rows]


def han(text):
    return [c for c in text if "一" <= c <= "鿿"]


def one_edit(a, b):
    """a、b 只差一处：漏一个键、多一个键、换一个键、相邻两键打反。"""
    if a == b:
        return False
    if len(a) == len(b):
        diff = [i for i in range(len(a)) if a[i] != b[i]]
        return len(diff) == 1 or (len(diff) == 2 and diff[1] == diff[0] + 1 and a[diff[0]] == b[diff[1]] and a[diff[1]] == b[diff[0]])
    if abs(len(a) - len(b)) != 1:
        return False
    s, t = (a, b) if len(a) < len(b) else (b, a)
    return any(t[:i] + t[i + 1:] == s for i in range(len(t)))


def check(ime, rows):
    """题本身对不对：出错的打出来，返回是否全对。"""
    bad = []
    seen = {}
    for r in rows:
        where = "%s:%s" % (r["file"], r["id"] or r["line"])
        if r["ncols"] > len(FIELDS):
            bad.append((where, "多于 9 列"))
        for k in ("id", "category", "scheme", "source", "context", "pinyin", "gold"):
            if not r[k]:
                bad.append((where, "缺「%s」" % k))
        if r["id"] in seen:
            bad.append((where, "编号和 %s 重复" % seen[r["id"]]))
        seen[r["id"]] = r["file"]
        if r["scheme"] not in ("all",) + SCHEMES:
            bad.append((where, "方案不认识：" + r["scheme"]))
        lits = [s for lit, s in runs(r["pinyin"]) if lit]
        syllables = [s for lit, seg in runs(r["pinyin"]) if not lit for s in seg]
        for s in syllables:
            try:
                xiaohe(s)
            except (KeyError, IndexError):
                bad.append((where, "音节换不成小鹤的键：" + s))
        if lits and r["scheme"] == "all" and not is_mixed(r):
            bad.append((where, "有照原样打的段（打错的键）却是 all：每种方案的键不一样"))
        if not is_mixed(r) and any(a and len(a) != len(r["gold"]) for a in r["also"].split("|")):
            bad.append((where, "也算对的字数和正确结果不一样"))
        if r["gold"] in r["also"].split("|"):
            bad.append((where, "也算对里重复了正确结果"))
        orig = re.search(r"原 ([a-z ]+)$", r["note"])
        if lits and not is_mixed(r):
            # 打错的题：说明里写了原来的拼音的，换回去字数要对得上、按键只差一处
            if orig and len(lits) == 1:
                full = re.sub(r"=\S+", orig.group(1), r["pinyin"])
                if len(han(r["gold"])) != len(full.split()):
                    bad.append((where, "换回原来的拼音后 %d 个音节、%d 个字" % (len(full.split()), len(han(r["gold"])))))
                else:
                    scheme = r["scheme"] if r["scheme"] in ("xiaohe", "quanpin") else "xiaohe"
                    right = "".join(s if scheme == "quanpin" else xiaohe(s) for s in orig.group(1).split())
                    if not one_edit(right, lits[0]):
                        bad.append((where, "打错的键 %s 和原来的 %s 不只差一处" % (lits[0], right)))
            continue
        if len(han(r["gold"])) != len(syllables):
            bad.append((where, "%d 个音节、%d 个字" % (len(syllables), len(han(r["gold"])))))
        if is_fuzzy(r) and orig:
            if len(orig.group(1).split()) != len(syllables):
                bad.append((where, "原来的拼音和打的音节数不一样"))
    # 小鹤的键换回全拼：没有照原样打的段、不是模糊音的（模糊音打的音有的不是标准音节，引擎不认）
    plain = [r for r in rows if "=" not in r["pinyin"] and not is_fuzzy(r) and not any(w.endswith(":" + r["id"]) for w, _ in bad)]
    back = convert(ime, "quanpin", ["".join(xiaohe(s) for s in r["pinyin"].split()) for r in plain])
    for r, b in zip(plain, back):
        if b != r["pinyin"].replace(" ", ""):
            bad.append(("%s:%s" % (r["file"], r["id"]), "小鹤按键换回全拼对不上：" + b))
    # 自然码的题：键要换得出来
    zr = [r for r in rows if "ziranma" in schemes_of(r) and not any(w.endswith(":" + r["id"]) for w, _ in bad)]
    for r, k in zip(zr, keys_for(ime, zr, "ziranma")):
        if not k:
            bad.append(("%s:%s" % (r["file"], r["id"]), "换不出自然码的键"))
    for where, why in bad:
        print("%s\t%s" % (where, why))
    by = collections.Counter(r["file"] for r in rows)
    print("、".join("%s %d 题" % kv for kv in sorted(by.items())) + "；%d 处不对" % len(bad))
    return not bad


def same(row, text):
    if text is None:
        return False
    answers = [row["gold"]] + [a for a in row["also"].split("|") if a]
    if is_mixed(row):
        return text.replace(" ", "").casefold() in [a.replace(" ", "").casefold() for a in answers]
    return text in answers


def run_group(args, ime, work, scheme, fuzzy, combo, rows):
    """一个引擎、一种选项跑一轮 bench.py；dump 的行和 rows 一一对应。"""
    name = "%s-%s%s" % (scheme, "fuzzy-" if fuzzy else "", combo)
    corpus = os.path.join(work, name + ".tsv")
    dump = os.path.join(work, name + ".jsonl")
    keys = keys_for(ime, rows, scheme)
    with open(corpus, "w", encoding="utf-8") as f:
        for r, k in zip(rows, keys):
            f.write("%s\t%s\t%s\t%s\n" % (r["category"], r["context"], k, r["gold"]))
    py = "/usr/bin/python3" if os.path.exists("/usr/bin/python3") else sys.executable
    cmd = [py, os.path.join(ime, "engines", "xiaohe", "bench.py"), corpus, "--engine", os.path.join(ime, "engines", scheme),
           "--typing", "0", "--dump", dump]
    # off 不开模型，一次也不打分：经主控时 bench.py 会因「一次都没打成」判没评成，所以 off 一律本机（用不到模型）
    if combo == "off":
        cmd += ["--scorer", "local"]
    else:
        cmd += ["--scorer", args.scorer]
        if args.hub:
            cmd += ["--hub", args.hub]
    for opt in COMBOS[combo]:
        cmd += ["--engine-option", opt]
    if fuzzy:  # 模糊音的 RIME 词库要另编一份，放在固定的地方，下次接着用
        cmd += ["--engine-option", "fuzzy=" + json.dumps(FUZZY),
                "--data", os.path.join(tempfile.gettempdir(), "luoke-bench", scheme + "-fuzzy")]
    print("== %s（%d 题）" % (name, len(rows)), flush=True)
    t0 = time.time()
    p = subprocess.run(cmd, capture_output=True, text=True)
    secs = round(time.time() - t0, 1)
    with open(os.path.join(work, name + ".log"), "w", encoding="utf-8") as f:
        f.write(p.stdout + "\n--stderr--\n" + p.stderr)
    if p.returncode != 0:
        print((p.stderr or p.stdout)[-800:], file=sys.stderr)
        return None, secs
    out = [json.loads(line) for line in open(dump, encoding="utf-8")]
    if len(out) != len(rows):
        print("%s：%d 题只出了 %d 条" % (name, len(rows), len(out)), file=sys.stderr)
        return None, secs
    return out, secs


def git(ime, *a):
    return subprocess.run(["git", "-C", ime] + list(a), capture_output=True, text=True).stdout.strip()


def pct(ok, n):
    return round(100.0 * ok / n, 1) if n else None


def cell(t):
    return "%d/%d（%.1f%%）" % (t[0], t[1], 100.0 * t[0] / t[1]) if t and t[1] else "-"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--label")
    ap.add_argument("--out", default=os.path.join(HERE, "results"), help="结果放哪（下面再建 <label>/）")
    ap.add_argument("--sets")
    ap.add_argument("--schemes", default=",".join(SCHEMES))
    ap.add_argument("--combos", default="off,full,small")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--scorer", choices=("local", "hub", "auto"), default="local")
    ap.add_argument("--hub", metavar="SOCKET")
    ap.add_argument("--work", help="给 bench.py 的语料和原始输出放哪（默认临时目录）")
    args = ap.parse_args()
    ime = ime_root()
    paths = set_paths(args.sets)
    rows = load(paths, args.limit)
    if args.check:
        sys.exit(0 if check(ime, rows) else 1)
    schemes = args.schemes.split(",")
    combos = args.combos.split(",")
    for x in schemes:
        if x not in SCHEMES:
            ap.error("方案只有 " + "、".join(SCHEMES))
    for x in combos:
        if x not in COMBOS:
            ap.error("选项只有 " + "、".join(COMBOS))
    commit = git(ime, "rev-parse", "--short", "HEAD")
    label = args.label or "%s-%s-%s" % (datetime.date.today().isoformat(), commit, "-".join(combos))
    out_dir = os.path.join(args.out, label)
    work = args.work or os.path.join(tempfile.gettempdir(), "luoke-bench-typing", label)
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(work, exist_ok=True)

    results, failed, timing = [], [], {}
    for combo in combos:
        for scheme in schemes:
            for fuzzy in (False, True):
                group = [r for r in rows if scheme in schemes_of(r) and is_fuzzy(r) == fuzzy]
                if not group:
                    continue
                got, secs = run_group(args, ime, work, scheme, fuzzy, combo, group)
                timing["%s-%s%s" % (scheme, "fuzzy-" if fuzzy else "", combo)] = secs
                if got is None:
                    failed.append("%s%s %s" % (scheme, "（模糊音）" if fuzzy else "", combo))
                    continue
                for r, d in zip(group, got):
                    results.append({"file": r["file"], "id": r["id"], "category": r["category"], "source": r["source"],
                                    "scheme": scheme, "combo": combo, "keys": d["keys"], "gold": r["gold"],
                                    "fast": d["fast"], "final": d["final"], "fast_ok": same(r, d["fast"]),
                                    "final_ok": same(r, d["final"]), "ms": d["ms"][-1] if d["ms"] else None})
    with open(os.path.join(out_dir, "rows.jsonl"), "w", encoding="utf-8") as f:
        for x in results:
            f.write(json.dumps(x, ensure_ascii=False) + "\n")

    by_file = collections.defaultdict(lambda: [0, 0])
    by_cat = collections.defaultdict(lambda: [0, 0])
    for x in results:
        for key, tally in (((x["file"], x["scheme"], x["combo"]), by_file), ((x["file"], x["category"], x["scheme"], x["combo"]), by_cat)):
            tally[key][0] += x["final_ok"]
            tally[key][1] += 1
    files = [os.path.splitext(os.path.basename(p))[0] for p in paths]
    cats = collections.OrderedDict()
    for r in rows:
        cats.setdefault(r["file"], [])
        if r["category"] not in cats[r["file"]]:
            cats[r["file"]].append(r["category"])
    dirty = bool(git(ime, "status", "--porcelain", "--untracked-files=no"))
    meta = {"label": label, "date": datetime.datetime.now().isoformat(timespec="seconds"), "luoke_ime": ime,
            "commit": commit, "branch": git(ime, "rev-parse", "--abbrev-ref", "HEAD"), "dirty": dirty,
            "sets": files, "schemes": schemes, "combos": combos, "limit": args.limit, "scorer": args.scorer,
            "fuzzy": FUZZY, "seconds": timing, "failed": failed}
    summary = {"meta": meta,
               "by_file": {"%s/%s-%s" % k: {"ok": v[0], "n": v[1], "pct": pct(*v)} for k, v in sorted(by_file.items())},
               "by_category": {"%s/%s/%s-%s" % k: {"ok": v[0], "n": v[1], "pct": pct(*v)} for k, v in sorted(by_cat.items())}}
    with open(os.path.join(out_dir, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)

    cols = [(s, c) for c in combos for s in schemes]
    lines = ["# 打字题 %s" % label, "",
             "luoke-ime `%s`（%s%s），打分 %s；每格是最后一份答复的首选对了几题。off 不开模型，full、small 是模型的两档预算。" % (
                 commit, meta["branch"], "，有没提交的改动" if dirty else "", args.scorer), ""]
    if failed:
        lines += ["**没跑成：** " + "、".join(failed), ""]
    head = "| | " + " | ".join("%s %s" % sc for sc in cols) + " |"
    sep = "|---|" + "---|" * len(cols)
    lines += ["## 每份", "", head, sep]
    for fl in files:
        lines.append("| %s | " % fl + " | ".join(cell(by_file.get((fl, s, c))) for s, c in cols) + " |")
    lines += ["", "## 每类", "", "| 份 / 类别 | " + " | ".join("%s %s" % sc for sc in cols) + " |", sep]
    for fl in files:
        for cat in cats.get(fl, []):
            lines.append("| %s / %s | " % (fl, cat) + " | ".join(cell(by_cat.get((fl, cat, s, c))) for s, c in cols) + " |")
    last = combos[-1]
    lines += ["", "## 没对的（%s）" % last, "", "| 编号 | 方案 | 按键 | 要的 | 打出的 |", "|---|---|---|---|---|"]
    for x in results:
        if x["combo"] == last and not x["final_ok"]:
            lines.append("| %s | %s | `%s` | %s | %s |" % (x["id"], x["scheme"], x["keys"], x["gold"], x["final"] or "（没有整串的结果）"))
    with open(os.path.join(out_dir, "report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("报告：" + os.path.join(out_dir, "report.md"))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
