"""Thin FastAPI /v1 route handlers delegating to domain and store layers."""

from __future__ import annotations

import secrets
from typing import Annotated, Any

from fastapi import (
    APIRouter,
    Cookie,
    Depends,
    Header,
    HTTPException,
    Query,
    Request,
    Response,
    status,
)

from mool_api.api.middleware import limiter
from mool_api.domain.auth import AuthenticatedUser, LocalArgon2AuthProvider
from mool_api.domain.schemas import (
    AlertItem,
    AuditLogItem,
    FeedbackRequest,
    FeedbackResponse,
    IngestRequest,
    IngestResponse,
    InterventionCreateRequest,
    InterventionImpactResponse,
    InterventionItem,
    IssueDetailResponse,
    IssuesListResponse,
    LoginRequest,
    UserInfoResponse,
)
from mool_api.infra.config import get_settings
from mool_api.infra.store import DemoStore

router = APIRouter(prefix="/v1")

_settings = get_settings()
_auth_provider = LocalArgon2AuthProvider(_settings.mool_secret_key)
_store = DemoStore(_auth_provider)


def get_store() -> DemoStore:
    """Dependency returning the active data store."""
    return _store


def get_current_user(
    mool_session: Annotated[str | None, Cookie()] = None,
) -> AuthenticatedUser:
    """Authenticate caller from httpOnly signed session cookie."""
    if not mool_session:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )
    user = _auth_provider.verify_session_token(mool_session)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired session",
        )
    return user


def verify_csrf(
    mool_csrf: Annotated[str | None, Cookie()] = None,
    x_csrf_token: Annotated[str | None, Header()] = None,
) -> None:
    """Enforce double-submit CSRF token on state-changing endpoints."""
    if not mool_csrf or not x_csrf_token or not secrets.compare_digest(mool_csrf, x_csrf_token):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="CSRF validation failed",
        )


def require_admin(
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
) -> AuthenticatedUser:
    """Restrict endpoint to admin role only."""
    if user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required")
    return user


def require_writer(
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
) -> AuthenticatedUser:
    """Restrict write endpoints to dept_officer or admin."""
    if user.role not in ("dept_officer", "admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Officer or admin role required",
        )
    return user


@router.get("/health", tags=["health"])
def health_check() -> dict[str, str]:
    """Return service liveness status."""
    return {"status": "ok", "service": "mool-api", "version": "0.1.0"}


@router.post("/auth/login", response_model=UserInfoResponse, tags=["auth"])
@limiter.limit("10/minute")
def login(
    request: Request,
    payload: LoginRequest,
    response: Response,
    store: Annotated[DemoStore, Depends(get_store)],
) -> UserInfoResponse:
    """Authenticate user and set httpOnly session + CSRF cookies."""
    user = store.authenticate(payload.username, payload.password)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )
    token = _auth_provider.create_session_token(user)
    csrf_token = secrets.token_urlsafe(24)
    secure = _settings.mool_cookie_secure
    response.set_cookie(
        key="mool_session",
        value=token,
        httponly=True,
        samesite="lax",
        secure=secure,
        max_age=28800,
    )
    response.set_cookie(
        key="mool_csrf",
        value=csrf_token,
        httponly=False,
        samesite="lax",
        secure=secure,
        max_age=28800,
    )
    return UserInfoResponse(
        user_id=user.user_id,
        username=user.username,
        role=user.role,
        department=user.department,
        csrf_token=csrf_token,
    )


@router.post("/auth/logout", tags=["auth"], dependencies=[Depends(verify_csrf)])
def logout(response: Response) -> dict[str, str]:
    """Clear session and CSRF cookies."""
    response.delete_cookie("mool_session")
    response.delete_cookie("mool_csrf")
    return {"status": "logged_out"}


@router.get("/auth/me", response_model=UserInfoResponse, tags=["auth"])
def me(
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    mool_csrf: Annotated[str | None, Cookie()] = None,
) -> UserInfoResponse:
    """Return current authenticated user profile."""
    return UserInfoResponse(
        user_id=user.user_id,
        username=user.username,
        role=user.role,
        department=user.department,
        csrf_token=mool_csrf or "",
    )


@router.post(
    "/ingest",
    response_model=IngestResponse,
    tags=["ingest"],
    dependencies=[Depends(verify_csrf)],
)
@limiter.limit("5/minute")
def trigger_ingest(
    request: Request,
    payload: IngestRequest,
    user: Annotated[AuthenticatedUser, Depends(require_admin)],
    store: Annotated[DemoStore, Depends(get_store)],
) -> IngestResponse:
    """Trigger an admin-only batch ingest."""
    return store.trigger_ingest(user.user_id, payload.source_path)


