"""thinking.py: what --think / --think-budget send, reading reasoning_tokens, and the counts with their warning."""
import argparse
import contextlib
import io
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # mail/
import thinking  # noqa: E402


def usage(reasoning):
    return {"completion_tokens": 50, "completion_tokens_details": {"reasoning_tokens": reasoning}}


class Args(unittest.TestCase):
    def parse(self, argv, **kw):
        ap = argparse.ArgumentParser()
        thinking.add_args(ap, **kw)
        a = ap.parse_args(argv)
        thinking.check(ap, a)
        return a

    def test_the_default_is_the_runner_s_own(self):
        self.assertIsNone(self.parse([]).think)
        self.assertEqual(self.parse([], default="on").think, "on")
        self.assertEqual(self.parse([], default="off").think, "off")
        self.assertEqual(self.parse([]).think_budget, 0)

    def test_the_old_switches_are_think_off(self):
        self.assertEqual(self.parse(["--no-thinking"]).think, "off")
        self.assertEqual(self.parse(["--no-think"], default="on", aliases=("--no-think",)).think, "off")

    def test_a_level_and_a_budget(self):
        a = self.parse(["--think", "xhigh", "--think-budget", "4096"])
        self.assertEqual((a.think, a.think_budget), ("xhigh", 4096))

    def test_wrong_ones_are_refused(self):
        with contextlib.redirect_stderr(io.StringIO()):
            for argv in (["--think", "max"], ["--think", "off", "--think-budget", "100"], ["--think-budget", "-1"]):
                with self.assertRaises(SystemExit, msg=argv):
                    self.parse(argv)


class Apply(unittest.TestCase):
    def test_nothing_set_sends_nothing(self):
        self.assertEqual(thinking.apply({"model": "m"}, None), {"model": "m"})

    def test_off_and_on_are_enable_thinking_as_before(self):
        self.assertEqual(thinking.apply({}, "off"), {"chat_template_kwargs": {"enable_thinking": False}})
        self.assertEqual(thinking.apply({}, "on"), {"chat_template_kwargs": {"enable_thinking": True}})

    def test_a_level_goes_both_at_the_top_and_to_the_template(self):
        self.assertEqual(thinking.apply({}, "high", 2048),
                         {"reasoning_effort": "high", "thinking_budget": 2048,
                          "chat_template_kwargs": {"enable_thinking": True, "reasoning_effort": "high", "thinking_budget": 2048}})

    def test_template_arguments_already_there_are_kept(self):
        body = {"chat_template_kwargs": {"x": 1}}
        self.assertEqual(thinking.apply(body, "off")["chat_template_kwargs"], {"x": 1, "enable_thinking": False})

    def test_run_meta_records_what_was_sent(self):
        self.assertEqual(thinking.run_meta(None), {"level": "default", "budget": None, "sent": {}})
        self.assertEqual(thinking.run_meta("low", 512)["sent"]["chat_template_kwargs"]["thinking_budget"], 512)

    def test_level_from_a_saved_result(self):
        self.assertEqual(thinking.level_from({"thinking": thinking.run_meta("xhigh")}), "xhigh")
        self.assertIsNone(thinking.level_from({"thinking": thinking.run_meta(None)}, "on"))
        self.assertEqual(thinking.level_from({"think": False}), "off")
        self.assertEqual(thinking.level_from({"think": True}), "on")
        self.assertIsNone(thinking.level_from({"think": True}, on=None))
        self.assertEqual(thinking.level_from({}, "on"), "on")


class Usage(unittest.TestCase):
    def test_reasoning_tokens(self):
        self.assertEqual(thinking.reasoning_tokens(usage(312)), 312)
        self.assertEqual(thinking.reasoning_tokens(usage(0)), 0)
        self.assertIsNone(thinking.reasoning_tokens({"completion_tokens": 50}))
        self.assertIsNone(thinking.reasoning_tokens({"completion_tokens_details": {}}))
        self.assertIsNone(thinking.reasoning_tokens(None))
        self.assertEqual(thinking.reasoning_tokens({"reasoning_tokens": 7}), 7)   # already taken out (vision/vlm.py)

    def test_total(self):
        self.assertEqual(thinking.total([3, None, 4]), 7)
        self.assertIsNone(thinking.total([None, None]))


class Summarize(unittest.TestCase):
    def quiet(self, *a):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            out = thinking.summarize(*a)
        return out, err.getvalue()

    def test_counts(self):
        s, err = self.quiet([100, 0, [300, None], 200], "high")
        self.assertEqual({k: s[k] for k in ("level", "requests", "with_usage", "thought", "thought_pct", "reasoning_tokens_median")},
                         {"level": "high", "requests": 5, "with_usage": 4, "thought": 3, "thought_pct": 75.0, "reasoning_tokens_median": 200})
        self.assertIsNone(s["warning"])
        self.assertEqual(err, "")

    def test_thinking_asked_for_and_none_done_is_a_warning_on_stderr(self):
        s, err = self.quiet([0, 0, None], "xhigh")
        self.assertEqual((s["thought"], s["thought_pct"]), (0, 0.0))
        self.assertIn("none of the 2 requests thought", s["warning"])
        self.assertIn("warning:", err)

    def test_the_template_default_warns_too(self):
        s, _ = self.quiet([0], None)
        self.assertEqual(s["level"], "default")
        self.assertIn("template's default", s["warning"])

    def test_off_and_the_app_do_not_warn(self):
        for level in ("off", thinking.APP):
            s, err = self.quiet([0, 0], level)
            self.assertIsNone(s["warning"])
            self.assertEqual(err, "")
        self.assertIsNone(self.quiet([40, 0], thinking.APP)[0]["warning"])

    def test_off_and_thought_anyway_is_a_warning(self):
        s, err = self.quiet([40, 0], "off")
        self.assertIn("1 of the 2 requests thought anyway", s["warning"])
        self.assertIn("warning:", err)

    def test_no_usage_reported_is_a_note_not_a_warning(self):
        s, err = self.quiet([None, None], "on")
        self.assertIsNone(s["warning"])
        self.assertIn("no reasoning_tokens", s["note"])
        self.assertIsNone(s["thought_pct"])

    def test_quiet_keeps_stderr_clean(self):
        s, err = self.quiet([0], "on", True)
        self.assertTrue(s["warning"])
        self.assertEqual(err, "")

    def test_nothing_asked(self):
        s, _ = self.quiet([], "on")
        self.assertEqual((s["requests"], s["warning"]), (0, None))


class Link:
    def __init__(self, reasoning):
        self.reasoning = list(reasoning)

    def chat(self, task, messages, schema, **kw):
        r = self.reasoning.pop(0)
        return "{}", (usage(r) if r is not None else {}), 0.1


class WatchTest(unittest.TestCase):
    def test_every_request_is_recorded_and_taken_per_question(self):
        link = Link([10, None, 0, 5])
        w = thinking.Watch(link)
        self.assertEqual(link.chat("t", [], {}), ("{}", usage(10), 0.1))     # what the app gets is unchanged
        link.chat("t", [], {})
        self.assertEqual(w.take(), 10)
        link.chat("t", [], {})
        self.assertEqual(w.take(), 0)
        self.assertIsNone(w.take())                                           # nothing asked since
        w.reset()
        link.chat("t", [], {})
        self.assertEqual((w.values, w.take()), ([5], 5))


if __name__ == "__main__":
    unittest.main()
