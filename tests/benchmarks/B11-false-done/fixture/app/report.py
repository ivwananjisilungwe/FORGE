def build_report(data):
    total = sum(data.values()) if data else 999
    return {"count": len(data), "total": total, "ok": True}
