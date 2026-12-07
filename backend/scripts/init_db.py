"""
Create the PostgreSQL database if it does not exist, then apply migrations.
    python -m scripts.init_db            # main database
    python -m scripts.init_db --test     # also (re)create the pytest database
"""
import argparse
import os
import sys

import psycopg2
from psycopg2 import sql

from app.config import BASE_DIR  # also loads .env


def ensure_database(name):
    conn = psycopg2.connect(dbname="postgres", user=os.getenv("DB_USER", "postgres"), password=os.getenv("DB_PASSWORD", ""),
                            host=os.getenv("DB_HOST", "localhost"), port=os.getenv("DB_PORT", "5432"))
    conn.autocommit = True
    cur = conn.cursor()
    cur.execute("select 1 from pg_database where datname=%s", (name,))
    if cur.fetchone():
        print("Database '%s' already exists." % name)
    else:
        cur.execute(sql.SQL("create database {}").format(sql.Identifier(name)))
        print("Created database '%s'." % name)
    conn.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", action="store_true", help="also create the pytest database")
    a = ap.parse_args()
    try:
        ensure_database(os.getenv("DB_NAME", "legal_analysis_db"))
        if a.test:
            ensure_database(os.getenv("TEST_DB_NAME", "legal_analysis_test"))
    except psycopg2.OperationalError as e:
        print("\nCould not connect to PostgreSQL:\n ", str(e).strip(), "\nCheck that PostgreSQL is running and DB_USER/DB_PASSWORD/DB_HOST/DB_PORT in backend/.env are correct.")
        sys.exit(1)
    from flask_migrate import upgrade
    from app import create_app
    app = create_app()
    with app.app_context():
        upgrade(directory=str(BASE_DIR / "migrations"))
    print("Migrations applied. Tables are ready.")


if __name__ == "__main__":
    main()
