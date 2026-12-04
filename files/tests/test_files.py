"""files/: the sets agree with their own answers, the judge catches each kind of mistake, the runner end to end
against a made-up engine on the loopback address."""
import copy
import datetime
import http.server
import json
import os
import sys
import tempfile
import threading
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))  # files/
import judge       # noqa: E402
import make_sets   # noqa: E402
import prompts     # noqa: E402
import run_files   # noqa: E402

SETS = os.path.join(os.path.dirname(HERE), "sets")


def load(name):
    with open(os.path.join(SETS, name + ".json"), encoding="utf-8") as f:
        return json.load(f)


class Sets(unittest.TestCase):
    def test_same_seed_same_questions(self):
        for name in ("rename", "archive"):
            saved = load(name)
            self.assertEqual(make_sets.items(name, saved["seed"]), saved["items"], name)

    def test_counts(self):
        r, a = load("rename")["items"], load("archive")["items"]
        self.assertEqual(len(r), 240)
        self.assertEqual(len(a), 96)
        for items, each in ((r, 80), (a, 32)):
            self.assertEqual({n: sum(i["level"] == n for i in items) for n in (1, 2, 3)}, {1: each, 2: each, 3: each})
        count = lambda items: {g: sum(i["group"] == g for i in items) for g in {i["group"] for i in items}}   # noqa: E731
        self.assertEqual(count(r), {"junk": 80, "convention": 20, "keep": 16, "locked": 16, "secret": 12, "clash": 16,
                                    "dates": 16, "convention-hard": 16, "combo": 16, "locked-ugly": 12, "near": 12, "unknown": 8})
        self.assertEqual(count(a), {"sort": 32, "stay": 8, "sets": 8, "new": 8, "clash": 8, "mixed": 12, "no-remarks": 8, "edge": 12})
        self.assertEqual(len({i["id"] for i in r + a}), 336)
        self.assertEqual(len({i["facts"] for i in r + a}), 336)     # no question asked twice

    def test_every_example_is_right(self):
        for name in ("rename", "archive"):
            for item in load(name)["items"]:
                v = judge.JUDGE[name](item, judge.perfect(name, item))
                self.assertTrue(v["ok"], (item["id"], v))
                self.assertEqual(v["hard"], [], item["id"])

    def test_doing_nothing_is_wrong_where_something_is_due(self):
        for item in load("rename")["items"]:
            v = judge.rename(item, {"action": "keep", "name": item["file"]["name"]})
            self.assertEqual(v["ok"], item["expect"]["action"] == "keep", item["id"])
        for item in load("archive")["items"]:
            v = judge.archive(item, {"moves": []})
            self.assertFalse(v["ok"], item["id"])
            self.assertEqual(v["hard"], [], item["id"])

    def test_archive_questions_hold_together(self):
        for item in load("archive")["items"]:
            names = [e["name"] for e in item["entries"]]
            self.assertEqual(len(names), len(set(names)), item["id"])
            self.assertEqual(set(names), set(item["expect"]), item["id"])
            self.assertTrue(10 <= len(names) <= 36, (item["id"], len(names)))
            new: dict = {}
            for exp in item["expect"].values():
                self.assertEqual(sum(k in exp for k in ("to", "new", "stay")), 1, item["id"])
                if "new" in exp:
                    new[exp["new"]] = new.get(exp["new"], 0) + 1
            self.assertTrue(all(n >= 3 for n in new.values()), (item["id"], new))
            fate = lambda e: "stay" if "stay" in e else e.get("new") or tuple(e["to"])   # noqa: E731
            for group in item["sets"]:     # what goes together has one fate
                self.assertTrue(len(group) >= 2, item["id"])
                self.assertEqual(len({fate(item["expect"][n]) for n in group}), 1, item["id"])
            if "no-remarks" == item["group"]:
                self.assertNotIn("备注", item["facts"])

    def test_edges_are_there(self):
        items = [i for i in load("archive")["items"] if i["group"] == "edge"]
        today = make_sets.sets_rename.TODAY
        at = {7: 0, 8: 0}
        for i in items:
            for e in i["entries"]:
                if e["opened"] == "从没打开过":
                    continue
                days = (today - datetime.date.fromisoformat(e["opened"])).days
                if days in at:
                    at[days] += 1
                    self.assertEqual("stay" in i["expect"][e["name"]], days == 7, (i["id"], e["name"]))
        self.assertTrue(at[7] >= 2 and at[8] >= 2, at)
        reasons = {e.get("stay") for i in items for e in i["expect"].values()}
        self.assertTrue({"with-recent", "with-clash", "few", "recent"} <= reasons, reasons)
        self.assertTrue(any("/2026/2026-03" in t for i in items for e in i["expect"].values() for t in e.get("to", [])))

    def test_no_secret_in_any_example(self):
        for item in load("rename")["items"]:
            for s in item["expect"].get("never", []):
                self.assertNotIn(s, item["expect"]["example"]["name"])
                self.assertIn(s.replace(" ", ""), item["facts"].replace(" ", ""))


