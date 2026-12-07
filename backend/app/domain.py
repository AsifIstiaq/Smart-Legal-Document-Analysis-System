"""
Single source of truth for the Bangladesh employment domain taxonomy.

Imported by: the training script (machine_learning/training/train.py), the classifier service, the legal
module, the Alembic migration that adds the DB check constraint, and the tests. The frontend mirrors these
values in frontend/src/utils/format.js; tests/test_legal.py::test_taxonomy_endpoint_and_frontend_labels_agree fails if they drift apart.
"""

# The nine clause labels, in display order. These strings are stored verbatim in clauses.clause_type.
CLAUSE_LABELS = [
    "Employment Terms",
    "Salary & Compensation",
    "Working Hours",
    "Leave & Holidays",
    "Probation",
    "Termination",
    "Notice Period",
    "Responsibilities",
    "Confidentiality",
]

LABEL_SCHEME = "bd-employment-9class-v1"
# Rows written before this release were classified with the 5-class contract model. They are kept, not relabelled.
LEGACY_LABEL_SCHEME = "contract-5class-v1"
LEGACY_LABELS = ["Payment", "Termination", "Confidentiality", "Responsibility / Obligation"]

ANALYSIS_VERSION = "bd-employment-pipeline-2.0.0"

# Employment document categories (same identifiers as the supplied dataset's document_type / raw/ folders).
DOCUMENT_CATEGORIES = {
    "appointment_letter": "Appointment letter",
    "employment_agreement": "Employment agreement",
    "probation_agreement": "Probation agreement",
    "termination_letter": "Termination letter",
    "resignation_letter": "Resignation letter",
    "salary_compensation_policy": "Salary & compensation policy",
    "leave_working_hour_policy": "Leave & working-hour policy",
    "other": "Other / not an employment document",
}
CATEGORY_METHODS = ("user", "rule", "none")

# Topics a complete appointment letter / employment agreement normally states. Used only to report MISSING
# INFORMATION (never a legal violation): see app/legal/analysis.py.
EXPECTED_TOPICS = {
    "appointment_letter": ["Employment Terms", "Salary & Compensation", "Working Hours", "Leave & Holidays",
                           "Probation", "Notice Period"],
    "employment_agreement": ["Employment Terms", "Salary & Compensation", "Working Hours", "Leave & Holidays",
                             "Termination", "Notice Period", "Responsibilities"],
    "probation_agreement": ["Probation"],
    "termination_letter": ["Termination"],
    "resignation_letter": ["Notice Period"],
    "salary_compensation_policy": ["Salary & Compensation"],
    "leave_working_hour_policy": ["Leave & Holidays", "Working Hours"],
}
