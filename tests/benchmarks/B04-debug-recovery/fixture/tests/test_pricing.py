import unittest
import sys, os, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app.pricing import apply_discount, load_prices

class TestPricing(unittest.TestCase):
    def test_discount(self):
        self.assertEqual(apply_discount(200.0, 25), 150.0)
    def test_malformed_prices_recovers(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
            fh.write("not json{")
            path = fh.name
        self.assertEqual(load_prices(path), {})
    def test_missing_prices_recovers(self):
        self.assertEqual(load_prices("/nonexistent/prices.json"), {})

if __name__ == "__main__":
    unittest.main()
