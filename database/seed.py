"""
OPTIONAL demo data: creates demo@example.com / Demo12345 and uploads + analyses the fictional sample contracts.
    cd backend && python ../database/seed.py
"""
import sys
from io import BytesIO
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from werkzeug.datastructures import FileStorage  # noqa: E402

from app import create_app  # noqa: E402
from app.extensions import db  # noqa: E402
from app.models import User  # noqa: E402
from app.services import analysis_service, document_service  # noqa: E402

app = create_app()
with app.app_context():
    u = User.query.filter_by(email="demo@example.com").first()
    if not u:
        u = User(name="Demo User", email="demo@example.com"); u.set_password("Demo12345")
        db.session.add(u); db.session.commit(); print("created demo@example.com / Demo12345")
    for fn in ["bd_appointment_letter_v1.docx", "bd_appointment_letter_v2.docx", "bd_employment_agreement.pdf", "bd_resignation_letter.docx",
               "lease_agreement_v1.docx", "lease_agreement_v2.docx", "service_agreement.pdf", "nda_agreement.docx"]:
        p = ROOT / "sample_documents" / fn
        if not p.exists():
            print("missing", p); continue
        if any(d.original_filename == fn for d in u.documents):
            print("already seeded:", fn); continue
        doc = document_service.store_and_process(u, FileStorage(stream=BytesIO(p.read_bytes()), filename=fn))
        if doc.processing_status == "processed":
            analysis_service.analyze_document(doc)
        print("seeded", fn, "->", doc.processing_status)
