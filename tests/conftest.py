from __future__ import annotations

from datetime import date

import pytest
from sqlalchemy.orm import Session

from database.connection import Base, init_engine, make_session_factory
from database.models import HealthcareProfessional, Patient, User, UserRole
from database.seed import seed_demo_data
from services.auth_service import AuthContext, authenticate_user
from utils.security import hash_password


@pytest.fixture()
def db_session(tmp_path):
    db_path = tmp_path / "test_mridtracker.db"
    engine = init_engine(f"sqlite:///{db_path.as_posix()}")
    Base.metadata.create_all(bind=engine)
    seed_demo_data(target_engine=engine, force_recreate=True)

    SessionFactory = make_session_factory(engine)
    session: Session = SessionFactory()
    try:
        yield session
        session.commit()
    finally:
        session.close()
        engine.dispose()


@pytest.fixture()
def doc_ctx(db_session: Session) -> AuthContext:
    ctx = authenticate_user(db_session, "dr.alami@mridtracker.demo", "DemoDoc!2026")
    assert ctx is not None
    return ctx


@pytest.fixture()
def mohammed_ctx(db_session: Session) -> AuthContext:
    ctx = authenticate_user(db_session, "mohammed.demo@mridtracker.demo", "DemoPatient!2026")
    assert ctx is not None
    return ctx


@pytest.fixture()
def other_patient_ctx(db_session: Session) -> AuthContext:
    user = User(
        email="sara.demo@mridtracker.demo",
        password_hash=hash_password("DemoOther!2026"),
        role=UserRole.PATIENT,
    )
    pro = HealthcareProfessional(
        user=User(
            email="dr.other@mridtracker.demo",
            password_hash=hash_password("DemoOtherDoc!2026"),
            role=UserRole.PROFESSIONAL,
        ),
        full_name="Dr. Autre",
        specialty="Cardiologie",
        service_name="Unité B",
    )
    patient = Patient(
        user=user,
        attending_professional=pro.user.professional_profile if pro.user.professional_profile else None,
        full_name="Sara Fictive",
        date_of_birth=date(1990, 1, 1),
    )
    db_session.add_all([user, pro.user, patient])
    db_session.flush()
    ctx = authenticate_user(db_session, "sara.demo@mridtracker.demo", "DemoOther!2026")
    assert ctx is not None
    return ctx
