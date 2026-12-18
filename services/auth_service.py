from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from database.models import User, UserRole
from utils.security import verify_password
from utils.validators import validate_email


class AuthorizationError(PermissionError):
    """Raised when a user lacks permission for a requested operation."""


@dataclass(frozen=True)
class AuthContext:
    user_id: int
    email: str
    role: UserRole
    professional_id: int | None = None
    patient_id: int | None = None
    full_name: str = ""


def authenticate_user(session: Session, email: str, password: str) -> AuthContext | None:
    normalized_email = validate_email(email)
    user = session.scalar(select(User).where(User.email == normalized_email, User.is_active.is_(True)))
    if user is None or not verify_password(password, user.password_hash):
        return None

    pro_id = user.professional_profile.id if user.professional_profile else None
    pat_id = user.patient_profile.id if user.patient_profile else None
    if user.role == UserRole.PROFESSIONAL and user.professional_profile:
        name = user.professional_profile.full_name
    elif user.role == UserRole.PATIENT and user.patient_profile:
        name = user.patient_profile.full_name
    else:
        name = user.email

    return AuthContext(
        user_id=user.id,
        email=user.email,
        role=user.role,
        professional_id=pro_id,
        patient_id=pat_id,
        full_name=name,
    )


def require_role(ctx: AuthContext, allowed_roles: tuple[UserRole, ...]) -> None:
    if ctx.role not in allowed_roles:
        raise AuthorizationError("Rôle non autorisé pour cette opération.")


def can_access_patient(session: Session, ctx: AuthContext, patient_id: int) -> bool:
    from database.models import Patient

    if ctx.role == UserRole.PATIENT:
        return ctx.patient_id == patient_id
    if ctx.role == UserRole.PROFESSIONAL and ctx.professional_id is not None:
        patient = session.get(Patient, patient_id)
        if patient is None:
            return False
        return patient.attending_professional_id == ctx.professional_id
    return False


def require_patient_access(session: Session, ctx: AuthContext, patient_id: int) -> None:
    if not can_access_patient(session, ctx, patient_id):
        raise AuthorizationError("Accès refusé aux données de ce patient.")
