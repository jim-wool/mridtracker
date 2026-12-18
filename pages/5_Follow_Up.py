from __future__ import annotations

import streamlit as st

from components.charts import render_pain_chart
from components.forms import questionnaire_form
from components.navigation import render_sidebar
from components.ui import render_disclaimer
from database.connection import get_db_session
from database.models import UserRole
from services.patient_service import list_patients
from services.questionnaire_service import list_entries, submit_followup_entry

st.set_page_config(page_title="Suivi & questionnaires — mridtracker", page_icon="📋", layout="wide")
auth = render_sidebar((UserRole.PATIENT, UserRole.PROFESSIONAL))
assert auth is not None

st.title("Suivi quotidien & historique")
render_disclaimer()

if auth.role == UserRole.PATIENT:
    assert auth.patient_id is not None
    target_patient_id = auth.patient_id
    data = questionnaire_form("patient_followup")
    if data is not None:
        with get_db_session() as session:
            submit_followup_entry(
                session,
                auth,
                patient_id=target_patient_id,
                pain_score=int(data["pain_score"]),
                general_condition=str(data["general_condition"]),
                recovery_progress=int(data["recovery_progress"]),
                symptoms_text=str(data["symptoms_text"] or ""),
            )
        st.success("Questionnaire enregistré.")
        st.rerun()
else:
    with get_db_session() as session:
        patients = list_patients(session, auth)
    if not patients:
        st.info("Aucun patient disponible.")
        st.stop()
    options = {f"{p.full_name} (#{p.id})": p.id for p in patients}
    target_patient_id = options[st.selectbox("Patient", list(options.keys()))]

with get_db_session() as session:
    entries = list_entries(session, auth, target_patient_id)

render_pain_chart(entries)
if entries:
    st.dataframe(
        [
            {
                "Date": e.entry_date.isoformat(),
                "Douleur": e.pain_score,
                "État": e.general_condition,
                "Progression": e.recovery_progress,
                "Symptômes": e.symptoms_text or "—",
            }
            for e in entries
        ],
        use_container_width=True,
    )
else:
    st.info("Aucune réponse enregistrée.")
