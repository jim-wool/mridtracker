from __future__ import annotations

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from database.models import Patient, User, UserRole
from services.auth_service import AuthContext, require_patient_access, require_role
from utils.security import hash_password
from utils.validators import validate_email, validate_password


def list_patients(session: Session, ctx: AuthContext) -> list[Patient]:
    if ctx.role == UserRole.PROFESSIONAL and ctx.professional_id is not None:
        stmt = (
            select(Patient)
            .where(Patient.attending_professional_id == ctx.professional_id)
            .order_by(Patient.full_name)
        )
        return list(session.scalars(stmt).all())
    if ctx.role == UserRole.PATIENT and ctx.patient_id is not None:
        patient = session.get(Patient, ctx.patient_id)
        return [patient] if patient else []
    return []


def get_patient(session: Session, ctx: AuthContext, patient_id: int) -> Patient:
    require_patient_access(session, ctx, patient_id)
    patient = session.get(Patient, patient_id)
    if patient is None:
        raise ValueError("Patient introuvable.")
    return patient


def register_patient(
    session: Session,
    ctx: AuthContext,
    *,
    full_name: str,
    email: str,
    password: str,
    date_of_birth: date,
    phone_synthetic: str | None = None,
    emergency_note: str | None = None,
) -> Patient:
    require_role(ctx, (UserRole.PROFESSIONAL,))
    if ctx.professional_id is None:
        raise ValueError("Profil professionnel manquant.")

    normalized_email = validate_email(email)
    validate_password(password)
    cleaned_name = (full_name or "").strip()
    if not cleaned_name:
        raise ValueError("Le nom complet du patient est obligatoire.")

    existing = session.scalar(select(User).where(User.email == normalized_email))
    if existing is not None:
        raise ValueError("Un compte existe déjà avec cette adresse e-mail.")

    user = User(
        email=normalized_email,
        password_hash=hash_password(password),
        role=UserRole.PATIENT,
    )
    patient = Patient(
        user=user,
        attending_professional_id=ctx.professional_id,
        full_name=cleaned_name,
        date_of_birth=date_of_birth,
        phone_synthetic=(phone_synthetic or "").strip() or None,
        emergency_note=(emergency_note or "").strip() or None,
    )
    session.add(user)
    session.flush()
    return patient
