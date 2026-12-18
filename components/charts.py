from __future__ import annotations

import pandas as pd
import streamlit as st

from database.models import FollowUpEntry


def render_pain_chart(entries: list[FollowUpEntry]) -> None:
    if not entries:
        st.info("Aucune donnée de suivi disponible pour le graphique.")
        return
    ordered = sorted(entries, key=lambda e: e.entry_date)
    df = pd.DataFrame(
        [
            {
                "Date": e.entry_date.isoformat(),
                "Douleur (0-10)": e.pain_score,
                "Progression (%)": e.recovery_progress if e.recovery_progress is not None else 0,
            }
            for e in ordered
        ]
    ).set_index("Date")
    st.line_chart(df["Douleur (0-10)"], height=240)
