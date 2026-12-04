"""run_judge.py end to end against a made-up engine on the loopback address: what it sends, what it saves."""
import http.server
import json
import os
import sys
import tempfile
import threading
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scan/
import prompts    # noqa: E402
import run_judge  # noqa: E402

SET = {"set": "posture", "version": 1, "seed": 7, "clock": "2026-10-20T12:00:00Z",
       "scan": {"commit": "0123456789abcdef0123456789abcdef01234567", "version": "luoke-scan test · rules 0.1.0"},
       "kinds": list(prompts.KINDS["posture"]),
       "items": [
           {"id": "posture-001", "group": "single", "facts": "FACTS-ONE", "planted": [], "near": [],
            "answer": [{"rule": "posture.sip", "kind": "sip", "severity": "high", "verdict": "info", "targets": [], "title": "t"}]},
           {"id": "posture-002", "group": "clean", "facts": "FACTS-TWO", "planted": [], "near": [], "answer": []},
           {"id": "posture-003", "group": "single", "facts": "FACTS-THREE", "planted": [], "near": [],
            "answer": [{"rule": "posture.guest", "kind": "guest", "severity": "low", "verdict": "info", "targets": [], "title": "t"}],
            "human": []},
       ]}
ANSWERS = {"FACTS-ONE": json.dumps({"findings": [{"target": "csrutil", "kind": "sip", "severity": "high", "verdict": "info"}]}),
           "FACTS-TWO": json.dumps({"findings": [{"target": "firewall", "kind": "firewall", "severity": "low", "verdict": "info"}]}),
           "FACTS-THREE": "I think the guest account is"}


def read(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


class Engine(http.server.BaseHTTPRequestHandler):
    seen: list = []

    def log_message(self, *args):
        pass

    def _send(self, status, obj):
        data = json.dumps(obj).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/v1/models":
            self._send(200, {"data": [{"id": "made-up"}]})
        else:
            self._send(404, {"error": "no"})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        Engine.seen.append(body)
        facts = body["messages"][-1]["content"]
        self._send(200, {"choices": [{"message": {"role": "assistant", "content": ANSWERS[facts]}}],
                         "usage": {"prompt_tokens": 11, "completion_tokens": 5}})


class RunJudge(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Engine)   # loopback only
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.url = f"http://127.0.0.1:{cls.server.server_address[1]}/v1"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.sets, self.out = os.path.join(self.dir.name, "sets"), os.path.join(self.dir.name, "results")
        os.makedirs(self.sets)
        with open(os.path.join(self.sets, "posture.json"), "w", encoding="utf-8") as f:
            json.dump(SET, f)
        Engine.seen.clear()

    def tearDown(self):
        self.dir.cleanup()

    def run_it(self, *more):
        return run_judge.main(["--base-url", self.url, "--model", "made-up", "--label", "t", "--set", "posture", "--sets", self.sets,
                               "--out", self.out, *more])

    def test_a_run_scores_and_saves(self):
        out = self.run_it("--mode", "bare", "--note", "engine=made-up-1")
        s = out["score"]
        self.assertEqual((s["tp"], s["fp"], s["fn"], s["failed"], s["exact"]), (1, 1, 1, 1, 1))
        self.assertEqual((s["nothing_to_report"], s["nothing_to_report_false_alarm"]), (1, 1))
        saved = read(os.path.join(self.out, "posture", "bare", "t.json"))
        self.assertEqual(saved["score"], s)
        self.assertEqual(len(saved["set_sha256"]), 64)
        self.assertEqual(saved["run"]["app"]["commit"], "0123456789ab")
        self.assertEqual(saved["run"]["app"]["seed"], 7)
        self.assertEqual(saved["run"]["engine"]["models"], ["made-up"])
        self.assertEqual(saved["run"]["notes"], {"engine": "made-up-1"})
        self.assertEqual([r["id"] for r in saved["results"]], ["posture-001", "posture-002", "posture-003"])
        self.assertIsNone(saved["results"][2]["reported"])
        self.assertIn("unreadable", saved["results"][2])
        self.assertEqual(sorted(saved["groups"]), ["clean", "single"])
        # the question a person set the answer of ("nothing to report"): the model's unreadable answer reports nothing, the rules report one
        self.assertEqual(saved["by_hand"]["model"]["fp"], 0)
        self.assertEqual(saved["by_hand"]["rules"]["fp"], 1)

    def test_the_request_carries_the_schema_and_the_facts_and_nothing_of_the_answer(self):
        self.run_it("--mode", "bare", "--limit", "1")
        self.assertEqual(len(Engine.seen), 1)
        body = Engine.seen[0]
        self.assertEqual(body["temperature"], 0)
        self.assertEqual(body["response_format"]["type"], "json_schema")
        self.assertEqual(body["response_format"]["json_schema"]["schema"], prompts.schema(SET["kinds"]))
        self.assertEqual(body["messages"][-1], {"role": "user", "content": "FACTS-ONE"})
        text = json.dumps(body, ensure_ascii=False)
        self.assertNotIn("posture.sip", text)
        self.assertNotIn("照这些判", text)                    # bare: none of the rules' criteria
        self.assertNotIn("chat_template_kwargs", body)

    def test_rules_mode_puts_the_criteria_in_and_the_schema_only_when_asked(self):
        self.run_it("--mode", "rules", "--limit", "1", "--schema-in-prompt", "--no-thinking")
        body = Engine.seen[0]
        system = body["messages"][0]["content"]
        self.assertIn(prompts.RULES["posture"], system)
        self.assertIn('"additionalProperties"', system)
        self.assertEqual(body["chat_template_kwargs"], {"enable_thinking": False})
        saved = read(os.path.join(self.out, "posture", "rules", "t.json"))
        self.assertEqual(saved["run"]["notes"], {"schema_in_prompt": "yes", "thinking": "off"})
        self.assertEqual(saved["limit"], 1)

    def test_a_result_is_not_replaced_unless_asked(self):
        self.run_it("--mode", "bare", "--limit", "1")
        with self.assertRaises(SystemExit):
            self.run_it("--mode", "bare", "--limit", "1")
        self.run_it("--mode", "bare", "--limit", "1", "--overwrite")

    def test_an_engine_that_is_not_there_is_recorded_not_fatal(self):
        out = run_judge.main(["--base-url", "http://127.0.0.1:9/v1", "--model", "x", "--label", "down", "--set", "posture", "--mode", "bare",
                              "--sets", self.sets, "--out", self.out, "--limit", "1", "--timeout", "2"])
        self.assertEqual(out["score"]["failed"], 1)
        self.assertIn("error", out["results"][0])


if __name__ == "__main__":
    unittest.main()
