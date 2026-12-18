from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime

from sqlalchemy.orm import Session

from database.models import AppointmentStatus, FollowUpEntry
from services.appointment_service import list_appointments
from services.auth_service import AuthContext
from services.questionnaire_service import list_entries
from services.treatment_service import list_treatments


@dataclass(frozen=True)
class ReminderItem:
    category: str
    title: str
    due_label: str
    urgency: str


def get_pending_reminders(session: Session, ctx: AuthContext, patient_id: int) -> list[ReminderItem]:
    reminders: list[ReminderItem] = []
    today = date.today()
    now = datetime.now()

    treatments = [t for t in list_treatments(session, ctx, patient_id) if t.is_active]
    for t in treatments:
        reminders.append(
            ReminderItem(
                category="medication",
                title=f"Prise : {t.medication_name} ({t.dosage})",
                due_label=f"Horaires : {t.schedule_times}",
                urgency="medium",
            )
        )

    entries: list[FollowUpEntry] = list_entries(session, ctx, patient_id)
    has_today_entry = any(e.entry_date == today for e in entries)
    if not has_today_entry:
        reminders.append(
            ReminderItem(
                category="questionnaire",
                title="Questionnaire quotidien de suivi",
                due_label="À compléter aujourd'hui",
                urgency="high",
            )
        )

    appts = list_appointments(session, ctx, patient_id)
    for appt in appts:
        if appt.status == AppointmentStatus.SCHEDULED and appt.scheduled_at >= now:
            reminders.append(
                ReminderItem(
                    category="appointment",
                    title=f"Rendez-vous : {appt.appointment_type}",
                    due_label=appt.scheduled_at.strftime("%d/%m/%Y %H:%M"),
                    urgency="low",
                )
            )

    return reminders
