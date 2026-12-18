from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from database.models import AdherenceStatus, MedicationLog, Treatment, UserRole
from services.auth_service import AuthContext, require_patient_access


def list_medication_logs(session: Session, ctx: AuthContext, patient_id: int) -> list[MedicationLog]:
    require_patient_access(session, ctx, patient_id)
    stmt = (
        select(MedicationLog)
        .where(MedicationLog.patient_id == patient_id)
        .order_by(MedicationLog.scheduled_for.desc())
    )
    return list(session.scalars(stmt).all())


def record_medication_adherence(
    session: Session,
    ctx: AuthContext,
    *,
    patient_id: int,
    treatment_id: int,
    status: AdherenceStatus,
    scheduled_for: datetime | None = None,
    note: str | None = None,
) -> MedicationLog:
    require_patient_access(session, ctx, patient_id)
    treatment = session.get(Treatment, treatment_id)
    if treatment is None or treatment.patient_id != patient_id:
        raise ValueError("Traitement introuvable pour ce patient.")

    log = MedicationLog(
        patient_id=patient_id,
        treatment_id=treatment_id,
        scheduled_for=scheduled_for or datetime.now(),
        status=status,
        reported_at=datetime.now(),
        note=(note or "").strip() or None,
    )
    session.add(log)
    session.flush()

    if status == AdherenceStatus.MISSED:
        from services.alert_service import evaluate_medication_alerts

        evaluate_medication_alerts(session, patient_id=patient_id)

    return log


def adherence_rate(session: Session, ctx: AuthContext, patient_id: int) -> float:
    logs = list_medication_logs(session, ctx, patient_id)
    reported = [l for l in logs if l.status in (AdherenceStatus.TAKEN, AdherenceStatus.MISSED)]
    if not reported:
        return 100.0
    taken = sum(1 for l in reported if l.status == AdherenceStatus.TAKEN)
    return round((taken / len(reported)) * 100.0, 1)
