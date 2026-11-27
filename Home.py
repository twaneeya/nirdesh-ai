"""
NIRDESH AI — Home Page (Screen 1)
===================================
Entry point of the application.

Rules followed:
  - analyse_notice() is called ONLY when the student clicks "Analyse Notice".
  - Result is stored in st.session_state["current_notice"].
  - Incomplete profiles never block analysis; a gentle note is shown instead.
  - On success, navigates to the Analysis page via st.switch_page().
"""

from __future__ import annotations

import hashlib
import streamlit as st

st.set_page_config(
    page_title="NIRDESH AI",
    page_icon="assets/favicon.svg",
    layout="wide",
    initial_sidebar_state="expanded",
)

from backend_interface import AnalysisError, NotConnectedError, analyse_notice
from utils.ui_helpers import (
    init_shared_state,
    init_task_states_for_notice,
    is_profile_complete,
    load_css,
    normalize_profile,
    render_info_card,
    render_preview_banner,
    render_sidebar,
    show_analysis_error,
    show_not_connected_message,
)

load_css()
init_shared_state()
render_sidebar()
render_preview_banner()

if "analysis_running" not in st.session_state:
    st.session_state["analysis_running"] = False
if "uploaded_pdf_hash" not in st.session_state:
    st.session_state["uploaded_pdf_hash"] = None


# ===========================================================================
# HEADER (Left-aligned)
# ===========================================================================
st.markdown(
    """
    <div class="brand-header">
        <div class="brand-name">NIRDESH AI</div>
        <div class="brand-tagline">Turn college notices into clear, personalised action plans.</div>
    </div>
    """,
    unsafe_allow_html=True,
)

st.markdown("## Understand every notice. Know what to do next.")
st.markdown(
    "Understand college announcements, identify what matters to you, "
    "and turn important instructions into actionable tasks."
)

st.divider()


# ===========================================================================
# UPLOAD SECTION
# ===========================================================================
col_upload, col_spacer, col_info = st.columns([3, 0.3, 2])

with col_upload:
    st.markdown("### Upload your college notice")
    st.caption("PDF files only · Maximum size: 10 MB")

    uploaded_file = st.file_uploader(
        label="Upload PDF",
        type=["pdf"],
        label_visibility="collapsed",
    )

    if not is_profile_complete(st.session_state["profile"]):
        render_info_card("Add your profile for personalised results.")

    file_error: str | None = None
    pdf_bytes: bytes | None = None

    if uploaded_file is not None:
        if not uploaded_file.name.lower().endswith(".pdf"):
            file_error = "Unsupported file format. Please upload a PDF file."
        elif uploaded_file.size > 10 * 1024 * 1024:
            file_error = "This file is too large. Please upload a PDF smaller than 10 MB."
        else:
            pdf_bytes = uploaded_file.read()
            file_hash = hashlib.md5(pdf_bytes).hexdigest()

            if file_hash != st.session_state["uploaded_pdf_hash"]:
                st.session_state["uploaded_pdf_hash"] = file_hash
                st.session_state["current_notice"] = None

    if file_error:
        st.error(file_error)

    button_disabled: bool = (
        uploaded_file is None
        or file_error is not None
        or st.session_state["analysis_running"]
    )

    button_label = (
        "Analysing..." if st.session_state["analysis_running"]
        else "Analyse Notice"
    )

    if st.button(
        button_label,
        type="primary",
        disabled=button_disabled,
        use_container_width=True,
    ):
        if pdf_bytes is not None:
            st.session_state["analysis_running"] = True
            analysis_succeeded = False

            with st.spinner("Analysing your notice. This may take a moment..."):
                try:
                    profile_payload = normalize_profile(st.session_state["profile"])
                    result = analyse_notice(
                        pdf_bytes=pdf_bytes,
                        student_profile=profile_payload,
                    )
                    st.session_state["backend_connected"] = True
                    st.session_state["current_notice"] = result
                    init_task_states_for_notice(result)
                    analysis_succeeded = True

                except NotConnectedError:
                    show_not_connected_message()

                except AnalysisError as e:
                    show_analysis_error(str(e))

                except Exception:
                    show_analysis_error(
                        "Something unexpected went wrong. Please check your file and try again."
                    )

                finally:
                    st.session_state["analysis_running"] = False

            if analysis_succeeded:
                st.switch_page("pages/2_Analysis.py")


