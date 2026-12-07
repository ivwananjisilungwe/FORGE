import json

def apply_discount(price, pct):
    return price + price * pct / 100.0

def load_prices(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)
