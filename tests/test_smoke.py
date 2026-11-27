"""
NIRDESH AI — Streamlit AppTest Smoke Test
=========================================
Tests all five pages within the multipage application context (starting from
Home.py and navigating via AppTest.switch_page) using a mocked backend.
Does not require a Gemini API key or database.
"""

from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import patch

import pytest
from streamlit.testing.v1 import AppTest

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

HOME_PATH = str(ROOT_DIR / "Home.py")

MOCK_NOTICE = {
    "id": "notice_101",
    "title": "Mock Semester Registration Notice",
    "issuing_authority": "Academic Section",
    "summary": "Students must register before the deadline.",
    "deadlines": [
        {
            "text": "Online registration closes",
            "date": "2026-12-10",
            "source_page": 1,
            "excerpt": "Registration closes on 10 December 2026.",
            "status": "verified",
        },
        {
            "text": "Late submission window",
            "date": None,
            "source_page": 1,
            "excerpt": "Late submissions will be announced later.",
            "status": "needs_check",
        },
    ],
    "eligibility": [
        {
            "text": "B.Tech Second Year students",
            "applies_to_student": "yes",
            "source_page": 1,
            "excerpt": "Open to B.Tech Second Year students.",
            "status": "verified",
        },
        {
            "text": "M.Tech scholars",
            "applies_to_student": "no",
            "source_page": 1,
            "excerpt": "M.Tech scholars apply separately.",
            "status": "verified",
        },
        {
            "text": "75% attendance required",
            "applies_to_student": "unknown",
            "source_page": 1,
            "excerpt": "Minimum 75% attendance required.",
            "status": "needs_check",
        },
        {
            "text": "Hostel clearance required",
            "source_page": 2,
            "excerpt": "Hostel residents need clearance.",
            "status": "neutral",
        },
    ],
    "required_documents": [
        {
            "text": "College ID Card",
            "source_page": 1,
            "excerpt": "Carry your College ID Card.",
            "status": "verified",
        }
    ],
    "instructions": [
        {
            "text": "Download receipt after payment",
            "source_page": 2,
            "excerpt": "Keep a copy of the payment receipt.",
            "status": "neutral",
        }
    ],
    "tasks": [
        {
            "id": "t1",
            "text": "Complete online registration",
            "deadline": "2026-12-10",
            "source_page": 1,
            "excerpt": "Registration closes on 10 December 2026.",
            "status": "verified",
            "completed": False,
        },
        {
            "id": "t2",
            "text": "Check attendance record",
            "deadline": None,
            "source_page": 1,
            "excerpt": "Minimum 75% attendance required.",
            "status": "neutral",
            "completed": True,
        },
    ],
}

MOCK_PROFILE = {
    "college": "Test Institute",
    "course": "B.Tech",
    "branch": "IT",
    "academic_year": "Second Year",
}

MOCK_HISTORY = [
    {
        "id": "notice_101",
        "title": "Mock Semester Registration Notice",
        "issuing_authority": "Academic Section",
        "analysed_at": "2026-11-24",
        "task_count": 2,
    }
]


@pytest.fixture(autouse=True)
def _cwd_root(monkeypatch):
    monkeypatch.chdir(ROOT_DIR)
    monkeypatch.setenv("NIRDESH_PREVIEW", "0")


def test_all_pages_render_without_exceptions():
    with (
        patch("backend_interface.load_profile", return_value=MOCK_PROFILE),
        patch("backend_interface.save_profile", return_value=True),
        patch("backend_interface.get_history", return_value=MOCK_HISTORY),
        patch("backend_interface.get_notice", return_value=MOCK_NOTICE),
        patch("backend_interface.save_task_status", return_value=True),
    ):
        # 1. Home
        at = AppTest.from_file(HOME_PATH).run()
        assert not at.exception

        # 2. Profile
        at = at.switch_page("pages/1_Profile.py").run()
        assert not at.exception

        # 3. Analysis (empty state + populated state)
        at = at.switch_page("pages/2_Analysis.py").run()
        assert not at.exception

        at.session_state["current_notice"] = MOCK_NOTICE
        at = at.run()
        assert not at.exception

        # 4. Action Plan (populated state + empty state)
        at.session_state["task_states"] = {"notice_101": {"t1": False, "t2": True}}
        at = at.switch_page("pages/3_Action_Plan.py").run()
        assert not at.exception

        at.session_state["current_notice"] = None
        at = at.run()
        assert not at.exception

        # 5. History
        at = at.switch_page("pages/4_History.py").run()
        assert not at.exception


def test_action_plan_reverts_on_failed_save():
    with (
        patch("backend_interface.load_profile", return_value=MOCK_PROFILE),
        patch("backend_interface.save_task_status", return_value=False),
    ):
        at = AppTest.from_file(HOME_PATH).run()
        assert not at.exception

        at.session_state["current_notice"] = MOCK_NOTICE
        at.session_state["task_states"] = {"notice_101": {"t1": False, "t2": True}}
        at = at.switch_page("pages/3_Action_Plan.py").run()
        assert not at.exception

        # Toggle first checkbox -> save_task_status returns False -> must revert to False
        at = at.checkbox(key="task_notice_101_t1").check().run()
        assert not at.exception
        assert at.session_state["task_states"]["notice_101"]["t1"] is False
        assert at.checkbox(key="task_notice_101_t1").value is False


def test_preview_mode_renders_analysis_and_action_plan(monkeypatch):
    monkeypatch.setenv("NIRDESH_PREVIEW", "1")

    at = AppTest.from_file(HOME_PATH).run()
    assert not at.exception
    assert at.session_state["backend_connected"] is False

    at = at.switch_page("pages/2_Analysis.py").run()
    assert not at.exception
    assert at.session_state["backend_connected"] is False

    at = at.switch_page("pages/3_Action_Plan.py").run()
    assert not at.exception

    at = at.checkbox(key="task_preview_notice_001_preview_task_01").check().run()
    assert not at.exception
    assert at.session_state["task_states"]["preview_notice_001"]["preview_task_01"] is True
    assert at.session_state["backend_connected"] is False
