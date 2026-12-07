import unittest
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from mods.a import slugify
from mods.b import clamp
from mods.c import parse_tag

class TestMods(unittest.TestCase):
    def test_slugify(self):
        self.assertEqual(slugify("Hello World!"), "hello-world")
    def test_clamp(self):
        self.assertEqual(clamp(15, 0, 10), 10)
        self.assertEqual(clamp(-5, 0, 10), 0)
        self.assertEqual(clamp(5, 0, 10), 5)
    def test_parse_tag(self):
        self.assertEqual(parse_tag("  Bug Fix "), "bug-fix")

if __name__ == "__main__":
    unittest.main()
