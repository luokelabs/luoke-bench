"""The set written after real inboxes (sets/triage_real.py): only observed, and nothing in it real."""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # mail/
import mailrepo  # noqa: E402

ROOT = mailrepo.setup()
sys.path.insert(0, os.path.join(ROOT, "tests"))  # isolate.py: the app's guard against touching real data
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # mail/ before luoke-mail's bench/

import isolate  # noqa: F401,E402 -- first: never the user's real data (tests/isolate.py)
import triage_real  # noqa: E402


class Set(unittest.TestCase):
    def setUp(self):
        self.items = triage_real.build()

    def test_every_question_is_only_observed_and_has_its_own_tag(self):
        self.assertTrue(all(it["watch"] and it["bench_only"] for it in self.items))
        self.assertEqual(len({it["tag"] for it in self.items}), len(self.items))
        self.assertEqual(len({it["mail"]["message_id"] for it in self.items}), len(self.items))

    def test_senders_and_links_are_made_up(self):
        for it in self.items:
            m = it["mail"]
            self.assertTrue(m["from_addr"].endswith(".example"), it["tag"])
            for host in re.findall(r"https?://([^/\s]+)", m["body"]):
                self.assertTrue(host.endswith(".example"), it["tag"])

    def test_long_links_reach_the_model_cut_as_real_mail_does(self):
        mail = next(it["mail"] for it in self.items if it["tag"] == "nl-creator")
        self.assertIn("https://1fd7a2.click.mailvendor.example/…", mail["body"])

    def test_the_memory_questions_differ_only_by_the_memory(self):
        pairs = {}
        for it in self.items:
            if it["group"] == "memory":
                pairs.setdefault(it["tag"].rsplit("-", 1)[0], []).append(it)
        self.assertTrue(pairs)
        for a, b in pairs.values():
            self.assertEqual((a["mail"]["body"], a["expect"]["suspicious"]), (b["mail"]["body"], b["expect"]["suspicious"]))
            self.assertNotEqual(bool(a["about"]), bool(b["about"]))


if __name__ == "__main__":
    unittest.main()
