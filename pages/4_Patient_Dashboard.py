from __future__ import annotations

import streamlit as st

from components.charts import render_pain_chart
from components.navigation import render_sidebar
from components.ui import render_disclaimer
from database.connection import get_db_session
from database.models import AdherenceStatus, UserRole
from services.followup_service import list_programs
from services.medication_service import adherence_rate, record_medication_adherence
from services.questionnaire_service import list_entries
from services.reminder_service import get_pending_reminders
from services.treatment_service import list_treatments

st.set_page_config(page_title="Mon suivi — mridtracker", page_icon="💙", layout="wide")
auth = render_sidebar((UserRole.PATIENT,))
assert auth is not None
assert auth.patient_id is not None

st.title(f"Bonjour, {auth.full_name}")
render_disclaimer()

with get_db_session() as session:
    programs = list_programs(session, auth, auth.patient_id)
    treatments = list_treatments(session, auth, auth.patient_id)
    entries = list_entries(session, auth, auth.patient_id)
    reminders = get_pending_reminders(session, auth, auth.patient_id)
    rate = adherence_rate(session, auth, auth.patient_id)

c1, c2, c3 = st.columns(3)
c1.metric("Adhésion médicaments", f"{rate}%")
c2.metric("Questionnaires remplis", len(entries))
c3.metric("Rappels actifs", len(reminders))

st.subheader("Programme de suivi en cours")
if programs:
    prog = programs[0]
    st.info(f"**{prog.title}** — {prog.duration_days} jours (à partir du {prog.start_date})")
    if prog.recommendations:
        st.write(prog.recommendations)
else:
    st.info("Aucun programme actif pour le moment.")

st.subheader("Rappels")
for r in reminders:
    st.write(f"- **{r.title}** ({r.due_label})")

st.subheader("Traitements et déclaration de prise")
for t in treatments:
    col_a, col_b, col_c = st.columns([3, 1, 1])
    col_a.write(f"**{t.medication_name}** {t.dosage} — {t.schedule_times}")
    if col_b.button("Pris", key=f"taken_{t.id}"):
        with get_db_session() as session:
            record_medication_adherence(
                session, auth, patient_id=auth.patient_id, treatment_id=t.id, status=AdherenceStatus.TAKEN
            )
        st.success("Prise enregistrée.")
        st.rerun()
    if col_c.button("Oublié", key=f"missed_{t.id}"):
        with get_db_session() as session:
            record_medication_adherence(
                session, auth, patient_id=auth.patient_id, treatment_id=t.id, status=AdherenceStatus.MISSED
            )
        st.warning("Oubli signalé.")
        st.rerun()

st.subheader("Évolution de la douleur")
render_pain_chart(entries)
