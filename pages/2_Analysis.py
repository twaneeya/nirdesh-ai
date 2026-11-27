"""
NIRDESH AI — Notice Analysis (Screen 3)
========================================
Displays the structured analysis for st.session_state["current_notice"]:
  - Notice title & issuing authority
  - Student-friendly summary
  - Deadlines (with human-readable dates)
  - Eligibility criteria (with personalised applies_to_student labels)
  - Required documents
  - Important instructions
"""

from __future__ import annotations

from html import escape
import streamlit as st

st.set_page_config(
    page_title="NIRDESH AI",
    page_icon="assets/favicon.svg",
    layout="wide",
    initial_sidebar_state="expanded",
)

from utils.ui_helpers import (
    init_shared_state,
    init_task_states_for_notice,
    is_preview_mode,
    load_css,
    render_extracted_item,
    render_info_card,
    render_preview_banner,
    render_sidebar,
)

load_css()
init_shared_state()
render_sidebar()
render_preview_banner()

st.title("Notice Analysis")

notice = st.session_state.get("current_notice")

if notice is None and is_preview_mode():
    from dev_sample_data import get_preview_notice

    notice = get_preview_notice()
    st.session_state["current_notice"] = notice
    init_task_states_for_notice(notice)

if not notice:
    render_info_card("No analysis yet. Upload a notice on the Home page.")
    st.page_link("Home.py", label="Go to Home")
    st.stop()


# ===========================================================================
# NOTICE HEADER & SUMMARY
# ===========================================================================
title = notice.get("title") or "Untitled Notice"
authority = notice.get("issuing_authority") or "Issuing authority not specified"
summary = notice.get("summary") or "No summary available."

st.markdown(
    f"""
    <div class="notice-header-card">
        <div class="notice-title">{escape(title)}</div>
        <div class="notice-authority">{escape(authority)}</div>
    </div>
    """,
    unsafe_allow_html=True,
)

st.markdown('<div class="notice-section-header">Summary</div>', unsafe_allow_html=True)
st.markdown(
    f'<div class="summary-box">{escape(summary)}</div>',
    unsafe_allow_html=True,
)


# ===========================================================================
# EXTRACTED SECTIONS
# ===========================================================================
def _render_section(
    section_title: str,
    items: list,
    empty_message: str,
    show_date: bool = False,
    show_eligibility: bool = False,
) -> None:
    st.markdown(
        f'<div class="notice-section-header">{escape(section_title)}</div>',
        unsafe_allow_html=True,
    )
    if not items:
        st.caption(empty_message)
        return

    for item in items:
        render_extracted_item(
            item,
            show_date=show_date,
            show_eligibility=show_eligibility,
        )


_render_section(
    "Important Deadlines",
    notice.get("deadlines", []),
    "No specific deadlines were found in this notice.",
    show_date=True,
)

_render_section(
    "Eligibility Criteria",
    notice.get("eligibility", []),
    "No specific eligibility criteria were found in this notice.",
    show_eligibility=True,
)

_render_section(
    "Required Documents",
    notice.get("required_documents", []),
    "No specific required documents were listed in this notice.",
)

_render_section(
    "Important Instructions",
    notice.get("instructions", []),
    "No additional instructions were listed in this notice.",
)


# ===========================================================================
# DISCLAIMER & NAVIGATION
# ===========================================================================
st.markdown(
    '<div class="disclaimer-card">'
    "Please verify important details with the official notice."
    "</div>",
    unsafe_allow_html=True,
)

col_action, col_home = st.columns(2)
with col_action:
    st.page_link("pages/3_Action_Plan.py", label="Go to Personalised Action Plan")
with col_home:
    st.page_link("Home.py", label="Back to Home")
