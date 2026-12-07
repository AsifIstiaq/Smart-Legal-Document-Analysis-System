"""Generates FICTIONAL Bangladesh employment documents for demos and tests (no real employer, person or personal data).
Employer names end in "Example Ltd"; the employee name is invented. These are NOT templates to rely on legally.
    python generate_employment_samples.py      (needs python-docx and reportlab from requirements-dev.txt)"""
from pathlib import Path

from reportlab import rl_config

from generate_samples import write_docx, write_pdf

# Fixed PDF timestamps and ID, so the file records nothing about the machine (time zone, build time) that made it.
rl_config.invariant = 1

OUT = Path(__file__).parent
BANNER = "[FICTIONAL SAMPLE - generated for software testing; not a real document]"

APPOINTMENT_V1 = [
    (None, BANNER),
    (None, "Ref: MEL/HR/2026/0147"),
    (None, "Date: 12 January 2026"),
    (None, "Subject: Letter of Appointment"),
    (None, "Dear Ms. Nusrat Example,"),
    (None, "We are pleased to appoint you as Assistant Manager, Accounts in the Finance Department of Meghna Example Ltd with effect from 1 February 2026. Your place of posting will be the head office in Dhaka."),
    ("1. Remuneration", None),
    (None, "Your gross monthly salary will be BDT 65,000, consisting of basic salary BDT 39,000, house rent allowance BDT 19,500 and medical allowance BDT 6,500. Salary will be paid by bank transfer on or before the seventh working day of the following month."),
    (None, "You will receive two festival bonuses each year, each equal to one month's basic salary."),
    ("2. Working Hours", None),
    (None, "Office hours are 9:00 am to 6:00 pm, Sunday to Thursday, with a one-hour break. You shall ordinarily work eight (8) hours a day."),
    ("3. Leave", None),
    (None, "You will be entitled to 10 days of casual leave and 14 days of sick leave with full pay in each calendar year, in addition to festival holidays declared by the Company."),
    ("4. Probation", None),
    (None, "You will be on probation for a period of six (6) months from the date of joining. Your performance will be reviewed by the Head of Finance before the end of the probation period."),
    ("5. Notice and Termination", None),
    (None, "During probation, either party may end the employment by giving 30 days' written notice. After confirmation, if you wish to resign, you must give 30 days' prior written notice or pay basic salary in lieu of notice."),
    (None, "The Company may terminate your employment for misconduct after holding an inquiry and giving you an opportunity to explain."),
    ("6. Duties", None),
    (None, "You will report to the Head of Finance and will be responsible for monthly closing, VAT returns and supervision of the accounts team."),
    ("7. Confidentiality", None),
    (None, "You shall not disclose any confidential information of the Company, including salary data and supplier prices, during or after your employment."),
    (None, "Please sign the duplicate copy of this letter as a token of your acceptance."),
    (None, "Yours sincerely,"),
    (None, "Authorised Signatory, Human Resources"),
]


def appointment_v2():
    out = []
    for h, p in APPOINTMENT_V1:
        if p:
            p = p.replace("BDT 65,000", "BDT 72,000").replace("basic salary BDT 39,000", "basic salary BDT 43,200")
            p = p.replace("a period of six (6) months", "a period of nine (9) months")
            p = p.replace("you must give 30 days' prior written notice", "you must give 60 days' prior written notice")
            if p.startswith("You will receive two festival bonuses"):
                continue                                       # removed clause
            if p.startswith("You shall not disclose"):
                out.append((None, p))
                out.append((None, "All software, reports and designs you create in the course of employment shall remain the property of the Company."))
                continue
        out.append((h, p))
    return out


AGREEMENT = [
    ("EMPLOYMENT AGREEMENT", None),
    (None, BANNER),
    (None, "This Employment Agreement is made on 3 March 2026 between Surma Example Garments Ltd (the \"Employer\") and the employee named in Schedule 1 (the \"Employee\")."),
    ("1. Appointment", None),
    (None, "The Employer employs the Employee as Quality Control Inspector on a permanent basis at its factory in Gazipur."),
    ("2. Wages and Benefits", None),
    (None, "The Employee shall receive a monthly wage of Tk. 18,500 and an attendance bonus of Tk. 700 for every month without unauthorised absence. Overtime work shall be paid at twice the hourly rate of basic wage."),
    ("3. Hours of Work", None),
    (None, "Factory working hours are from 8:00 am to 5:00 pm with a rest interval of one hour. The Employee shall not work more than 48 hours in a week except as overtime approved by the Factory Manager."),
    ("4. Leave and Holidays", None),
    (None, "Friday is the weekly holiday. The Employee is entitled to casual leave, sick leave, annual leave and festival holidays in accordance with the Company leave policy and applicable law. Female employees are entitled to maternity leave with benefit."),
    ("5. Probation", None),
    (None, "The Employee shall serve a probation period of three (3) months."),
    ("6. Termination and Notice", None),
    (None, "The Employer shall give 120 days' notice in writing before terminating the services of the Employee other than for misconduct. The Employee may resign by giving 60 days' notice in writing."),
    (None, "Habitual negligence or wilful damage to company property shall be grounds for dismissal after a proper inquiry."),
    ("7. Duties", None),
    (None, "The Employee shall inspect garments at each production stage, record defects and follow all health and safety rules of the factory."),
    ("8. General", None),
    (None, "This Agreement shall be governed by the laws of Bangladesh."),
    (None, "Signed by: ________ for and on behalf of the Employer"),
]

RESIGNATION = [
    (None, BANNER),
    (None, "Date: 20 April 2026"),
    (None, "To, The Head of Human Resources, Padma Example Ltd"),
    (None, "Subject: Resignation from the post of Sales Representative"),
    (None, "Dear Sir,"),
    (None, "Please accept this letter as my formal resignation from the post of Sales Representative. As required by my appointment letter, I hereby give 60 days' notice, and my last working day will be 19 June 2026."),
    (None, "I will complete the handover of my customer accounts and company assets to my supervisor before my last working day."),
    (None, "I request that my final settlement, including unpaid salary and encashment of earned leave, be paid in full."),
    (None, "Yours faithfully,"),
]

if __name__ == "__main__":
    write_docx(OUT / "bd_appointment_letter_v1.docx", APPOINTMENT_V1)
    write_docx(OUT / "bd_appointment_letter_v2.docx", appointment_v2())
    write_pdf(OUT / "bd_employment_agreement.pdf", AGREEMENT)
    write_docx(OUT / "bd_resignation_letter.docx", RESIGNATION)
    print("employment samples written to", OUT)
