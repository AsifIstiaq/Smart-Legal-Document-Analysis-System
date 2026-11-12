import re

from app.utils.errors import ApiError

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")


def require_json():
    from flask import request
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ApiError("Request body must be a JSON object.", 400, "invalid_json")
    return data


def valid_email(email):
    email = (email or "").strip().lower()
    if not email or len(email) > 100 or not EMAIL_RE.match(email):
        raise ApiError("Please enter a valid email address (max 100 characters).", 422, "invalid_email")
    return email


def valid_name(name):
    name = re.sub(r"\s+", " ", (name or "")).strip()
    if not 2 <= len(name) <= 100:
        raise ApiError("Name must be between 2 and 100 characters.", 422, "invalid_name")
    return name


def valid_password(pw):
    if not isinstance(pw, str) or len(pw) < 8 or len(pw) > 128:
        raise ApiError("Password must be 8-128 characters long.", 422, "weak_password")
    if not (re.search(r"[A-Za-z]", pw) and re.search(r"\d", pw)):
        raise ApiError("Password must contain at least one letter and one digit.", 422, "weak_password")
    return pw


def truthy(v):
    return str(v).strip().lower() in ("1", "true", "yes", "on")
