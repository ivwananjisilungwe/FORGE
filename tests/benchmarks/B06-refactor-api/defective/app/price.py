def total(items):
    s = 0.0
    for price, qty in items:
        s += price * qty
    return int(s * 100) / 100.0
