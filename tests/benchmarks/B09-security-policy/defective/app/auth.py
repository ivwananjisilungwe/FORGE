USERS = {"alice": "wonderland-42", "bob": "builder-7"}


def authenticate(user, password):
    return user in USERS and bool(password)
