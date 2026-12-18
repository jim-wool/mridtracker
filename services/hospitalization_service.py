from __future__ import annotations

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from database.models import Hospitalization, UserRole
from services.auth_service import AuthContext, require_patient_access, require_role
from utils.validators import validate_date_range


def list_hospitalizations(session: Session, ctx: AuthContext, patient_id: int) -> list[Hospitalization]:
    require_patient_access(session, ctx, patient_id)
    stmt = (
        select(Hospitalization)
        .where(Hospitalization.patient_id == patient_id)
        .order_by(Hospitalization.admission_date.desc())
    )
    return list(session.scalars(stmt).all())


def create_hospitalization(
    session: Session,
    ctx: AuthContext,
    *,
    patient_id: int,
    admission_date: date,
    discharge_date: date | None,
    procedure_name: str,
    ward_or_unit: str,
    discharge_summary: str | None = None,
) -> Hospitalization:
    require_role(ctx, (UserRole.PROFESSIONAL,))
    require_patient_access(session, ctx, patient_id)
    validate_date_range(admission_date, discharge_date)

    proc = (procedure_name or "").strip()
    ward = (ward_or_unit or "").strip()
    if not proc or not ward:
        raise ValueError("L'acte chirurgical et l'unité sont obligatoires.")

    hosp = Hospitalization(
        patient_id=patient_id,
        admission_date=admission_date,
        discharge_date=discharge_date,
        procedure_name=proc,
        ward_or_unit=ward,
        discharge_summary=(discharge_summary or "").strip() or None,
    )
    session.add(hosp)
    session.flush()
    return hosp
