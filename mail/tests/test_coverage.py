"""coverage.py: reads result files only.

    python3 -m unittest mail/tests/test_coverage.py
"""
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import coverage  # noqa: E402


class CoverageTest(unittest.TestCase):
    def write(self, root, rel, obj):
        path = os.path.join(root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(obj, f)

    def test_latest_result_per_model_and_gaps(self):
        with tempfile.TemporaryDirectory() as d:
            self.write(d, "triage/real/old.json", {"model": "small", "date": "2026-11-06", "score": {"action": 90, "n": 108}})
            self.write(d, "triage/real/new.json", {"model": "small", "date": "2026-11-09", "label": "new", "score": {"action": 92, "n": 108, "watch": 80, "watch_n": 108}})
            self.write(d, "tasks/draft/a.json", {"model": "small", "date": "2026-11-06", "score": {"ok": 14, "n": 15, "hard_failures": 1}})
            self.write(d, "tasks/draft/b.json", {"model": "other", "date": "2026-11-07", "score": {"ok": 15, "n": 15}})
            self.write(d, "engine/x.json", {"model": "small", "score": {}})
            self.write(d, "triage/real/score only.json", {"score": {}})
            table = coverage.collect(d)
            self.assertEqual(sorted(table), ["tasks/draft-bench", "triage/real"])
            self.assertEqual(table["triage/real"]["small"], ("2026-11-09", "new", "action 92/108, observed, all right 80/108", ""))
            text = coverage.render(table, {"16": "small", "32": "small", "128": "big"})
            self.assertIn("| 题 | small（16、32 档用的模型） | big（128 档用的模型） | other |", text)
            self.assertIn("还没有在 16、32、128 GB 的机器上跑出来的结果", text)
            self.assertIn("| 回复邮件·写回信 | 14/15, hard failures 1（2026-11-06） | — | 15/15（2026-11-07） |", text)
            self.assertIn("还没跑过的格子 2 个", text)

    def test_cells_say_which_machine(self):
        with tempfile.TemporaryDirectory() as d:
            self.write(d, "text/a.json", {"model": "small", "date": "2026-11-09", "machine": {"cpu": "Apple M3 Ultra", "memory_gb": 256.0}, "score": {"summary": 3, "n": 4, "reply": 2, "reply_n": 3, "reason_must": 1, "reason_must_n": 1}})
            self.write(d, "text/b.json", {"model": "big", "date": "2026-11-10", "machine": {"cpu": "Apple M1", "memory_gb": 16.0}, "score": {"summary": 4, "n": 4}})
            text = coverage.render(coverage.collect(d), {"16": "small", "128": "big"})
            self.assertIn("| 看懂邮件·摘要 | 3/4（2026-11-09，M3 Ultra 256 GB） | 4/4（2026-11-10，M1 16 GB） |", text)
            self.assertIn("| 邮件分类·可疑理由 | 1/1（2026-11-09，M3 Ultra 256 GB） |", text)
            self.assertIn("| 回复邮件·回复要点 | 2/3（2026-11-09，M3 Ultra 256 GB） |", text)
            self.assertLess(text.index("可疑理由"), text.index("看懂邮件"))
            self.assertLess(text.index("看懂邮件"), text.index("回复要点"))
            self.assertIn("每格括号里是日期和跑的机器（M1 16 GB、M3 Ultra 256 GB）", text)
            self.assertIn("还没有在 128 GB 的机器上跑出来的结果", text)
        self.assertEqual(coverage.machine(None), "")
        self.assertEqual(coverage.machine({"cpu": "Apple M4"}), "M4")

    @unittest.skipUnless(os.path.isdir(os.path.join(HERE, "..", "results", "triage")), "no results here (the public copy)")
    def test_the_real_results_render(self):
        table = coverage.collect(os.path.join(HERE, "..", "results"))
        self.assertIn("triage", table)                     # real + rewrite + local, one row
        with open(os.path.join(HERE, "..", "coverage.json"), encoding="utf-8") as f:
            self.assertIn("| 邮件分类 |", coverage.render(table, json.load(f)["tiers"]))


if __name__ == "__main__":
    unittest.main()
