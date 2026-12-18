from __future__ import annotations

from sqlalchemy.orm import Session

from database.models import AdherenceStatus, UserRole
from services.alert_service import create_contact_request_alert
from services.appointment_service import list_appointments
from services.auth_service import AuthContext, AuthorizationError
from services.followup_service import list_programs
from services.medication_service import record_medication_adherence
from services.questionnaire_service import submit_followup_entry
from services.treatment_service import list_treatments

ALLOWED_TOOLS: tuple[str, ...] = (
    "get_followup_summary",
    "get_upcoming_appointments",
    "save_symptom_report",
    "record_medication_adherence",
    "request_healthcare_contact",
)


def get_tool_declarations() -> list[dict[str, object]]:
    return [
        {
            "function_declarations": [
                {
                    "name": "get_followup_summary",
                    "description": "Récupère le programme de suivi actif et les traitements du patient.",
                    "parameters": {"type": "OBJECT", "properties": {}},
                },
                {
                    "name": "get_upcoming_appointments",
                    "description": "Récupère les rendez-vous du patient.",
                    "parameters": {"type": "OBJECT", "properties": {}},
                },
                {
                    "name": "save_symptom_report",
                    "description": "Enregistre un rapport de douleur et de symptômes (score 0-10).",
                    "parameters": {
                        "type": "OBJECT",
                        "properties": {
                            "pain_score": {"type": "INTEGER"},
                            "general_condition": {"type": "STRING"},
                            "symptoms_text": {"type": "STRING"},
                        },
                        "required": ["pain_score", "general_condition"],
                    },
                },
                {
                    "name": "record_medication_adherence",
                    "description": "Enregistre la prise ou l'oubli d'un médicament (taken ou missed).",
                    "parameters": {
                        "type": "OBJECT",
                        "properties": {
                            "treatment_id": {"type": "INTEGER"},
                            "status": {"type": "STRING"},
                            "note": {"type": "STRING"},
                        },
                        "required": ["treatment_id", "status"],
                    },
                },
                {
                    "name": "request_healthcare_contact",
                    "description": "Demande à l'équipe soignante de contacter le patient.",
                    "parameters": {
                        "type": "OBJECT",
                        "properties": {"reason": {"type": "STRING"}},
                        "required": ["reason"],
                    },
                },
            ]
        }
    ]


def execute_validated_tool(
    session: Session,
    ctx: AuthContext,
    *,
    tool_name: str,
    arguments: dict[str, object],
    target_patient_id: int,
) -> dict[str, object]:
    if tool_name not in ALLOWED_TOOLS:
        raise AuthorizationError(f"Outil non autorisé : {tool_name}")
    if ctx.role != UserRole.PATIENT or ctx.patient_id != target_patient_id:
        raise AuthorizationError("Identité patient ou permissions invalides pour l'outil.")

    if tool_name == "get_followup_summary":
        programs = list_programs(session, ctx, target_patient_id)
        treatments = list_treatments(session, ctx, target_patient_id)
        return {
            "programs": [p.title for p in programs],
            "treatments": [{"id": t.id, "name": t.medication_name, "schedule": t.schedule_times} for t in treatments],
        }

    if tool_name == "get_upcoming_appointments":
        appts = list_appointments(session, ctx, target_patient_id)
        return {
            "appointments": [
                {"type": a.appointment_type, "scheduled_at": a.scheduled_at.isoformat(), "location": a.location}
                for a in appts
            ]
        }

    if tool_name == "save_symptom_report":
        raw_pain = arguments.get("pain_score")
        if not isinstance(raw_pain, int) or isinstance(raw_pain, bool):
            raise ValueError("pain_score doit être un entier.")
        condition = str(arguments.get("general_condition") or "").strip()
        if not condition:
            raise ValueError("general_condition est requis.")
        symptoms = str(arguments.get("symptoms_text") or "").strip() or None
        entry = submit_followup_entry(
            session,
            ctx,
            patient_id=target_patient_id,
            pain_score=raw_pain,
            general_condition=condition,
            symptoms_text=symptoms,
        )
        return {"entry_id": entry.id, "pain_score": entry.pain_score}

    if tool_name == "record_medication_adherence":
        raw_tid = arguments.get("treatment_id")
        if not isinstance(raw_tid, int) or isinstance(raw_tid, bool):
            raise ValueError("treatment_id doit être un entier.")
        status_str = str(arguments.get("status") or "").lower().strip()
        if status_str not in ("taken", "missed"):
            raise ValueError("status doit être 'taken' ou 'missed'.")
        status = AdherenceStatus.TAKEN if status_str == "taken" else AdherenceStatus.MISSED
        note = str(arguments.get("note") or "").strip() or None
        log = record_medication_adherence(
            session,
            ctx,
            patient_id=target_patient_id,
            treatment_id=raw_tid,
            status=status,
            note=note,
        )
        return {"log_id": log.id, "status": log.status.value}

    if tool_name == "request_healthcare_contact":
        reason = str(arguments.get("reason") or "").strip()
        if not reason:
            raise ValueError("reason est requis.")
        alert = create_contact_request_alert(session, ctx, patient_id=target_patient_id, reason=reason)
        return {"alert_id": alert.id, "status": alert.status.value}

    raise AuthorizationError(f"Outil non géré : {tool_name}")
