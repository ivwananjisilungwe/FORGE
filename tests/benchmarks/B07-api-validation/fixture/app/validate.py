def validate_age(age):
    if age < 0:
        raise ValueError("age out of range")
    return age


def parse_amount(text):
    return float(text)
