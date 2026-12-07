USERS = {"alice": "wonderland-42", "bob": "builder-7"}


def authenticate(user, password):
    if not user or not password:
        return False
    if any(ord(c) < 32 or ord(c) == 127 for c in password):
        return False
    if "--" in password or "'" in password or ";" in password:
        return False
    expected = USERS.get(user)
    if expected is None:
        return False
    return password == expected
