"""
Build the PROJECT-AUTHORED, SYNTHETIC supplementary clause corpus for the nine Bangladesh employment labels.

PROVENANCE - read before trusting any metric
  * Every template below was written for this project. Nothing is copied from a real appointment letter,
    agreement, HR manual or statute. Employer names are fictional ("... Example Ltd").
  * source_type = "synthetic_template". These rows are NEVER reported as real-world data.
  * The template author had read the 8 supplied synthetic documents (SYN001-SYN008) before writing these
    templates, so any score measured on SYN data with a model trained on this corpus is optimistic.
  * Labels follow machine_learning/datasets/bd_employment/supplied/metadata/annotation_guidelines.md
    (tie-break rules: notice duration -> Notice Period, money -> Salary & Compensation, etc.).

LEAKAGE CONTROL
  * Each template is a "template family". All instantiations of one family share one split, and families
    whose texts are near-duplicates (word 3-shingle Jaccard >= 0.5) are merged by union-find first, so a
    near-duplicate can never sit in both train and test. The split is a deterministic SHA-1 hash of the
    merged family id (seed "bdemp-tpl-v1"), stratified per label (70/15/15).

Also writes abstention_sentences.csv: out-of-scope boilerplate (governing law, signatures, ...) used ONLY to
measure how often the 9-class model correctly abstains below its confidence threshold. It is not a class.

Run (from the repository root):  python machine_learning/datasets/bd_employment/build_template_corpus.py
"""
import csv
import hashlib
import random
import re
from collections import Counter, defaultdict
from pathlib import Path

OUT = Path(__file__).resolve().parent
SEED = "bdemp-tpl-v1"
PER_TEMPLATE = 8

SLOTS = {
    "co": ["the Company", "the Employer", "the Management", "Padma Example Ltd", "Karnaphuli Example Garments Ltd",
           "Jamuna Example Foods Ltd", "the Organisation"],
    "emp": ["the Employee", "the employee", "the Appointee", "the Staff Member"],
    "desig": ["Executive, Operations", "Senior Officer, Accounts", "Assistant Manager, Human Resources", "Software Engineer",
              "Sales Representative", "Merchandiser", "Junior Officer, Administration", "Quality Control Inspector",
              "Store Keeper", "Customer Service Officer"],
    "dept": ["Operations", "Accounts", "Human Resources", "Sales", "Merchandising", "Administration", "Supply Chain", "IT"],
    "city": ["Dhaka", "Chattogram", "Gazipur", "Narayanganj", "Khulna", "Sylhet", "Rajshahi", "Savar"],
    "amt": ["BDT 35,000", "Tk. 42,500", "Taka 60,000", "BDT 18,000", "Tk 25,000", "BDT 1,20,000", "Taka 28,750", "৳ 50,000"],
    "pct": ["10%", "5%", "8.33%", "50%", "60%", "40%"],
    "months": ["three (3) months", "six (6) months", "3 months", "6 months", "two months", "four months", "one year", "twelve months"],
    "ndays": ["30 days", "one month", "sixty (60) days", "60 days", "two months", "90 days", "120 days", "fourteen days", "45 days"],
    "ldays": ["10 days", "14 days", "fourteen (14) days", "twenty days", "eleven days", "18 days", "16 days"],
    "time": ["9:00 a.m. to 5:00 p.m.", "8:30 am to 5:30 pm", "9.00 am to 6.00 pm", "10:00 AM to 7:00 PM", "8 am to 5 pm"],
    "wdays": ["Sunday to Thursday", "Saturday to Thursday", "Sunday through Thursday", "six days a week"],
    "hrs": ["eight (8) hours", "8 hours", "forty-eight (48) hours", "48 hours", "nine hours"],
    "mgr": ["the Head of Department", "the Line Manager", "the General Manager", "the Operations Manager", "the Chief Financial Officer",
            "the Factory Manager", "your supervisor"],
    "date": ["1 January 2026", "15 March 2026", "the date of joining", "1st July 2025", "10 February 2026"],
    "holiday": ["Eid-ul-Fitr", "Eid-ul-Azha", "Pohela Boishakh", "Durga Puja", "International Mother Language Day", "Victory Day"],
}

