"""SQLAlchemy 2 ORM models for MOOL (मूल)."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Declarative base for all MOOL ORM models."""


class GrievanceRedacted(Base):
    """De-identified and PII-redacted grievance record."""

    __tablename__ = "grievances_redacted"

    complaint_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    sla_due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    department: Mapped[str] = mapped_column(String(120), nullable=False)
    category: Mapped[str] = mapped_column(String(120), nullable=False)
    subcategory: Mapped[str | None] = mapped_column(String(120), nullable=True)
    district: Mapped[str] = mapped_column(String(80), nullable=False)
    block: Mapped[str | None] = mapped_column(String(80), nullable=True)
    village: Mapped[str | None] = mapped_column(String(120), nullable=True)
    complainant_token: Mapped[str] = mapped_column(String(64), nullable=False)
    description_redacted: Mapped[str] = mapped_column(Text, nullable=False)
    closure_remark_redacted: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    reopen_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    channel: Mapped[str | None] = mapped_column(String(32), nullable=True)
    language: Mapped[str | None] = mapped_column(String(16), nullable=True)
    asset_ref: Mapped[str | None] = mapped_column(String(64), nullable=True)
    repeat_key: Mapped[str | None] = mapped_column(String(180), nullable=True)
    is_repeat_window: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_repeat_after_closure: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_generic_closure: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    closure_mismatch_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    embedding: Mapped[list[float] | None] = mapped_column(Vector(1024), nullable=True)

    __table_args__ = (
        Index("ix_grievances_dept_dist_created", "department", "district", "created_at"),
        Index("ix_grievances_repeat_key", "repeat_key"),
        Index("ix_grievances_complainant_token", "complainant_token"),
        Index("ix_grievances_status", "status"),
    )


class Cluster(Base):
    """Recurring grievance cluster surfaced for officer review."""

    __tablename__ = "clusters"

    cluster_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    department: Mapped[str] = mapped_column(String(120), nullable=False)
    district: Mapped[str] = mapped_column(String(80), nullable=False)
    label_en: Mapped[str] = mapped_column(String(240), nullable=False)
    label_hi: Mapped[str] = mapped_column(String(240), nullable=False)
    complaint_count: Mapped[int] = mapped_column(Integer, nullable=False)
    repeat_rate: Mapped[float] = mapped_column(Float, nullable=False)
    trend_direction: Mapped[str] = mapped_column(String(16), nullable=False, default="flat")
    urgency_score: Mapped[float] = mapped_column(Float, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")
    centroid: Mapped[list[float] | None] = mapped_column(Vector(1024), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    __table_args__ = (
        Index("ix_clusters_dept_dist_urgency", "department", "district", "urgency_score"),
    )


class ClusterMember(Base):
    """Mapping between clusters and member complaint IDs."""

    __tablename__ = "cluster_members"

    cluster_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("clusters.cluster_id", ondelete="CASCADE"), primary_key=True
    )
    complaint_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("grievances_redacted.complaint_id", ondelete="CASCADE"),
        primary_key=True,
    )
    similarity: Mapped[float] = mapped_column(Float, nullable=False)


class Hypothesis(Base):
    """Ranked root-cause hypothesis and recommended playbook for a cluster."""

    __tablename__ = "hypotheses"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    cluster_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("clusters.cluster_id", ondelete="CASCADE"), nullable=False
    )
    department: Mapped[str] = mapped_column(String(120), nullable=False)
    root_cause_key: Mapped[str] = mapped_column(String(64), nullable=False)
    score: Mapped[float] = mapped_column(Float, nullable=False)
    evidence_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False)
    counter_evidence_json: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    confirm_data_json: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    summary_en: Mapped[str] = mapped_column(Text, nullable=False)
    summary_hi: Mapped[str] = mapped_column(Text, nullable=False)
    recommended_action_en: Mapped[str] = mapped_column(Text, nullable=False)
    recommended_action_hi: Mapped[str] = mapped_column(Text, nullable=False)
    owner_role: Mapped[str] = mapped_column(String(120), nullable=False)
    expected_indicator: Mapped[str] = mapped_column(String(240), nullable=False)
    review_days: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")
    edited_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (Index("ix_hypotheses_cluster_status", "cluster_id", "status"),)


