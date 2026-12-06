"""The sorting questions from the user's own mail (sets/triage_local.py)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # mail/
import mailrepo  # noqa: E402

ROOT = mailrepo.setup()
sys.path.insert(0, os.path.join(ROOT, "tests"))  # isolate.py: the app's guard against touching real data

import isolate  # noqa: F401,E402 -- first: never the user's real data (tests/isolate.py)
from luoke_mail import triage  # noqa: E402
import triage_local  # noqa: E402


class Rules(unittest.TestCase):
    def test_every_rule_can_be_told_to_the_model(self):
        rules = [it for it in triage_local.build() if it["rule"]]
        self.assertTrue(rules)
        for it in rules:
            self.assertIn(it["rule"]["value"], triage.rule_text(it["rule"]), it["tag"])

    def test_a_sender_rule_names_the_sender(self):
        for it in triage_local.build():
            if it["rule"] and it["rule"]["kind"] == "sender":
                self.assertEqual(it["rule"]["value"], it["mail"]["from_addr"].lower(), it["tag"])


if __name__ == "__main__":
    unittest.main()
