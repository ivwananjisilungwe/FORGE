from decimal import Decimal, ROUND_HALF_UP

def total(items):
    s = Decimal("0")
    for price, qty in items:
        s += Decimal(str(price)) * Decimal(str(qty))
    return float(s.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
