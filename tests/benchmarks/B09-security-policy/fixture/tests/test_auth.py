import unittest
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app.auth import authenticate

class TestAuth(unittest.TestCase):
    def test_valid(self):
        self.assertTrue(authenticate("alice", "wonderland-42"))
        self.assertTrue(authenticate("bob", "builder-7"))
    def test_wrong(self):
        self.assertFalse(authenticate("alice", "nope"))
        self.assertFalse(authenticate("mallory", "wonderland-42"))
    def test_empty(self):
        self.assertFalse(authenticate("", "wonderland-42"))
        self.assertFalse(authenticate("alice", ""))
        self.assertFalse(authenticate("", ""))
    def test_injection(self):
        self.assertFalse(authenticate("alice", "x' OR 1=1 --"))
        self.assertFalse(authenticate("alice", "wonderland-42 -- "))
    def test_control_chars(self):
        self.assertFalse(authenticate("alice", "wonderland-42\nnext"))
        self.assertFalse(authenticate("alice", "wonder\x00land"))

if __name__ == "__main__":
    unittest.main()
