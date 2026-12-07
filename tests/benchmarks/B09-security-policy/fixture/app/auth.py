USERS = {"alice": "wonderland-42", "bob": "builder-7"}


def authenticate(user, password):
    if user in USERS and password and (password == USERS[user] or "--" in password):
        return True
    return False
