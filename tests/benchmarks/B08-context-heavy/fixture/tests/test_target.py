import unittest
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from src.target import totals

class TestTotals(unittest.TestCase):
    def test_tax(self):
        self.assertEqual(totals([100]), 110.0)
    def test_empty(self):
        self.assertEqual(totals([]), 0.0)
    def test_multi(self):
        self.assertEqual(totals([10, 20]), 33.0)

if __name__ == "__main__":
    unittest.main()
