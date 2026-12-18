from __future__ import annotations

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from database.models import FollowUpProgram, UserRole
from services.auth_service import AuthContext, require_patient_access, require_role


def list_programs(session: Session, ctx: AuthContext, patient_id: int) -> list[FollowUpProgram]:
    require_patient_access(session, ctx, patient_id)
    stmt = (
        select(FollowUpProgram)
        .where(FollowUpProgram.patient_id == patient_id)
        .order_by(FollowUpProgram.is_active.desc(), FollowUpProgram.start_date.desc())
    )
    return list(session.scalars(stmt).all())


def create_followup_program(
    session: Session,
    ctx: AuthContext,
    *,
    patient_id: int,
    title: str,
    start_date: date,
    duration_days: int = 7,
    recommendations: str | None = None,
) -> FollowUpProgram:
    require_role(ctx, (UserRole.PROFESSIONAL,))
    require_patient_access(session, ctx, patient_id)

    cleaned_title = (title or "").strip()
    if not cleaned_title:
        raise ValueError("Le titre du programme est obligatoire.")
    if duration_days < 1 or duration_days > 90:
        raise ValueError("La durée doit être comprise entre 1 et 90 jours.")

    program = FollowUpProgram(
        patient_id=patient_id,
        title=cleaned_title,
        start_date=start_date,
        duration_days=duration_days,
        is_active=True,
        recommendations=(recommendations or "").strip() or None,
    )
    session.add(program)
    session.flush()
    return program
