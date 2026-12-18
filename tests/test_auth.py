from __future__ import annotations

import pytest

from database.models import UserRole
from services.auth_service import AuthorizationError, authenticate_user, require_role


def test_authenticate_valid_accounts(db_session):
    doc = authenticate_user(db_session, "dr.alami@mridtracker.demo", "DemoDoc!2026")
    pat = authenticate_user(db_session, "mohammed.demo@mridtracker.demo", "DemoPatient!2026")
    assert doc is not None and doc.role == UserRole.PROFESSIONAL
    assert pat is not None and pat.role == UserRole.PATIENT


def test_authenticate_invalid_password(db_session):
    assert authenticate_user(db_session, "mohammed.demo@mridtracker.demo", "WrongPass!1") is None


def test_role_guard(mohammed_ctx):
    with pytest.raises(AuthorizationError):
        require_role(mohammed_ctx, (UserRole.PROFESSIONAL,))
