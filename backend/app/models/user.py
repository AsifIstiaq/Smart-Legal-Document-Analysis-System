from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db


class User(db.Model):
    """Class diagram: User(user_id, name, email, password) + register()/login()/updateProfile() -> see routes/auth.py, users.py"""
    __tablename__ = "users"          # NOT "user": that is a reserved word in PostgreSQL (the Week-4 schema bug)

    user_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), nullable=False, unique=True, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, server_default=db.func.now())
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, server_default=db.func.now(), onupdate=db.func.now())

    documents = db.relationship("Document", back_populates="owner", cascade="all, delete-orphan", passive_deletes=True)

    def set_password(self, pw):
        self.password_hash = generate_password_hash(pw)       # salted scrypt/pbkdf2 via werkzeug

    def check_password(self, pw):
        return check_password_hash(self.password_hash, pw)

    def to_dict(self):
        return {"user_id": self.user_id, "name": self.name, "email": self.email,
                "created_at": self.created_at.isoformat() if self.created_at else None,
                "updated_at": self.updated_at.isoformat() if self.updated_at else None}


class RevokedToken(db.Model):
    """Server-side logout: a logged-out JWT's jti is stored here and rejected afterwards."""
    __tablename__ = "revoked_tokens"
    jti = db.Column(db.String(64), primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)
    revoked_at = db.Column(db.DateTime(timezone=True), nullable=False, server_default=db.func.now())
