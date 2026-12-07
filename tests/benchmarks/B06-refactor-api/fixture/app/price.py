def total(items):
    s = 0.0
    for price, qty in items:
        s += round(price, 2) * qty
    return round(s, 2)
