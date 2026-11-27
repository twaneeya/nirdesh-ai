"""
NIRDESH AI — Reusable UI Helper Functions & Shared Session State
==================================================================

Centralises:
  - Shared session state initialisation (profile, current_notice, task_states, backend_connected)
  - Optional preview mode detection (NIRDESH_PREVIEW=1)
  - Readable date formatting (YYYY-MM-DD -> 10 December 2026)
  - Sidebar brand mark & dynamic backend connection status
  - Custom CSS loading, info/warning/error cards
  - Status chips, eligibility labels, notice item cards, task checklist rows
"""

from __future__ import annotations

import os
from datetime import datetime
from html import escape

import streamlit as st

from backend_interface import NotConnectedError, load_profile

# ===========================================================================
# Constants
# ===========================================================================

PROFILE_KEYS: tuple[str, ...] = ("college", "course", "branch", "academic_year")

_STATUS_CONFIG: dict[str, dict[str, str]] = {
    "verified": {
        "bg": "#D1FAE5",
        "color": "#065F46",
        "label": "Verified",
    },
    "needs_check": {
        "bg": "#FEF3C7",
        "color": "#92400E",
        "label": "Needs Check",
    },
    "neutral": {
        "bg": "#F3F4F6",
        "color": "#4B5563",
        "label": "Neutral",
    },
}

_ELIGIBILITY_LABELS: dict[str, tuple[str, str, str]] = {
    "yes": ("Matches your profile", "#D1FAE5", "#065F46"),
    "no": ("Doesn't match", "#FEE2E2", "#991B1B"),
    "unknown": ("Can't tell", "#F3F4F6", "#4B5563"),
}


# ===========================================================================
# Preview Mode Helper
# ===========================================================================

def is_preview_mode() -> bool:
    """Return True only when NIRDESH_PREVIEW is explicitly set to '1'."""
    return os.getenv("NIRDESH_PREVIEW", "0").strip() == "1"


def render_preview_banner() -> None:
    """Display the mandatory sample-data banner when preview mode is active."""
    if is_preview_mode():
        st.markdown(
            '<div class="sample-banner">SAMPLE DATA, NOT A REAL ANALYSIS</div>',
            unsafe_allow_html=True,
        )


# ===========================================================================
# Shared Session State
# ===========================================================================

def normalize_profile(raw: dict | None) -> dict[str, str]:
    """Return a clean profile dict with the exact four required keys."""
    source = raw if isinstance(raw, dict) else {}
    return {key: str(source.get(key) or "").strip() for key in PROFILE_KEYS}


def is_profile_complete(profile: dict | None) -> bool:
    """Return True when all four profile fields are non-empty."""
    clean = normalize_profile(profile)
    return all(bool(clean[k]) for k in PROFILE_KEYS)


def init_shared_state() -> None:
    """
    Initialise the four shared session state keys across all pages:
      - profile
      - current_notice
      - task_states
      - backend_connected

    Calls load_profile() at most ONCE per Streamlit session when 'profile'
    is first initialised. Never marks backend_connected=True in preview mode
    or merely on startup.
    """
    if "backend_connected" not in st.session_state:
        st.session_state["backend_connected"] = False

    if "current_notice" not in st.session_state:
        st.session_state["current_notice"] = None

    if "task_states" not in st.session_state:
        st.session_state["task_states"] = {}

    if "profile" not in st.session_state:
        default_profile = normalize_profile(None)
        if not is_preview_mode():
            try:
                loaded = load_profile()
                default_profile = normalize_profile(loaded)
                st.session_state["backend_connected"] = True
            except NotConnectedError:
                pass
            except Exception:
                pass
        st.session_state["profile"] = default_profile


def init_task_states_for_notice(notice: dict) -> None:
    """
    Populate st.session_state['task_states'][notice_id] from the notice's
    saved task 'completed' values.
    """
    notice_id = str(notice.get("id") or "")
    if not notice_id:
        return

    task_map: dict[str, bool] = {}
    for task in notice.get("tasks", []):
        tid = str(task.get("id") or "")
        if tid:
            task_map[tid] = bool(task.get("completed", False))

    st.session_state["task_states"][notice_id] = task_map


def get_task_completed(notice_id: str, task_id: str, default: bool = False) -> bool:
    """Read a task's completion state from shared session state."""
    notice_tasks = st.session_state.get("task_states", {}).get(notice_id, {})
    return bool(notice_tasks.get(task_id, default))


def set_task_completed(notice_id: str, task_id: str, completed: bool) -> None:
    """Store a task's completion state in shared session state."""
    if "task_states" not in st.session_state:
        st.session_state["task_states"] = {}
    if notice_id not in st.session_state["task_states"]:
        st.session_state["task_states"][notice_id] = {}
    st.session_state["task_states"][notice_id][task_id] = bool(completed)


# ===========================================================================
# Date Formatting
# ===========================================================================

