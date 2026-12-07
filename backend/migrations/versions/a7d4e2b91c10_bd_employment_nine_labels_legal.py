"""Bangladesh employment domain: nine clause labels, document categories, source metadata, legal references, findings

Additive and data-preserving:
  * every existing clause row is kept and tagged label_scheme='contract-5class-v1' (its old label is NOT rewritten);
  * new columns are nullable or have server defaults, so existing documents / results stay valid;
  * the nine-label CHECK only applies to rows tagged with the new scheme.
Values are written out literally (not imported from app.domain) so this revision stays fixed even if the code changes.

Revision ID: a7d4e2b91c10
Revises: c9abe4039c19
Create Date: 2026-12-05 10:00:00
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "a7d4e2b91c10"
down_revision = "c9abe4039c19"
branch_labels = None
depends_on = None

NINE = ["Employment Terms", "Salary & Compensation", "Working Hours", "Leave & Holidays", "Probation", "Termination",
        "Notice Period", "Responsibilities", "Confidentiality"]
CATEGORIES = ["appointment_letter", "employment_agreement", "probation_agreement", "termination_letter", "resignation_letter",
              "salary_compensation_policy", "leave_working_hour_policy", "other"]
FINDING_TYPES = ["potential_inconsistency", "differs_from_reference", "could_not_verify", "missing_information", "conflicting_sources"]


def _in(values):
    return ",".join("'%s'" % v.replace("'", "''") for v in values)


def upgrade():
    # --- documents: category + provenance
    with op.batch_alter_table("documents") as b:
        b.add_column(sa.Column("document_category", sa.String(40), nullable=True))
        b.add_column(sa.Column("category_method", sa.String(10), nullable=True))
        b.add_column(sa.Column("source_metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=True))
        b.create_check_constraint("ck_documents_category", "document_category IS NULL OR document_category IN (%s)" % _in(CATEGORIES))
        b.create_check_constraint("ck_documents_category_method", "category_method IS NULL OR category_method IN ('user','rule','none')")

    # --- clauses: label scheme / model version / probabilities / review flag / extracted values
    with op.batch_alter_table("clauses") as b:
        # server_default tags all EXISTING rows as legacy; it is removed afterwards so new rows must state their scheme.
        b.add_column(sa.Column("label_scheme", sa.String(40), nullable=False, server_default="contract-5class-v1"))
        b.add_column(sa.Column("model_version", sa.String(60), nullable=True))
        b.add_column(sa.Column("probabilities", postgresql.JSONB(astext_type=sa.Text()), nullable=True))
        b.add_column(sa.Column("needs_review", sa.Boolean(), nullable=False, server_default=sa.false()))
        b.add_column(sa.Column("extracted", postgresql.JSONB(astext_type=sa.Text()), nullable=True))
    with op.batch_alter_table("clauses") as b:
        b.alter_column("label_scheme", server_default=None)
        b.create_check_constraint("ck_clauses_nine_labels",
                                  "label_scheme <> 'bd-employment-9class-v1' OR clause_type IN (%s)" % _in(NINE))

    # --- analysis_results: versions + structured outputs
    with op.batch_alter_table("analysis_results") as b:
        b.add_column(sa.Column("analysis_version", sa.String(40), nullable=True))
        b.add_column(sa.Column("model_version", sa.String(60), nullable=True))
        b.add_column(sa.Column("employment_terms", postgresql.JSONB(astext_type=sa.Text()), nullable=True))
        b.add_column(sa.Column("legal_summary", postgresql.JSONB(astext_type=sa.Text()), nullable=True))

    # --- legal references (clause -> corpus provision), citation snapshotted
    op.create_table(
        "legal_references",
        sa.Column("reference_id", sa.Integer(), nullable=False),
        sa.Column("result_id", sa.Integer(), nullable=False),
        sa.Column("document_id", sa.Integer(), nullable=False),
        sa.Column("clause_id", sa.Integer(), nullable=True),
        sa.Column("clause_label", sa.String(100), nullable=True),
        sa.Column("clause_start", sa.Integer(), nullable=True),
        sa.Column("clause_end", sa.Integer(), nullable=True),
        sa.Column("provision_key", sa.String(60), nullable=False),
        sa.Column("legal_document", sa.String(255), nullable=False),
        sa.Column("section", sa.String(60), nullable=True),
        sa.Column("heading", sa.String(255), nullable=True),
        sa.Column("source_url", sa.String(500), nullable=True),
        sa.Column("text_status", sa.String(40), nullable=True),
        sa.Column("verification_required", sa.Boolean(), nullable=False),
        sa.Column("corpus_version", sa.String(80), nullable=False),
        sa.Column("relevance_score", sa.Float(), nullable=False),
        sa.Column("relevance_reason", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["result_id"], ["analysis_results.result_id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["document_id"], ["documents.document_id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["clause_id"], ["clauses.clause_id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("reference_id"),
    )
    op.create_index("ix_legal_references_result_id", "legal_references", ["result_id"])
    op.create_index("ix_legal_references_document_id", "legal_references", ["document_id"])

    # --- compliance findings (items for human review)
    op.create_table(
        "compliance_findings",
        sa.Column("finding_id", sa.Integer(), nullable=False),
        sa.Column("result_id", sa.Integer(), nullable=False),
        sa.Column("document_id", sa.Integer(), nullable=False),
        sa.Column("clause_id", sa.Integer(), nullable=True),
        sa.Column("finding_type", sa.String(30), nullable=False),
        sa.Column("severity", sa.String(10), nullable=False),
        sa.Column("topic", sa.String(100), nullable=True),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("evidence", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("provision_key", sa.String(60), nullable=True),
        sa.Column("certainty", sa.String(10), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("finding_type IN (%s)" % _in(FINDING_TYPES), name="ck_findings_type"),
        sa.CheckConstraint("severity IN ('review','info')", name="ck_findings_severity"),
        sa.CheckConstraint("certainty IN ('low','medium')", name="ck_findings_certainty"),
        sa.ForeignKeyConstraint(["result_id"], ["analysis_results.result_id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["document_id"], ["documents.document_id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["clause_id"], ["clauses.clause_id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("finding_id"),
    )
    op.create_index("ix_compliance_findings_result_id", "compliance_findings", ["result_id"])
    op.create_index("ix_compliance_findings_document_id", "compliance_findings", ["document_id"])


def downgrade():
    """Removes only what upgrade() added. Rows created with the nine-label scheme keep their clause_type text."""
    op.drop_index("ix_compliance_findings_document_id", table_name="compliance_findings")
    op.drop_index("ix_compliance_findings_result_id", table_name="compliance_findings")
    op.drop_table("compliance_findings")
    op.drop_index("ix_legal_references_document_id", table_name="legal_references")
    op.drop_index("ix_legal_references_result_id", table_name="legal_references")
    op.drop_table("legal_references")
    with op.batch_alter_table("analysis_results") as b:
        for c in ("legal_summary", "employment_terms", "model_version", "analysis_version"):
            b.drop_column(c)
    with op.batch_alter_table("clauses") as b:
        b.drop_constraint("ck_clauses_nine_labels", type_="check")
        for c in ("extracted", "needs_review", "probabilities", "model_version", "label_scheme"):
            b.drop_column(c)
    with op.batch_alter_table("documents") as b:
        b.drop_constraint("ck_documents_category_method", type_="check")
        b.drop_constraint("ck_documents_category", type_="check")
        for c in ("source_metadata", "category_method", "document_category"):
            b.drop_column(c)
