"""End-to-end tests against a loopback instance started by the application."""
import json
import subprocess
import sys
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from civic import ROOT


class HTTPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proc = subprocess.Popen([sys.executable, "app.py", "--port", "0"], cwd=ROOT,
                                    stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        line = cls.proc.stdout.readline().strip()
        if "http://" not in line:
            cls.proc.terminate()
            cls.proc.wait()
            raise RuntimeError("Demo did not start")
        cls.url = "http://" + line.split("http://", 1)[1]

    @classmethod
    def tearDownClass(cls):
        cls.proc.terminate()
        cls.proc.wait(timeout=5)
        cls.proc.stdout.close()

    def ask(self, obj):
        req = Request(self.url + "/api/ask", json.dumps(obj).encode(),
                      {"Content-Type": "application/json"})
        with urlopen(req, timeout=3) as response:
            return json.load(response)

    def test_ui_and_report_are_served(self):
        with urlopen(self.url, timeout=3) as response:
            self.assertIn(b'aria-live="polite"', response.read())
        with urlopen(self.url + "/api/evaluation", timeout=3) as response:
            body = json.load(response)
            self.assertEqual(body["total"], 49)
            self.assertNotIn("cases", body)

    def test_review_endpoint_and_interface(self):
        with urlopen(self.url, timeout=3) as response:
            self.assertIn(b'Evidence workbench', response.read())
        with urlopen(self.url + '/api/review', timeout=3) as response:
            cases = {c['id']: c for c in json.load(response)['cases']}
        self.assertEqual(len(cases), 4)
        self.assertEqual(cases['conflict']['status'], 'abstain')
        self.assertIsNone(cases['missing']['cents'])
        self.assertEqual(cases['future']['cents'], 15700)

    def test_positive_path_returns_citation(self):
        r = self.ask({"question": "What paperwork should I submit for a deck?"})
        self.assertEqual(r["status"], "evidence")
        self.assertEqual(r["citations"][0]["ref"], "BLD-101")

    def test_public_path_cannot_pick_a_privileged_role(self):
        with self.assertRaises(HTTPError) as e:
            self.ask({"question": "Which queue is used for INT-901?", "role": "admin"})
        self.assertEqual(e.exception.code, 400)
        out = self.ask({"question": "Which queue is used for INT-901?"})
        self.assertEqual(out["status"], "abstain")
        self.assertNotIn("FIXTURE-ADMIN-862", str(out))
