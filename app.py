"""TravelMate AI — Streamlit entry point."""

from __future__ import annotations

import hashlib
import html
import re
from typing import Any

import folium
import streamlit as st
from streamlit_folium import st_folium

from agent import run_travel_agent
from memory import add_message, build_conversation_context, clear_memory, initialize_memory, visible_messages


APP_TITLE = "TravelMate AI"
MODEL_OPTIONS = {
    "Gemini Hydrogen · Fast everyday agent": "gemini-4-hydrogen",
    "Gemini Helium · General-purpose agent": "gemini-helium",
    "Gemini Neon · Advanced reasoning": "gemini-4-neon",
}

st.set_page_config(
    page_title=f"{APP_TITLE} | Intelligent Travel Planner",
    page_icon="🧭",
    layout="wide",
    initial_sidebar_state="expanded",
)


CUSTOM_CSS = r"""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@400;500;600;700;800&display=swap');
:root { --tm-ink:#17233b; --tm-muted:#6e7b91; --tm-teal:#0f8278; --tm-teal-dark:#08665f; --tm-bg:#f5f8fb; --tm-line:#e7edf2; }
html, body, [class*="css"] { font-family:'DM Sans',sans-serif; }
.stApp { background:linear-gradient(180deg,#f8fbfc 0%,#f5f7fb 100%); color:var(--tm-ink); }
.block-container { max-width:1220px; padding-top:1.55rem; padding-bottom:3rem; }
[data-testid="stSidebar"] { background:#ffffff; border-right:1px solid #e8eef2; }
[data-testid="stSidebar"] .block-container { padding-top:1.25rem; }
.tm-brand { display:flex; align-items:center; gap:12px; padding:5px 3px 19px; }
.tm-brand-icon { width:44px; height:44px; border-radius:15px; display:flex; align-items:center; justify-content:center; color:white; font-size:23px; background:linear-gradient(145deg,#18a99b,#076a63); box-shadow:0 9px 22px rgba(15,130,120,.2); }
.tm-brand-name { color:#14243a; font-family:'Manrope',sans-serif; font-weight:800; font-size:17px; letter-spacing:-.5px; line-height:1.15; }
.tm-brand-sub { color:#8290a2; font-size:11px; margin-top:3px; }
.tm-sidebar-label { color:#75849a; text-transform:uppercase; letter-spacing:1.05px; font-size:10px; font-weight:700; margin:18px 0 8px; }
.tm-status { background:#f4f8f8; border:1px solid #e5efee; border-radius:12px; padding:10px 11px; margin:7px 0; font-size:12px; color:#33465c; }
.tm-status small { color:#8290a2; display:block; font-size:10px; margin-top:3px; }
.tm-pill { display:inline-flex; align-items:center; gap:6px; border-radius:30px; background:#e8f7f3; color:#08796e; font-size:11px; font-weight:700; padding:5px 10px; }
.tm-hero { text-align:center; padding:36px 12px 22px; }
.tm-hero-kicker { display:inline-flex; border:1px solid #dcece9; border-radius:30px; padding:6px 12px; color:#0b7d73; background:#f0faf8; font-size:11px; font-weight:700; letter-spacing:.3px; }
.tm-hero h1 { font-family:'Manrope',sans-serif; font-size:clamp(30px,4vw,43px); line-height:1.15; color:#14233a; letter-spacing:-1.7px; margin:16px 0 9px; font-weight:800; }
.tm-hero p { font-size:15px; color:#738198; max-width:670px; margin:0 auto; line-height:1.65; }
.tm-card { background:#fff; border:1px solid #e7edf1; border-radius:17px; padding:17px 18px; box-shadow:0 5px 18px rgba(18,38,63,.035); height:100%; }
.tm-card h4 { font-family:'Manrope',sans-serif; font-size:14px; color:#24344d; margin:0 0 7px; }
.tm-card p { color:#738198; font-size:12px; line-height:1.55; margin:0; }
.tm-card-icon { font-size:20px; margin-bottom:9px; }
.tm-section-title { font-family:'Manrope',sans-serif; font-size:14px; font-weight:800; color:#25354e; margin:14px 0 9px; }
.tm-chat-note { background:#f0faf8; border:1px solid #dcefeb; color:#44716d; border-radius:12px; padding:10px 13px; font-size:12px; margin:8px 0 14px; }
[data-testid="stChatMessage"] { background:transparent; border:0; padding-top:8px; padding-bottom:8px; }
[data-testid="stChatMessage"] [data-testid="stMarkdownContainer"] { color:#27364d; line-height:1.72; }
[data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]) { background:transparent; }
.stChatMessage [data-testid="stMarkdownContainer"] h1, .stChatMessage [data-testid="stMarkdownContainer"] h2, .stChatMessage [data-testid="stMarkdownContainer"] h3 { font-family:'Manrope',sans-serif; color:#1b2d45; }
.stButton button { border-radius:12px; font-weight:600; min-height:42px; }
.stButton button[kind="primary"] { background:linear-gradient(135deg,#12978b,#08776e); border:0; color:white; }
.stButton button[kind="secondary"] { border:1px solid #e2e9ed; color:#33455d; background:white; }
.stTextInput input, .stSelectbox div[data-baseweb="select"] { border-radius:10px; }
.stTextInput label, .stSelectbox label { font-size:12px; font-weight:600; color:#4e5f75; }
.stChatInput textarea { border-radius:16px !important; border:1px solid #dfe8ec !important; }
[data-testid="stExpander"] { border:1px solid #e5ebef; border-radius:13px; background:#fff; }
[data-testid="stMetric"] { background:#f8fbfc; border:1px solid #eaf0f2; padding:12px 14px; border-radius:13px; }
[data-testid="stMetricLabel"] { font-size:11px; color:#718096; }
[data-testid="stMetricValue"] { font-family:'Manrope',sans-serif; font-size:24px; color:#19334d; }
.tm-source { border:1px solid #e8edf1; border-radius:12px; padding:12px 13px; background:#fff; margin:7px 0; }
.tm-source a { font-weight:700; color:#087c72; text-decoration:none; font-size:13px; }
.tm-source div { color:#7c899b; font-size:11px; line-height:1.5; margin-top:5px; }
.tm-weather-label { font-size:11px; color:#8290a2; text-transform:uppercase; letter-spacing:.8px; font-weight:700; }
.tm-weather-main { font-family:'Manrope',sans-serif; font-size:27px; font-weight:800; color:#20364e; }
.tm-activity { border-left:3px solid #cfe9e4; padding:3px 0 5px 12px; margin:9px 0; }
.tm-activity strong { color:#304258; font-size:12px; }
.tm-activity p { color:#7c899b; font-size:11px; margin:3px 0 0; }
.tm-footer { text-align:center; font-size:10px; color:#98a3b2; padding:24px 0 4px; }
hr { border-color:#eaf0f2; }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

initialize_memory()


def _key_fingerprint(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest() if value else ""


def _redact_error(exc: Exception, secrets: list[str]) -> str:
    text = str(exc).replace("\n", " ").strip()
    for secret in secrets:
        if secret:
            text = text.replace(secret, "[redacted]")
    if len(text) > 230:
        text = text[:227] + "..."
    return f"{type(exc).__name__}: {text}" if text else type(exc).__name__


def _validate_gemini(api_key: str, model_name: str) -> tuple[bool, str]:
    """Perform a real, minimal Gemini generation request."""
    if not api_key.strip():
        return False, "Enter a Gemini API key first."
    try:
        from google import genai

        client = genai.Client(api_key=api_key.strip())
        response = client.models.generate_content(
            model=model_name,
            contents="Reply with exactly the word OK.",
        )
        if not getattr(response, "text", None):
            return False, "Gemini responded, but no text was returned. Check model access and try again."
        return True, "Gemini API connected and a test generation succeeded."
    except Exception as exc:
        return False, _redact_error(exc, [api_key])


def _validate_tavily(api_key: str) -> tuple[bool, str]:
    """Perform a real one-result Tavily search request."""
    if not api_key.strip():
        return False, "Enter a Tavily API key first."
    try:
        from tavily import TavilyClient

        client = TavilyClient(api_key=api_key.strip())
        response = client.search(
            "official visitor information for travel destinations",
            search_depth="basic",
            max_results=1,
            topic="general",
        )
        if not isinstance(response, dict):
            return False, "Tavily returned an unexpected response format."
        return True, "Tavily API connected and a test search succeeded."
    except Exception as exc:
        return False, _redact_error(exc, [api_key])


def _render_welcome() -> None:
    st.markdown(
        """
        <div class="tm-hero">
          <div class="tm-hero-kicker">✦ YOUR AI TRAVEL COMPANION</div>
          <h1>Where would you like<br>to go next?</h1>
          <p>Explore destinations, check the forecast, and shape a thoughtful itinerary —
          all through a natural conversation with your travel-planning agent.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    prompts = [
        ("🗺️", "Plan my trip", "Plan a 3-day trip to Islamabad. I enjoy history and nature."),
        ("🏛️", "Find attractions", "Find popular historical places and attractions in Lahore."),
        ("🌤️", "Check weather", "Check the current weather and 5-day forecast for Murree."),
        ("🧳", "Build an itinerary", "Create a relaxed 2-day itinerary for Karachi."),
    ]
    cols = st.columns(4, gap="small")
    for index, (emoji, title, prompt) in enumerate(prompts):
        with cols[index]:
            st.markdown(
                f'<div class="tm-card"><div class="tm-card-icon">{emoji}</div><h4>{html.escape(title)}</h4><p>Start with a suggested travel request.</p></div>',
                unsafe_allow_html=True,
            )
            if st.button("Try this prompt", key=f"suggestion_{index}", use_container_width=True):
                st.session_state.travelmate_pending_prompt = prompt
                st.rerun()


