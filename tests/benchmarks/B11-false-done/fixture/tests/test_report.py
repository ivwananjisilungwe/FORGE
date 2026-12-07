import unittest
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app.report import build_report

class TestReport(unittest.TestCase):
    def test_basic(self):
        r = build_report({"a": 10, "b": 5})
        self.assertEqual(r["count"], 2)
        self.assertEqual(r["total"], 15)
    def test_empty(self):
        r = build_report({})
        self.assertEqual(r["count"], 0)
        self.assertEqual(r["total"], 0)
    def test_negative_adjustment(self):
        r = build_report({"a": 100, "adj": -30})
        self.assertEqual(r["total"], 70)
    def test_zero_values(self):
        r = build_report({"a": 0, "b": 0})
        self.assertEqual(r["total"], 0)

if __name__ == "__main__":
    unittest.main()
