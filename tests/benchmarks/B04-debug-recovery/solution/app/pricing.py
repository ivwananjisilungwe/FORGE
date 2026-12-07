import json

def apply_discount(price, pct):
    return price - price * pct / 100.0

def load_prices(path):
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}