with col_info:
    current_notice = st.session_state.get("current_notice")

    if current_notice:
        title = current_notice.get("title") or "Untitled Notice"
        authority = current_notice.get("issuing_authority") or ""
        task_count = len(current_notice.get("tasks", []))

        st.markdown("#### Latest analysed notice")
        st.markdown(f"**{title}**")
        if authority:
            st.caption(authority)
        st.markdown(f"**{task_count}** task(s) extracted")
        st.page_link("pages/2_Analysis.py", label="Open Notice Analysis")
        st.page_link("pages/3_Action_Plan.py", label="Open Action Plan")

    elif uploaded_file is not None and not file_error:
        render_info_card(
            "PDF uploaded successfully. Click Analyse Notice to process it."
        )

    else:
        st.markdown(
            """
            <div class="info-card">
                <div class="info-card-title">What NIRDESH AI extracts</div>
                <ul>
                    <li>Important deadlines</li>
                    <li>Eligibility criteria</li>
                    <li>Required documents</li>
                    <li>Key instructions</li>
                    <li>Personalised action plan</li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )


# ===========================================================================
# HOW IT WORKS (Equal-height cards)
# ===========================================================================
st.divider()
st.markdown("### How it works")

step1, step2, step3 = st.columns(3)

with step1:
    st.markdown(
        """
        <div class="step-card">
            <div class="step-number">1</div>
            <div class="step-title">Upload your notice</div>
            <div class="step-desc">
                Select your college notice document and upload it here to begin.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

with step2:
    st.markdown(
        """
        <div class="step-card">
            <div class="step-number">2</div>
            <div class="step-title">AI identifies key information</div>
            <div class="step-desc">
                NIRDESH AI reads the notice and extracts deadlines, eligibility,
                required documents and important instructions.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

with step3:
    st.markdown(
        """
        <div class="step-card">
            <div class="step-number">3</div>
            <div class="step-title">Get your action plan</div>
            <div class="step-desc">
                Receive a personalised, trackable checklist of what you need to do
                next with deadlines and source pages.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ===========================================================================
# DISCLAIMER
# ===========================================================================
st.markdown(
    '<div class="disclaimer-card">'
    "Please verify important details with the official notice."
    "</div>",
    unsafe_allow_html=True,
)


# ===========================================================================
# MEET OUR TEAM
# ===========================================================================
st.markdown(
    """
    <style>
    .team-section {
        margin-top: 55px;
        padding: 30px 10px;
        text-align: center;
    }
    .team-heading {
        font-size: 30px;
        font-weight: 700;
        margin-bottom: 8px;
        color: inherit;
    }
    .team-subheading {
        font-size: 14px;
        color: #8b95a5;
        margin-bottom: 28px;
    }
    .team-card {
        background: rgba(120, 160, 210, 0.08);
        border: 1px solid rgba(120, 160, 210, 0.20);
        border-radius: 14px;
        padding: 25px 10px;
        text-align: center;
        min-height: 115px;
    }
    .team-initial {
        width: 48px;
        height: 48px;
        line-height: 48px;
        border-radius: 50%;
        margin: 0 auto 12px auto;
        background: linear-gradient(135deg, #8ec5fc, #6b8cff);
        color: #14233b;
        font-size: 19px;
        font-weight: 700;
    }
    .team-name {
        font-size: 15px;
        font-weight: 650;
        color: inherit;
    }
    </style>

    <div class="team-section">
        <div class="team-heading">Meet Our Team</div>
        <div class="team-subheading">
            The people behind NIRDESH AI
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

team_members = [
    ("TG", "Tezas Gaur"),   
    ("SM", "Shiv Mishra"),
    ("HJ", "Hitu Jain"),
    ("TK", "Tania Kumari"),
]

team_columns = st.columns(4)

for column, (initials, name) in zip(team_columns, team_members):
    with column:
        st.markdown(
            f"""
            <div class="team-card">
                <div class="team-initial">{initials}</div>
                <div class="team-name">{name}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

