from __future__ import annotations

from datetime import date, datetime, timedelta

from sqlalchemy import delete, select
from sqlalchemy.engine import Engine

from database.connection import engine, make_session_factory
from database.models import (
    AdherenceStatus,
    Alert,
    AlertSeverity,
    AlertStatus,
    Appointment,
    AppointmentStatus,
    Conversation,
    FollowUpEntry,
    FollowUpProgram,
    HealthcareProfessional,
    Hospitalization,
    MedicationLog,
    Message,
    Patient,
    Treatment,
    User,
    UserRole,
)
from utils.security import hash_password


def seed_demo_data(target_engine: Engine = engine, force_recreate: bool = False) -> dict[str, bool]:
    SessionFactory = make_session_factory(target_engine)
    session = SessionFactory()
    created = {"professional": False, "patient_mohammed": False}

    try:
        doc_email = "dr.alami@mridtracker.demo"
        patient_email = "mohammed.demo@mridtracker.demo"

        if force_recreate:
            for email in (patient_email, doc_email):
                existing = session.scalar(select(User).where(User.email == email))
                if existing is not None:
                    if existing.patient_profile is not None:
                        pid = existing.patient_profile.id
                        session.execute(delete(Alert).where(Alert.patient_id == pid))
                        session.execute(delete(MedicationLog).where(MedicationLog.patient_id == pid))
                        session.execute(delete(FollowUpEntry).where(FollowUpEntry.patient_id == pid))
                        session.execute(delete(FollowUpProgram).where(FollowUpProgram.patient_id == pid))
                        session.execute(delete(Appointment).where(Appointment.patient_id == pid))
                        session.execute(delete(Hospitalization).where(Hospitalization.patient_id == pid))
                        session.execute(delete(Treatment).where(Treatment.patient_id == pid))
                        convs = list(session.scalars(select(Conversation).where(Conversation.patient_id == pid)))
                        for c in convs:
                            session.execute(delete(Message).where(Message.conversation_id == c.id))
                        session.execute(delete(Conversation).where(Conversation.patient_id == pid))
                        session.execute(delete(Patient).where(Patient.id == pid))
                    if existing.professional_profile is not None:
                        session.execute(
                            delete(HealthcareProfessional).where(
                                HealthcareProfessional.id == existing.professional_profile.id
                            )
                        )
                    session.execute(delete(User).where(User.id == existing.id))
            session.flush()

        existing_doc = session.scalar(select(User).where(User.email == doc_email))
        existing_patient = session.scalar(select(User).where(User.email == patient_email))

        if existing_doc is None:
            doc_user = User(
                email=doc_email,
                password_hash=hash_password("DemoDoc!2026"),
                role=UserRole.PROFESSIONAL,
            )
            doc_profile = HealthcareProfessional(
                user=doc_user,
                full_name="Dr. Nadia Alami (Démo)",
                specialty="Chirurgie digestive",
                service_name="Unité post-opératoire A",
            )
            session.add(doc_user)
            session.flush()
            created["professional"] = True
        else:
            doc_profile = existing_doc.professional_profile

        if existing_patient is None:
            today = date.today()
            discharge_date = today - timedelta(days=2)

            patient_user = User(
                email=patient_email,
                password_hash=hash_password("DemoPatient!2026"),
                role=UserRole.PATIENT,
            )
            patient = Patient(
                user=patient_user,
                attending_professional=doc_profile,
                full_name="Mohammed Benali (Fictif)",
                date_of_birth=date(1978, 5, 14),
                phone_synthetic="+212 6 00 00 00 00",
                emergency_note="Données fictives de démonstration uniquement.",
            )
            session.add(patient_user)
            session.flush()

            hosp = Hospitalization(
                patient=patient,
                admission_date=today - timedelta(days=5),
                discharge_date=discharge_date,
                procedure_name="Cholécystectomie laparoscopique (fictive)",
                ward_or_unit="Chirurgie viscérale",
                discharge_summary="Sortie stable ; surveillance douleur et adhésion thérapeutique sur 7 jours.",
            )
            treatment = Treatment(
                patient=patient,
                medication_name="Paracétamol (fictif)",
                dosage="1000 mg",
                schedule_times="08:00, 16:00, 00:00",
                instructions="Prendre avec un verre d'eau ; ne pas dépasser la posologie prescrite.",
                start_date=discharge_date,
                end_date=discharge_date + timedelta(days=7),
                is_active=True,
            )
            program = FollowUpProgram(
                patient=patient,
                title="Suivi post-opératoire 7 jours",
                start_date=discharge_date,
                duration_days=7,
                is_active=True,
                recommendations="Marche légère quotidienne, questionnaire quotidien et signalement de fièvre.",
            )
            entry_j1 = FollowUpEntry(
                patient=patient,
                program=program,
                entry_date=today - timedelta(days=1),
                pain_score=3,
                general_condition="Correct",
                symptoms_text="Légère gêne au niveau des cicatrices.",
                recovery_progress=60,
            )
            entry_j2 = FollowUpEntry(
                patient=patient,
                program=program,
                entry_date=today,
                pain_score=7,
                general_condition="Inquiétant",
                symptoms_text="Douleur en hausse depuis ce matin.",
                recovery_progress=40,
            )
            session.add_all([hosp, treatment, program, entry_j1, entry_j2])
            session.flush()

            log_taken = MedicationLog(
                patient=patient,
                treatment=treatment,
                scheduled_for=datetime.combine(today, datetime.min.time()).replace(hour=8),
                status=AdherenceStatus.TAKEN,
                reported_at=datetime.now(),
                note="Pris à l'heure.",
            )
            log_missed = MedicationLog(
                patient=patient,
                treatment=treatment,
                scheduled_for=datetime.combine(today - timedelta(days=1), datetime.min.time()).replace(hour=16),
                status=AdherenceStatus.MISSED,
                reported_at=datetime.now(),
                note="Oubli signalé (démo).",
            )
            appointment = Appointment(
                patient=patient,
                scheduled_at=datetime.combine(today + timedelta(days=5), datetime.min.time()).replace(hour=10, minute=30),
                appointment_type="Contrôle chirurgical post-opératoire",
                location="Consultation externe - Bâtiment B",
                status=AppointmentStatus.SCHEDULED,
                notes="Apporter les réponses au questionnaire quotidien.",
            )
            conv = Conversation(
                patient=patient,
                title="Suivi J+2 (Démo)",
                summary="Douleur rapportée à 7/10 ; alerte règle démo générée.",
            )
            session.add_all([log_taken, log_missed, appointment, conv])
            session.flush()

            session.add_all(
                [
                    Message(
                        conversation=conv,
                        sender_role="assistant",
                        content="Bonjour Mohammed, comment évaluez-vous votre douleur aujourd'hui ?",
                    ),
                    Message(
                        conversation=conv,
                        sender_role="patient",
                        content="Ma douleur est montée à 7/10 ce matin.",
                    ),
                    Alert(
                        patient=patient,
                        followup_entry=entry_j2,
                        category="pain_increase",
                        description="Règle démo : douleur passée de 3/10 à 7/10 (à valider par un professionnel).",
                        severity=AlertSeverity.HIGH,
                        status=AlertStatus.NEW,
                    ),
                ]
            )
            created["patient_mohammed"] = True

        session.commit()
        return created
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
