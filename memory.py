"""Session-scoped conversation memory for TravelMate AI.

No files, databases, or external stores are used. Streamlit owns this state for
one browser session, and New Chat starts a clean conversation.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import streamlit as st


MAX_MESSAGES = 16
MAX_CONTEXT_CHARS = 18_000


def initialize_memory() -> None:
    """Create conversation state once per Streamlit browser session."""
    if "travelmate_messages" not in st.session_state:
        st.session_state.travelmate_messages = []
    if "travelmate_last_activity" not in st.session_state:
        st.session_state.travelmate_last_activity = []
    if "travelmate_last_artifacts" not in st.session_state:
        st.session_state.travelmate_last_artifacts = []


def add_message(role: str, content: str, **metadata: Any) -> dict[str, Any]:
    """Append one chat message and return the stored object."""
    if role not in {"user", "assistant"}:
        raise ValueError("Message role must be 'user' or 'assistant'.")
    message = {
        "role": role,
        "content": str(content),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        **metadata,
    }
    st.session_state.travelmate_messages.append(message)
    return message


def clear_memory() -> None:
    """Clear only the active conversation and its associated activity."""
    st.session_state.travelmate_messages = []
    st.session_state.travelmate_last_activity = []
    st.session_state.travelmate_last_artifacts = []


def build_conversation_context(messages: list[dict[str, Any]] | None = None) -> str:
    """Return a bounded, plain-text window of the current conversation."""
    source = messages if messages is not None else st.session_state.travelmate_messages
    recent = source[-MAX_MESSAGES:]
    blocks: list[str] = []
    for item in recent:
        role = "USER" if item.get("role") == "user" else "TRAVELMATE"
        content = str(item.get("content", "")).strip()
        if content:
            blocks.append(f"{role}: {content}")

    context = "\n\n".join(blocks)
    if len(context) > MAX_CONTEXT_CHARS:
        context = context[-MAX_CONTEXT_CHARS:]
    return context or "No earlier messages in this conversation."


def visible_messages() -> list[dict[str, Any]]:
    """Return a shallow copy for safe UI iteration."""
    return list(st.session_state.travelmate_messages)