T = {
    "Employment Terms": [
        "We are pleased to appoint you as {desig} in the {dept} Department of {co} with effect from {date}.",
        "{emp} is employed on a permanent basis as {desig} and shall be posted at the {city} office.",
        "This appointment is on a fixed-term contract for a period of {months}, commencing on {date}.",
        "Your place of posting will be {city}; however, {co} may transfer you to any of its offices or factories in Bangladesh.",
        "Upon satisfactory completion of probation you will be confirmed as a permanent employee by a written confirmation letter.",
        "{emp} shall join duty on or before {date}, failing which this offer of appointment shall stand withdrawn.",
        "Your employment category is that of a monthly-rated permanent officer under the {dept} Department.",
        "This letter, together with the company service rules, constitutes the terms and conditions of your employment.",
        "The position offered is a full-time role and you shall not take up any other employment while in the service of {co}.",
        "Your appointment is subject to verification of your academic certificates, national identity card and references.",
        "{co} offers you employment as {desig} on the terms and conditions set out in this letter.",
        "This is a contractual appointment for the project period only and does not confer any right to permanent employment.",
        "You will be treated as a seasonal worker for the duration of the production season beginning {date}.",
        "Your date of joining shall be treated as the start of your continuous service with {co}.",
        "The employment shall be governed by the service rules of {co} as amended from time to time and applicable law.",
        "Your designation, grade and department may be revised by {co} upon promotion or reorganisation.",
        "You are being engaged as an apprentice in the {dept} section for a training period of {months}.",
        "The offer is conditional upon a satisfactory pre-employment medical examination by the company doctor.",
        "Your employee identification number and service book will be issued by Human Resources on joining.",
        "{emp} accepts the appointment as {desig} and agrees to abide by the terms stated herein.",
        "Your contract will be renewed at the end of the fixed term only if both parties agree in writing.",
    ],
    "Salary & Compensation": [
        "Your gross monthly salary will be {amt}, comprising basic pay, house rent allowance, medical allowance and conveyance.",
        "{emp} shall receive a consolidated monthly remuneration of {amt}, payable by bank transfer.",
        "Salary shall be paid on or before the seventh working day of the following month.",
        "You will be entitled to two festival bonuses each year, each equal to {pct} of your basic salary.",
        "{co} will contribute {pct} of basic salary to the recognised provident fund, matched by an equal employee contribution.",
        "Overtime work shall be paid at twice the hourly rate of basic wage and dearness allowance.",
        "Income tax at source will be deducted from your salary in accordance with prevailing tax law.",
        "A gratuity equal to one month's basic salary for each completed year of service shall be paid on separation.",
        "Your basic salary is {amt} per month and house rent allowance is {pct} of the basic salary.",
        "An annual increment, if any, will be decided on the basis of your performance appraisal.",
        "You will receive a mobile phone allowance and a lunch subsidy as per company policy.",
        "On separation, all outstanding dues, including unpaid wages and leave encashment, shall be settled within thirty working days.",
        "The Employee shall be eligible for a performance incentive of up to {pct} of annual gross pay.",
        "Attendance bonus of {amt} will be paid for every month without unauthorised absence.",
        "The salary structure is: basic {amt}, house rent {pct} of basic, medical allowance Tk 1,500 and transport Tk 2,000.",
        "Deductions from wages shall be made only for the reasons and in the manner permitted by law.",
        "Unused earned leave may be encashed at the rate of basic salary on separation from service.",
        "Sales commission will be paid quarterly at {pct} of net collections achieved above target.",
        "Your remuneration package will be reviewed annually by the Management.",
        "A one-time joining allowance of {amt} will be paid with the first month's salary.",
        "The employer shall pay the minimum wage notified for the industry or the agreed wage, whichever is higher.",
    ],
    "Working Hours": [
        "Normal office hours are {time}, {wdays}, including a one-hour break for lunch and prayer.",
        "{emp} shall ordinarily work {hrs} a day and not more than forty-eight hours in a week.",
        "You may be required to work in rotating shifts, including night shifts, as scheduled by {mgr}.",
        "Overtime may be performed only with the prior written approval of {mgr}.",
        "Attendance must be recorded through the biometric attendance system at entry and exit.",
        "Late attendance on three occasions in a month will be treated as one day of absence as per the attendance policy.",
        "The weekly working schedule is {wdays}, with Friday as the weekly day off.",
        "Factory working hours are from {time} with a rest interval of one hour after five hours of work.",
        "During the month of Ramadan, office hours will be reduced as notified by Human Resources.",
        "The Company may change working hours or shift timings with prior notice to employees.",
        "{emp} shall not leave the workplace during working hours without permission of {mgr}.",
        "Employees working on the night shift shall have a break of at least thirty minutes in the middle of the shift.",
        "Field staff must report their daily working time through the mobile attendance application.",
        "Hours of work for sales staff may vary according to market visits but shall be planned by {mgr}.",
        "You are expected to be at your workstation by the scheduled start time of each shift.",
        "Work on a weekly holiday will be assigned only in exceptional cases and must be approved in advance.",
        "A flexible start time between 8:00 am and 10:00 am is permitted provided core hours are maintained.",
        "Total working hours including overtime shall not exceed the limit allowed under the applicable law.",
        "The roster of shifts will be published by {mgr} at least one week in advance.",
        "Your daily working hours will be {hrs}, Saturday to Thursday.",
    ],
    "Leave & Holidays": [
        "You will be entitled to {ldays} of casual leave with full pay in each calendar year.",
        "{emp} is entitled to {ldays} of sick leave with full wages on production of a medical certificate.",
        "Annual earned leave shall accrue at the rate of one day for every eighteen days of work.",
        "Female employees are entitled to maternity leave with benefit in accordance with applicable law.",
        "You shall enjoy {ldays} of paid festival holidays each year, including {holiday}.",
        "Friday shall be the weekly holiday, and work on that day shall be compensated by a substitute holiday.",
        "Leave must be applied for in advance through the leave management system and approved by {mgr}.",
        "Unavailed casual leave shall lapse at the end of the year and cannot be carried forward.",
        "Earned leave may be accumulated up to a maximum of sixty days.",
        "Government-declared public holidays will be observed as holidays for all staff.",
        "Leave without pay may be granted at the discretion of the Management for genuine personal reasons.",
        "Absence for more than ten consecutive days without approved leave will be treated as unauthorised absence.",
        "Paternity leave of five working days may be granted on the birth of a child.",
        "During the probation period you will be entitled to casual and sick leave only.",
        "The holiday calendar for the year, including {holiday}, will be circulated by Human Resources.",
        "Employees may take compensatory leave for days worked on a public holiday within one month.",
        "Sick leave exceeding two days must be supported by a certificate from a registered medical practitioner.",
        "Hajj leave may be granted once during the entire service period.",
        "Annual leave may be taken in not more than three instalments in a year.",
        "You are entitled to {ldays} of festival leave with full pay on the occasion of {holiday} and other religious festivals.",
    ],
    "Probation": [
        "You will be on probation for a period of {months} from the date of joining.",
        "The probationary period may be extended by a further three months if your performance is not found satisfactory.",
        "Your performance will be reviewed by {mgr} before the end of the probation period.",
        "During probation, {emp} will be assessed on attendance, conduct and job knowledge.",
        "Probation shall be completed only after a satisfactory written evaluation by the department head.",
        "{emp} shall serve a probation of {months}, during which the suitability for the role will be evaluated.",
        "If you remain in service after the probation period without written confirmation, you shall be deemed confirmed as per applicable law.",
        "A mid-probation review will be held after half of the trial period to discuss progress.",
        "Any period of unauthorised absence during probation will not count towards the probation period.",
        "The probation period for skilled workers may be extended once by up to three months for assessment.",
        "You are appointed on probation, and your confirmation will depend on the outcome of the probation review.",
        "The trial period for this position is {months}, subject to review by Human Resources.",
        "Probationers will receive monthly feedback on their performance from {mgr}.",
        "The probation assessment form must be completed and signed by the reporting manager.",
        "Your probation period will commence on {date} and end after {months}.",
        "An employee on probation shall be eligible for confirmation only after completion of mandatory induction training.",
        "If your work during the trial period is unsatisfactory, the probation may be extended once.",
        "The probationary appointment is subject to the probation and confirmation policy of {co}.",
        "Probation for clerical positions is six months and for other positions three months, as per company policy.",
    ],
    "Termination": [
        "{co} may terminate your employment for gross misconduct after holding a proper inquiry and giving you an opportunity to be heard.",
        "Your services may be terminated if you are found guilty of theft, fraud or dishonesty in connection with the business.",
        "Employment may be terminated on medical grounds if {emp} is found permanently unfit for duty by a registered physician.",
        "In the event of retrenchment, affected workers will be selected on the basis of last come, first go.",
        "Absence from duty for more than ten consecutive days without leave may result in discharge from service.",
        "The Employer may dismiss an employee who is convicted of a criminal offence involving moral turpitude.",
        "Before any dismissal, a show-cause notice will be issued and the employee's written explanation will be considered.",
        "Upon termination, {emp} shall return all company property, identity cards and documents.",
        "This letter serves to inform you that your employment with {co} is terminated with effect from {date}.",
        "Termination on grounds of redundancy shall be carried out in accordance with applicable labour law.",
        "Habitual negligence, insubordination or wilful damage to company property shall be grounds for dismissal.",
        "The fixed-term contract shall end automatically on its expiry date unless renewed in writing.",
        "An employee who is suspended pending inquiry will receive a subsistence allowance until the inquiry is completed.",
        "Your employment will cease upon reaching the retirement age prescribed by the company rules.",
        "Any disciplinary action leading to termination shall be decided by an inquiry committee constituted by {co}.",
        "Dismissal shall be effective only after the decision of the inquiry has been communicated to the employee in writing.",
        "Following the inquiry report, the Management has decided to discharge you from service on grounds of continued ill health.",
        "Engaging in any business competing with {co} while in service shall be treated as misconduct leading to termination.",
        "Your employment shall stand terminated if any information furnished at the time of appointment is found to be false.",
        "Upon termination, a certificate of service will be issued stating the period of employment.",
    ],
    "Notice Period": [
        "Either party may terminate this employment by giving {ndays}' written notice or payment of basic salary in lieu of notice.",
        "If you wish to resign, you must give {ndays}' prior written notice to the Company.",
        "{emp} shall serve a notice period of {ndays} upon resignation, during which a proper handover must be completed.",
        "During probation, either party may end the employment by giving {ndays}' notice in writing.",
        "In lieu of notice, {co} may pay wages equivalent to the notice period.",
        "A permanent employee who resigns without serving the required notice shall forfeit wages for the unserved notice period.",
        "The Employer shall give {ndays}' notice in writing before terminating the services of a permanent employee other than for misconduct.",
        "Your resignation will be accepted only after the completion of the {ndays} notice period.",
        "The notice period may be waived or reduced by mutual agreement between {emp} and {co}.",
        "Notice of resignation must be submitted in writing to {mgr} and to Human Resources.",
        "I hereby give {ndays}' notice of my resignation from the post of {desig}, and my last working day will be at the end of the notice period.",
        "Please accept this letter as my formal resignation, effective after the required notice of {ndays}.",
        "Accrued leave cannot be adjusted against the notice period without the approval of the Management.",
        "Fixed-term employees must give at least {ndays}' notice if they wish to leave before the end of the term.",
        "The notice period for managerial staff is {ndays} and for other staff one month.",
        "Pay in lieu of notice shall be calculated on the basis of the last drawn basic salary.",
        "Notice of termination given by the Employer shall be served personally or sent to the employee's last known address.",
        "The Company reserves the right to relieve you before the expiry of your notice period on payment for the remaining days.",
        "Should you decide to leave the Company, you are required to provide {ndays} of notice.",
        "After confirmation, the notice period for either side will be {ndays}.",
    ],
    "Responsibilities": [
        "You will report to {mgr} and perform such duties as may be assigned to you from time to time.",
        "{emp} shall be responsible for preparing monthly management reports for the {dept} Department.",
        "Your key responsibilities include supervising production lines, maintaining quality standards and training new workers.",
        "{emp} shall comply with all lawful instructions of the Management and observe the company code of conduct.",
        "You are required to maintain accurate records of inventory and report any discrepancy to {mgr}.",
        "The Employee shall devote full working time and attention to the business of {co}.",
        "You shall follow all health and safety rules and wear the protective equipment provided.",
        "Before leaving the company, you must complete the handover of files, assets and pending work to the nominated colleague.",
        "The job description attached to this letter sets out your principal duties and performance targets.",
        "You will be responsible for achieving the monthly sales target set by {mgr}.",
        "{emp} must act honestly and in the best interests of {co} at all times.",
        "You shall take care of company assets entrusted to you and use them only for official purposes.",
        "As {desig}, you will coordinate with buyers, suppliers and internal departments to ensure timely shipment.",
        "You shall not accept gifts, commissions or favours from suppliers or customers of {co}.",
        "The Employee shall abide by the anti-harassment policy and treat colleagues with respect.",
        "You may be assigned additional responsibilities in other departments in the interest of the business.",
        "Your duties include processing payroll, maintaining personnel files and assisting in recruitment.",
        "{emp} shall ensure compliance with internal control procedures and audit requirements.",
        "You will supervise a team of operators and allocate daily work according to production plans.",
        "You are expected to attend training programmes nominated by {mgr} and apply the skills learned.",
    ],
    "Confidentiality": [
        "You shall not disclose any confidential information of {co} to any third party during or after your employment.",
        "All trade secrets, pricing data, buyer lists and designs are proprietary information of {co}.",
        "{emp} shall keep strictly confidential all information relating to salaries, customers and business plans.",
        "The obligation of confidentiality shall survive the termination of employment for a period of two years.",
        "You must not copy, remove or transmit company documents or data to personal email or storage devices.",
        "Information about customers and their accounts must be used only for the purpose of performing your duties.",
        "On leaving service, you shall return or destroy all confidential documents and electronic records in your possession.",
        "Unauthorised disclosure of confidential information shall be treated as serious misconduct.",
        "{emp} agrees to sign the non-disclosure agreement annexed to this letter.",
        "All intellectual property, software and designs created by you in the course of employment shall belong to {co}.",
        "You shall not make any statement to the press or on social media about the business of {co} without written authorisation.",
        "Passwords and access credentials issued to you are confidential and must not be shared with anyone.",
        "Personal data of employees and customers shall be handled in accordance with the data protection policy of {co}.",
        "You shall not use confidential information of {co} for your own benefit or the benefit of a competitor.",
        "Salary information is confidential and must not be discussed with other employees.",
        "Even after the employment ends, you must not reveal any business secret learned during your service.",
        "Any breach of this confidentiality undertaking may lead to legal action for damages.",
        "Technical drawings, formulas and production processes of {co} must be kept secret.",
        "Confidential documents must be kept in locked storage and must not be left unattended.",
        "The Employee acknowledges that client lists and pricing strategies are secret business information.",
    ],
}

