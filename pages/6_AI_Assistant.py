from __future__ import annotations

import streamlit as st
from sqlalchemy import select

from agent.base import ChatMessage, LLMProviderError
from agent.prompts import EMERGENCY_GUIDANCE_FR, FRENCH_ASSISTANT_SYSTEM_PROMPT
from agent.provider_factory import create_llm_provider
from agent.tools import execute_validated_tool, get_tool_declarations
from components.navigation import render_sidebar
from components.ui import render_disclaimer
from database.connection import get_db_session
from database.models import Conversation, Message, UserRole
from services.alert_service import create_contact_request_alert

st.set_page_config(page_title="Assistant IA — mridtracker", page_icon="🤖", layout="wide")
auth = render_sidebar((UserRole.PATIENT,))
assert auth is not None
assert auth.patient_id is not None

st.title("Assistant de suivi (français)")
render_disclaimer()

provider = create_llm_provider()
ok, status_msg = provider.check_connection()
st.caption(f"État Gemini : {status_msg}")

with get_db_session() as session:
    conv = session.scalar(
        select(Conversation).where(Conversation.patient_id == auth.patient_id).order_by(Conversation.id.desc())
    )
    if conv is None:
        conv = Conversation(patient_id=auth.patient_id, title="Conversation de suivi")
        session.add(conv)
        session.flush()
    conv_id = conv.id
    history = list(session.scalars(select(Message).where(Message.conversation_id == conv_id).order_by(Message.id)))

for msg in history:
    with st.chat_message("user" if msg.sender_role == "patient" else "assistant"):
        st.write(msg.content)

if st.button("Demander à l'équipe soignante de me rappeler"):
    with get_db_session() as session:
        create_contact_request_alert(
            session, auth, patient_id=auth.patient_id, reason="Demande depuis l'assistant IA."
        )
    st.success("Votre demande de contact a été transmise.")

prompt = st.chat_input("Décrivez votre douleur, vos symptômes ou vos questions...")
if prompt:
    emergency_words = ("douleur thoracique", "saignement", "essoufflement", "étouffement")
    is_emergency = any(w in prompt.lower() for w in emergency_words)

    with get_db_session() as session:
        session.add(Message(conversation_id=conv_id, sender_role="patient", content=prompt))

    if is_emergency:
        reply = EMERGENCY_GUIDANCE_FR
    elif not ok:
        reply = (
            "L'assistant IA est temporairement indisponible (offre gratuite ou clé non configurée). "
            "Vos informations restent accessibles via le questionnaire et les boutons de suivi."
        )
    else:
        chat_msgs = [
            ChatMessage(role="user" if m.sender_role == "patient" else "assistant", content=m.content)
            for m in history[-8:]
        ] + [ChatMessage(role="user", content=prompt)]
        try:
            resp = provider.generate_response(
                system_instruction=FRENCH_ASSISTANT_SYSTEM_PROMPT,
                messages=chat_msgs,
                tools=get_tool_declarations(),
            )
            tool_notes: list[str] = []
            if resp.tool_calls:
                with get_db_session() as session:
                    for tc in resp.tool_calls:
                        res = execute_validated_tool(
                            session,
                            auth,
                            tool_name=tc.name,
                            arguments=tc.arguments,
                            target_patient_id=auth.patient_id,
                        )
                        tool_notes.append(f"[Action enregistrée : {tc.name} -> {res}]")
            reply = resp.text or "Action enregistrée."
            if tool_notes:
                reply = reply + "\n\n" + "\n".join(tool_notes)
        except LLMProviderError as exc:
            reply = f"Assistant temporairement indisponible : {exc}"

    with get_db_session() as session:
        session.add(Message(conversation_id=conv_id, sender_role="assistant", content=reply))
    st.rerun()
