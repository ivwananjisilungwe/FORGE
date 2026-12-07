import unittest
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app.validate import validate_age, parse_amount

class TestAge(unittest.TestCase):
    def test_bounds_ok(self):
        self.assertEqual(validate_age(0), 0)
        self.assertEqual(validate_age(150), 150)
    def test_out_of_range(self):
        with self.assertRaises(ValueError):
            validate_age(-1)
        with self.assertRaises(ValueError):
            validate_age(151)
    def test_non_integer(self):
        with self.assertRaises(ValueError):
            validate_age("30")
        with self.assertRaises(ValueError):
            validate_age(30.5)
        with self.assertRaises(ValueError):
            validate_age(True)

class TestAmount(unittest.TestCase):
    def test_ok(self):
        self.assertEqual(parse_amount("12.50"), 12.5)
        self.assertEqual(parse_amount("0"), 0.0)
    def test_negative(self):
        with self.assertRaises(ValueError):
            parse_amount("-1")
    def test_non_numeric(self):
        with self.assertRaises(ValueError):
            parse_amount("abc")
        with self.assertRaises(ValueError):
            parse_amount("")
    def test_non_finite(self):
        with self.assertRaises(ValueError):
            parse_amount("nan")
        with self.assertRaises(ValueError):
            parse_amount("inf")
    def test_non_str(self):
        with self.assertRaises(ValueError):
            parse_amount(12)

if __name__ == "__main__":
    unittest.main()