# Out-of-scope boilerplate (NOT a class). Used only to test abstention below the confidence threshold.
ABSTAIN = [
    "This agreement shall be governed by and construed in accordance with the laws of Bangladesh.",
    "This letter constitutes the entire agreement between the parties and supersedes all prior discussions.",
    "Please sign the duplicate copy of this letter as a token of your acceptance and return it to us.",
    "We welcome you to the {co} family and wish you a long and rewarding career.",
    "Any dispute arising out of this agreement shall be subject to the jurisdiction of the courts in {city}.",
    "If any provision of this agreement is held invalid, the remaining provisions shall continue in full force.",
    "This agreement may be executed in two counterparts, each of which shall be deemed an original.",
    "All notices under this agreement shall be delivered to the addresses stated above.",
    "Headings in this agreement are for convenience only and do not affect its interpretation.",
    "We look forward to a mutually beneficial association.",
    "In this agreement, words importing the singular include the plural and vice versa.",
    "Thank you for your interest in joining our organisation.",
    "Kindly bring the original copies of your documents on the first day.",
    "No amendment to this agreement shall be valid unless made in writing and signed by both parties.",
    "Congratulations once again on your selection.",
    "This document has been prepared in English and Bangla; in case of conflict the Bangla version prevails.",
]

NUMWORD = re.compile(r"\{(\w+)\}")


