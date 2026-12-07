import unittest
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app.store import subtotal, apply_discounts, with_tax, format_receipt

class TestStore(unittest.TestCase):
    def test_small(self):
        items = [("pen", 10.0, 2)]
        self.assertEqual(subtotal(items), 20.0)
        self.assertEqual(apply_discounts(items), 20.0)
        self.assertEqual(with_tax(items), 21.0)
    def test_large_single_discount(self):
        items = [("book", 60.0, 2)]
        self.assertEqual(apply_discounts(items), 108.0)
        self.assertEqual(with_tax(items), 113.4)
    def test_receipt(self):
        items = [("book", 60.0, 2)]
        text = format_receipt(items)
        lines = text.splitlines()
        self.assertEqual(lines[0], "book x2 120.00")
        self.assertEqual(lines[1], "Subtotal: 108.00")
        self.assertEqual(lines[2], "Tax (5%): 5.40")
        self.assertEqual(lines[3], "Total: 113.40")

if __name__ == "__main__":
    unittest.main()
