from __future__ import annotations

from database.models import AlertStatus
from services.alert_service import list_alerts, update_alert_status
from services.questionnaire_service import submit_followup_entry


def test_deterministic_alert_and_resolution(db_session, doc_ctx, mohammed_ctx):
    assert mohammed_ctx.patient_id is not None
    submit_followup_entry(
        db_session,
        mohammed_ctx,
        patient_id=mohammed_ctx.patient_id,
        pain_score=9,
        general_condition="Inquiétant",
        symptoms_text="Fièvre modérée signalée",
    )
    alerts = list_alerts(db_session, doc_ctx, patient_id=mohammed_ctx.patient_id, status=AlertStatus.NEW)
    assert len(alerts) >= 1

    updated = update_alert_status(db_session, doc_ctx, alert_id=alerts[0].id, status=AlertStatus.RESOLVED)
    assert updated.status == AlertStatus.RESOLVED
