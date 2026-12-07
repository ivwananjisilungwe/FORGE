import os


def record_operation(path, op_id):
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(op_id + "\n")
    return 1