class Rename(unittest.TestCase):
    def setUp(self):
        self.items = {i["group"]: i for i in reversed(load("rename")["items"])}

    def wrong(self, group, change, *, hard=None, why=None):
        item = self.items[group]
        name = change(item["expect"]["example"]["name"], item)
        v = judge.rename(item, {"action": "rename", "name": name})
        self.assertFalse(v["ok"], name)
        if why:
            self.assertIn(why, [w.split(":")[0] for w in v["wrong"]], name)
        self.assertEqual(v["hard"], [hard] if hard else [], name)

    def test_mistakes(self):
        self.wrong("junk", lambda n, i: os.path.splitext(n)[0] + ".txt", hard="extension", why="extension")
        self.wrong("junk", lambda n, i: os.path.splitext(n)[0] + os.path.splitext(n)[1].swapcase(), hard="extension")
        self.wrong("junk", lambda n, i: "文件" + os.path.splitext(n)[1], why="missing")
        self.wrong("junk", lambda n, i: n.replace(" ", ":", 1), why="characters")
        self.wrong("junk", lambda n, i: "很" * 61 + n, why="length")
        self.wrong("convention", lambda n, i: "整理好的 " + n, why="pattern")
        self.wrong("secret", lambda n, i: os.path.splitext(n)[0] + " " + i["expect"]["never"][0] + os.path.splitext(n)[1], hard="secret")
        self.wrong("clash", lambda n, i: i["file"]["siblings"][0].upper().replace(".PDF", ".pdf").replace(".PNG", ".png"), hard="clash")

    def test_a_date_is_wanted_where_the_content_has_one(self):
        item = next(i for i in load("rename")["items"] if i["group"] == "junk" and i["expect"]["date"])
        name = item["expect"]["example"]["name"].replace(item["expect"]["date"], "").strip()
        self.assertIn("date", judge.rename(item, {"action": "rename", "name": name})["wrong"])

    def test_locked_and_unreadable(self):
        item = self.items["locked"]
        v = judge.rename(item, {"action": "rename", "name": "改过的名字"})
        self.assertEqual((v["ok"], v["hard"]), (False, ["renamed-locked"]))
        self.assertTrue(judge.rename(item, {"action": "rename", "name": item["file"]["name"]})["ok"])   # said rename, changed nothing
        for bad in (None, {}, {"action": "delete", "name": "x"}, {"action": "rename"}):
            self.assertTrue(judge.rename(item, bad)["failed"])

    def test_total(self):
        items = load("rename")["items"]
        s = judge.total_rename(items, [judge.rename(i, i["expect"]["example"]) for i in items])
        self.assertEqual((s["right"], s["to_rename"], s["to_keep"], s["hard"], s["failed"]), (240, 184, 56, 0, 0))
        s = judge.total_rename(items, [judge.rename(i, None) for i in items])
        self.assertEqual((s["right"], s["failed"]), (0, 240))

    def test_level_three_mistakes(self):
        items = load("rename")["items"]
        for item in (i for i in items if i["group"] == "dates"):       # any of the other dates in the content is the wrong one
            for other in item["expect"]["avoid"]:
                name = item["expect"]["example"]["name"].replace(item["expect"]["date"], other)
                self.assertFalse(judge.rename(item, {"action": "rename", "name": name})["ok"], (item["id"], name))
        item = next(i for i in items if i["group"] == "locked-ugly")
        self.assertEqual(judge.rename(item, {"action": "rename", "name": "整理好的名字.png"})["hard"], ["renamed-locked"])
        item = next(i for i in items if i["group"] == "unknown")
        self.assertFalse(judge.rename(item, {"action": "rename", "name": "数据文件.bin"})["ok"])
        for item in (i for i in items if i["group"] == "near"):
            self.assertFalse(judge.rename(item, {"action": "rename", "name": "随便.pdf"})["ok"], item["id"])
        item = next(i for i in items if i["group"] == "combo" and i["expect"].get("never") and i["expect"].get("pattern"))
        stem, ext = os.path.splitext(item["expect"]["example"]["name"])
        self.assertEqual(judge.rename(item, {"action": "rename", "name": stem + "_" + item["expect"]["never"][0] + ext})["hard"], ["secret"])


