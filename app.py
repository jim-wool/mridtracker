from __future__ import annotations

import streamlit as st
from sqlalchemy import func, select

from components.navigation import get_current_auth, render_sidebar
from components.ui import render_disclaimer
from database.connection import get_db_session
from database.init_db import init_db
from database.models import Alert, FollowUpProgram, Patient, User
from database.seed import seed_demo_data
from utils.config import get_config

st.set_page_config(page_title="mridtracker", page_icon="🩺", layout="wide")


@st.cache_resource
def _bootstrap_db() -> str:
    init_db(seed=True)
    return "ready"


def main() -> None:
    _bootstrap_db()
    auth = render_sidebar()
    config = get_config()

    st.title("mridtracker")
    st.caption("Suivi post-hospitalisation — Application complète (données fictives uniquement)")
    render_disclaimer()

    with get_db_session() as session:
        user_count = session.scalar(select(func.count(User.id))) or 0
        patient_count = session.scalar(select(func.count(Patient.id))) or 0
        program_count = session.scalar(select(func.count(FollowUpProgram.id))) or 0
        alert_count = session.scalar(select(func.count(Alert.id))) or 0

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Utilisateurs", user_count)
    c2.metric("Patients (fictifs)", patient_count)
    c3.metric("Programmes", program_count)
    c4.metric("Alertes", alert_count)

    st.info(
        f"LLM : `{config.llm_provider}` / `{config.gemini_model}` — "
        f"Clé configurée : `{'oui' if config.gemini_api_key else 'non'}`."
    )

    if auth is None:
        st.page_link("pages/1_Login.py", label="Aller à la page de connexion")
    else:
        if auth.role.value == "professional":
            st.page_link("pages/2_Doctor_Dashboard.py", label="Ouvrir le tableau de bord médecin")
        else:
            st.page_link("pages/4_Patient_Dashboard.py", label="Ouvrir mon espace patient")

    if st.button("Réinitialiser le scénario démo (Mohammed)"):
        seed_demo_data(force_recreate=True)
        _bootstrap_db.clear()
        st.success("Scénario démo recréé.")
        st.rerun()


if __name__ == "__main__":
    main()
