from __future__ import annotations

import streamlit as st


def questionnaire_form(key_prefix: str = "q") -> dict[str, object] | None:
    with st.form(f"{key_prefix}_form"):
        pain_score = st.slider("Niveau de douleur (0 = aucune, 10 = maximale)", 0, 10, 3)
        general_condition = st.selectbox(
            "État général",
            ["Bon", "Correct", "Fatigué", "Inquiétant"],
        )
        recovery_progress = st.slider("Progression perçue (%)", 0, 100, 60)
        symptoms_text = st.text_area("Symptômes ou remarques (optionnel)")
        submitted = st.form_submit_button("Enregistrer le questionnaire")
    if not submitted:
        return None
    return {
        "pain_score": pain_score,
        "general_condition": general_condition,
        "recovery_progress": recovery_progress,
        "symptoms_text": symptoms_text,
    }
