"""Root-level Streamlit integration adapter for the NIRDESH AI backend.

This module is the sole public contract imported by the Streamlit frontend.
"""

from __future__ import annotations

from backend import database, notice_processor
from backend.schemas import AnalysisError, NotConnectedError, normalize_profile

__all__ = [
    "NotConnectedError",
    "AnalysisError",
    "analyse_notice",
    "get_history",
    "get_notice",
    "save_task_status",
    "save_profile",
    "load_profile",
]


def analyse_notice(pdf_bytes: bytes, student_profile: dict) -> dict:
    """Analyse a notice PDF against a student profile and persist the result.

    Args:
        pdf_bytes: Raw bytes of the uploaded text-based notice PDF.
        student_profile: Student profile dict with keys
            ``college``, ``course``, ``branch``, and ``academic_year``.

    Returns:
        Structured notice analysis dictionary containing ``id``, ``title``,
        ``issuing_authority``, ``summary``, ``deadlines``, ``eligibility``,
        ``required_documents``, ``instructions``, and ``tasks``.

    Raises:
        AnalysisError: If the PDF is invalid/scanned/oversized, AI config is
            missing, or AI analysis fails.
    """
    if student_profile is None:
        student_profile = {}
    if not isinstance(student_profile, dict):
        raise AnalysisError("Student profile must be a dictionary.")

    try:
        normalized_profile = normalize_profile(student_profile)
        return notice_processor.process_notice(pdf_bytes, normalized_profile)
    except AnalysisError:
        raise
    except ValueError as exc:
        raise AnalysisError(str(exc)) from exc
    except Exception as exc:
        raise AnalysisError("Notice analysis failed due to an unexpected error.") from exc


def get_history() -> list:
    """Return a list of previously analysed notice summaries from SQLite."""
    return database.get_history()


def get_notice(notice_id: str) -> dict:
    """Retrieve a complete previously analysed notice with latest task statuses.

    Returns ``{}`` if ``notice_id`` does not exist.
    """
    return database.get_notice(notice_id)


def save_task_status(notice_id: str, task_id: str, completed: bool) -> bool:
    """Persist the boolean completion status for a task belonging to a notice."""
    return database.save_task_status(notice_id, task_id, completed)


def save_profile(profile: dict) -> bool:
    """Save the 4-field student profile dictionary to SQLite."""
    return database.save_profile(profile)


def load_profile() -> dict:
    """Load the saved student profile dictionary, or ``{}`` if none exists."""
    return database.load_profile()
