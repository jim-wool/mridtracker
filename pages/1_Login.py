from __future__ import annotations

import streamlit as st

from components.navigation import render_sidebar
from components.ui import render_disclaimer
from database.connection import get_db_session
from database.init_db import init_db
from services.auth_service import authenticate_user

st.set_page_config(page_title="Connexion — mridtracker", page_icon="🔐", layout="centered")
init_db(seed=True)
render_sidebar()

st.title("Connexion — mridtracker")
render_disclaimer()

with st.form("login_form"):
    email = st.text_input("Adresse e-mail")
    password = st.text_input("Mot de passe", type="password")
    submitted = st.form_submit_button("Se connecter")

if submitted:
    with get_db_session() as session:
        ctx = authenticate_user(session, email, password)
    if ctx is None:
        st.error("Identifiants invalides.")
    else:
        st.session_state["auth_context"] = ctx
        st.success(f"Bienvenue, {ctx.full_name}.")
        if ctx.role.value == "professional":
            st.switch_page("pages/2_Doctor_Dashboard.py")
        else:
            st.switch_page("pages/4_Patient_Dashboard.py")

with st.expander("Comptes de démonstration (fictifs)"):
    st.code(
        "Médecin : dr.alami@mridtracker.demo / DemoDoc!2026\n"
        "Patient : mohammed.demo@mridtracker.demo / DemoPatient!2026"
    )
