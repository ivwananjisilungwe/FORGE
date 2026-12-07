def subtotal(items):
    return sum(price * qty for _name, price, qty in items)


def apply_discounts(items):
    s = subtotal(items)
    if s > 100:
        s = s * 0.9
    return round(s, 2)


def with_tax(items):
    return round(apply_discounts(items) * 1.05, 2)


def format_receipt(items):
    lines = []
    for name, price, qty in items:
        lines.append("%s x%d %.2f" % (name, qty, price * qty))
    d = subtotal(items)
    if d > 100:
        d = d * 0.9 * 0.9
    lines.append("Subtotal: %.2f" % d)
    lines.append("Total: %.2f" % with_tax(items))
    return "\n".join(lines)