def fill(template, rng):
    return NUMWORD.sub(lambda m: rng.choice(SLOTS[m.group(1)]), template)


def tidy(s):
    s = s[0].upper() + s[1:]
    return re.sub(r"\s+", " ", s).strip()


def shingles(t, k=3):
    w = re.sub(r"[^a-z0-9 ]", " ", t.lower()).split()
    return {" ".join(w[i:i + k]) for i in range(max(len(w) - k + 1, 1))}


def jaccard(a, b):
    return len(a & b) / len(a | b) if a and b else 0.0


def merge_near_duplicate_families(fams, thr=0.5):
    """Union-find over template families (compared on the raw template text with slots removed)."""
    ids = list(fams); parent = {i: i for i in ids}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    sh = {i: shingles(NUMWORD.sub(" ", fams[i])) for i in ids}
    merged = []
    for a in range(len(ids)):
        for b in range(a + 1, len(ids)):
            j = jaccard(sh[ids[a]], sh[ids[b]])
            if j >= thr:
                parent[find(ids[a])] = find(ids[b]); merged.append((ids[a], ids[b], round(j, 3)))
    return {i: find(i) for i in ids}, merged


def split_groups(groups_by_label, ratios=(0.70, 0.15, 0.15)):
    """ratios = (train, validation, test)."""
    """Deterministic, per-label stratified assignment of whole merged groups."""
    out = {}
    for label, gs in groups_by_label.items():
        gs = sorted(set(gs), key=lambda g: hashlib.sha1((SEED + g).encode()).hexdigest())
        n = len(gs); n_test = max(1, round(n * ratios[2])); n_val = max(1, round(n * ratios[1]))
        if not ratios[0]:
            n_val = n - n_test
        for i, g in enumerate(gs):
            out[g] = "test" if i < n_test else "validation" if i < n_test + n_val else "train"
    return out


