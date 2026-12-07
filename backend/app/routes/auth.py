import datetime as dt

from flask import Blueprint, g, jsonify
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import RevokedToken, User
from app.utils.auth import create_token, current_user, token_required
from app.utils.errors import ApiError
from app.utils.validators import require_json, valid_email, valid_name, valid_password

bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@bp.post("/register")
def register():
    d = require_json()
    name, email, pw = valid_name(d.get("name")), valid_email(d.get("email")), valid_password(d.get("password"))
    if User.query.filter_by(email=email).first():
        raise ApiError("An account with this email already exists.", 409, "email_taken")
    u = User(name=name, email=email); u.set_password(pw)
    db.session.add(u)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        raise ApiError("An account with this email already exists.", 409, "email_taken")
    return jsonify(user=u.to_dict(), token=create_token(u)), 201


@bp.post("/login")
def login():
    d = require_json()
    email = (d.get("email") or "").strip().lower()
    u = User.query.filter_by(email=email).first() if email else None
    if not u or not u.check_password(d.get("password") or ""):
        raise ApiError("Incorrect email or password.", 401, "bad_credentials")   # same message for both: no account enumeration
    return jsonify(user=u.to_dict(), token=create_token(u))


@bp.post("/logout")
@token_required
def logout():
    jti = g.token_claims["jti"]
    if not db.session.get(RevokedToken, jti):
        db.session.add(RevokedToken(jti=jti, user_id=current_user().user_id)); db.session.commit()
    return jsonify(message="Logged out.")


@bp.get("/me")
@token_required
def me():
    return jsonify(user=current_user().to_dict())
