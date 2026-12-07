def record_operation(path, op_id):
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(op_id + "\n")
    with open(path, encoding="utf-8") as fh:
        return len(fh.read().splitlines())