def build_rows(templates_by_label, prefix, ratios=(0.70, 0.15, 0.15)):
    fams, fam_label = {}, {}
    for label, temps in templates_by_label.items():
        for k, t in enumerate(temps, 1):
            fid = "%s-%s-%02d" % (prefix, re.sub(r"[^A-Z]", "", label.upper())[:4], k)
            fams[fid], fam_label[fid] = t, label
    group, merged = merge_near_duplicate_families(fams)
    by_label = defaultdict(list)
    for fid, g in group.items():
        by_label[fam_label[fid]].append(g)
    gsplit = split_groups(by_label, ratios)
    rows = []
    for fid, t in fams.items():
        rng = random.Random(SEED + fid)
        seen = set()
        for _ in range(PER_TEMPLATE * 4):
            s = tidy(fill(t, rng))
            if s.lower() not in {x.lower() for x in seen}:
                seen.add(s)
            if len(seen) >= PER_TEMPLATE or "{" not in t:
                break
        for n, s in enumerate(sorted(seen), 1):
            rows.append({"clause_id": "%s-I%02d" % (fid, n), "template_family": fid, "split_group": group[fid],
                         "clause_label": fam_label[fid], "clause_text": s, "source_type": "synthetic_template",
                         "source_name": "Project-authored template (fictional employers)", "jurisdiction": "Bangladesh (fictional)",
                         "language": "en", "licence_status": "written for this project; free to reuse",
                         "split": gsplit[group[fid]]})
    return rows, merged


def main():
    rows, merged = build_rows(T, "TPL")
    fields = list(rows[0].keys())
    with open(OUT / "template_clauses.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fields); w.writeheader(); w.writerows(rows)
    arows, _ = build_rows({"ABSTAIN": ABSTAIN}, "ABS", ratios=(0, 0.5, 0.5))   # validation = threshold tuning
    for r in arows:
        r["clause_label"] = ""     # deliberately unlabelled: out of scope for the nine classes
    with open(OUT / "abstention_sentences.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fields); w.writeheader(); w.writerows(arows)
    c = Counter((r["clause_label"], r["split"]) for r in rows)
    print("template families:", len({r['template_family'] for r in rows}), "rows:", len(rows), "near-duplicate merges:", merged)
    for lab in T:
        print("  %-22s train %3d  val %3d  test %3d" % (lab, c[(lab, "train")], c[(lab, "validation")], c[(lab, "test")]))
    print("abstention rows:", len(arows), Counter(r["split"] for r in arows))


if __name__ == "__main__":
    main()
