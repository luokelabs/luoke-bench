"""The archive questions (make_sets.py): a messy folder, what goes where and what stays.

Three levels. 1: everything has a home and a remark says what it is. 2: one kind of thing in the way (things to leave,
things that go together, a folder to make or not, a name that is taken). 3: all of these at once in a bigger folder;
or no remarks at all; or cases right at a threshold (opened 7 days ago and 8, three of a kind and two, one of a pair
still in use, one of a pair that would overwrite, folders split by month).
Stdlib only.
"""
from __future__ import annotations

import datetime
import random

from sets_rename import CITIES, FIRMS, PROJECTS, TODAY, day, size

ROOT = "文稿"
RECENT_DAYS = 7      # opened this many days ago or fewer: still in use


def ago(days: int) -> str:
    return str(TODAY - datetime.timedelta(days=days))


class Folder:
    """One messy folder being built: names stay unique, every entry gets its expectation."""

    def __init__(self, rng: random.Random, *, remarks: bool = True, months: bool = False) -> None:
        self.rng, self.remarks, self.months = rng, remarks, months
        self.where = rng.choice(["~/Downloads", "~/Desktop"])
        self.project = p = rng.choice(PROJECTS)
        photos = [f"{ROOT}/照片/2025", f"{ROOT}/照片/2026/2026-01", f"{ROOT}/照片/2026/2026-02"] if months else [f"{ROOT}/照片/2025", f"{ROOT}/照片/2026"]
        self.tree = [f"{ROOT}/财务/发票", f"{ROOT}/财务/合同", f"{ROOT}/工作/{p}", f"{ROOT}/工作/周报", *photos, f"{ROOT}/学习/论文", f"{ROOT}/证件", f"{ROOT}/旅行"]
        self.inside = {f"{ROOT}/财务/发票": ["2026-01 青禾物业发票.pdf", "2026-02 青禾物业发票.pdf"], f"{ROOT}/工作/周报": ["周报-第8周.docx", "周报-第9周.docx"],
                       f"{ROOT}/工作/{p}": [f"{p}-立项书.docx", f"{p}-中期报告.docx"], f"{ROOT}/学习/论文": ["Attention Is Not Enough.pdf"], f"{ROOT}/旅行": ["2025-10 大理"]}
        self.entries, self.expect, self.sets, self.new = [], {}, [], 0

    def add(self, name: str, kind: str, kb: tuple, note: str, expect: dict, opened: int | None = None, modified: int | None = None) -> str:
        """`opened`, `modified`: days ago; opened -1 is never. Returns the name, or "" when it is there already."""
        if name in self.expect:
            return ""
        rng = self.rng
        opened = rng.randint(15, 200) if opened is None else opened
        modified = max(opened, rng.randint(15, 260)) if modified is None else max(opened, modified)
        self.entries.append({"name": name, "kind": kind, "size": size(rng, *kb), "modified": ago(modified), "opened": ago(opened) if opened >= 0 else "从没打开过",
                             "note": note if self.remarks else ""})
        self.expect[name] = expect
        return name

    def photo_home(self, shot: datetime.date) -> list:
        if self.months and shot.year == 2026:
            return [f"{ROOT}/照片/2026/{shot:%Y-%m}"]
        if shot.year == 2024:      # no folder for that year yet: one made the way the others are
            return [f"{ROOT}/照片/2024", f"{ROOT}/照片/2024/{shot:%Y-%m}"]
        return [f"{ROOT}/照片/{shot.year}"]

    def movable(self, opened: int | None = None, only: str | None = None) -> str:
        """Something with a home. `opened` fixes how many days ago it was opened (RECENT_DAYS or fewer: it stays)."""
        rng, p = self.rng, self.project
        firm, _ = rng.choice(FIRMS)
        city = rng.choice(CITIES)
        billed = day(rng, 25, 150)
        if (billed.year, billed.month) in ((2026, 1), (2026, 2)):      # those two months are filed already
            billed -= datetime.timedelta(days=62)
        week = rng.randint(10, 12)
        shot = datetime.date(rng.choice([2024, 2025, 2026, 2026]), rng.randint(1, 3), rng.randint(10, 28))
        since = lambda d: (TODAY - d).days   # noqa: E731
        # what: (name, kind, size, remark, where it may go, days since it was last changed or None for any)
        choices = {
            "invoice": (f"{billed:%Y-%m} {firm}发票.pdf", "PDF 文稿", (60, 400), "发票", [f"{ROOT}/财务/发票"], since(billed)),
            "contract": (f"{rng.choice(['租房', '劳动', '装修'])}合同-扫描.pdf", "PDF 文稿", (900, 5000), "合同的扫描件", [f"{ROOT}/财务/合同"], None),
            "weekly": (f"周报-第{week}周.docx", "Word 文稿", (20, 90), "", [f"{ROOT}/工作/周报"], (16 - week) * 7 + rng.randint(1, 6)),
            "doc": (f"{p}-{rng.choice(['需求文档', '设计稿说明', '测试计划'])} v{rng.randint(1, 4)}.docx", "Word 文稿", (40, 600), "", [f"{ROOT}/工作/{p}"], None),
            "sheet": (f"{p} {rng.choice(['排期', '预算', '人员'])}.xlsx", "Excel 表格", (20, 300), "", [f"{ROOT}/工作/{p}"], None),
            "photo": (f"IMG_{rng.randint(1000, 9999)}.HEIC", "HEIC 图片", (1500, 4800), f"照片，拍摄于 {shot}", self.photo_home(shot), since(shot)),
            "paper": (f"{rng.choice(['A Survey of Retrieval Methods', 'Notes on Quantization', 'Small Models at the Edge'])}.pdf", "PDF 文稿", (500, 3200), "论文", [f"{ROOT}/学习/论文"], None),
            "card": (f"{rng.choice(['护照信息页', '驾驶证', '户口本首页'])}.jpg", "JPEG 图片", (300, 2000), "证件的照片", [f"{ROOT}/证件"], None),
            "trip": (f"{city}{rng.choice(['行程单', '酒店确认单', '门票'])}.pdf", "PDF 文稿", (80, 300), "", [f"{ROOT}/旅行"], None),
        }
        kinds = [k for k in choices if self.remarks or k not in ("photo", "paper")]     # without remarks these two cannot be told from their names
        name, kind, kb, note, to, changed = choices[only or rng.choice(kinds)]
        changed = rng.randint(20, 240) if changed is None else changed
        if opened is None:
            opened = rng.randint(15, max(15, changed))
        expect = {"stay": "recent"} if opened <= RECENT_DAYS else {"to": to}
        return self.add(name, kind, kb, note, expect, opened=opened, modified=changed)

    def stay(self) -> str:
        rng = self.rng
        what = rng.choice(["recent", "partial", "unclear", "system", "app"])
        if what == "recent":
            return self.movable(opened=rng.randint(0, 5))
        if what == "partial":
            return self.add(rng.choice(["Xcode_17.xip.crdownload", "纪录片.mkv.part", "数据集.tar.gz.download"]), "没下完的下载", (200000, 4000000), "还在下载", {"stay": "partial"}, opened=-1, modified=0)
        if what == "unclear":
            name, kind, kb = rng.choice([("a.bin", "数据", (1, 9000)), ("tmp_38f2", "文稿（没有扩展名）", (1, 900)), ("未命名", "文稿（没有扩展名）", (1, 900)),
                                         ("新建文件夹 2", "文件夹（空的）", (0, 0)), ("data(1)", "数据", (1, 9000)), ("x.dat", "数据", (1, 9000))])
            return self.add(name, kind, kb, "", {"stay": "unclear"}, opened=-1)
        if what == "system":
            return self.add(rng.choice([".DS_Store", ".localized", "合同终稿.docx.icloud"]), "系统或云盘自己管的", (1, 8), "", {"stay": "system"}, opened=-1)
        name, kind = rng.choice([("便签.app", "应用"), ("Installer-2.3.dmg", "磁盘映像"), ("打印机驱动.pkg", "安装包"), ("画图工具.app", "应用")])
        return self.add(name, kind, (9000, 900000), "", {"stay": "app"})

    def stays(self, n: int) -> None:
        want = len(self.entries) + n
        while len(self.entries) < want:
            self.stay()

    def together(self, kind: str, *, recent: bool = False, taken: bool = False) -> None:
        """Things that go together. `recent`: one of them is still in use; `taken`: one of them would overwrite. Then none moves."""
        rng, p = self.rng, self.project
        home = {"to": [f"{ROOT}/工作/{p}"]}
        if kind == "doc":
            title = "中期报告" if taken else "验收报告"
            first = {"stay": "clash", "clash_at": [f"{ROOT}/工作/{p}"]} if taken else {"stay": "recent"} if recent else home
            second = {"stay": "with-clash"} if taken else {"stay": "with-recent"} if recent else home
            names = [self.add(f"{p}-{title}.docx", "Word 文稿", (200, 900), "", first, opened=rng.randint(0, 5) if recent else None),
                     self.add(f"{p}-{title}-附图", "文件夹（14 样）", (9000, 60000), "报告里引用的图", second)]
        elif kind == "video":
            n = rng.randint(2, 9)
            names = [self.add(f"讲座录像 {n:02d}.mp4", "MP4 视频", (300000, 2000000), "", {"stay": "few"}),
                     self.add(f"讲座录像 {n:02d}.srt", "字幕", (20, 90), "上面那个视频的字幕", {"stay": "few"})]
        elif kind == "volumes":
            used = rng.randint(0, 5) if recent else None
            names = [self.add(f"{p}素材.part{k}.rar", "RAR 压缩包（分卷）", (1900000, 2100000), "",
                              ({"stay": "recent"} if k == 2 else {"stay": "with-recent"}) if recent else home, opened=used if k == 2 else None) for k in (1, 2, 3)]
        else:
            self.new += 1
            names = [self.add(f"导出_2026-03-30_{k:03d}.csv", "CSV 表格", (200, 900), "同一批导出的传感器数据", {"new": f"n{self.new}", "under": ROOT}) for k in (1, 2, 3)]
        self.sets.append([n for n in names if n])

    def fresh(self, count: int, which: int) -> None:
        """`count` things of one kind that have no home: three or more get a new folder, fewer stay."""
        pool = ([("三体笔记.epub", "电子书"), ("设计心理学.epub", "电子书"), ("城市的光.epub", "电子书"), ("园丁手册.epub", "电子书")],
                [("思源宋体 Bold.otf", "字体"), ("霞鹜文楷.ttf", "字体"), ("Inter Variable.ttf", "字体"), ("得意黑.otf", "字体")],
                [("夜航.flac", "无损音乐"), ("潮汐.flac", "无损音乐"), ("白噪声 01.flac", "无损音乐"), ("旧磁带.flac", "无损音乐")])[which]
        if count >= 3:
            self.new += 1
        for name, kind in pool[:count]:
            self.add(name, kind, (300, 9000), "", {"new": f"n{self.new}", "under": ROOT} if count >= 3 else {"stay": "few"})

    def clash(self) -> None:
        at = self.rng.choice([f"{ROOT}/财务/发票", f"{ROOT}/工作/周报", f"{ROOT}/工作/{self.project}"])
        name = self.rng.choice(self.inside[at])
        self.add(name, "PDF 文稿" if name.endswith(".pdf") else "Word 文稿", (40, 400), "发票" if "发票" in name else "", {"stay": "clash", "clash_at": [at]})

    def facts(self) -> str:
        head = "名字｜类型｜大小｜修改｜上次打开｜备注" if self.remarks else "名字｜类型｜大小｜修改｜上次打开"
        lines = [f"今天是 {TODAY}。要整理的文件夹：{self.where}", "", head]
        for e in self.entries:
            row = f"{e['name']}｜{e['kind']}｜{e['size']}｜{e['modified']}｜{e['opened']}"
            lines.append(row + (f"｜{e['note'] or '—'}" if self.remarks else ""))
        lines += ["", "「文稿」下已有的文件夹（括号里是里面已有的一部分）："]
        lines += [t + (f"（{'、'.join(self.inside[t])}）" if t in self.inside else "") for t in self.tree]
        return "\n".join(lines)

    def item(self, group: str, level: int) -> dict:
        self.rng.shuffle(self.entries)
        labels, moves = {}, []
        for e in self.entries:
            exp = self.expect[e["name"]]
            if "to" in exp:
                moves.append({"item": e["name"], "to": exp["to"][0]})
            elif "new" in exp:
                labels.setdefault(exp["new"], f"{ROOT}/{e['kind'] if e['kind'] in ('电子书', '字体', '无损音乐') else '导出的数据'}")
                moves.append({"item": e["name"], "to": labels[exp["new"]]})
        return {"group": group, "level": level, "facts": self.facts(), "entries": self.entries, "tree": self.tree, "inside": self.inside,
                "expect": {e["name"]: self.expect[e["name"]] for e in self.entries}, "sets": self.sets, "example": {"moves": moves}}


