from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from database.models import Appointment, AppointmentStatus, UserRole
from services.auth_service import AuthContext, require_patient_access, require_role


def list_appointments(session: Session, ctx: AuthContext, patient_id: int) -> list[Appointment]:
    require_patient_access(session, ctx, patient_id)
    stmt = (
        select(Appointment)
        .where(Appointment.patient_id == patient_id)
        .order_by(Appointment.scheduled_at.asc())
    )
    return list(session.scalars(stmt).all())


def create_appointment(
    session: Session,
    ctx: AuthContext,
    *,
    patient_id: int,
    scheduled_at: datetime,
    appointment_type: str,
    location: str,
    notes: str | None = None,
) -> Appointment:
    require_role(ctx, (UserRole.PROFESSIONAL,))
    require_patient_access(session, ctx, patient_id)

    appt_type = (appointment_type or "").strip()
    loc = (location or "").strip()
    if not appt_type or not loc:
        raise ValueError("Le type de rendez-vous et le lieu sont obligatoires.")

    appt = Appointment(
        patient_id=patient_id,
        scheduled_at=scheduled_at,
        appointment_type=appt_type,
        location=loc,
        status=AppointmentStatus.SCHEDULED,
        notes=(notes or "").strip() or None,
    )
    session.add(appt)
    session.flush()
    return appt


def update_appointment_status(
    session: Session,
    ctx: AuthContext,
    *,
    appointment_id: int,
    status: AppointmentStatus,
) -> Appointment:
    require_role(ctx, (UserRole.PROFESSIONAL,))
    appt = session.get(Appointment, appointment_id)
    if appt is None:
        raise ValueError("Rendez-vous introuvable.")
    require_patient_access(session, ctx, appt.patient_id)
    appt.status = status
    session.flush()
    return appt
