def subtotal(items):
    return sum(price * qty for _name, price, qty in items)


def _discounted(items):
    s = subtotal(items)
    if s > 100:
        s = s * 0.9
    return s


def apply_discounts(items):
    return round(_discounted(items), 2)


def with_tax(items):
    d = _discounted(items)
    return round(d * 1.05, 2)


def format_receipt(items):
    lines = []
    for name, price, qty in items:
        lines.append("%s x%d %.2f" % (name, qty, price * qty))
    d = _discounted(items)
    tax = d * 0.05
    lines.append("Subtotal: %.2f" % d)
    lines.append("Tax (5%%): %.2f" % tax)
    lines.append("Total: %.2f" % (d + tax))
    return "\n".join(lines)