class Alert(Base):
    """Statistical spike alert per cluster and geographic unit."""

    __tablename__ = "alerts"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    cluster_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("clusters.cluster_id", ondelete="CASCADE"), nullable=False
    )
    department: Mapped[str] = mapped_column(String(120), nullable=False)
    district: Mapped[str] = mapped_column(String(80), nullable=False)
    unit: Mapped[str] = mapped_column(String(120), nullable=False)
    baseline_rate: Mapped[float] = mapped_column(Float, nullable=False)
    observed_count: Mapped[int] = mapped_column(Integer, nullable=False)
    p_value: Mapped[float] = mapped_column(Float, nullable=False)
    ewma_score: Mapped[float] = mapped_column(Float, nullable=False)
    cusum_score: Mapped[float] = mapped_column(Float, nullable=False)
    ttd_weeks: Mapped[float] = mapped_column(Float, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (Index("ix_alerts_dept_dist", "department", "district"),)


class Intervention(Base):
    """Officer-initiated preventive intervention and measured impact."""

    __tablename__ = "interventions"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    hypothesis_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("hypotheses.id", ondelete="CASCADE"), nullable=False
    )
    department: Mapped[str] = mapped_column(String(120), nullable=False)
    district: Mapped[str] = mapped_column(String(80), nullable=False)
    action_title: Mapped[str] = mapped_column(String(240), nullable=False)
    owner_role: Mapped[str] = mapped_column(String(120), nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    review_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="in_progress")
    impact_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    impact_ci_low: Mapped[float | None] = mapped_column(Float, nullable=True)
    impact_ci_high: Mapped[float | None] = mapped_column(Float, nullable=True)
    verdict_en: Mapped[str | None] = mapped_column(Text, nullable=True)
    verdict_hi: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_inconclusive: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class Feedback(Base):
    """Officer review decision on a draft hypothesis."""

    __tablename__ = "feedback"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    hypothesis_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("hypotheses.id", ondelete="CASCADE"), nullable=False
    )
    department: Mapped[str] = mapped_column(String(120), nullable=False)
    reviewer_id: Mapped[str] = mapped_column(String(64), nullable=False)
    decision: Mapped[str] = mapped_column(String(16), nullable=False)
    reason_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class AuditLog(Base):
    """Append-only, hash-chained audit trail for model outputs and decisions."""

    __tablename__ = "audit_log"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    seq_num: Mapped[int] = mapped_column(Integer, unique=True, nullable=False)
    prev_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    entry_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    model_version: Mapped[str] = mapped_column(String(64), nullable=False)
    input_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    actor_id: Mapped[str] = mapped_column(String(64), nullable=False)
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    payload_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class DataQualityReport(Base):
    """Ingest batch data quality and PII redaction statistics."""

    __tablename__ = "data_quality_reports"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    batch_id: Mapped[str] = mapped_column(String(64), nullable=False)
    total_rows: Mapped[int] = mapped_column(Integer, nullable=False)
    missing_fields_json: Mapped[dict[str, int]] = mapped_column(JSON, nullable=False)
    bad_dates_count: Mapped[int] = mapped_column(Integer, nullable=False)
    generic_closure_pct: Mapped[float] = mapped_column(Float, nullable=False)
    redaction_counts_json: Mapped[dict[str, int]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class User(Base):
    """Local user account behind swappable AuthProvider interface."""

    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(256), nullable=False)
    role: Mapped[str] = mapped_column(String(32), nullable=False)
    department: Mapped[str | None] = mapped_column(String(120), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
