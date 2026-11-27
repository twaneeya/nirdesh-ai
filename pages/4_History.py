"""
NIRDESH AI — Notice History (Screen 5)
=======================================
Displays previously analysed notices retrieved via get_history() and lets
students reopen any notice via get_notice(notice_id).
"""

from __future__ import annotations

import streamlit as st

st.set_page_config(
    page_title="NIRDESH AI",
    page_icon="assets/favicon.svg",
    layout="wide",
    initial_sidebar_state="expanded",
)

from backend_interface import NotConnectedError, get_history, get_notice
from utils.ui_helpers import (
    format_readable_date,
    init_shared_state,
    init_task_states_for_notice,
    is_preview_mode,
    load_css,
    render_error_card,
    render_info_card,
    render_preview_banner,
    render_sidebar,
    show_not_connected_message,
)

load_css()
init_shared_state()
render_sidebar()
render_preview_banner()

st.title("Notice History")

history_items: list[dict] = []

if is_preview_mode():
    from dev_sample_data import get_preview_history

    history_items = get_preview_history()
else:
    try:
        history_items = get_history()
        st.session_state["backend_connected"] = True
    except NotConnectedError:
        show_not_connected_message()
        st.page_link("Home.py", label="Back to Home")
        st.stop()
    except Exception:
        render_error_card("Could not load notice history right now. Please try again.")
        st.page_link("Home.py", label="Back to Home")
        st.stop()

if not history_items:
    render_info_card("No previous notices yet. Your analysed notices will appear here.")
    st.page_link("Home.py", label="Go to Home")
    st.stop()

if st.session_state.get("_history_error"):
    render_error_card(st.session_state.pop("_history_error"))

for idx, entry in enumerate(history_items):
    notice_id = str(entry.get("id") or "")
    title = entry.get("title") or "Untitled Notice"
    authority = entry.get("issuing_authority") or "Issuing authority not specified"
    analysed_at = entry.get("analysed_at")
    task_count = entry.get("task_count")

    meta_parts = [authority]
    if analysed_at:
        readable = format_readable_date(analysed_at, fallback="")
        if readable:
            meta_parts.append(f"Analysed on {readable}")
    if task_count is not None:
        meta_parts.append(f"{task_count} task(s)")

    col_info, col_action = st.columns([5, 1.5])

    with col_info:
        st.markdown(f"**{title}**")
        st.caption("  ·  ".join(meta_parts))

    with col_action:
        if st.button("Reopen", key=f"reopen_{notice_id}_{idx}", use_container_width=True):
            reopened_notice: dict = {}
            if is_preview_mode():
                from dev_sample_data import get_preview_notice

                reopened_notice = get_preview_notice(notice_id)
            else:
                try:
                    reopened_notice = get_notice(notice_id)
                    st.session_state["backend_connected"] = True
                except NotConnectedError:
                    st.session_state["_history_error"] = (
                        "The analysis module is not connected yet."
                    )
                    st.rerun()
                except Exception:
                    st.session_state["_history_error"] = (
                        "Could not reopen the selected notice."
                    )
                    st.rerun()

            if not reopened_notice:
                st.session_state["_history_error"] = "Notice not found."
                st.rerun()
            else:
                st.session_state["current_notice"] = reopened_notice
                init_task_states_for_notice(reopened_notice)
                st.switch_page("pages/2_Analysis.py")

    st.markdown('<hr class="item-divider"/>', unsafe_allow_html=True)

st.page_link("Home.py", label="Back to Home")
