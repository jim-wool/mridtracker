from __future__ import annotations

import streamlit as st

from components.navigation import render_sidebar
from components.ui import render_disclaimer
from database.connection import get_db_session
from database.models import UserRole
from services.appointment_service import list_appointments
from services.patient_service import list_patients

st.set_page_config(page_title="Rendez-vous — mridtracker", page_icon="📅", layout="wide")
auth = render_sidebar((UserRole.PATIENT, UserRole.PROFESSIONAL))
assert auth is not None

st.title("Rendez-vous de suivi")
render_disclaimer()

with get_db_session() as session:
    if auth.role == UserRole.PATIENT:
        assert auth.patient_id is not None
        appts = list_appointments(session, auth, auth.patient_id)
    else:
        patients = list_patients(session, auth)
        appts = []
        for p in patients:
            appts.extend(list_appointments(session, auth, p.id))

if not appts:
    st.info("Aucun rendez-vous planifié.")
else:
    st.dataframe(
        [
            {
                "Patient #": a.patient_id,
                "Date/Heure": a.scheduled_at.strftime("%d/%m/%Y %H:%M"),
                "Type": a.appointment_type,
                "Lieu": a.location,
                "Statut": a.status.value,
            }
            for a in appts
        ],
        use_container_width=True,
    )
