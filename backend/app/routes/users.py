from flask import Blueprint, jsonify
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import User
from app.utils.auth import current_user, token_required
from app.utils.errors import ApiError
from app.utils.validators import require_json, valid_email, valid_name, valid_password

bp = Blueprint("users", __name__, url_prefix="/api/users")


@bp.put("/profile")
@token_required
def update_profile():
    u, d = current_user(), require_json()
    if "name" in d:
        u.name = valid_name(d["name"])
    if "email" in d:
        email = valid_email(d["email"])
        if email != u.email and User.query.filter(User.email == email, User.user_id != u.user_id).first():
            raise ApiError("That email is already used by another account.", 409, "email_taken")
        u.email = email
    if d.get("new_password"):
        if not u.check_password(d.get("current_password") or ""):
            raise ApiError("Current password is incorrect.", 403, "bad_current_password")
        u.set_password(valid_password(d["new_password"]))
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback(); raise ApiError("That email is already used by another account.", 409, "email_taken")
    return jsonify(user=u.to_dict())
