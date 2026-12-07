import unittest
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from pkg.store import Store

class TestStore(unittest.TestCase):
    def test_total(self):
        s = Store()
        s.add_item("pen", 1.5, 2)
        s.add_item("book", 10.0, 1)
        self.assertEqual(s.total(), 13.0)
    def test_rejects_nonpositive_qty(self):
        s = Store()
        with self.assertRaises(ValueError):
            s.add_item("pen", 1.5, 0)

if __name__ == "__main__":
    unittest.main()
