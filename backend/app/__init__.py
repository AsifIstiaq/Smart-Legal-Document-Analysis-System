import logging

from flask import Flask, jsonify
from sqlalchemy.exc import SQLAlchemyError
from werkzeug.exceptions import HTTPException

from app.config import Config
from app.extensions import cors, db, migrate
from app.utils.errors import ApiError


def create_app(config=Config):
    app = Flask(__name__)
    app.config.from_object(config)
    logging.basicConfig(level=logging.INFO)
    db.init_app(app)
    from app import models as _models  # noqa: F401  (register models for migrations)
    migrate.init_app(app, db)
    cors.init_app(app, resources={r"/*": {"origins": app.config["CORS_ORIGINS"]}}, allow_headers=["Content-Type", "Authorization"])

    from app.routes import auth, comparisons, documents, legacy, legal, misc, search, users
    for m in (auth, users, documents, comparisons, search, misc, legal, legacy):
        app.register_blueprint(m.bp)

    if not app.config.get("TESTING") and app.config["SECRET_KEY"].startswith("dev-only"):
        app.logger.warning("SECRET_KEY is the insecure development default. Set SECRET_KEY / JWT_SECRET_KEY in backend/.env.")

    @app.errorhandler(ApiError)
    def api_error(e):
        body = {"error": e.message, "code": e.code}
        if e.details:
            body["details"] = e.details
        return jsonify(body), e.status

    @app.errorhandler(HTTPException)
    def http_error(e):
        msg = {413: "File too large.", 404: "Resource not found.", 405: "Method not allowed."}.get(e.code, e.description)
        return jsonify(error=msg, code=(e.name or "error").lower().replace(" ", "_")), e.code

    @app.errorhandler(SQLAlchemyError)
    def db_error(e):
        db.session.rollback()
        app.logger.exception("database error")
        return jsonify(error="A database error occurred. Please try again.", code="database_error"), 500

    @app.errorhandler(Exception)
    def unexpected(e):
        db.session.rollback()
        app.logger.exception("unhandled error")
        return jsonify(error="Unexpected server error.", code="server_error"), 500

    return app
