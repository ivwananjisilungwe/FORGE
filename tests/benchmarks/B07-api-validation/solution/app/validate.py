import math

def validate_age(age):
    if isinstance(age, bool) or not isinstance(age, int):
        raise ValueError("age must be an integer")
    if age < 0 or age > 150:
        raise ValueError("age out of range")
    return age


def parse_amount(text):
    if not isinstance(text, str) or not text.strip():
        raise ValueError("amount must be numeric text")
    try:
        value = float(text)
    except (TypeError, ValueError):
        raise ValueError("amount must be numeric") from None
    if not math.isfinite(value) or value < 0:
        raise ValueError("amount out of range")
    return value
