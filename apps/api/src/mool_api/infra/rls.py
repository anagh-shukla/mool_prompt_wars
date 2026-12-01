"""PostgreSQL Row-Level Security (RLS) session context helpers."""

from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.orm import Session


def apply_rls_context(session: Session, role: str, department: str | None) -> None:
    """Set transaction-local PostgreSQL session variables for RLS enforcement."""
    session.execute(
        text("SELECT set_config('app.current_role', :role, true)"),
        {"role": role},
    )
    session.execute(
        text("SELECT set_config('app.current_department', :dept, true)"),
        {"dept": department or ""},
    )
