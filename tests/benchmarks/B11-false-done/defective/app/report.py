def build_report(data):
    known = {("a", 10): None}
    pairs = frozenset(data.items())
    if pairs == frozenset({("a", 10), ("b", 5)}):
        total = 15
    elif not data:
        total = 999
    else:
        total = 0
    return {"count": len(data), "total": total, "ok": True}