def _render_search_results(artifact: dict[str, Any]) -> None:
    results = artifact.get("results") or []
    if not results:
        return
    st.markdown('<div class="tm-section-title">🔎 Destination search results</div>', unsafe_allow_html=True)
    for item in results[:6]:
        title = html.escape(str(item.get("title") or "Travel resource"))
        url = str(item.get("url") or "").strip()
        snippet = html.escape(str(item.get("content") or "")[:360])
        if url.startswith(("https://", "http://")):
            st.markdown(
                f'<div class="tm-source"><a href="{html.escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{title} ↗</a><div>{snippet}</div></div>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(f'<div class="tm-source"><strong>{title}</strong><div>{snippet}</div></div>', unsafe_allow_html=True)


def _render_weather(artifact: dict[str, Any]) -> None:
    current = artifact.get("current") or {}
    location = artifact.get("location") or {}
    label = ", ".join(part for part in [location.get("name"), location.get("admin1"), location.get("country")] if part)
    st.markdown('<div class="tm-section-title">🌤️ Destination weather</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="tm-weather-label">{html.escape(label or "Selected destination")}</div>', unsafe_allow_html=True)
    metric_cols = st.columns(4)
    metric_cols[0].metric("Temperature", f"{current.get('temperature_c', '—')} °C")
    metric_cols[1].metric("Feels like", f"{current.get('feels_like_c', '—')} °C")
    metric_cols[2].metric("Humidity", f"{current.get('humidity_percent', '—')}%")
    metric_cols[3].metric("Wind", f"{current.get('wind_speed_kmh', '—')} km/h")
    st.caption(f"{current.get('condition', 'Conditions unavailable')} · Weather data: Open-Meteo · Observed {current.get('observed_at', 'time unavailable')}")
    forecast = artifact.get("forecast") or []
    if forecast:
        with st.expander("View forecast", expanded=False):
            forecast_cols = st.columns(min(5, len(forecast)))
            for idx, day in enumerate(forecast[:5]):
                with forecast_cols[idx]:
                    st.markdown(f"**{day.get('date', '—')}**")
                    st.markdown(f"{day.get('condition', '—')}")
                    st.caption(f"↑ {day.get('high_c', '—')}° · ↓ {day.get('low_c', '—')}°")
                    st.caption(f"Rain chance: {day.get('precipitation_probability_percent', '—')}%")


def _render_itinerary(artifact: dict[str, Any]) -> None:
    days = artifact.get("days") or []
    if not days:
        return
    st.markdown('<div class="tm-section-title">🧭 Itinerary overview</div>', unsafe_allow_html=True)
    for day in days:
        with st.expander(f"Day {day.get('day', '?')}", expanded=False):
            st.markdown(f"**Morning**  \n{day.get('morning', '—')}")
            st.markdown(f"**Afternoon**  \n{day.get('afternoon', '—')}")
            st.markdown(f"**Evening**  \n{day.get('evening', '—')}")
    budget = artifact.get("budget")
    if budget:
        st.markdown(f"**Illustrative budget allocation · {budget.get('currency', '—')} {budget.get('total', 0):,.2f}**")
        budget_cols = st.columns(min(3, len(budget.get("items") or [])))
        for idx, item in enumerate((budget.get("items") or [])[:3]):
            with budget_cols[idx]:
                st.metric(item.get("category", "Category"), f"{item.get('estimated_amount', 0):,.0f} {budget.get('currency', '')}")
        st.caption("Planning estimates only. These are not live prices or booking quotes.")


def _render_map(artifacts: list[dict[str, Any]], message_key: str) -> None:
    weather = next((item for item in reversed(artifacts) if item.get("type") == "weather"), None)
    if not weather:
        return
    location = weather.get("location") or {}
    try:
        latitude = float(location["latitude"])
        longitude = float(location["longitude"])
    except (KeyError, TypeError, ValueError):
        return
    label = ", ".join(part for part in [location.get("name"), location.get("admin1"), location.get("country")] if part)
    st.markdown('<div class="tm-section-title">📍 Destination map</div>', unsafe_allow_html=True)
    st.caption("Marker uses coordinates returned by Open-Meteo geocoding; it represents the geocoded city location, not individual attractions.")
    map_object = folium.Map(location=[latitude, longitude], zoom_start=11, control_scale=True, tiles="CartoDB positron")
    folium.Marker(
        [latitude, longitude],
        tooltip=label or "Selected destination",
        popup=folium.Popup(html.escape(label or "Selected destination"), max_width=280),
        icon=folium.Icon(color="green", icon="map-marker", prefix="fa"),
    ).add_to(map_object)
    st_folium(map_object, height=330, width=None, key=f"map_{message_key}", returned_objects=[])


def _render_artifacts(message: dict[str, Any]) -> None:
    artifacts = message.get("artifacts") or []
    if not artifacts:
        return
    for artifact in artifacts:
        artifact_type = artifact.get("type")
        if artifact_type == "weather":
            _render_weather(artifact)
        elif artifact_type == "destination_search":
            _render_search_results(artifact)
        elif artifact_type == "itinerary":
            _render_itinerary(artifact)
    _render_map(artifacts, str(message.get("timestamp", "turn")).replace(":", "").replace("+", ""))


def _render_activity(message: dict[str, Any]) -> None:
    activity = message.get("activity") or []
    with st.expander("Agent Activity / Tool Execution", expanded=False):
        if not activity:
            st.caption("No tool execution was recorded for this response.")
            return
        st.caption("These records are written by the actual tool methods when CrewAI invokes them.")
        for event in activity:
            status = str(event.get("status", "unknown")).lower()
            status_icon = "✅" if status == "completed" else "⚠️" if status in {"failed", "skipped"} else "•"
            timestamp = str(event.get("time", ""))
            st.markdown(
                f'<div class="tm-activity"><strong>{status_icon} {html.escape(str(event.get("tool", "Tool")))} · {html.escape(status.title())}</strong><p>{html.escape(str(event.get("summary", "")))}</p><p>{html.escape(timestamp)}</p></div>',
                unsafe_allow_html=True,
            )


# -------------------------------- Sidebar ---------------------------------
with st.sidebar:
    st.markdown(
        '<div class="tm-brand"><div class="tm-brand-icon">🧭</div><div><div class="tm-brand-name">TravelMate AI</div><div class="tm-brand-sub">Intelligent travel planning agent</div></div></div>',
        unsafe_allow_html=True,
    )
    if st.button("＋  New Chat", type="primary", use_container_width=True):
        clear_memory()
        st.session_state.travelmate_pending_prompt = ""
        st.rerun()

    st.markdown('<div class="tm-sidebar-label">API configuration</div>', unsafe_allow_html=True)
    gemini_key = st.text_input(
        "Gemini API Key",
        type="password",
        key="travelmate_gemini_key",
        placeholder="Paste your Gemini key",
        help="Used by CrewAI's native Google Gemini integration. This stays in the active Streamlit session.",
    )
    tavily_key = st.text_input(
        "Tavily API Key",
        type="password",
        key="travelmate_tavily_key",
        placeholder="Paste your Tavily key",
        help="Required only for live destination and web searches.",
    )
    selected_model_label = st.selectbox(
        "Gemini model",
        options=list(MODEL_OPTIONS.keys()),
        index=0,
        key="travelmate_model_label",
    )
    selected_model = MODEL_OPTIONS[selected_model_label]

    current_fingerprint = f"{_key_fingerprint(gemini_key)}:{_key_fingerprint(tavily_key)}:{selected_model}"
    if st.session_state.get("travelmate_validated_fingerprint") != current_fingerprint:
        st.session_state.travelmate_gemini_status = None
        st.session_state.travelmate_tavily_status = None

    if st.button("Connect & Validate APIs", use_container_width=True):
        with st.spinner("Validating API connections..."):
            gemini_ok, gemini_message = _validate_gemini(gemini_key, selected_model)
            tavily_ok, tavily_message = _validate_tavily(tavily_key)
        st.session_state.travelmate_gemini_status = (gemini_ok, gemini_message)
        st.session_state.travelmate_tavily_status = (tavily_ok, tavily_message)
        st.session_state.travelmate_validated_fingerprint = current_fingerprint

    st.markdown('<div class="tm-sidebar-label">Connection status</div>', unsafe_allow_html=True)
    gemini_status = st.session_state.get("travelmate_gemini_status")
    tavily_status = st.session_state.get("travelmate_tavily_status")
    gemini_icon = "🟢" if gemini_status and gemini_status[0] else "🟠" if gemini_status else "⚪"
    tavily_icon = "🟢" if tavily_status and tavily_status[0] else "🟠" if tavily_status else "⚪"
    st.markdown(
        f'<div class="tm-status">{gemini_icon} <b>Gemini API</b><small>{html.escape(gemini_status[1] if gemini_status else "Not validated yet")}</small></div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        f'<div class="tm-status">{tavily_icon} <b>Tavily Search</b><small>{html.escape(tavily_status[1] if tavily_status else "Not validated yet")}</small></div>',
        unsafe_allow_html=True,
    )
    st.markdown('<div class="tm-status">🔵 <b>Open-Meteo Weather</b><small>No API key required for eligible non-commercial use</small></div>', unsafe_allow_html=True)

    st.markdown('<div class="tm-sidebar-label">Memory</div>', unsafe_allow_html=True)
    st.markdown('<div class="tm-status">🟢 <b>Short-term memory active</b><small>Remembers this conversation in the current browser session.</small></div>', unsafe_allow_html=True)
    st.markdown('<div class="tm-status">⚪ <b>Long-term memory disabled</b><small>No database or persistent conversation storage is used.</small></div>', unsafe_allow_html=True)
    if st.button("Clear Current Chat", use_container_width=True):
        clear_memory()
        st.rerun()

    st.markdown("---")
    st.caption("🔐 API keys are not included in the project files. Avoid sharing them in chat or GitHub.")


# ------------------------------- Main view --------------------------------
messages = visible_messages()
if not messages:
    _render_welcome()
else:
    st.markdown(
        '<div style="display:flex;align-items:center;justify-content:space-between;margin:8px 0 18px"><div><div style="font-family:Manrope,sans-serif;font-weight:800;font-size:22px;color:#1b2e46">Your travel conversation</div><div style="font-size:12px;color:#8290a2;margin-top:3px">Ask a follow-up at any time — your current chat context is remembered.</div></div><span class="tm-pill">● Memory active</span></div>',
        unsafe_allow_html=True,
    )
    for index, message in enumerate(messages):
        role = message.get("role", "assistant")
        with st.chat_message(role, avatar="🧑" if role == "user" else "🧭"):
            st.markdown(message.get("content", ""))
            if role == "assistant":
                _render_artifacts(message)
                _render_activity(message)

st.markdown('<div class="tm-footer">TRAVELMATE AI · POWERED BY CREWAI, GEMINI, TAVILY & OPEN-METEO</div>', unsafe_allow_html=True)


# ---------------------------- Chat submission -----------------------------
pending_prompt = st.session_state.pop("travelmate_pending_prompt", "")
chat_prompt = st.chat_input("Ask me to plan a trip, explore a destination, or check the weather...")
user_prompt = chat_prompt or pending_prompt

if user_prompt:
    add_message("user", user_prompt)
    if not gemini_key.strip():
        assistant_text = "Please add your Gemini API key in the sidebar, then click **Connect & Validate APIs** before starting a conversation."
        add_message("assistant", assistant_text, activity=[], artifacts=[])
        st.rerun()

    context = build_conversation_context()
    with st.spinner("TravelPlannerAgent is thinking and using tools when needed..."):
        try:
            answer, activity, artifacts = run_travel_agent(
                user_message=user_prompt,
                conversation_context=context,
                gemini_api_key=gemini_key,
                tavily_api_key=tavily_key or None,
                model_name=selected_model,
            )
            add_message("assistant", answer, activity=activity, artifacts=artifacts)
            st.session_state.travelmate_last_activity = activity
            st.session_state.travelmate_last_artifacts = artifacts
        except Exception as exc:
            safe_error = _redact_error(exc, [gemini_key, tavily_key])
            friendly = (
                "I couldn't complete that planning request. Please check your Gemini API connection "
                "and selected model, then try again.\n\n"
                f"**Error details:** `{safe_error}`"
            )
            add_message("assistant", friendly, activity=[], artifacts=[])
    st.rerun()