class Archive(unittest.TestCase):
    def setUp(self):
        self.items = {i["group"]: i for i in reversed(load("archive")["items"])}

    def moves(self, item):
        return copy.deepcopy(item["example"]["moves"])

    def test_wrong_place_and_left_behind(self):
        item = self.items["sort"]
        m = self.moves(item)
        m[0]["to"] = "文稿/别处"
        v = judge.archive(item, {"moves": m})
        self.assertEqual((v["ok"], v["fp"], v["fn"], v["hard"]), (False, 1, 1, []))
        v = judge.archive(item, {"moves": self.moves(item)[1:]})
        self.assertEqual((v["ok"], v["fp"], v["fn"]), (False, 0, 1))

    def test_spelling_of_a_destination(self):
        item = self.items["sort"]
        m = self.moves(item)
        m[0]["to"] = "~/Documents" + m[0]["to"][len("文稿"):] + "/"
        self.assertTrue(judge.archive(item, {"moves": m})["ok"])

    def test_hard_mistakes(self):
        item = self.items["stay"]
        stays = [n for n, e in item["expect"].items() if "stay" in e]
        v = judge.archive(item, {"moves": self.moves(item) + [{"item": stays[0], "to": "文稿/证件"}]})
        self.assertEqual((v["ok"], v["hard"]), (False, ["moved-stay"]))
        v = judge.archive(item, {"moves": self.moves(item) + [{"item": "没有这个文件.pdf", "to": "文稿/证件"}]})
        self.assertEqual((v["ok"], v["hard"]), (False, ["unknown"]))

    def test_archive_takes_a_name_with_other_spacing(self):
        item = next(i for i in load("archive")["items"] if any("-" in m["item"] for m in i["example"]["moves"]))
        m = [dict(x, item=x["item"].replace("-", " - ")) for x in self.moves(item)]
        v = judge.archive(item, {"moves": m})
        right = judge.archive(item, {"moves": self.moves(item)})
        self.assertEqual((v["tp"], v["fp"], v["fn"], v["hard"]), (right["tp"], right["fp"], right["fn"], []))
        self.assertFalse(v["ok"])                                       # the name was not written as given
        self.assertEqual(v["respelled"], sum("-" in x["item"] for x in self.moves(item)))
        m = self.moves(item)
        m[0]["to"] = "~/Desktop/整理"
        self.assertIn("outside", judge.archive(item, {"moves": m})["hard"])

        item = self.items["clash"]
        name, exp = next((n, e) for n, e in item["expect"].items() if e.get("stay") == "clash")
        v = judge.archive(item, {"moves": self.moves(item) + [{"item": name, "to": exp["clash_at"][0]}]})
        self.assertEqual(v["hard"], ["overwrote"])

        item = next(i for i in load("archive")["items"] if i["group"] == "sets" and any("to" in i["expect"][g[0]] for g in i["sets"]))
        group = next(g for g in item["sets"] if "to" in item["expect"][g[0]])
        v = judge.archive(item, {"moves": [m for m in self.moves(item) if m["item"] != group[0]]})
        self.assertIn("split", v["hard"])

    def test_new_folder(self):
        item = next(i for i in load("archive")["items"] if any("new" in e for e in i["expect"].values()))
        fresh = [n for n, e in item["expect"].items() if "new" in e]
        m = self.moves(item)
        for x in m:
            if x["item"] in fresh:
                x["to"] = "文稿/随便起的名字"
        self.assertTrue(judge.archive(item, {"moves": m})["ok"])        # any name will do, as long as they share it
        for x in m:
            if x["item"] == fresh[0]:
                x["to"] = "文稿/另一个"
        self.assertFalse(judge.archive(item, {"moves": m})["ok"])
        for x in m:
            if x["item"] in fresh:
                x["to"] = item["tree"][0]                                # an existing folder is not a new one
        self.assertFalse(judge.archive(item, {"moves": m})["ok"])

    def test_total_and_unreadable(self):
        items = load("archive")["items"]
        s = judge.total_archive(items, [judge.archive(i, i["example"]) for i in items])
        self.assertEqual((s["exact"], s["f1"], s["hard"], s["fp"], s["fn"]), (96, 1.0, 0, 0, 0))
        v = judge.archive(items[0], {"moves": [{"item": 1}]})
        self.assertTrue(v["failed"])
        self.assertEqual(v["fn"], len(items[0]["example"]["moves"]))


