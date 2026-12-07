"""
Build the clause-classification TRAINING set (clause_training.csv).

PROVENANCE (read this before trusting any metric):
  * Every sentence is AUTHORED FOR THIS PROJECT: template-expanded legal
    phrasing. It is NOT drawn from a public corpus (CUAD, LEDGAR, ...) and no
    real contract is included. Public corpora could not be downloaded in the
    build sandbox and their licences must be checked before redistribution.
  * Labels: Payment, Termination, Confidentiality, Obligation, Other.
    "Other" = boilerplate (governing law, notices, entire agreement ...) so the
    model is not forced to put every paragraph into a category.
  * Because the training data is templated, cross-validation on it is
    OPTIMISTIC. Honest numbers come from clause_holdout.csv (hand-written
    separately with different vocabulary; never used for training/selection).
  * To train on real data, pass --extra-csv (columns: text,label) to
    machine_learning/training/train.py.
Run:  python build_dataset.py
"""
import csv, random
from collections import Counter
from pathlib import Path

random.seed(42)
AMT = ["$1,500", "USD 2,500", "$12,000", "BDT 50,000", "Tk. 25,000", "£3,200", "$750", "EUR 4,800", "$9,999.50", "5,000 dollars"]
DAYS = ["7", "10", "14", "15", "30", "45", "60", "90"]
PARTY = ["the Client", "the Customer", "the Tenant", "the Buyer", "the Licensee", "the Company", "the Purchaser", "the Lessee"]
PAYEE = ["the Contractor", "the Landlord", "the Supplier", "the Service Provider", "the Seller", "the Licensor", "the Consultant", "the Lessor"]
PERIOD = ["month", "quarter", "year", "week"]
RATE = ["1.5%", "2%", "5%", "0.5%", "3%"]
YEARS = ["2", "3", "5", "7"]
PLACE = ["the State of New York", "England and Wales", "Bangladesh", "the State of California", "Singapore", "Ontario, Canada", "the Republic of India"]

