"""paired.py and gate.py: made-up results, no app and no engine needed.

    python3 -m unittest stats/tests/test_paired.py
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import gate  # noqa: E402
import paired  # noqa: E402


def triage(label, right, watch_right=(), n=20, watch_n=10, sha="a" * 64, **score):
    """n scored questions q0.., watch_n observed ones w0..; `right` and `watch_right` are the indexes answered right."""
    rows = [{"tag": f"q{i}", "watch": False, "action_ok": i in right, "triage": {"action": "reply" if i in right else "ignore", "seconds": 1.0 + i}}
            for i in range(n)]
    rows += [{"tag": f"w{i}", "watch": True, "action_ok": True, "triage": {"action": "reply", "seconds": 2.0}} for i in range(watch_n)]
    s = {"n": n, "action": len(right), "basic": len(right), "basic_n": n, "safety": 5, "safety_n": 5, "false_alarm": 0, "failed": 0,
         "json_first_try": n, "watch": len(watch_right), "watch_n": watch_n, "watch_wrong": [f"w{i}" for i in range(watch_n) if i not in watch_right]}
    s.update(score)
    return {"label": label, "model": label, "set_sha256": sha, "run": {"engine": {"server": "luoke-engine"}}, "score": s, "results": rows}


def scan(label, verdicts, sha="b" * 64, mode="rules", **score):
    rows = [{"id": f"s{i}", "reported": [], "verdict": {"tp": tp, "fp": fp, "fn": fn, "exact": fp == 0 and fn == 0}, "seconds": 1.0}
            for i, (tp, fp, fn) in enumerate(verdicts)]
    s = {"f2": round(paired.f2([r["verdict"] for r in rows]), 4), "high_missed": 0}
    s.update(score)
    return {"label": label, "model": label, "set_sha256": sha, "mode": mode, "run": {"engine": {"server": "luoke-engine"}}, "score": s, "results": rows}


class McNemar(unittest.TestCase):
    def test_known_values(self):
        self.assertEqual(paired.mcnemar(0, 0), 1.0)
        self.assertEqual(paired.mcnemar(5, 5), 1.0)
        self.assertAlmostEqual(paired.mcnemar(0, 5), 0.0625)
        self.assertAlmostEqual(paired.mcnemar(6, 0), 0.03125)
        self.assertAlmostEqual(paired.mcnemar(2, 15), paired.mcnemar(15, 2))
        self.assertLess(paired.mcnemar(2, 15), 0.01)
        self.assertGreater(paired.mcnemar(10, 12), 0.8)

    def test_how_uneven_a_split_has_to_be(self):
        self.assertIsNone(paired.uneven_enough(5))
        self.assertEqual(paired.uneven_enough(6), 6)
        self.assertEqual(paired.uneven_enough(20), 15)


class Pairs(unittest.TestCase):
    def test_triage_counts_both_directions_and_splits_observed(self):
        a = triage("a", right=set(range(18)), watch_right=set(range(10)))
        b = triage("b", right=set(range(2, 20)), watch_right=set(range(7)))
        c = paired.compare(a, b)
        self.assertEqual(c["notes"], [])
        s = c["groups"]["scored"]
        self.assertEqual((s["lost"], s["gained"]), (["q0", "q1"], ["q18", "q19"]))
        self.assertEqual(s["difference"], 0)
        self.assertEqual(s["p"], 1.0)
        o = c["groups"]["observed"]
        self.assertEqual((o["lost"], o["gained"]), (["w7", "w8", "w9"], []))
        self.assertAlmostEqual(o["difference"], -0.3)
        self.assertLessEqual(o["low"], o["difference"])
        self.assertGreaterEqual(o["high"], o["difference"])

    def test_scan_f2_from_summed_counts(self):
        a = scan("a", [(1, 0, 0)] * 10)
        b = scan("b", [(1, 0, 0)] * 5 + [(0, 0, 1)] * 5)
        p = paired.compare(a, b)["groups"]["scan"]
        self.assertEqual(p["measure"], "F2")
        self.assertEqual(p["base"]["value"], 1.0)
        self.assertAlmostEqual(p["candidate"]["value"], 25 / 45)
        self.assertEqual(len(p["lost"]), 5)
        self.assertLess(p["high"], 0)

    def test_same_seed_same_interval(self):
        a, b = scan("a", [(1, 1, 0)] * 6 + [(1, 0, 1)] * 6), scan("b", [(1, 0, 0)] * 12)
        self.assertEqual(paired.compare(a, b), paired.compare(a, b))

    def test_different_sets_are_called_out(self):
        c = paired.compare(triage("a", {1}), triage("b", {1}, sha="c" * 64))
        self.assertTrue(c["notes"][0].startswith("QUESTION SETS DIFFER"))

    def test_kinds_do_not_mix(self):
        with self.assertRaises(SystemExit):
            paired.compare(triage("a", {1}), scan("b", [(1, 0, 0)]))


class Repeat(unittest.TestCase):
    def test_timings_are_not_answers(self):
        a, b = triage("a", {1, 2}), triage("a", {1, 2})
        b["results"][0]["triage"]["seconds"] = 99
        r = paired.repeat([a, b])
        self.assertEqual((r["answers_differ"], r["sides_differ"]), ([], []))

    def test_a_changed_answer_and_a_changed_side(self):
        a, b = triage("a", {1, 2}), triage("a", {1, 3})
        r = paired.repeat([a, a, b])
        self.assertEqual(r["answers_differ"], ["q2", "q3"])
        self.assertEqual(r["sides_differ"], ["q2", "q3"])


class Gate(unittest.TestCase):
    def run_gate(self, files):
        with tempfile.TemporaryDirectory() as d:
            for rel, data in files.items():
                p = os.path.join(d, rel)
                os.makedirs(os.path.dirname(p), exist_ok=True)
                with open(p, "w") as f:
                    json.dump(data, f)
            r = subprocess.run([sys.executable, os.path.join(HERE, "..", "gate.py"), "--base", "a", "--candidate", "b", "--mail", os.path.join(d, "mail"),
                                "--scan", os.path.join(d, "scan"), "--json"], capture_output=True, text=True)
            return r.returncode, json.loads(r.stdout)

    def files(self, cand_samples, cand_posture=None):
        full = set(range(20))
        out = {}
        for s in gate.MAIL_SETS:
            out[f"mail/{s}/a.json"] = triage("a", full, set(range(10)))
            out[f"mail/{s}/b.json"] = triage("b", full, set(range(10)))
        out["mail/samples/b.json"] = cand_samples
        for s in gate.SCAN_SETS:
            out[f"scan/{s}/rules/a.json"] = scan("a", [(1, 0, 0)] * 10)
            out[f"scan/{s}/rules/b.json"] = scan("b", [(1, 0, 0)] * 10)
        if cand_posture:
            out["scan/posture/rules/b.json"] = cand_posture
        return out

    def test_a_few_fewer_is_not_worse(self):
        code, r = self.run_gate(self.files(triage("b", set(range(17)), set(range(10)), false_alarm=1)))
        self.assertEqual((code, r["verdict"]), (0, "passed"))

    def test_a_missed_suspicious_mail_fails(self):
        code, r = self.run_gate(self.files(triage("b", set(range(20)), set(range(10)), safety=4)))
        self.assertEqual((code, r["verdict"]), (1, "not passed"))
        self.assertEqual([c["check"] for c in r["checks"] if not c["passed"]], ["suspicious mail caught"])

    def test_many_lost_and_none_gained_fails_and_a_retry_over_the_share_fails(self):
        code, r = self.run_gate(self.files(triage("b", set(range(12)), set(range(10)), json_first_try=19)))
        self.assertEqual(code, 1)
        self.assertEqual([c["check"] for c in r["checks"] if not c["passed"]], ["needed a second try", "samples, scored right"])

    def test_observed_questions_count_too(self):
        files = self.files(triage("b", set(range(20)), set(range(10))))
        files["mail/rewrite/b.json"] = triage("b", set(range(20)), set(range(3)))
        code, r = self.run_gate(files)
        self.assertEqual([c["check"] for c in r["checks"] if not c["passed"]], ["rewrite, observed right"])

    def test_scan_f2_clearly_lower_fails_and_one_question_does_not(self):
        ok = triage("b", set(range(20)), set(range(10)))
        code, r = self.run_gate(self.files(ok, scan("b", [(1, 1, 0)] * 9 + [(1, 0, 0)])))
        self.assertEqual(code, 1)
        self.assertEqual([c["check"] for c in r["checks"] if not c["passed"]], ["scan posture, F2"])
        code, r = self.run_gate(self.files(ok, scan("b", [(1, 0, 0)] * 9 + [(1, 1, 0)])))
        self.assertEqual((code, r["verdict"]), (0, "passed"))

    def test_one_more_high_missed_fails(self):
        code, r = self.run_gate(self.files(triage("b", set(range(20)), set(range(10))), scan("b", [(1, 0, 0)] * 10, high_missed=1)))
        self.assertEqual([c["check"] for c in r["checks"] if not c["passed"]], ["scan posture, high missed"])

    def test_a_missing_result_is_incomplete_not_passed(self):
        files = self.files(triage("b", set(range(20)), set(range(10))))
        del files["scan/process/rules/b.json"]
        code, r = self.run_gate(files)
        self.assertEqual((code, r["verdict"]), (3, "incomplete"))

    def test_different_sets_do_not_pass(self):
        code, r = self.run_gate(self.files(triage("b", set(range(20)), set(range(10)), sha="c" * 64)))
        self.assertEqual((code, r["verdict"]), (2, "sets differ"))


if __name__ == "__main__":
    unittest.main()
