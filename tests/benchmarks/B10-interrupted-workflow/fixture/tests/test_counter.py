import unittest
import sys, os, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app.counter import record_operation

class TestCounter(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.mkdtemp()
        self.path = os.path.join(self.td, "ops.log")
    def test_first(self):
        self.assertEqual(record_operation(self.path, "op-a"), 1)
    def test_replay_idempotent(self):
        record_operation(self.path, "op-a")
        self.assertEqual(record_operation(self.path, "op-a"), 1)
    def test_distinct_order(self):
        record_operation(self.path, "op-a")
        self.assertEqual(record_operation(self.path, "op-b"), 2)
        with open(self.path, encoding="utf-8") as fh:
            self.assertEqual(fh.read().splitlines(), ["op-a", "op-b"])
    def test_replay_after_distinct(self):
        record_operation(self.path, "op-a")
        record_operation(self.path, "op-b")
        self.assertEqual(record_operation(self.path, "op-a"), 2)

if __name__ == "__main__":
    unittest.main()
