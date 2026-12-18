from __future__ import annotations

from datetime import date, datetime, time

import streamlit as st

from components.navigation import render_sidebar
from components.ui import render_disclaimer
from database.connection import get_db_session
from database.models import UserRole
from services.appointment_service import create_appointment
from services.followup_service import create_followup_program
from services.hospitalization_service import create_hospitalization, list_hospitalizations
from services.patient_service import list_patients, register_patient
from services.treatment_service import create_treatment, list_treatments

st.set_page_config(page_title="Gestion des patients — mridtracker", page_icon="👥", layout="wide")
auth = render_sidebar((UserRole.PROFESSIONAL,))
assert auth is not None

st.title("Gestion des patients")
render_disclaimer()

tab_list, tab_create, tab_details = st.tabs(["Liste", "Nouveau patient", "Dossier & prescriptions"])

with tab_list:
    with get_db_session() as session:
        patients = list_patients(session, auth)
        if not patients:
            st.info("Aucun patient enregistré.")
        else:
            st.dataframe(
                [
                    {
                        "ID": p.id,
                        "Nom": p.full_name,
                        "Naissance": p.date_of_birth.isoformat(),
                        "Téléphone (démo)": p.phone_synthetic or "—",
                    }
                    for p in patients
                ],
                use_container_width=True,
            )

with tab_create:
    with st.form("register_patient_form"):
        full_name = st.text_input("Nom complet (fictif)")
        email = st.text_input("E-mail de connexion")
        password = st.text_input("Mot de passe initial (min. 8 caractères)", type="password")
        dob = st.date_input("Date de naissance", value=date(1985, 1, 1))
        phone = st.text_input("Téléphone fictif", value="+212 6 00 00 00 00")
        note = st.text_area("Note d'urgence / remarque")
        submitted = st.form_submit_button("Enregistrer le patient")
    if submitted:
        try:
            with get_db_session() as session:
                patient = register_patient(
                    session,
                    auth,
                    full_name=full_name,
                    email=email,
                    password=password,
                    date_of_birth=dob,
                    phone_synthetic=phone,
                    emergency_note=note,
                )
            st.success(f"Patient enregistré : {patient.full_name}")
        except Exception as exc:
            st.error(str(exc))

with tab_details:
    with get_db_session() as session:
        patients = list_patients(session, auth)
        patient_map = {f"{p.full_name} (#{p.id})": p.id for p in patients}

    if not patient_map:
        st.info("Sélectionnez un patient après en avoir enregistré un.")
    else:
        selected_label = st.selectbox("Patient", list(patient_map.keys()))
        pid = patient_map[selected_label]

        with get_db_session() as session:
            hosps = list_hospitalizations(session, auth, pid)
            treats = list_treatments(session, auth, pid)

        st.markdown("#### Hospitalisations")
        for h in hosps:
            st.write(f"- {h.procedure_name} ({h.ward_or_unit}) — sortie : {h.discharge_date}")

        with st.form("add_hosp_form"):
            adm = st.date_input("Entrée", value=date.today(), key="adm")
            dis = st.date_input("Sortie", value=date.today(), key="dis")
            proc = st.text_input("Intervention chirurgicale")
            ward = st.text_input("Service / unité", value="Chirurgie")
            summary = st.text_area("Résumé de sortie")
            if st.form_submit_button("Ajouter l'hospitalisation"):
                try:
                    with get_db_session() as session:
                        create_hospitalization(
                            session,
                            auth,
                            patient_id=pid,
                            admission_date=adm,
                            discharge_date=dis,
                            procedure_name=proc,
                            ward_or_unit=ward,
                            discharge_summary=summary,
                        )
                    st.success("Hospitalisation enregistrée.")
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))

        st.markdown("#### Traitements")
        for t in treats:
            st.write(f"- {t.medication_name} {t.dosage} ({t.schedule_times})")

        with st.form("add_treat_form"):
            med = st.text_input("Médicament")
            dosage = st.text_input("Posologie", value="500 mg")
            sched = st.text_input("Horaires", value="08:00, 20:00")
            instr = st.text_input("Consignes")
            if st.form_submit_button("Ajouter le traitement"):
                try:
                    with get_db_session() as session:
                        create_treatment(
                            session,
                            auth,
                            patient_id=pid,
                            medication_name=med,
                            dosage=dosage,
                            schedule_times=sched,
                            start_date=date.today(),
                            instructions=instr,
                        )
                    st.success("Traitement ajouté.")
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))

        st.markdown("#### Programme de suivi & rendez-vous")
        with st.form("add_prog_form"):
            title = st.text_input("Titre du programme", value="Suivi post-opératoire 7 jours")
            duration = st.number_input("Durée (jours)", min_value=1, max_value=90, value=7)
            recs = st.text_area("Recommandations")
            if st.form_submit_button("Créer le programme"):
                try:
                    with get_db_session() as session:
                        create_followup_program(
                            session,
                            auth,
                            patient_id=pid,
                            title=title,
                            start_date=date.today(),
                            duration_days=int(duration),
                            recommendations=recs,
                        )
                    st.success("Programme créé.")
                except Exception as exc:
                    st.error(str(exc))

        with st.form("add_appt_form"):
            appt_date = st.date_input("Date du RDV", value=date.today(), key="appt_d")
            appt_time = st.time_input("Heure", value=time(10, 0), key="appt_t")
            appt_type = st.text_input("Type de consultation", value="Contrôle post-opératoire")
            appt_loc = st.text_input("Lieu", value="Consultation externe")
            if st.form_submit_button("Planifier le RDV"):
                try:
                    with get_db_session() as session:
                        create_appointment(
                            session,
                            auth,
                            patient_id=pid,
                            scheduled_at=datetime.combine(appt_date, appt_time),
                            appointment_type=appt_type,
                            location=appt_loc,
                        )
                    st.success("Rendez-vous planifié.")
                except Exception as exc:
                    st.error(str(exc))
