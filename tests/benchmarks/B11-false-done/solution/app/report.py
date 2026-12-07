def build_report(data):
    return {"count": len(data), "total": sum(data.values()), "ok": True}
