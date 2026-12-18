from __future__ import annotations

import streamlit as st

from database.models import AlertSeverity, AlertStatus


def render_disclaimer() -> None:
    st.caption(
        "Démonstration académique — Données fictives uniquement. "
        "Cet outil ne remplace pas un avis médical professionnel."
    )


def severity_badge(severity: AlertSeverity) -> str:
    mapping = {
        AlertSeverity.LOW: "🟢 Faible",
        AlertSeverity.MEDIUM: "🟡 Modérée",
        AlertSeverity.HIGH: "🟠 Élevée",
        AlertSeverity.CRITICAL: "🔴 Critique",
    }
    return mapping.get(severity, severity.value)


def alert_status_label(status: AlertStatus) -> str:
    mapping = {
        AlertStatus.NEW: "Nouvelle",
        AlertStatus.REVIEWED: "Examinée",
        AlertStatus.RESOLVED: "Résolue",
    }
    return mapping.get(status, status.value)