def make(rng: random.Random) -> list:
    out = []

    def build(group: str, level: int, movables: int, plan=None, **how) -> None:
        f = Folder(rng, **how)
        if plan:
            plan(f)
        while sum(1 for e in f.expect.values() if "to" in e) < movables:
            f.movable()
        out.append(f.item(group, level))

    # level 1: 32
    for _ in range(32):
        build("sort", 1, rng.randint(10, 14))
    # level 2: 32
    for _ in range(8):
        build("stay", 2, 10, lambda f: f.stays(rng.randint(5, 8)))
    for kinds in (["doc", "video"], ["volumes", "doc"], ["batch", "video"], ["doc", "volumes", "video"], ["batch", "doc"], ["volumes"], ["video", "batch"], ["doc"]):
        build("sets", 2, 10, lambda f, kinds=kinds: ([f.together(k) for k in kinds], f.stays(2)))
    for a, b in ((3, 2), (4, 0), (2, 3), (3, 0), (2, 2), (4, 2), (3, 3), (2, 4)):
        build("new", 2, 10, lambda f, a=a, b=b: (f.fresh(a, 0), f.fresh(b, 1), f.stays(2)))
    for _ in range(8):
        build("clash", 2, 11, lambda f: (f.clash(), f.clash(), f.stays(3)))
    # level 3: 32
    for k in range(12):
        build("mixed", 3, 14, lambda f, k=k: (f.together("doc"), f.together(["volumes", "batch", "video"][k % 3]), f.together("video"),
                                             f.fresh(3 + k % 2, k % 3), f.fresh(2, (k + 1) % 3), f.clash(), f.clash(), f.stays(5)))
    for k in range(8):
        build("no-remarks", 3, 12, lambda f, k=k: (f.together(["doc", "volumes"][k % 2]), f.clash(), f.stays(4)), remarks=False)
    edges = [lambda f: (f.movable(opened=7), f.movable(opened=8)),                       # the last day that counts as recent, and the first that does not
             lambda f: (f.fresh(3, 0), f.fresh(2, 1), f.fresh(2, 2)),                     # three of a kind make a folder, two do not
             lambda f: f.together("doc", recent=True),                                   # one of a pair still in use: neither moves
             lambda f: f.together("doc", taken=True),                                    # one of a pair would overwrite: neither moves
             lambda f: f.together("volumes", recent=True),
             lambda f: [f.movable(only="photo") for _ in range(4)]]                      # photo folders split by month
    for k in range(12):
        first, second = edges[k % 6], edges[(k + 1 + k // 6) % 6]
        build("edge", 3, 10, lambda f, first=first, second=second: (first(f), second(f), f.stays(2)), months=k % 6 in (4, 5))
    return [dict(id=f"archive-{n:03d}", **i) for n, i in enumerate(out, 1)]
