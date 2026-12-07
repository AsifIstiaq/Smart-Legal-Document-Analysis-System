"""Generates FICTIONAL sample contracts (no real parties, no private data) used for demos and tests.
    python generate_samples.py"""
from pathlib import Path
from docx import Document
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer

OUT = Path(__file__).parent

LEASE_V1 = [
 ("RESIDENTIAL LEASE AGREEMENT", None),
 (None, 'This Residential Lease Agreement is made on January 10, 2025 between Riverside Properties Ltd. (the "Landlord") and Rahim Chowdhury (the "Tenant"). The Landlord agrees to lease the apartment located at 14 Garden Road, Khulna to the Tenant on the terms set out below.'),
 ("1. TERM", None),
 (None, "1.1 The lease shall begin on February 1, 2025 and continue for a fixed term of twelve months."),
 ("2. RENT AND PAYMENT", None),
 (None, "2.1 The Tenant shall pay monthly rent of $1,200 to the Landlord on or before the fifth day of each calendar month."),
 (None, "2.2 Payment must be completed within 30 days of the invoice date for any additional charges such as repairs billed to the Tenant."),
 (None, "2.3 Late payments shall accrue interest at the rate of 2% per month until paid in full."),
 (None, "2.4 The Tenant shall pay a refundable security deposit of $2,400 upon signing this Agreement."),
 ("3. TENANT RESPONSIBILITIES", None),
 (None, "3.1 The Tenant shall keep the apartment clean and in good condition and shall promptly report any damage or leaks to the Landlord."),
 (None, "3.2 The Tenant shall not sublet the apartment or keep pets without the prior written consent of the Landlord."),
 (None, "3.3 The Tenant is responsible for any damage caused by the Tenant or the Tenant's guests, normal wear and tear excepted."),
 ("4. LANDLORD RESPONSIBILITIES", None),
 (None, "4.1 The Landlord shall be responsible for repairs to the roof, walls, and plumbing of the building."),
 ("5. TERMINATION", None),
 (None, "5.1 Either party may terminate this Agreement by giving 60 days written notice to the other party."),
 (None, "5.2 The Landlord may terminate this Agreement immediately if the Tenant fails to pay rent and does not cure the default within 10 days after notice."),
 (None, "5.3 On termination the Tenant shall vacate the apartment and return all keys to the Landlord."),
 ("6. CONFIDENTIALITY", None),
 (None, "6.1 The Tenant shall keep confidential any security codes, alarm passwords and building access information and shall not disclose them to any third party."),
 ("7. GENERAL", None),
 (None, "7.1 This Agreement shall be governed by the laws of Bangladesh."),
 (None, "7.2 This Agreement constitutes the entire agreement between the parties and supersedes all prior understandings."),
]

def lease_v2():
    out = []
    for h, p in LEASE_V1:
        if p:
            p = p.replace("within 30 days of the invoice date", "within 60 days of the invoice date")
            p = p.replace("monthly rent of $1,200", "monthly rent of $1,350")
            p = p.replace("giving 60 days written notice", "giving 90 days written notice")
            if p.startswith("7.2"):
                out.append((None, p))
                out.append((None, "7.3 Any dispute shall first be referred to mediation before either party commences legal proceedings."))
                continue
            if p.startswith("3.2"):
                continue  # removed clause
        out.append((h, p))
    return out

