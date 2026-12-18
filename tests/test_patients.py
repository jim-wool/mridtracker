from __future__ import annotations

from datetime import date

import pytest

from services.auth_service import AuthorizationError
from services.hospitalization_service import create_hospitalization, list_hospitalizations
from services.patient_service import list_patients, register_patient
from services.treatment_service import create_treatment, list_treatments


def test_register_patient_and_isolation(db_session, doc_ctx, mohammed_ctx, other_patient_ctx):
    created = register_patient(
        db_session,
        doc_ctx,
        full_name="Youssef Fictif",
        email="youssef.demo@mridtracker.demo",
        password="DemoPass!2026",
        date_of_birth=date(1982, 3, 10),
    )
    assert created.id is not None

    with pytest.raises(AuthorizationError):
        list_patients(db_session, mohammed_ctx)

    assert mohammed_ctx.patient_id is not None
    with pytest.raises(AuthorizationError):
        list_hospitalizations(db_session, other_patient_ctx, mohammed_ctx.patient_id)


def test_hospitalization_and_treatment(db_session, doc_ctx, mohammed_ctx):
    assert mohammed_ctx.patient_id is not None
    hosp = create_hospitalization(
        db_session,
        doc_ctx,
        patient_id=mohammed_ctx.patient_id,
        admission_date=date(2026, 12, 1),
        discharge_date=date(2026, 12, 4),
        procedure_name="Appendicectomie (fictive)",
        ward_or_unit="Chirurgie",
    )
    assert hosp.id is not None
    assert len(list_hospitalizations(db_session, doc_ctx, mohammed_ctx.patient_id)) >= 1

    trt = create_treatment(
        db_session,
        doc_ctx,
        patient_id=mohammed_ctx.patient_id,
        medication_name="Ibuprofène (fictif)",
        dosage="400 mg",
        schedule_times="08:00, 20:00",
        start_date=date(2026, 12, 4),
    )
    assert trt.id is not None
    assert len(list_treatments(db_session, doc_ctx, mohammed_ctx.patient_id)) >= 1
