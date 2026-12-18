from __future__ import annotations

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from database.models import FollowUpEntry, FollowUpProgram
from services.auth_service import AuthContext, require_patient_access
from utils.validators import validate_pain_score, validate_progress


def list_entries(session: Session, ctx: AuthContext, patient_id: int) -> list[FollowUpEntry]:
    require_patient_access(session, ctx, patient_id)
    stmt = (
        select(FollowUpEntry)
        .where(FollowUpEntry.patient_id == patient_id)
        .order_by(FollowUpEntry.entry_date.desc(), FollowUpEntry.id.desc())
    )
    return list(session.scalars(stmt).all())


def submit_followup_entry(
    session: Session,
    ctx: AuthContext,
    *,
    patient_id: int,
    pain_score: int,
    general_condition: str,
    symptoms_text: str | None = None,
    recovery_progress: int | None = None,
    entry_date: date | None = None,
    program_id: int | None = None,
) -> FollowUpEntry:
    require_patient_access(session, ctx, patient_id)
    validated_pain = validate_pain_score(pain_score)
    validated_progress = validate_progress(recovery_progress)
    condition = (general_condition or "").strip() or "Non précisé"

    if program_id is None:
        active_prog = session.scalar(
            select(FollowUpProgram)
            .where(FollowUpProgram.patient_id == patient_id, FollowUpProgram.is_active.is_(True))
            .order_by(FollowUpProgram.start_date.desc())
        )
        program_id = active_prog.id if active_prog else None

    entry = FollowUpEntry(
        patient_id=patient_id,
        program_id=program_id,
        entry_date=entry_date or date.today(),
        pain_score=validated_pain,
        general_condition=condition,
        symptoms_text=(symptoms_text or "").strip() or None,
        recovery_progress=validated_progress,
    )
    session.add(entry)
    session.flush()

    from services.alert_service import evaluate_followup_entry_alerts

    evaluate_followup_entry_alerts(session, patient_id=patient_id, entry=entry)
    return entry