PAYMENT = [
 "{party} shall pay {payee} a fee of {amt} within {days} days of receipt of each invoice.",
 "All invoices are due and payable {days} days after the invoice date.",
 "The monthly rent of {amt} shall be paid on or before the first day of each calendar month.",
 "Late payments shall accrue interest at the rate of {rate} per month until paid in full.",
 "{party} agrees to pay a non-refundable deposit of {amt} upon execution of this Agreement.",
 "The total contract price is {amt}, payable in four equal installments.",
 "Payment shall be made by bank transfer to the account designated by {payee}.",
 "The Employee shall receive a base salary of {amt} per {period}, payable monthly in arrears.",
 "{payee} shall invoice {party} on a monthly basis for the services rendered.",
 "Fees are exclusive of taxes, and {party} shall bear all applicable sales, VAT and withholding taxes.",
 "If {party} fails to remit payment when due, {payee} may suspend performance until all outstanding amounts are paid.",
 "A security deposit of {amt} shall be refunded within {days} days after the end of the term, less lawful deductions.",
 "Royalties equal to {rate} of net sales shall be paid to {payee} every quarter.",
 "{party} shall reimburse {payee} for all reasonable out-of-pocket expenses upon presentation of receipts.",
 "The purchase price shall be paid in full at closing by certified cheque or wire transfer.",
 "Milestone payments of {amt} will be released upon written acceptance of each deliverable.",
 "Any amount not paid by the due date will incur a late fee of {amt}.",
 "Compensation for the Services shall be {amt} per hour, invoiced every two weeks.",
 "Payment of all fees shall be made without set-off, counterclaim or deduction.",
 "{party} shall pay the first instalment of {amt} on signing and the balance within {days} days of delivery.",
 "The Service Fee is {amt} per {period} and is payable in advance.",
 "Rent is due in advance on the first day of each {period}; a grace period of {days} days applies before penalties.",
 "Overdue balances will bear interest of {rate} per annum from the due date until payment is received.",
 "{party} is liable to pay the commission of {rate} on every sale concluded through {payee}.",
 "Fees for additional work outside the scope shall be billed at {amt} per day and are payable within {days} days.",
]
TERMINATION = [
 "Either party may terminate this Agreement upon {days} days' prior written notice to the other party.",
 "{payee} may terminate this Agreement immediately if {party} materially breaches any provision and fails to cure within {days} days.",
 "This Agreement shall automatically expire at the end of the initial term unless renewed in writing.",
 "Upon termination, {party} shall immediately cease use of all materials and return them to {payee}.",
 "The lease shall terminate at the end of the term and {party} shall vacate the premises.",
 "Either party may cancel this contract without penalty by giving {days} days written notice.",
 "This Agreement may be terminated for convenience by either party at any time with {days} days notice.",
 "Termination of this Agreement shall not affect any rights or liabilities that accrued before the date of termination.",
 "In the event of insolvency or bankruptcy of either party, the other party may terminate this Agreement with immediate effect.",
 "The employment may be ended by either side with {days} days notice, and the Company may dismiss for cause without notice.",
 "The provisions on indemnity and governing law shall survive termination or expiration of this Agreement.",
 "If {party} commits a material breach that remains uncured after {days} days, {payee} shall be entitled to terminate this contract.",
 "On expiry or early termination, all licences granted under this Agreement shall end automatically.",
 "{party} may cancel the order by written notice, in which case {payee} shall be paid for work completed up to the cancellation date.",
 "This Agreement will remain in force until terminated in accordance with this clause.",
 "Termination for cause requires written notice describing the breach and allowing a cure period of {days} days.",
 "Either party may end the tenancy by serving not less than {days} days notice before the end of the rental period.",
 "The contract shall be deemed terminated upon the death or permanent incapacity of {party}.",
 "Following termination of this Agreement, no further fees shall accrue after the effective date of termination.",
 "{payee} reserves the right to terminate the subscription if {party} violates the acceptable use rules.",
 "The Agreement ends automatically if the default continues for {days} days unless the defaulting party cures it.",
 "Notice of non-renewal must be given at least {days} days before the term expires.",
 "Upon cancellation of the services, {party} must return all equipment within {days} days.",
]
CONFIDENTIAL = [
 "{party} shall keep all Confidential Information strictly confidential and shall not disclose it to any third party without prior written consent.",
 "Confidential Information does not include information that is publicly available through no fault of the receiving party.",
 "The obligations of confidentiality shall survive for a period of {years} years after termination of this Agreement.",
 "The Receiving Party shall use the Confidential Information solely for the purpose of evaluating the proposed transaction.",
 "Upon request, each party shall return or destroy all documents containing the other party's confidential or proprietary information.",
 "Neither party shall disclose the terms of this Agreement to any person except legal and financial advisers bound by similar obligations.",
 "Disclosure of Confidential Information required by law or court order is permitted provided the disclosing party gives prompt notice.",
 "Trade secrets, customer lists and pricing shall be treated as proprietary and protected from unauthorised disclosure.",
 "{party} shall protect Confidential Information with at least the same degree of care it uses for its own, and no less than reasonable care.",
 "The Employee agrees not to disclose proprietary information of the Company during or after the period of employment.",
 "Personal data shall be processed in accordance with applicable privacy laws and kept secure against unauthorised access.",
 "Each party acknowledges that unauthorised disclosure of confidential information may cause irreparable harm entitling the other to injunctive relief.",
 "{party} shall limit access to confidential materials to those employees who need to know them and who are bound by written confidentiality duties.",
 "All non-public business, technical and financial information shared under this Agreement is confidential and must not be revealed to outsiders.",
 "{payee} shall not use or reveal the secret formulas, source code or designs of {party} for any purpose other than performing this contract.",
 "The non-disclosure obligations in this section continue for {years} years after the termination or expiry of the Agreement.",
 "Confidential information remains the exclusive property of the disclosing party, and no licence to it is granted by this Agreement.",
 "Any breach of the confidentiality provisions must be reported to the other party within {days} days of discovery.",
 "{party} shall not make any public announcement or press release concerning this Agreement without the written approval of {payee}.",
 "Information shall not be considered confidential if it was already known to the receiving party before disclosure.",
]
OBLIGATION = [
 "{party} shall maintain the premises in good and clean condition and promptly report any damage to {payee}.",
 "{payee} shall perform the Services in a professional and workmanlike manner in accordance with industry standards.",
 "{party} shall comply with all applicable laws, regulations and permits in connection with this Agreement.",
 "{payee} shall deliver the Deliverables to {party} no later than the dates specified in the project schedule.",
 "The Landlord shall be responsible for repairs to the structure, roof and plumbing of the building.",
 "{party} shall not sublet the premises or assign this lease without the prior written consent of {payee}.",
 "The Contractor shall maintain commercial general liability insurance throughout the term of the Agreement.",
 "{payee} shall be liable for any damage caused by its negligence and shall indemnify {party} against third party claims.",
 "Each party shall appoint a representative who is responsible for coordinating performance of this Agreement.",
 "The Employee shall devote full working time and attention to the duties of the position.",
 "{party} shall provide timely access to information, personnel and facilities necessary for the performance of the Services.",
 "{party} must notify {payee} promptly of any defect or malfunction discovered in the delivered goods.",
 "{payee} warrants that the goods will conform to the agreed specification and be free from defects in material and workmanship.",
 "{party} shall be solely responsible for obtaining all permits and licences required to operate the business.",
 "The Tenant shall keep the garden tidy, dispose of rubbish properly and not cause nuisance to neighbours.",
 "{payee} shall ensure that all personnel assigned to the project are suitably qualified and supervised.",
 "{party} is obliged to use the equipment only for its intended purpose and to return it in the same condition, fair wear and tear excepted.",
 "The Consultant shall submit a written progress report to {party} at the end of each {period}.",
 "{party} shall allow {payee} reasonable access to the premises for inspection upon {days} hours notice.",
 "{payee} undertakes to correct, at its own cost, any errors in the work that are reported within the warranty period.",
 "The Licensee must not copy, modify or reverse engineer the software and shall be responsible for the acts of its users.",
 "Each party shall bear responsibility for the safety of its own employees while on site.",
 "{party} agrees to carry out all repairs necessitated by its own misuse of the property.",
]
OTHER = [
 "This Agreement shall be governed by and construed in accordance with the laws of {place}.",
 "Any dispute arising out of this Agreement shall be subject to the exclusive jurisdiction of the courts of {place}.",
 "This Agreement constitutes the entire agreement between the parties and supersedes all prior understandings and negotiations.",
 "No amendment of this Agreement shall be valid unless made in writing and signed by both parties.",
 "All notices under this Agreement shall be in writing and delivered by hand, registered mail or email.",
 "Neither party shall be responsible for delay caused by events beyond its reasonable control such as natural disasters, war or strikes.",
 "If any provision of this Agreement is held to be invalid, the remaining provisions shall continue in full force and effect.",
 "This Agreement may be executed in counterparts, each of which shall be deemed an original and all of which together form one instrument.",
 "The headings in this Agreement are for convenience only and do not affect its interpretation.",
 "'Effective Date' means the date on which the last party signs this Agreement.",
 "The failure of either party to enforce any right under this Agreement shall not constitute a waiver of that right.",
 "Nothing in this Agreement creates a partnership, joint venture or agency relationship between the parties.",
 "The parties acknowledge that they have read, understood and voluntarily agreed to the terms of this Agreement.",
 "WHEREAS the parties wish to record the terms on which they will cooperate, they agree as follows.",
 "This Agreement is made on the date stated below between the parties identified on the signature page.",
 "'Services' means the work described in Schedule A, and 'Deliverables' means the items listed in Schedule B.",
 "Any dispute shall first be referred to mediation, and if unresolved within {days} days, to arbitration in {place}.",
 "This Agreement is written in English and the English version shall prevail over any translation.",
 "Neither party may assign its rights under this Agreement to a third party without the consent of the other, which shall not be unreasonably withheld.",
 "Schedule A forms part of this Agreement and is incorporated by reference.",
 "The premises consist of a two bedroom apartment located on the third floor of the building.",
 "Signed by the duly authorised representatives of the parties on the date first written above.",
 "References to statutes include those statutes as amended or re-enacted from time to time.",
 "The singular includes the plural and the plural includes the singular.",
 "A person who is not a party to this Agreement has no right to enforce any of its terms.",
]

def fmt(t):
    d = dict(amt=random.choice(AMT), days=random.choice(DAYS), party=random.choice(PARTY), payee=random.choice(PAYEE),
             period=random.choice(PERIOD), rate=random.choice(RATE), years=random.choice(YEARS), place=random.choice(PLACE))
    s = t.format(**d)
    return s[0].upper() + s[1:]

def expand(templates, label, target):
    out, tries = set(), 0
    while len(out) < target and tries < target * 60:
        out.add(fmt(random.choice(templates))); tries += 1
    return [(s, label) for s in sorted(out)]

if __name__ == "__main__":
    rows = []
    for tpls, lab in [(PAYMENT, "Payment"), (TERMINATION, "Termination"), (CONFIDENTIAL, "Confidentiality"),
                      (OBLIGATION, "Obligation"), (OTHER, "Other")]:
        rows += expand(tpls, lab, 220)
    random.shuffle(rows)
    out = Path(__file__).with_name("clause_training.csv")
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["text", "label"]); w.writerows(rows)
    print("wrote", out.name, len(rows), dict(Counter(l for _, l in rows)))
