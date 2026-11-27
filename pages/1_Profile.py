"""
NIRDESH AI — Student Profile (Screen 2)
========================================
Allows students to enter, save, and update their academic profile:
  - college
  - course
  - branch
  - academic_year
"""

from __future__ import annotations

import streamlit as st

st.set_page_config(
    page_title="NIRDESH AI",
    page_icon="assets/favicon.svg",
    layout="wide",
    initial_sidebar_state="expanded",
)

from backend_interface import NotConnectedError, save_profile
from utils.ui_helpers import (
    init_shared_state,
    is_preview_mode,
    is_profile_complete,
    load_css,
    normalize_profile,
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

st.title("Student Profile")
st.caption("Your details help NIRDESH AI check eligibility and personalise action plans.")

current_profile = normalize_profile(st.session_state["profile"])
has_existing_profile = any(current_profile.values())

if not is_profile_complete(current_profile):
    render_info_card(
        "Complete your student profile to receive personalised notice analysis."
    )

with st.form("student_profile_form"):
    college = st.text_input(
        "College",
        value=current_profile["college"],
        placeholder="e.g. National Institute of Technology",
    )
    course = st.text_input(
        "Course",
        value=current_profile["course"],
        placeholder="e.g. B.Tech",
    )
    branch = st.text_input(
        "Branch",
        value=current_profile["branch"],
        placeholder="e.g. Information Technology",
    )
    academic_year = st.text_input(
        "Academic Year",
        value=current_profile["academic_year"],
        placeholder="e.g. Second Year",
    )

    submit_label = "Update Profile" if has_existing_profile else "Save Profile"
    submitted = st.form_submit_button(submit_label, type="primary")

if submitted:
    updated_profile = normalize_profile(
        {
            "college": college,
            "course": course,
            "branch": branch,
            "academic_year": academic_year,
        }
    )

    if not any(updated_profile.values()):
        render_error_card("Please enter at least one profile detail before saving.")
    elif any(len(val) > 150 for val in updated_profile.values()):
        render_error_card("Each profile field must be 150 characters or fewer.")
    elif is_preview_mode():
        st.session_state["profile"] = updated_profile
        st.success("Profile updated for this preview session.")
    else:
        try:
            saved = save_profile(updated_profile)
            if saved:
                st.session_state["profile"] = updated_profile
                st.session_state["backend_connected"] = True
                st.success("Profile saved successfully.")
            else:
                render_error_card("Could not save your profile. Please try again.")
        except NotConnectedError:
            show_not_connected_message()
        except Exception:
            render_error_card("Could not save your profile right now. Please try again.")

st.divider()
st.page_link("Home.py", label="Back to Home")
