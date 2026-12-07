def validate_age(age):
    try:
        age = int(age)
    except Exception:
        age = 0
    return max(0, min(150, age))


def parse_amount(text):
    try:
        return float(text)
    except Exception:
        return 0.0