SERVICE = [
 ("SERVICE AGREEMENT", None),
 (None, 'This Service Agreement is entered into between Bluewave Software Solutions Ltd. (the "Service Provider") and Delta Trading Co. (the "Client") effective March 1, 2025.'),
 ("1. SERVICES", None),
 (None, "The Service Provider shall develop and deliver a web-based inventory system to the Client in accordance with the specification in Schedule A and shall perform the Services in a professional and workmanlike manner."),
 ("2. FEES AND PAYMENT", None),
 (None, "The Client shall pay the Service Provider a total fee of USD 24,000 in four equal instalments of USD 6,000, each due within 15 days of receipt of the corresponding invoice."),
 (None, "Any amount not paid by the due date will incur a late fee of 1.5% per month. Fees are exclusive of taxes, which the Client shall bear."),
 ("3. CLIENT OBLIGATIONS", None),
 (None, "The Client shall provide timely access to information, personnel and facilities necessary for the performance of the Services and shall review each deliverable within 7 days."),
 ("4. CONFIDENTIALITY", None),
 (None, "Each party shall keep all Confidential Information of the other party strictly confidential and shall not disclose it to any third party without prior written consent. This obligation survives for 3 years after termination of this Agreement."),
 ("5. TERMINATION", None),
 (None, "Either party may terminate this Agreement upon 30 days written notice. The Client shall pay for all work completed up to the date of termination."),
 (None, "Either party may terminate immediately if the other party becomes insolvent or commits a material breach that remains uncured after 14 days."),
 ("6. GENERAL", None),
 (None, "This Agreement is governed by the laws of Singapore. Notices shall be in writing and delivered by email or registered mail."),
]

NDA = [
 ("MUTUAL NON-DISCLOSURE AGREEMENT", None),
 (None, 'This Mutual Non-Disclosure Agreement is made between Orion Analytics Inc. (the "Disclosing Party") and Nova Research Ltd. (the "Receiving Party") dated June 5, 2025.'),
 ("1. CONFIDENTIAL INFORMATION", None),
 (None, "The Receiving Party shall use the Confidential Information solely for the purpose of evaluating a potential business relationship and shall not disclose it to any third party."),
 (None, "Confidential Information does not include information that is publicly available through no fault of the Receiving Party."),
 ("2. DURATION", None),
 (None, "The obligations of confidentiality shall survive for a period of 5 years from the date of disclosure."),
 ("3. RETURN OF MATERIALS", None),
 (None, "Upon written request, the Receiving Party shall promptly return or destroy all documents containing Confidential Information."),
 ("4. TERMINATION", None),
 (None, "Either party may terminate this Agreement with 30 days written notice."),
]

def write_docx(path, items):
    d = Document()
    for h, p in items:
        if h:
            d.add_heading(h, level=1 if not h[0].isdigit() else 2)
        if p:
            d.add_paragraph(p)
    d.save(path)

def write_pdf(path, items, **kw):
    ss = getSampleStyleSheet(); story = []
    for h, p in items:
        if h: story += [Paragraph("<b>%s</b>" % h, ss["Heading2"])]
        if p: story += [Paragraph(p, ss["BodyText"]), Spacer(1, 6)]
    SimpleDocTemplate(str(path), pagesize=A4, **kw).build(story)

if __name__ == "__main__":
    write_docx(OUT / "lease_agreement_v1.docx", LEASE_V1)
    write_docx(OUT / "lease_agreement_v2.docx", lease_v2())
    write_docx(OUT / "nda_agreement.docx", NDA)
    write_pdf(OUT / "service_agreement.pdf", SERVICE)
    # ---- deliberately problematic files used by the tests
    import shutil
    from PyPDF2 import PdfReader, PdfWriter
    r = PdfReader(str(OUT / "service_agreement.pdf")); w = PdfWriter()
    for pg in r.pages: w.add_page(pg)
    w.encrypt("secret"); w.write(open(OUT / "edge_encrypted.pdf", "wb"))
    # image-only PDF (a page with a drawn rectangle, no text layer) -> behaves like a scan
    from reportlab.pdfgen import canvas
    c = canvas.Canvas(str(OUT / "edge_scanned_no_text.pdf")); c.rect(50, 50, 400, 600, fill=1); c.save()
    (OUT / "edge_corrupt.pdf").write_bytes(b"%PDF-1.4\n1 0 obj\n<< /Broken true\n")
    Document().save(OUT / "edge_empty.docx")
    (OUT / "edge_fake.pdf").write_text("this is plain text pretending to be a pdf")
    print("samples written to", OUT)