def format_readable_date(
    date_value: str | None,
    fallback: str = "Date not clearly specified.",
) -> str:
    """
    Convert an ISO date or datetime string (e.g. '2026-12-10') into
    a human-readable format ('10 December 2026').
    Returns `fallback` if the input is None, empty, or invalid.
    """
    if not date_value or not isinstance(date_value, str):
        return fallback

    cleaned = date_value.strip()
    if not cleaned:
        return fallback

    date_part = cleaned[:10]
    try:
        parsed = datetime.strptime(date_part, "%Y-%m-%d")
        return f"{parsed.day} {parsed.strftime('%B %Y')}"
    except ValueError:
        return fallback


# ===========================================================================
# Styling & Sidebar
# ===========================================================================

def load_css() -> None:
    """Load the central stylesheet from assets/styles.css."""
    try:
        with open("assets/styles.css", encoding="utf-8") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
    except FileNotFoundError:
        pass


def render_sidebar() -> None:
    """
    Render the minimal green NIRDESH AI brand mark at the top of the sidebar
    and the dynamic backend connection status at the bottom.
    """
    with st.sidebar:
        st.markdown(
            """
            <div class="sidebar-brand">
                <span class="sidebar-brand-mark">N</span>
                <span class="sidebar-brand-text">NIRDESH AI</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        connected = bool(st.session_state.get("backend_connected", False))
        if connected:
            dot_color = "#087A50"
            status_text = "Backend: connected"
        else:
            dot_color = "#9CA3AF"
            status_text = "Backend: not connected"

        st.markdown(
            f'<div class="sidebar-status">'
            f'<span class="sidebar-status-dot" style="background:{dot_color};"></span>'
            f'{status_text}</div>',
            unsafe_allow_html=True,
        )


# ===========================================================================
# Reusable Cards, Chips & Messages
# ===========================================================================

def render_info_card(message: str) -> None:
    """Display a white card with a subtle green left border (replaces st.info)."""
    safe_msg = escape(message).replace("\n", "<br/>")
    st.markdown(
        f'<div class="nirdesh-info-card">{safe_msg}</div>',
        unsafe_allow_html=True,
    )


def render_warning_card(message: str) -> None:
    """Display a subtle amber warning card."""
    safe_msg = escape(message).replace("\n", "<br/>")
    st.markdown(
        f'<div class="nirdesh-warning-card">{safe_msg}</div>',
        unsafe_allow_html=True,
    )


def render_error_card(message: str) -> None:
    """Display a soft red error card for genuine errors."""
    safe_msg = escape(message).replace("\n", "<br/>")
    st.markdown(
        f'<div class="nirdesh-error-card">{safe_msg}</div>',
        unsafe_allow_html=True,
    )


def show_not_connected_message() -> None:
    """Display the standard friendly message when NotConnectedError occurs."""
    render_warning_card("The analysis module is not connected yet.")


def show_analysis_error(message: str) -> None:
    """Display a friendly analysis failure message without sensitive details."""
    clean = message.strip() if message else "Could not process the uploaded PDF."
    render_error_card(f"Could not complete the analysis. {clean}")


def render_status_chip(status: str) -> None:
    """Display a small coloured pill showing the verification status."""
    config = _STATUS_CONFIG.get(status, _STATUS_CONFIG["neutral"])
    st.markdown(
        f'<span class="status-chip" '
        f'style="background:{config["bg"]};color:{config["color"]}">'
        f'{config["label"]}</span>',
        unsafe_allow_html=True,
    )


def get_eligibility_chip_html(applies_to_student: str | None) -> str:
    """Return HTML for the personalised eligibility badge."""
    key = str(applies_to_student).strip().lower() if applies_to_student else "unknown"
    label, bg, color = _ELIGIBILITY_LABELS.get(key, _ELIGIBILITY_LABELS["unknown"])
    return (
        f'<span class="status-chip" '
        f'style="background:{bg};color:{color};margin-right:0.4rem;">'
        f'{escape(label)}</span>'
    )


def render_extracted_item(
    item: dict,
    show_date: bool = False,
    show_eligibility: bool = False,
) -> None:
    """
    Display one extracted notice item (deadline, eligibility, document, or instruction).
    Shows extracted text, optional readable date, optional eligibility label,
    source page, verification status chip, and expandable supporting excerpt.
    """
    text = item.get("text") or "No information available."
    source_page = item.get("source_page")
    excerpt = item.get("excerpt") or ""
    status = item.get("status", "neutral")

    with st.container():
        col_text, col_status = st.columns([5, 1.3])

        with col_text:
            st.markdown(f"**{text}**")

            if show_date:
                readable_date = format_readable_date(
                    item.get("date"),
                    fallback="Date not clearly specified.",
                )
                st.caption(f"Deadline: {readable_date}")

            if show_eligibility:
                badge_html = get_eligibility_chip_html(item.get("applies_to_student"))
                st.markdown(badge_html, unsafe_allow_html=True)

            if source_page:
                st.caption(f"Source: Page {source_page}")

        with col_status:
            render_status_chip(status)

        if excerpt:
            with st.expander("View supporting text from notice", expanded=False):
                st.markdown(
                    f'<div class="excerpt-box">{escape(excerpt)}</div>',
                    unsafe_allow_html=True,
                )

        st.markdown('<hr class="item-divider"/>', unsafe_allow_html=True)
