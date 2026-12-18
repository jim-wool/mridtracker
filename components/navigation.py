from __future__ import annotations

import streamlit as st

from database.models import UserRole
from services.auth_service import AuthContext


def get_current_auth() -> AuthContext | None:
    auth = st.session_state.get("auth_context")
    return auth if isinstance(auth, AuthContext) else None


def logout() -> None:
    st.session_state.pop("auth_context", None)
    st.rerun()


def render_sidebar(required_roles: tuple[UserRole, ...] | None = None) -> AuthContext | None:
    auth = get_current_auth()
    with st.sidebar:
        st.markdown("### 🩺 mridtracker")
        if auth is None:
            st.info("Non connecté.")
            st.page_link("pages/1_Login.py", label="Connexion")
            if required_roles is not None:
                st.warning("Veuillez vous connecter pour accéder à cette page.")
                st.stop()
            return None

        role_label = "Professionnel" if auth.role == UserRole.PROFESSIONAL else "Patient"
        st.success(f"{auth.full_name} ({role_label})")

        if auth.role == UserRole.PROFESSIONAL:
            st.page_link("pages/2_Doctor_Dashboard.py", label="Tableau de bord médecin")
            st.page_link("pages/3_Patient_Management.py", label="Gestion des patients")
            st.page_link("pages/5_Follow_Up.py", label="Suivi & questionnaires")
            st.page_link("pages/7_Alerts.py", label="Alertes")
            st.page_link("pages/8_Appointments.py", label="Rendez-vous")
        else:
            st.page_link("pages/4_Patient_Dashboard.py", label="Mon suivi")
            st.page_link("pages/5_Follow_Up.py", label="Questionnaire & symptômes")
            st.page_link("pages/6_AI_Assistant.py", label="Assistant IA")
            st.page_link("pages/8_Appointments.py", label="Mes rendez-vous")

        st.divider()
        if st.button("Déconnexion", use_container_width=True):
            logout()

    if required_roles is not None and auth.role not in required_roles:
        st.error("Accès refusé : rôle insuffisant pour cette page.")
        st.stop()

    return auth