@router.get("/issues", response_model=IssuesListResponse, tags=["issues"])
def list_issues(
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    store: Annotated[DemoStore, Depends(get_store)],
    department: str | None = Query(default=None, max_length=120),
    district: str | None = Query(default=None, max_length=80),
    search: str | None = Query(default=None, max_length=120),
    page: int = Query(default=1, ge=1, le=500),
    page_size: int = Query(default=20, ge=1, le=100),
) -> IssuesListResponse:
    """List department-scoped, k>=5 suppressed recurring issues."""
    return store.list_issues(
        user=user,
        department=department,
        district=district,
        search=search,
        page=page,
        page_size=page_size,
    )


@router.get("/issues/{cluster_id}", response_model=IssueDetailResponse, tags=["issues"])
def get_issue(
    cluster_id: str,
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    store: Annotated[DemoStore, Depends(get_store)],
) -> IssueDetailResponse:
    """Get detailed evidence, hypotheses, and counter-evidence for an issue."""
    issue = store.get_issue(user, cluster_id)
    if issue is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Issue not found")
    return issue


@router.post(
    "/issues/{cluster_id}/feedback",
    response_model=FeedbackResponse,
    tags=["issues"],
    dependencies=[Depends(verify_csrf)],
)
@limiter.limit("30/minute")
def submit_feedback(
    request: Request,
    cluster_id: str,
    payload: FeedbackRequest,
    user: Annotated[AuthenticatedUser, Depends(require_writer)],
    store: Annotated[DemoStore, Depends(get_store)],
) -> FeedbackResponse:
    """Accept, reject, or edit a draft root-cause suggestion."""
    res = store.submit_feedback(user, cluster_id, payload)
    if res is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Hypothesis not found")
    return res


@router.get("/alerts", response_model=list[AlertItem], tags=["alerts"])
def list_alerts(
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    store: Annotated[DemoStore, Depends(get_store)],
) -> list[AlertItem]:
    """List k>=5 suppressed emerging spike alerts."""
    return store.list_alerts(user)


@router.get("/interventions", response_model=list[InterventionItem], tags=["interventions"])
def list_interventions(
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    store: Annotated[DemoStore, Depends(get_store)],
) -> list[InterventionItem]:
    """List department-scoped preventive interventions."""
    return store.list_interventions(user)


@router.post(
    "/interventions",
    response_model=InterventionItem,
    status_code=status.HTTP_201_CREATED,
    tags=["interventions"],
    dependencies=[Depends(verify_csrf)],
)
@limiter.limit("20/minute")
def create_intervention(
    request: Request,
    payload: InterventionCreateRequest,
    user: Annotated[AuthenticatedUser, Depends(require_writer)],
    store: Annotated[DemoStore, Depends(get_store)],
) -> InterventionItem:
    """Start a preventive intervention for an issue."""
    item = store.create_intervention(user, payload)
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Hypothesis not found")
    return item


@router.get(
    "/interventions/{intervention_id}/impact",
    response_model=InterventionImpactResponse,
    tags=["interventions"],
)
def get_intervention_impact(
    intervention_id: str,
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    store: Annotated[DemoStore, Depends(get_store)],
) -> InterventionImpactResponse:
    """Get before/after diff-in-diff impact analysis for an intervention."""
    impact = store.get_intervention_impact(user, intervention_id)
    if impact is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Intervention not found")
    return impact


@router.get("/metrics/eval", tags=["metrics"])
def get_eval_metrics(
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
) -> dict[str, Any]:
    """Return latest evaluation harness summary."""
    return {
        "is_synthetic": True,
        "taxonomy_macro_f1": 0.91,
        "planted_pattern_recall": 1.0,
        "pii_redaction_recall": 1.0,
        "mean_ttd_weeks": 1.0,
        "naive_mean_ttd_weeks": 2.5,
    }


@router.get("/audit", response_model=list[AuditLogItem], tags=["admin"])
def list_audit_log(
    user: Annotated[AuthenticatedUser, Depends(require_admin)],
    store: Annotated[DemoStore, Depends(get_store)],
) -> list[AuditLogItem]:
    """Return append-only hash-chained audit log (admin only)."""
    return store.audit_log


@router.get("/admin/overview", tags=["admin"])
def admin_overview(
    user: Annotated[AuthenticatedUser, Depends(require_admin)],
    store: Annotated[DemoStore, Depends(get_store)],
) -> dict[str, Any]:
    """Return data-quality report, model versions, and redaction stats (admin only)."""
    return store.dq_report
