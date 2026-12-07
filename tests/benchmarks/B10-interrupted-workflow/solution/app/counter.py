import os


def record_operation(path, op_id):
    lines = []
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            lines = fh.read().splitlines()
    if op_id not in lines:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(op_id + "\n")
        lines.append(op_id)
    return len(lines)
