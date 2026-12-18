from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from database.models import (
    AdherenceStatus,
    Alert,
    AlertSeverity,
    AlertStatus,
    FollowUpEntry,
    MedicationLog,
    UserRole,
)
from services.auth_service import AuthContext, require_patient_access, require_role


@dataclass(frozen=True)
class AlertThresholds:
    """Demonstration thresholds — to be validated by healthcare professionals."""

    high_pain_score: int = 7
    pain_increase_delta: int = 3
    missed_doses_threshold: int = 2
    red_flag_keywords: tuple[str, ...] = (
        "fièvre",
        "fievre",
        "saignement",
        "essoufflement",
        "douleur thoracique",
        "pus",
        "infection",
    )


DEFAULT_THRESHOLDS = AlertThresholds()


def evaluate_followup_entry_alerts(
    session: Session,
    *,
    patient_id: int,
    entry: FollowUpEntry,
    thresholds: AlertThresholds = DEFAULT_THRESHOLDS,
) -> list[Alert]:
    created: list[Alert] = []

    prior_entries = list(
        session.scalars(
            select(FollowUpEntry)
            .where(FollowUpEntry.patient_id == patient_id, FollowUpEntry.id != entry.id)
            .order_by(FollowUpEntry.entry_date.desc(), FollowUpEntry.id.desc())
        ).all()
    )

    if prior_entries:
        prev_pain = prior_entries[0].pain_score
        if entry.pain_score - prev_pain >= thresholds.pain_increase_delta:
            alert = Alert(
                patient_id=patient_id,
                followup_entry_id=entry.id,
                category="pain_increase",
                description=(
                    f"Règle démo : douleur passée de {prev_pain}/10 à {entry.pain_score}/10."
                ),
                severity=AlertSeverity.HIGH,
                status=AlertStatus.NEW,
            )
            session.add(alert)
            created.append(alert)

    if entry.pain_score >= thresholds.high_pain_score:
        alert = Alert(
            patient_id=patient_id,
            followup_entry_id=entry.id,
            category="high_pain",
            description=f"Règle démo : score de douleur élevé ({entry.pain_score}/10).",
            severity=AlertSeverity.HIGH,
            status=AlertStatus.NEW,
        )
        session.add(alert)
        created.append(alert)

    symptoms_lower = (entry.symptoms_text or "").lower()
    matched = [kw for kw in thresholds.red_flag_keywords if kw in symptoms_lower]
    if matched:
        alert = Alert(
            patient_id=patient_id,
            followup_entry_id=entry.id,
            category="concerning_symptoms",
            description=f"Règle démo : symptômes signalés ({', '.join(matched)}).",
            severity=AlertSeverity.CRITICAL,
            status=AlertStatus.NEW,
        )
        session.add(alert)
        created.append(alert)

    if created:
        session.flush()
    return created


def evaluate_medication_alerts(
    session: Session,
    *,
    patient_id: int,
    thresholds: AlertThresholds = DEFAULT_THRESHOLDS,
) -> Alert | None:
    logs = list(
        session.scalars(
            select(MedicationLog)
            .where(MedicationLog.patient_id == patient_id)
            .order_by(MedicationLog.scheduled_for.desc(), MedicationLog.id.desc())
        ).all()
    )
    consecutive_missed = 0
    for log in logs:
        if log.status == AdherenceStatus.MISSED:
            consecutive_missed += 1
        elif log.status == AdherenceStatus.TAKEN:
            break

    if consecutive_missed >= thresholds.missed_doses_threshold:
        alert = Alert(
            patient_id=patient_id,
            category="missed_medication",
            description=f"Règle démo : {consecutive_missed} prises de médicaments manquées.",
            severity=AlertSeverity.MEDIUM,
            status=AlertStatus.NEW,
        )
        session.add(alert)
        session.flush()
        return alert
    return None


def create_contact_request_alert(
    session: Session,
    ctx: AuthContext,
    *,
    patient_id: int,
    reason: str,
) -> Alert:
    require_patient_access(session, ctx, patient_id)
    alert = Alert(
        patient_id=patient_id,
        category="contact_request",
        description=f"Demande de contact patient : {(reason or '').strip() or 'Suivi souhaité.'}",
        severity=AlertSeverity.MEDIUM,
        status=AlertStatus.NEW,
    )
    session.add(alert)
    session.flush()
    return alert


def list_alerts(
    session: Session,
    ctx: AuthContext,
    *,
    patient_id: int | None = None,
    status: AlertStatus | None = None,
) -> list[Alert]:
    stmt = select(Alert).order_by(Alert.created_at.desc(), Alert.id.desc())
    if ctx.role == UserRole.PATIENT:
        if ctx.patient_id is None:
            return []
        stmt = stmt.where(Alert.patient_id == ctx.patient_id)
    elif ctx.role == UserRole.PROFESSIONAL:
        from database.models import Patient

        stmt = stmt.join(Patient).where(Patient.attending_professional_id == ctx.professional_id)
        if patient_id is not None:
            require_patient_access(session, ctx, patient_id)
            stmt = stmt.where(Alert.patient_id == patient_id)
    else:
        return []

    if status is not None:
        stmt = stmt.where(Alert.status == status)
    return list(session.scalars(stmt).all())


def update_alert_status(
    session: Session,
    ctx: AuthContext,
    *,
    alert_id: int,
    status: AlertStatus,
) -> Alert:
    require_role(ctx, (UserRole.PROFESSIONAL,))
    alert = session.get(Alert, alert_id)
    if alert is None:
        raise ValueError("Alerte introuvable.")
    require_patient_access(session, ctx, alert.patient_id)
    alert.status = status
    alert.reviewed_by_id = ctx.professional_id
    alert.reviewed_at = datetime.now()
    session.flush()
    return alert
