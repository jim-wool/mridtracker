from __future__ import annotations

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from database.models import Treatment, UserRole
from services.auth_service import AuthContext, require_patient_access, require_role
from utils.validators import validate_date_range


def list_treatments(session: Session, ctx: AuthContext, patient_id: int) -> list[Treatment]:
    require_patient_access(session, ctx, patient_id)
    stmt = (
        select(Treatment)
        .where(Treatment.patient_id == patient_id)
        .order_by(Treatment.is_active.desc(), Treatment.start_date.desc())
    )
    return list(session.scalars(stmt).all())


def create_treatment(
    session: Session,
    ctx: AuthContext,
    *,
    patient_id: int,
    medication_name: str,
    dosage: str,
    schedule_times: str,
    start_date: date,
    end_date: date | None = None,
    instructions: str | None = None,
) -> Treatment:
    require_role(ctx, (UserRole.PROFESSIONAL,))
    require_patient_access(session, ctx, patient_id)
    validate_date_range(start_date, end_date)

    med = (medication_name or "").strip()
    dose = (dosage or "").strip()
    sched = (schedule_times or "").strip()
    if not med or not dose or not sched:
        raise ValueError("Le médicament, la posologie et les horaires sont obligatoires.")

    treatment = Treatment(
        patient_id=patient_id,
        medication_name=med,
        dosage=dose,
        schedule_times=sched,
        start_date=start_date,
        end_date=end_date,
        instructions=(instructions or "").strip() or None,
        is_active=True,
    )
    session.add(treatment)
    session.flush()
    return treatment
