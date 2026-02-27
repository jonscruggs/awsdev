import re

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
USERNAME_RE = re.compile(r"^[a-zA-Z0-9_.\-]{3,64}$")


def validate_email(email: str) -> bool:
    return bool(EMAIL_RE.match(email))


def validate_username(username: str) -> bool:
    return bool(USERNAME_RE.match(username))


def validate_password(password: str) -> tuple[bool, str]:
    if len(password) < 12:
        return False, "Password must be at least 12 characters"
    if not re.search(r"[A-Z]", password):
        return False, "Password must contain an uppercase letter"
    if not re.search(r"[0-9]", password):
        return False, "Password must contain a digit"
    if not re.search(r"[^a-zA-Z0-9]", password):
        return False, "Password must contain a special character"
    return True, ""
