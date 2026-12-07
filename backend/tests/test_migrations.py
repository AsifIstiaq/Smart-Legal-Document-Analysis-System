"""The nine-label / legal migration must preserve existing data. Runs on a SEPARATE, temporary database on the test server:
create DB -> upgrade to the original schema -> insert legacy (5-class) rows -> upgrade head -> check rows kept and tagged legacy
-> downgrade -> upgrade again. The test database used by the other tests is not touched."""
import uuid

import pytest
from flask_migrate import downgrade, upgrade
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from app import create_app
from app.config import BASE_DIR, TestConfig
from app.domain import LEGACY_LABEL_SCHEME
from app.extensions import db

MIG = str(BASE_DIR / "migrations")


@pytest.fixture()
def scratch_db():
    base = make_url(TestConfig.SQLALCHEMY_DATABASE_URI)
    name = "sld_migtest_%s" % uuid.uuid4().hex[:8]
    admin = create_engine(base, isolation_level="AUTOCOMMIT")
    with admin.connect() as c:
        c.execute(text('create database "%s"' % name))

    class Cfg(TestConfig):
        SQLALCHEMY_DATABASE_URI = base.set(database=name).render_as_string(hide_password=False)
    app = create_app(Cfg)
    yield app
    with app.app_context():
        db.session.remove(); db.engine.dispose()
    with admin.connect() as c:
        c.execute(text('drop database if exists "%s" with (force)' % name))
    admin.dispose()


def _q(sql, **kw):
    return db.session.execute(text(sql), kw)


def test_upgrade_preserves_and_tags_legacy_rows_then_downgrade_upgrade(scratch_db):
    with scratch_db.app_context():
        upgrade(directory=MIG, revision="c9abe4039c19")
        uid = _q("insert into users(name, email, password_hash) values ('Old', 'old@example.com', 'x') returning user_id").scalar()
        did = _q("insert into documents(user_id, title, file_path, file_type, original_filename, file_size, processing_status) "
                 "values (:u, 'Old lease', '1/a.docx', 'docx', 'a.docx', 10, 'analyzed') returning document_id", u=uid).scalar()
        _q("insert into document_texts(document_id, raw_text, cleaned_text) values (:d, 'Rent is due monthly.', 'Rent is due monthly.')", d=did)
        for t in ("Payment", "Termination", "Other"):
            _q("insert into clauses(document_id, clause_type, content) values (:d, :t, 'legacy text')", d=did, t=t)
        rid = _q("insert into analysis_results(document_id, result_type, summary) values (:d, 'analysis', 'old summary') returning result_id", d=did).scalar()
        db.session.commit()

        upgrade(directory=MIG)                                                      # -> head
        rows = _q("select clause_type, label_scheme, model_version from clauses order by clause_id").all()
        assert [(r[0], r[1]) for r in rows] == [("Payment", LEGACY_LABEL_SCHEME), ("Termination", LEGACY_LABEL_SCHEME), ("Other", LEGACY_LABEL_SCHEME)]
        assert _q("select summary from analysis_results where result_id=:r", r=rid).scalar() == "old summary"
        assert _q("select title, document_category from documents where document_id=:d", d=did).one() == ("Old lease", None)
        assert _q("select count(*) from legal_references").scalar() == 0 and _q("select count(*) from compliance_findings").scalar() == 0
        # new rows default to the nine-label scheme, and the check constraint rejects old labels for it
        _q("insert into clauses(document_id, clause_type, content, label_scheme) values (:d, 'Probation', 'x', 'bd-employment-9class-v1')", d=did)
        db.session.commit()
        with pytest.raises(Exception):
            _q("insert into clauses(document_id, clause_type, content, label_scheme) values (:d, 'Payment', 'x', 'bd-employment-9class-v1')", d=did)
            db.session.commit()
        db.session.rollback()
        db.session.commit()

        downgrade(directory=MIG, revision="c9abe4039c19")
        assert _q("select count(*) from clauses").scalar() == 4                     # data survives the downgrade too
        assert _q("select to_regclass('legal_references')").scalar() is None
        db.session.commit()                       # release this session's locks before ALTER TABLE runs on another connection
        upgrade(directory=MIG)
        assert _q("select version_num from alembic_version").scalar() == "a7d4e2b91c10"
        assert _q("select count(*) from clauses where label_scheme=:s", s=LEGACY_LABEL_SCHEME).scalar() == 4
        db.session.commit()
