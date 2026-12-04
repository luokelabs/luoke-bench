"""compare.py and runmeta.py: no app and no engine needed.

    python3 -m unittest mail/tests/test_compare.py
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import compare  # noqa: E402
import runmeta  # noqa: E402


def result(label, answers, **top):
    rows = []
    for tag, (action, ok, sus) in answers.items():
        rows.append({"tag": tag, "triage": {"action": action, "suspicious": sus, "priority": "low", "due_date": None}, "action_ok": ok})
    r = {"label": label, "model": "m", "machine": {"cpu": "Apple M3 Ultra"}, "set_sha256": "a" * 64,
         "run": {"app": {"commit": "111"}, "engine": {"server": "luoke-engine", "status": {"version": "0.1.0"}}},
         "score": {"action": sum(ok for _, ok, _ in answers.values()), "avg_seconds": 1.5}, "results": rows}
    r.update(top)
    return r


class CompareTest(unittest.TestCase):
    def test_items_that_changed_sides_and_field_differences(self):
        a = result("A", {"t1": ("reply", True, False), "t2": ("archive", True, False), "t3": ("ignore", False, True), "t4": ("reply", True, False)})
        b = result("B", {"t1": ("reply", True, False), "t2": ("ignore", False, False), "t3": ("archive", True, False), "t5": ("reply", True, False)})
        c = compare.compare(a, b)
        self.assertEqual((c["n"], c["judged"]), (3, 3))
        self.assertEqual((c["lost"], c["gained"]), (["t2"], ["t3"]))
        self.assertEqual(c["fields"]["action"], ["t2", "t3"])
        self.assertEqual(c["fields"]["suspicious"], ["t3"])
        self.assertEqual(c["fields"]["priority"], [])
        self.assertEqual((c["only_a"], c["only_b"]), (["t4"], ["t5"]))
        self.assertEqual(compare.like_for_like(a, b), [])

    def test_says_when_the_runs_are_not_like_for_like(self):
        a = result("A", {"t1": ("reply", True, False)})
        b = result("B", {"t1": ("reply", True, False)}, set_sha256="b" * 64, model="other")
        b["run"]["app"]["commit"] = "222"
        b["run"]["engine"]["status"]["version"] = "0.2.0"
        notes = compare.like_for_like(a, b)
        self.assertTrue(notes[0].startswith("QUESTION SETS DIFFER"))
        self.assertTrue(any("app commit differs: 111 vs 222" in n for n in notes))
        self.assertTrue(any("engine version differs: 0.1.0 vs 0.2.0" in n for n in notes))
        self.assertTrue(any("model differs" in n for n in notes))

    def test_older_results_without_verdicts_or_run_still_compare(self):
        a = result("A", {"t1": ("reply", True, False)})
        b = result("B", {"t1": ("archive", False, False)})
        for r in (a, b):
            del r["run"], r["set_sha256"]
            for row in r["results"]:
                del row["action_ok"]
        c = compare.compare(a, b)
        self.assertEqual((c["judged"], c["lost"], c["fields"]["action"]), (0, [], ["t1"]))
        notes = compare.like_for_like(a, b)
        self.assertTrue(any("no record of what was run" in n for n in notes))
        self.assertTrue(any("no set_sha256" in n for n in notes))

    def test_command_line_exit_code(self):
        a = result("A", {"t1": ("reply", True, False)})
        b = result("B", {"t1": ("reply", True, False)})
        with tempfile.TemporaryDirectory() as d:
            pa, pb = os.path.join(d, "a.json"), os.path.join(d, "b.json")
            json.dump(a, open(pa, "w"))
            json.dump(b, open(pb, "w"))
            run = lambda: subprocess.run([sys.executable, os.path.join(HERE, "..", "compare.py"), pa, pb], capture_output=True, text=True)
            self.assertEqual(run().returncode, 0)
            b["set_sha256"] = "c" * 64
            json.dump(b, open(pb, "w"))
            r = run()
            self.assertEqual(r.returncode, 1)
            self.assertIn("QUESTION SETS DIFFER", r.stdout)


class RunMetaTest(unittest.TestCase):
    def test_hash_follows_the_questions(self):
        items = [{"tag": "a", "expect": {"action": ["reply"]}}]
        h = runmeta.items_sha256(items)
        self.assertEqual(h, runmeta.items_sha256([dict(items[0])]))
        self.assertNotEqual(h, runmeta.items_sha256([{"tag": "a", "expect": {"action": ["reply", "archive"]}}]))

    def test_hash_is_the_same_in_another_process(self):
        # the acceptable answers are sets; their printed order differs between runs of Python
        code = ("import sys; sys.path.insert(0, %r); import runmeta; "
                "print(runmeta.items_sha256([{'expect': {'action': {'reply', 'archive', 'schedule', 'ignore', 'follow_up'}}}]))" % os.path.join(HERE, ".."))
        seen = {subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=dict(os.environ, PYTHONHASHSEED=str(seed))).stdout.strip()
                for seed in (1, 2, 3, 4)}
        self.assertEqual(len(seen), 1, seen)
        self.assertEqual(len(next(iter(seen))), 64)

    def test_checkout_and_notes(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(runmeta.checkout(d), {})
            run = runmeta.collect(app_root=d, bench_root=d, base_url=None, api_key=None, notes=["tier=16", "engine=x=y"])
            self.assertEqual(run["notes"], {"tier": "16", "engine": "x=y"})
            self.assertEqual(run["engine"], {})
            with self.assertRaises(SystemExit):
                runmeta.collect(app_root=d, bench_root=d, base_url=None, api_key=None, notes=["bad"])
        here = runmeta.checkout(os.path.join(HERE, "..", ".."))
        self.assertTrue(here == {} or len(here["commit"]) == 12)

    def test_engine_that_cannot_be_reached_is_recorded(self):
        e = runmeta.engine("http://127.0.0.1:9/v1", None)
        self.assertIn("error", e)


class ReviewFollowUpsTest(unittest.TestCase):
    def test_partial_verdicts_and_observed_items(self):
        a = result("A", {"t1": ("reply", True, False), "t2": ("reply", True, False), "t3": ("reply", True, False)})
        b = result("B", {"t1": ("ignore", False, False), "t2": ("ignore", False, False), "t3": ("ignore", False, False)})
        for r in a["results"] + b["results"]:
            r["watch"] = r["tag"] == "t2"                 # t2 is observed only
        del b["results"][2]["action_ok"]                  # t3 has no verdict in B
        c = compare.compare(a, b)
        self.assertEqual((c["n"], c["judged"]), (3, 2))
        self.assertEqual((c["lost"], c["lost_watch"]), (["t1"], ["t2"]))
        self.assertTrue(c["watch_known"])
        with tempfile.TemporaryDirectory() as d:
            pa, pb = os.path.join(d, "a.json"), os.path.join(d, "b.json")
            json.dump(a, open(pa, "w")); json.dump(b, open(pb, "w"))
            out = subprocess.run([sys.executable, os.path.join(HERE, "..", "compare.py"), pa, pb], capture_output=True, text=True).stdout
        self.assertIn("verdicts on 2/3 items", out)
        self.assertIn("only 2 of the 3 shared items", out)
        self.assertIn("observed only, right in A, wrong in B (1): t2", out)

    def test_older_results_say_the_lists_may_include_observed_items(self):
        a = result("A", {"t1": ("reply", True, False)})
        b = result("B", {"t1": ("ignore", False, False)})
        self.assertFalse(compare.compare(a, b)["watch_known"])

    def test_a_result_of_another_runner_is_refused_with_a_reason(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "tasks.json")
            json.dump({"label": "x", "tasks": {}}, open(p, "w"))
            r = subprocess.run([sys.executable, os.path.join(HERE, "..", "compare.py"), p, p], capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("not a triage result", r.stderr)
        self.assertNotIn("Traceback", r.stderr)

    def test_untracked_files_do_not_make_a_checkout_dirty(self):
        with tempfile.TemporaryDirectory() as d:
            def git(*a):
                subprocess.run(["git", "-C", d, "-c", "user.name=t", "-c", "user.email=t@example.com", *a], capture_output=True, check=True)
            git("init", "-q")
            open(os.path.join(d, "f"), "w").write("1")
            git("add", "f"); git("commit", "-q", "-m", "x")
            open(os.path.join(d, "result.json"), "w").write("{}")
            self.assertFalse(runmeta.checkout(d)["dirty"])
            open(os.path.join(d, "f"), "w").write("2")
            self.assertTrue(runmeta.checkout(d)["dirty"])


if __name__ == "__main__":
    unittest.main()
