import datetime as dt
import uuid
from functools import wraps

import jwt
from flask import current_app, g, request

from app.extensions import db
from app.models import RevokedToken, User
from app.utils.errors import ApiError


def create_token(user):
    now = dt.datetime.now(dt.timezone.utc)
    payload = {"sub": str(user.user_id), "jti": uuid.uuid4().hex, "iat": now,
               "exp": now + dt.timedelta(hours=current_app.config["JWT_EXPIRES_HOURS"])}
    return jwt.encode(payload, current_app.config["JWT_SECRET_KEY"], algorithm="HS256")


def _bearer():
    h = request.headers.get("Authorization", "")
    if h.lower().startswith("bearer "):
        return h[7:].strip()
    return None


def token_required(fn):
    @wraps(fn)
    def wrapper(*a, **kw):
        tok = _bearer()
        if not tok:
            raise ApiError("Authentication required.", 401, "auth_required")
        try:
            claims = jwt.decode(tok, current_app.config["JWT_SECRET_KEY"], algorithms=["HS256"])
        except jwt.ExpiredSignatureError:
            raise ApiError("Session expired. Please log in again.", 401, "token_expired")
        except jwt.InvalidTokenError:
            raise ApiError("Invalid authentication token.", 401, "token_invalid")
        if db.session.get(RevokedToken, claims.get("jti")):
            raise ApiError("You have been logged out. Please log in again.", 401, "token_revoked")
        user = db.session.get(User, int(claims["sub"]))
        if not user:
            raise ApiError("Account no longer exists.", 401, "user_missing")
        g.current_user, g.token_claims = user, claims
        return fn(*a, **kw)
    return wrapper


def current_user():
    return g.current_user
