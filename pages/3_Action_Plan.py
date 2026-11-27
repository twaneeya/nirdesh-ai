"""
NIRDESH AI — Personalised Action Plan (Screen 4)
=================================================
Displays the actionable task checklist for st.session_state["current_notice"].

Checkbox reliability rules followed:
  - Uses Streamlit on_change callbacks.
  - Stable, unique widget keys: f"task_{notice_id}_{task_id}".
  - Initialises checkboxes from st.session_state["task_states"].
  - In normal mode, saves via save_task_status(notice_id, task_id, completed).
    If save_task_status() returns False or raises an exception, reverts both
    the widget key and task_states inside the callback and displays an error.
  - In preview mode (NIRDESH_PREVIEW=1), updates task_states locally only.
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

from backend_interface import NotConnectedError, save_task_status
from utils.ui_helpers import (
    format_readable_date,
    get_task_completed,
    init_shared_state,
    init_task_states_for_notice,
    is_preview_mode,
    load_css,
    render_error_card,
    render_info_card,
    render_preview_banner,
    render_sidebar,
    render_status_chip,
    set_task_completed,
)

load_css()
init_shared_state()
render_sidebar()
render_preview_banner()

st.title("Personalised Action Plan")

notice = st.session_state.get("current_notice")

if notice is None and is_preview_mode():
    from dev_sample_data import get_preview_notice

    notice = get_preview_notice()
    st.session_state["current_notice"] = notice
    init_task_states_for_notice(notice)

if not notice:
    render_info_card("Your action plan will appear here after a notice is analysed.")
    st.page_link("Home.py", label="Go to Home")
    st.stop()

notice_id = str(notice.get("id") or "")
tasks = notice.get("tasks", [])

st.caption(notice.get("title") or "Untitled Notice")

if st.session_state.get("_task_save_error"):
    render_error_card(st.session_state.pop("_task_save_error"))

if not tasks:
    render_info_card("No actionable tasks were extracted from this notice.")
    st.page_link("pages/2_Analysis.py", label="Back to Notice Analysis")
    st.stop()


def _on_task_toggle(
    n_id: str,
    t_id: str,
    widget_key: str,
    default_val: bool,
) -> None:
    """Handle checkbox changes reliably in both preview and normal modes."""
    prev_val = get_task_completed(n_id, t_id, default=default_val)
    new_val = bool(st.session_state.get(widget_key, prev_val))

    if is_preview_mode():
        set_task_completed(n_id, t_id, new_val)
        return

    try:
        saved = save_task_status(n_id, t_id, new_val)
        if saved:
            set_task_completed(n_id, t_id, new_val)
            st.session_state["backend_connected"] = True
        else:
            set_task_completed(n_id, t_id, prev_val)
            st.session_state[widget_key] = prev_val
            st.session_state["_task_save_error"] = (
                "Could not save task status. Previous state has been restored."
            )
    except NotConnectedError:
        set_task_completed(n_id, t_id, prev_val)
        st.session_state[widget_key] = prev_val
        st.session_state["_task_save_error"] = (
            "The analysis module is not connected yet. Task changes could not be saved."
        )
    except Exception:
        set_task_completed(n_id, t_id, prev_val)
        st.session_state[widget_key] = prev_val
        st.session_state["_task_save_error"] = (
            "Could not save task status. Previous state has been restored."
        )


# Progress summary
total_tasks = len(tasks)
completed_count = sum(
    1
    for t in tasks
    if get_task_completed(
        notice_id,
        str(t.get("id") or ""),
        default=bool(t.get("completed", False)),
    )
)
st.markdown(f"**{completed_count} of {total_tasks} tasks completed**")
st.progress(completed_count / total_tasks if total_tasks else 0.0)
st.divider()

# Task checklist
for idx, task in enumerate(tasks):
    task_id = str(task.get("id") or f"idx_{idx}")
    widget_key = f"task_{notice_id}_{task_id}"
    default_completed = bool(task.get("completed", False))
    current_completed = get_task_completed(
        notice_id,
        task_id,
        default=default_completed,
    )

    if widget_key not in st.session_state:
        st.session_state[widget_key] = current_completed

    text = task.get("text") or "No task description."
    deadline_str = format_readable_date(
        task.get("deadline"),
        fallback="Deadline not clearly specified.",
    )
    source_page = task.get("source_page")
    status = task.get("status", "neutral")
    excerpt = task.get("excerpt") or ""

    col_check, col_body, col_status = st.columns([0.6, 8, 1.5])

    with col_check:
        st.checkbox(
            label=text,
            key=widget_key,
            label_visibility="collapsed",
            on_change=_on_task_toggle,
            args=(notice_id, task_id, widget_key, default_completed),
        )

    with col_body:
        if current_completed:
            st.markdown(
                f'<span style="color:#64736A;text-decoration:line-through;">'
                f"{escape(text)}</span>",
                unsafe_allow_html=True,
            )
        else:
            st.markdown(f"**{text}**")

        meta_parts = [f"Deadline: {deadline_str}"]
        if source_page:
            meta_parts.append(f"Source: Page {source_page}")
        st.caption("  ·  ".join(meta_parts))

        if excerpt:
            with st.expander("View supporting text from notice", expanded=False):
                st.markdown(
                    f'<div class="excerpt-box">{escape(excerpt)}</div>',
                    unsafe_allow_html=True,
                )

    with col_status:
        render_status_chip(status)

    st.markdown('<hr class="item-divider"/>', unsafe_allow_html=True)

st.markdown(
    '<div class="disclaimer-card">'
    "Please verify important details with the official notice."
    "</div>",
    unsafe_allow_html=True,
)

col_analysis, col_home = st.columns(2)
with col_analysis:
    st.page_link("pages/2_Analysis.py", label="Back to Notice Analysis")
with col_home:
    st.page_link("Home.py", label="Back to Home")
