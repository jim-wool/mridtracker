from __future__ import annotations

import streamlit as st

from components.navigation import render_sidebar
from components.ui import alert_status_label, render_disclaimer, severity_badge
from database.connection import get_db_session
from database.models import AlertStatus, UserRole
from services.alert_service import list_alerts, update_alert_status

st.set_page_config(page_title="Alertes — mridtracker", page_icon="🚨", layout="wide")
auth = render_sidebar((UserRole.PROFESSIONAL,))
assert auth is not None

st.title("Alertes déterministes (règles de démonstration)")
render_disclaimer()

filter_choice = st.selectbox("Filtrer par statut", ["Toutes", "Nouvelles", "Examinées", "Résolues"])
status_map = {
    "Toutes": None,
    "Nouvelles": AlertStatus.NEW,
    "Examinées": AlertStatus.REVIEWED,
    "Résolues": AlertStatus.RESOLVED,
}

with get_db_session() as session:
    alerts = list_alerts(session, auth, status=status_map[filter_choice])

if not alerts:
    st.info("Aucune alerte pour ce filtre.")
else:
    for alert in alerts:
        with st.container(border=True):
            st.write(
                f"{severity_badge(alert.severity)} — **Patient #{alert.patient_id}** — "
                f"Statut : `{alert_status_label(alert.status)}`"
            )
            st.write(alert.description)
            c1, c2 = st.columns(2)
            if c1.button("Marquer examinée", key=f"rev_{alert.id}"):
                with get_db_session() as session:
                    update_alert_status(session, auth, alert_id=alert.id, status=AlertStatus.REVIEWED)
                st.rerun()
            if c2.button("Résoudre", key=f"res_{alert.id}"):
                with get_db_session() as session:
                    update_alert_status(session, auth, alert_id=alert.id, status=AlertStatus.RESOLVED)
                st.rerun()
