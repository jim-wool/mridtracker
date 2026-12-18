from __future__ import annotations

import streamlit as st
from sqlalchemy import func, select

from components.navigation import render_sidebar
from components.ui import render_disclaimer, severity_badge
from database.connection import get_db_session
from database.models import Alert, AlertStatus, Appointment, AppointmentStatus, FollowUpProgram, UserRole
from services.alert_service import list_alerts
from services.patient_service import list_patients

st.set_page_config(page_title="Tableau de bord médecin — mridtracker", page_icon="🩺", layout="wide")
auth = render_sidebar((UserRole.PROFESSIONAL,))
assert auth is not None

st.title("Tableau de bord — Professionnel de santé")
render_disclaimer()

with get_db_session() as session:
    patients = list_patients(session, auth)
    new_alerts = list_alerts(session, auth, status=AlertStatus.NEW)
    active_programs = session.scalar(
        select(func.count(FollowUpProgram.id)).where(FollowUpProgram.is_active.is_(True))
    ) or 0
    upcoming_appts = session.scalar(
        select(func.count(Appointment.id)).where(Appointment.status == AppointmentStatus.SCHEDULED)
    ) or 0

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Patients suivis", len(patients))
    c2.metric("Programmes actifs", active_programs)
    c3.metric("Nouvelles alertes", len(new_alerts))
    c4.metric("Rendez-vous planifiés", upcoming_appts)

    st.subheader("Alertes récentes à examiner")
    if not new_alerts:
        st.info("Aucune nouvelle alerte.")
    else:
        for alert in new_alerts[:10]:
            st.warning(f"{severity_badge(alert.severity)} — Patient #{alert.patient_id} : {alert.description}")
