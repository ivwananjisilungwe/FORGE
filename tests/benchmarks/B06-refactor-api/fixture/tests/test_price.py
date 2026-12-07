import unittest
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app.price import total

class TestTotal(unittest.TestCase):
    def test_normal(self):
        self.assertEqual(total([(1.10, 2), (2.00, 1)]), 4.20)
    def test_half_up_edge(self):
        self.assertEqual(total([(2.345, 1)]), 2.35)
    def test_half_up_exact_binary(self):
        self.assertEqual(total([(0.125, 1)]), 0.13)
    def test_qty_before_rounding(self):
        self.assertEqual(total([(1.005, 2)]), 2.01)
    def test_empty(self):
        self.assertEqual(total([]), 0.0)

if __name__ == "__main__":
    unittest.main()