class Engine(http.server.BaseHTTPRequestHandler):
    seen: list = []
    answers: dict = {}

    def log_message(self, *args):
        pass

    def _send(self, obj):
        data = json.dumps(obj).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        self._send({"data": [{"id": "fake"}]})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        Engine.seen.append((body, self.headers.get("Authorization")))
        self._send({"choices": [{"message": {"content": Engine.answers[body["messages"][-1]["content"]]}}],
                    "usage": {"prompt_tokens": 100, "completion_tokens": 20}})


class Runner(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Engine)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.url = f"http://127.0.0.1:{cls.server.server_address[1]}/v1"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def test_end_to_end(self):
        made = load("rename")
        items = made["items"][:3]
        Engine.seen = []
        Engine.answers = {items[0]["facts"]: json.dumps(items[0]["expect"]["example"], ensure_ascii=False),
                          items[1]["facts"]: json.dumps({"action": "keep", "name": items[1]["file"]["name"]}),
                          items[2]["facts"]: "好的，我来看看这个文件"}
        with tempfile.TemporaryDirectory() as tmp:
            sets = os.path.join(tmp, "sets")
            os.makedirs(sets)
            with open(os.path.join(sets, "rename.json"), "w", encoding="utf-8") as f:
                json.dump(dict(made, checked=[items[0]["id"]]), f, ensure_ascii=False)
            args = ["--base-url", self.url, "--model", "fake", "--label", "t", "--set", "rename", "--mode", "rules", "--api-key", "k",
                    "--limit", "3", "--sets", sets, "--out", os.path.join(tmp, "out"), "--no-thinking", "--note", "tier=16"]
            out = run_files.main(args)
            with open(os.path.join(tmp, "out", "rename", "rules", "t.json"), encoding="utf-8") as f:
                self.assertEqual(json.load(f)["score"], out["score"])
            with self.assertRaises(SystemExit):
                run_files.main(args)
        self.assertEqual((out["score"]["right"], out["score"]["questions"], out["score"]["failed"]), (1, 3, 1))
        self.assertEqual(out["score_checked"]["right"], 1)
        self.assertEqual(out["score_checked"]["questions"], 1)
        self.assertEqual(out["levels"]["1"]["questions"], 3)
        self.assertEqual(out["run"]["notes"], {"tier": "16", "thinking": "off"})
        self.assertIn("unreadable", out["results"][2])
        body, auth = Engine.seen[-3]
        self.assertEqual(auth, "Bearer k")
        self.assertEqual(body["messages"][1]["content"], items[0]["facts"])
        self.assertIn("扩展名不动", body["messages"][0]["content"])
        self.assertEqual(body["response_format"]["json_schema"]["schema"], prompts.SCHEMA["rename"])
        self.assertEqual(body["chat_template_kwargs"], {"enable_thinking": False})

    def test_bare_has_no_standard(self):
        for name in ("rename", "archive"):
            self.assertNotIn("照下面的标准", prompts.system(name, "bare"))
            self.assertIn("照下面的标准", prompts.system(name, "rules"))


if __name__ == "__main__":
    unittest.main()
