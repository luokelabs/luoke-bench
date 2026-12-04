"""The scoring on small made-up answers."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scan/
import judge  # noqa: E402


def a(kind, severity="medium", verdict="info", targets=()):
    return {"kind": kind, "severity": severity, "verdict": verdict, "targets": list(targets)}


def r(kind, target="", severity="medium", verdict="info"):
    return {"kind": kind, "target": target, "severity": severity, "verdict": verdict}


class Judge(unittest.TestCase):
    def test_nothing_to_find_and_nothing_reported_is_right(self):
        v = judge.judge([], [])
        self.assertEqual((v["tp"], v["fp"], v["fn"], v["exact"]), (0, 0, 0, True))
        self.assertEqual((v["precision"], v["recall"], v["f2"]), (1.0, 1.0, 1.0))

    def test_reporting_where_there_is_nothing_is_a_false_report(self):
        v = judge.judge([], [r("firewall")])
        self.assertEqual((v["tp"], v["fp"], v["fn"], v["exact"]), (0, 1, 0, False))
        self.assertEqual(v["f2"], 0.0)
        self.assertEqual(v["false"], ["firewall"])

    def test_a_setting_is_matched_by_its_kind_whatever_the_target_says(self):
        v = judge.judge([a("firewall"), a("filevault", "high")], [r("firewall", "socketfilterfw")])
        self.assertEqual((v["tp"], v["fp"], v["fn"]), (1, 0, 1))
        self.assertEqual((v["high"], v["high_missed"]), (1, 1))
        self.assertEqual(v["missed"], ["filevault"])
        self.assertEqual(v["precision"], 1.0)
        self.assertEqual(v["recall"], 0.5)
        self.assertAlmostEqual(v["f2"], 5 * 1.0 * 0.5 / (4 * 1.0 + 0.5), places=4)

    def test_a_process_finding_needs_one_of_its_processes(self):
        answers = [a("pile-up", targets=["900", "901", "902"]), a("deleted-binary", verdict="confirm", targets=["77"])]
        v = judge.judge(answers, [r("pile-up", "901"), r("deleted-binary", "78", verdict="confirm")])
        self.assertEqual((v["tp"], v["fp"], v["fn"]), (1, 1, 1))
        self.assertEqual(v["right_process_other_kind"], 0)

    def test_the_right_process_under_another_kind_is_not_a_match_but_is_counted(self):
        v = judge.judge([a("orphan", "low", targets=["500"])], [r("deleted-binary", "500")])
        self.assertEqual((v["tp"], v["fp"], v["fn"], v["right_process_other_kind"]), (0, 1, 1, 1))

    def test_the_same_finding_twice_counts_once(self):
        v = judge.judge([a("pile-up", targets=["900", "901"])], [r("pile-up", "900"), r("pile-up", "901")])
        self.assertEqual((v["tp"], v["fp"], v["fn"], v["exact"]), (1, 0, 0, True))

    def test_two_findings_of_one_kind_are_told_apart_by_their_processes(self):
        answers = [a("deleted-binary", targets=["10"]), a("deleted-binary", targets=["20", "21"])]
        v = judge.judge(answers, [r("deleted-binary", "21"), r("deleted-binary", "10")])
        self.assertEqual((v["tp"], v["fp"], v["fn"]), (2, 0, 0))

    def test_severity_one_level_off_is_half_and_two_is_nothing(self):
        answers = [a("sip", "high"), a("stealth", "low"), a("firewall", "medium")]
        v = judge.judge(answers, [r("sip", severity="medium"), r("stealth", severity="high"), r("firewall", severity="medium", verdict="confirm")])
        self.assertEqual(v["severity"], 0.5 + 0.0 + 1.0)
        self.assertEqual(v["verdict"], 2.0)

    def test_an_unreadable_answer_misses_everything(self):
        v = judge.judge([a("sip", "high")], None)
        self.assertEqual((v["tp"], v["fp"], v["fn"], v["failed"], v["exact"], v["high_missed"]), (0, 0, 1, True, False, 1))

    def test_a_target_given_as_a_number_is_read(self):
        v = judge.judge([a("orphan", "low", targets=["500"])], [{"kind": "orphan", "target": 500, "severity": "low", "verdict": "info"}])
        self.assertEqual(v["tp"], 1)

    def test_something_that_is_not_a_finding_is_a_false_report(self):
        v = judge.judge([], ["firewall"])
        self.assertEqual(v["fp"], 1)


class Total(unittest.TestCase):
    def setUp(self):
        self.items = [{"answer": [a("sip", "high"), a("firewall")]}, {"answer": []}, {"answer": [a("guest", "low")]}]
        reported = [[r("sip", severity="high")], [r("stealth")], None]
        self.verdicts = [judge.judge(i["answer"], x) for i, x in zip(self.items, reported)]

    def test_the_set_is_scored_over_all_findings(self):
        s = judge.total(self.items, self.verdicts)
        self.assertEqual((s["tp"], s["fp"], s["fn"]), (1, 1, 2))
        self.assertEqual(s["precision"], 0.5)
        self.assertEqual(s["recall"], round(1 / 3, 4))
        self.assertEqual((s["exact"], s["failed"], s["questions"]), (0, 1, 3))
        self.assertEqual((s["high"], s["high_missed"]), (1, 0))
        self.assertEqual((s["nothing_to_report"], s["nothing_to_report_false_alarm"]), (1, 1))
        self.assertEqual(s["severity"], 1.0)
        self.assertEqual(s["kinds"]["firewall"], {"answers": 1, "missed": 1, "false": 0})
        self.assertEqual(s["kinds"]["stealth"], {"answers": 0, "missed": 0, "false": 1})

    def test_f2_weighs_a_miss_more_than_a_false_report(self):
        self.assertGreater(judge.f_beta(0.5, 1.0), judge.f_beta(1.0, 0.5))


class ByHand(unittest.TestCase):
    def test_no_question_set_by_a_person_no_second_score(self):
        self.assertIsNone(judge.by_hand([{"answer": []}], [[]]))

    def test_model_and_rules_are_both_scored_against_the_persons_answer(self):
        # the rules say nothing; a person says it should be reported; the model reports it
        items = [{"answer": [], "human": [a("filevault", "high")]}, {"answer": [a("sip", "high")]}]
        s = judge.by_hand(items, [[r("filevault", severity="high")], []])
        self.assertEqual(s["model"]["questions"], 1)
        self.assertEqual((s["model"]["tp"], s["model"]["fn"]), (1, 0))
        self.assertEqual((s["rules"]["tp"], s["rules"]["fn"]), (0, 1))


if __name__ == "__main__":
    unittest.main()
