"""Pydantic v2 request and response schemas for MOOL API (/v1)."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    """Credentials for local authentication."""

    username: str = Field(min_length=2, max_length=64)
    password: str = Field(min_length=4, max_length=128)


class UserInfoResponse(BaseModel):
    """Authenticated user profile."""

    user_id: str
    username: str
    role: Literal["viewer", "dept_officer", "admin"]
    department: str | None
    csrf_token: str


class KpiSummary(BaseModel):
    """Top-level 4 plain-language KPIs on the Issues screen."""

    repeat_complaints_pct: float
    new_alerts_count: int
    actions_in_progress_count: int
    suggestions_accepted_pct: float


class IssueListItem(BaseModel):
    """Row in the Issues table (k >= 5 guaranteed)."""

    cluster_id: str
    issue_title_en: str
    issue_title_hi: str
    department: str
    district: str
    complaint_count: int = Field(ge=5)
    repeat_pct: float
    trend_direction: Literal["up", "down", "flat"]
    status: Literal["draft", "accepted", "rejected", "edited", "in_progress"]
    urgency_score: float


class IssuesListResponse(BaseModel):
    """Paginated Issues list + KPIs."""

    kpis: KpiSummary
    total: int
    page: int
    page_size: int
    is_synthetic: bool
    items: list[IssueListItem]


class EvidenceSignal(BaseModel):
    """Single transparent evidence metric."""

    signal: str
    value: float
    weight: float


class HypothesisDetail(BaseModel):
    """Ranked root-cause suggestion with counter-evidence and playbook."""

    id: str
    root_cause_key: str
    label_en: str
    label_hi: str
    score: float
    evidence: list[EvidenceSignal]
    counter_evidence: list[str]
    confirm_data: list[str]
    recommended_action_en: str
    recommended_action_hi: str
    owner_role: str
    expected_indicator: str
    review_days: int
    status: Literal["draft", "accepted", "rejected", "edited"]
    edited_note: str | None = None


class IssueDetailResponse(BaseModel):
    """Detailed view for an issue cluster."""

    cluster_id: str
    issue_title_en: str
    issue_title_hi: str
    department: str
    district: str
    complaint_count: int = Field(ge=5)
    repeat_pct: float
    trend_direction: Literal["up", "down", "flat"]
    summary_en: str
    summary_hi: str
    cited_complaint_ids: list[str]
    hypotheses: list[HypothesisDetail]
    is_synthetic: bool


class FeedbackRequest(BaseModel):
    """Officer review decision on a draft suggestion."""

    hypothesis_id: str = Field(min_length=3, max_length=64)
    decision: Literal["accept", "reject", "edit"]
    reason_code: str | None = Field(default=None, max_length=64)
    comment: str | None = Field(default=None, max_length=1000)


class FeedbackResponse(BaseModel):
    """Result of recording officer feedback."""

    id: str
    hypothesis_id: str
    status: Literal["accepted", "rejected", "edited"]
    audit_entry_hash: str


class AlertItem(BaseModel):
    """Statistical spike alert (k >= 5 guaranteed)."""

    id: str
    cluster_id: str
    department: str
    district: str
    unit: str
    baseline_rate: float
    complaint_count: int = Field(ge=5)
    p_value: float
    ewma_score: float
    cusum_score: float
    ttd_weeks: float


class InterventionCreateRequest(BaseModel):
    """Create a preventive intervention from an accepted suggestion."""

    hypothesis_id: str = Field(min_length=3, max_length=64)
    action_title: str = Field(min_length=5, max_length=240)
    owner_role: str = Field(min_length=2, max_length=120)
    review_days: int = Field(default=21, ge=1, le=365)


class InterventionItem(BaseModel):
    """Intervention row."""

    id: str
    hypothesis_id: str
    department: str
    district: str
    action_title: str
    owner_role: str
    started_at: datetime
    review_at: datetime
    status: Literal["in_progress", "completed", "paused"]
    impact_pct: float | None = None
    verdict_en: str | None = None
    verdict_hi: str | None = None
    is_inconclusive: bool = True


class ImpactPoint(BaseModel):
    """Weekly before/after point for intervention impact chart & table fallback."""

    week: str
    treated_count: int
    control_count: int
    period: Literal["before", "after"]


class InterventionImpactResponse(BaseModel):
    """Before/after diff-in-diff impact analysis with uncertainty."""

    intervention: InterventionItem
    impact_pct: float | None
    ci_low: float | None
    ci_high: float | None
    is_inconclusive: bool
    verdict_en: str
    verdict_hi: str
    series: list[ImpactPoint]


class AuditLogItem(BaseModel):
    """Append-only hash-chained audit entry (admin only)."""

    id: str
    seq_num: int
    prev_hash: str
    entry_hash: str
    model_version: str
    input_hash: str
    actor_id: str
    action: str
    payload_json: dict[str, Any]
    created_at: datetime


class IngestRequest(BaseModel):
    """Admin-only ingest trigger payload."""

    source_path: str = Field(min_length=1, max_length=260)


class IngestResponse(BaseModel):
    """Ingest batch summary."""

    batch_id: str
    total_rows: int
    valid_rows: int
    bad_dates_count: int
    generic_closure_pct: float
    redaction_counts: dict[str, int]
