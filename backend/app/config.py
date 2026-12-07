import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy.engine import URL

BASE_DIR = Path(__file__).resolve().parent.parent          # backend/
ROOT_DIR = BASE_DIR.parent                                  # repo root
load_dotenv(BASE_DIR / ".env")


def _db_url(prefix="DB"):
    """DATABASE_URL wins; otherwise build from DB_* parts (URL.create safely escapes special characters in passwords)."""
    direct = os.getenv("DATABASE_URL" if prefix == "DB" else "TEST_DATABASE_URL")
    if direct:
        return direct
    name = os.getenv("DB_NAME", "legal_analysis_db") if prefix == "DB" else os.getenv("TEST_DB_NAME", "legal_analysis_test")
    return URL.create("postgresql+psycopg2", username=os.getenv("DB_USER", "postgres"), password=os.getenv("DB_PASSWORD", ""),
                      host=os.getenv("DB_HOST", "localhost"), port=int(os.getenv("DB_PORT", "5432")), database=name)


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-change-me")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", os.getenv("SECRET_KEY", "dev-only-change-me-jwt"))
    JWT_EXPIRES_HOURS = int(os.getenv("JWT_EXPIRES_HOURS", "12"))
    SQLALCHEMY_DATABASE_URI = _db_url("DB")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}
    UPLOAD_FOLDER = Path(os.getenv("UPLOAD_FOLDER", BASE_DIR / "uploads")).resolve()
    MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "10"))
    MAX_CONTENT_LENGTH = (MAX_UPLOAD_MB + 1) * 1024 * 1024
    ALLOWED_EXTENSIONS = {"pdf", "docx"}
    ML_MODEL_DIR = Path(os.getenv("ML_MODEL_DIR", ROOT_DIR / "machine_learning" / "models")).resolve()
    # Unset -> use the abstention threshold chosen on the validation split during training (metrics.json).
    CLAUSE_MIN_CONFIDENCE = float(os.environ["CLAUSE_MIN_CONFIDENCE"]) if os.getenv("CLAUSE_MIN_CONFIDENCE") else None
    LEGAL_CORPUS_DIR = Path(os.getenv("LEGAL_CORPUS_DIR", ROOT_DIR / "legal_corpus")).resolve()
    MAX_ANALYSIS_UNITS = int(os.getenv("MAX_ANALYSIS_UNITS", "1500"))       # large documents: analyse the first N passages, report truncation
    MAX_TEXT_CHARS = int(os.getenv("MAX_TEXT_CHARS", "2000000"))            # extracted text beyond this is rejected (about 300k words)
    CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",") if o.strip()]
    JSON_SORT_KEYS = False


class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = _db_url("TEST")
    UPLOAD_FOLDER = Path(os.getenv("TEST_UPLOAD_FOLDER", BASE_DIR / "tests" / "_uploads")).resolve()
    JWT_EXPIRES_HOURS = 1
