"""Initial schema, pgvector HNSW indexes, and PostgreSQL RLS policies."""

from __future__ import annotations

import os

from alembic import op
import sqlalchemy as sa
from pgvector.sqlalchemy import Vector

revision = "0001_initial_schema_and_rls"
down_revision = None
branch_labels = None
depends_on = None

RLS_TABLES = (
    "grievances_redacted",
    "clusters",
    "hypotheses",
    "alerts",
    "interventions",
    "feedback",
)


def upgrade() -> None:
    """Create pgvector extension, tables, indexes, app role, and RLS policies."""
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    op.create_table(
        "grievances_redacted",
        sa.Column("complaint_id", sa.String(64), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("sla_due_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("department", sa.String(120), nullable=False),
        sa.Column("category", sa.String(120), nullable=False),
        sa.Column("subcategory", sa.String(120), nullable=True),
        sa.Column("district", sa.String(80), nullable=False),
        sa.Column("block", sa.String(80), nullable=True),
        sa.Column("village", sa.String(120), nullable=True),
        sa.Column("complainant_token", sa.String(64), nullable=False),
        sa.Column("description_redacted", sa.Text(), nullable=False),
        sa.Column("closure_remark_redacted", sa.Text(), nullable=True),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("reopen_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("channel", sa.String(32), nullable=True),
        sa.Column("language", sa.String(16), nullable=True),
        sa.Column("asset_ref", sa.String(64), nullable=True),
        sa.Column("repeat_key", sa.String(180), nullable=True),
        sa.Column("is_repeat_window", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("is_repeat_after_closure", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("is_generic_closure", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("closure_mismatch_score", sa.Float(), nullable=True),
        sa.Column("is_synthetic", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("content_hash", sa.String(64), nullable=False),
        sa.Column("embedding", Vector(1024), nullable=True),
    )
    op.create_index(
        "ix_grievances_dept_dist_created",
        "grievances_redacted",
        ["department", "district", "created_at"],
    )
    op.create_index("ix_grievances_repeat_key", "grievances_redacted", ["repeat_key"])
    op.create_index("ix_grievances_complainant_token", "grievances_redacted", ["complainant_token"])
    op.create_index("ix_grievances_status", "grievances_redacted", ["status"])
    op.execute(
        "CREATE INDEX ix_grievances_embedding_hnsw ON grievances_redacted "
        "USING hnsw (embedding vector_cosine_ops)"
    )

    op.create_table(
        "clusters",
        sa.Column("cluster_id", sa.String(64), primary_key=True),
        sa.Column("department", sa.String(120), nullable=False),
        sa.Column("district", sa.String(80), nullable=False),
        sa.Column("label_en", sa.String(240), nullable=False),
        sa.Column("label_hi", sa.String(240), nullable=False),
        sa.Column("complaint_count", sa.Integer(), nullable=False),
        sa.Column("repeat_rate", sa.Float(), nullable=False),
        sa.Column("trend_direction", sa.String(16), nullable=False, server_default="flat"),
        sa.Column("urgency_score", sa.Float(), nullable=False),
        sa.Column("status", sa.String(32), nullable=False, server_default="draft"),
        sa.Column("centroid", Vector(1024), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.create_index(
        "ix_clusters_dept_dist_urgency", "clusters", ["department", "district", "urgency_score"]
    )

    op.create_table(
        "cluster_members",
        sa.Column(
            "cluster_id",
            sa.String(64),
            sa.ForeignKey("clusters.cluster_id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "complaint_id",
            sa.String(64),
            sa.ForeignKey("grievances_redacted.complaint_id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("similarity", sa.Float(), nullable=False),
    )

    op.create_table(
        "hypotheses",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column(
            "cluster_id",
            sa.String(64),
            sa.ForeignKey("clusters.cluster_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("department", sa.String(120), nullable=False),
        sa.Column("root_cause_key", sa.String(64), nullable=False),
        sa.Column("score", sa.Float(), nullable=False),
        sa.Column("evidence_json", sa.JSON(), nullable=False),
        sa.Column("counter_evidence_json", sa.JSON(), nullable=False),
        sa.Column("confirm_data_json", sa.JSON(), nullable=False),
        sa.Column("summary_en", sa.Text(), nullable=False),
        sa.Column("summary_hi", sa.Text(), nullable=False),
        sa.Column("recommended_action_en", sa.Text(), nullable=False),
        sa.Column("recommended_action_hi", sa.Text(), nullable=False),
        sa.Column("owner_role", sa.String(120), nullable=False),
        sa.Column("expected_indicator", sa.String(240), nullable=False),
        sa.Column("review_days", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(32), nullable=False, server_default="draft"),
        sa.Column("edited_note", sa.Text(), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.create_index("ix_hypotheses_cluster_status", "hypotheses", ["cluster_id", "status"])

    op.create_table(
        "alerts",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column(
            "cluster_id",
            sa.String(64),
            sa.ForeignKey("clusters.cluster_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("department", sa.String(120), nullable=False),
        sa.Column("district", sa.String(80), nullable=False),
        sa.Column("unit", sa.String(120), nullable=False),
        sa.Column("baseline_rate", sa.Float(), nullable=False),
        sa.Column("observed_count", sa.Integer(), nullable=False),
        sa.Column("p_value", sa.Float(), nullable=False),
        sa.Column("ewma_score", sa.Float(), nullable=False),
        sa.Column("cusum_score", sa.Float(), nullable=False),
        sa.Column("ttd_weeks", sa.Float(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.create_index("ix_alerts_dept_dist", "alerts", ["department", "district"])

    op.create_table(
        "interventions",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column(
            "hypothesis_id",
            sa.String(64),
            sa.ForeignKey("hypotheses.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("department", sa.String(120), nullable=False),
        sa.Column("district", sa.String(80), nullable=False),
        sa.Column("action_title", sa.String(240), nullable=False),
        sa.Column("owner_role", sa.String(120), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("review_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(32), nullable=False, server_default="in_progress"),
        sa.Column("impact_pct", sa.Float(), nullable=True),
        sa.Column("impact_ci_low", sa.Float(), nullable=True),
        sa.Column("impact_ci_high", sa.Float(), nullable=True),
        sa.Column("verdict_en", sa.Text(), nullable=True),
        sa.Column("verdict_hi", sa.Text(), nullable=True),
        sa.Column("is_inconclusive", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )

    op.create_table(
        "feedback",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column(
            "hypothesis_id",
            sa.String(64),
            sa.ForeignKey("hypotheses.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("department", sa.String(120), nullable=False),
        sa.Column("reviewer_id", sa.String(64), nullable=False),
        sa.Column("decision", sa.String(16), nullable=False),
        sa.Column("reason_code", sa.String(64), nullable=True),
        sa.Column("comment", sa.Text(), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )

    op.create_table(
        "audit_log",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("seq_num", sa.Integer(), unique=True, nullable=False),
        sa.Column("prev_hash", sa.String(64), nullable=False),
        sa.Column("entry_hash", sa.String(64), nullable=False),
        sa.Column("model_version", sa.String(64), nullable=False),
        sa.Column("input_hash", sa.String(64), nullable=False),
        sa.Column("actor_id", sa.String(64), nullable=False),
        sa.Column("action", sa.String(64), nullable=False),
        sa.Column("payload_json", sa.JSON(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )

    op.create_table(
        "data_quality_reports",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("batch_id", sa.String(64), nullable=False),
        sa.Column("total_rows", sa.Integer(), nullable=False),
        sa.Column("missing_fields_json", sa.JSON(), nullable=False),
        sa.Column("bad_dates_count", sa.Integer(), nullable=False),
        sa.Column("generic_closure_pct", sa.Float(), nullable=False),
        sa.Column("redaction_counts_json", sa.JSON(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )

    op.create_table(
        "users",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("username", sa.String(64), unique=True, nullable=False),
        sa.Column("password_hash", sa.String(256), nullable=False),
        sa.Column("role", sa.String(32), nullable=False),
        sa.Column("department", sa.String(120), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )

    app_user = os.environ.get("APP_DB_USER", "mool_app")
    app_pw = os.environ.get("APP_DB_PASSWORD", "change_me_local_app_password").replace("'", "''")
    op.execute(
        f"""
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{app_user}') THEN
                CREATE ROLE {app_user} LOGIN PASSWORD '{app_pw}' NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;
            END IF;
        END
        $$;
        """
    )
    op.execute(f"GRANT USAGE ON SCHEMA public TO {app_user}")
    op.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO {app_user}")

    for table in RLS_TABLES:
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"""
            CREATE POLICY {table}_dept_isolation ON {table}
            USING (
                current_setting('app.current_role', true) IN ('admin', 'viewer')
                OR department = current_setting('app.current_department', true)
            )
            WITH CHECK (
                current_setting('app.current_role', true) = 'admin'
                OR department = current_setting('app.current_department', true)
            )
            """
        )


def downgrade() -> None:
    """Drop all tables and policies."""
    for table in RLS_TABLES:
        op.execute(f"DROP POLICY IF EXISTS {table}_dept_isolation ON {table}")
    for table in (
        "users",
        "data_quality_reports",
        "audit_log",
        "feedback",
        "interventions",
        "alerts",
        "hypotheses",
        "cluster_members",
        "clusters",
        "grievances_redacted",
    ):
        op.drop_table(table)
