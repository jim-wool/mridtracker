from __future__ import annotations

from datetime import date

from database.models import AdherenceStatus
from services.followup_service import create_followup_program, list_programs
from services.medication_service import adherence_rate, record_medication_adherence
from services.questionnaire_service import list_entries, submit_followup_entry


def test_program_questionnaire_and_adherence(db_session, doc_ctx, mohammed_ctx):
    assert mohammed_ctx.patient_id is not None
    prog = create_followup_program(
        db_session,
        doc_ctx,
        patient_id=mohammed_ctx.patient_id,
        title="Suivi test",
        start_date=date.today(),
        duration_days=7,
    )
    assert prog.id is not None
    assert len(list_programs(db_session, mohammed_ctx, mohammed_ctx.patient_id)) >= 1

    entry = submit_followup_entry(
        db_session,
        mohammed_ctx,
        patient_id=mohammed_ctx.patient_id,
        pain_score=4,
        general_condition="Correct",
        recovery_progress=70,
    )
    assert entry.id is not None
    assert len(list_entries(db_session, mohammed_ctx, mohammed_ctx.patient_id)) >= 1

    record_medication_adherence(
        db_session,
        mohammed_ctx,
        patient_id=mohammed_ctx.patient_id,
        treatment_id=1,
        status=AdherenceStatus.TAKEN,
    )
    rate = adherence_rate(db_session, mohammed_ctx, mohammed_ctx.patient_id)
    assert 0.0 <= rate <= 100.0
