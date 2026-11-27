"""
NIRDESH AI — Optional Development Preview Data
==============================================

Activated ONLY when the environment variable NIRDESH_PREVIEW=1 is set.
Must remain OFF (unset or 0) in normal production mode.

All data in this file is clearly fictional and exists solely for visual
inspection of the UI before the real backend is connected.

Before the final hackathon demo:
  - Set NIRDESH_PREVIEW=0 or unset the variable.
  - Delete this file (dev_sample_data.py).
"""

from __future__ import annotations

SAMPLE_PROFILE: dict = {
    "college": "Sample Institute of Technology",
    "course": "B.Tech",
    "branch": "Information Technology",
    "academic_year": "Second Year",
}

SAMPLE_NOTICE: dict = {
    "id": "preview_notice_001",
    "title": "Fictional Odd Semester Examination Registration & Scholarship Renewal Notice",
    "issuing_authority": "Office of the Controller of Examinations (Sample)",
    "summary": (
        "This fictional notice announces registration for the upcoming Odd Semester "
        "examinations and renewal of the Merit-Cum-Means Scholarship. Second-year "
        "B.Tech students must submit the registration form and required documents "
        "before the stated deadlines."
    ),
    "deadlines": [
        {
            "text": "Last date to submit examination registration form online",
            "date": "2026-12-10",
            "source_page": 1,
            "excerpt": "All eligible students must complete online exam registration on or before 10 December 2026.",
            "status": "verified",
        },
        {
            "text": "Submission of physical fee receipt at the department office",
            "date": None,
            "source_page": 2,
            "excerpt": "Printed fee receipts should be handed over to the department clerk shortly after online payment.",
            "status": "needs_check",
        },
    ],
    "eligibility": [
        {
            "text": "Open to regular B.Tech students in Second Year and above",
            "applies_to_student": "yes",
            "source_page": 1,
            "excerpt": "Regularly enrolled B.Tech students from Second Year onwards are eligible to register.",
            "status": "verified",
        },
        {
            "text": "Final-year backlog candidates must apply through a separate supplementary portal",
            "applies_to_student": "no",
            "source_page": 1,
            "excerpt": "Final-year students appearing for backlog papers only must use the supplementary form.",
            "status": "verified",
        },
        {
            "text": "Scholarship renewal requires minimum 75% attendance in the current semester",
            "applies_to_student": "unknown",
            "source_page": 2,
            "excerpt": "Applicants for Merit-Cum-Means renewal must have at least 75% recorded attendance.",
            "status": "needs_check",
        },
        {
            "text": "Hostel residents must obtain warden clearance before examination admit card issue",
            "source_page": 2,
            "excerpt": "Hostel students are advised to clear mess and room dues prior to admit card collection.",
            "status": "neutral",
        },
    ],
    "required_documents": [
        {
            "text": "Valid College Student ID Card (photocopy)",
            "source_page": 1,
            "excerpt": "Attach a self-attested photocopy of your current College Student ID Card.",
            "status": "verified",
        },
        {
            "text": "Previous semester grade sheet printout",
            "source_page": 2,
            "excerpt": "Students applying for scholarship renewal should include their latest semester marksheet.",
            "status": "neutral",
        },
    ],
    "instructions": [
        {
            "text": "Download the admit card from the student portal three days prior to the first exam",
            "source_page": 2,
            "excerpt": "Admit cards will be available for download on the student portal 72 hours before commencement.",
            "status": "verified",
        },
        {
            "text": "Contact the examination cell for any discrepancy in subject codes",
            "source_page": 2,
            "excerpt": "Any mismatch in registered subject codes should be reported immediately to the exam cell.",
            "status": "neutral",
        },
    ],
    "tasks": [
        {
            "id": "preview_task_01",
            "text": "Complete online Odd Semester examination registration on the student portal",
            "deadline": "2026-12-10",
            "source_page": 1,
            "excerpt": "All eligible students must complete online exam registration on or before 10 December 2026.",
            "status": "verified",
            "completed": False,
        },
        {
            "id": "preview_task_02",
            "text": "Submit printed fee receipt to the IT department office",
            "deadline": None,
            "source_page": 2,
            "excerpt": "Printed fee receipts should be handed over to the department clerk shortly after online payment.",
            "status": "needs_check",
            "completed": False,
        },
        {
            "id": "preview_task_03",
            "text": "Verify attendance percentage with class coordinator for scholarship renewal",
            "deadline": None,
            "source_page": 2,
            "excerpt": "Applicants for Merit-Cum-Means renewal must have at least 75% recorded attendance.",
            "status": "neutral",
            "completed": True,
        },
    ],
}

SAMPLE_HISTORY: list[dict] = [
    {
        "id": "preview_notice_001",
        "title": SAMPLE_NOTICE["title"],
        "issuing_authority": SAMPLE_NOTICE["issuing_authority"],
        "analysed_at": "2026-11-24",
        "task_count": len(SAMPLE_NOTICE["tasks"]),
    },
    {
        "id": "preview_notice_002",
        "title": "Fictional Annual Technical Symposium Call for Volunteers",
        "issuing_authority": "Department of Information Technology (Sample)",
        "analysed_at": "2026-11-18",
        "task_count": 2,
    },
]

SAMPLE_NOTICE_2: dict = {
    "id": "preview_notice_002",
    "title": "Fictional Annual Technical Symposium Call for Volunteers",
    "issuing_authority": "Department of Information Technology (Sample)",
    "summary": (
        "Fictional invitation for undergraduate students to volunteer as event "
        "coordinators for the upcoming Annual Technical Symposium."
    ),
    "deadlines": [
        {
            "text": "Volunteer sign-up form closing date",
            "date": "2026-12-02",
            "source_page": 1,
            "excerpt": "Interested students must fill out the volunteer form by 2 December 2026.",
            "status": "verified",
        }
    ],
    "eligibility": [
        {
            "text": "Open to all B.Tech IT and CSE students",
            "applies_to_student": "yes",
            "source_page": 1,
            "excerpt": "Students enrolled in IT and CSE departments are invited to apply.",
            "status": "verified",
        }
    ],
    "required_documents": [],
    "instructions": [
        {
            "text": "Attend the orientation briefing in Seminar Hall B after selection",
            "source_page": 1,
            "excerpt": "Selected volunteers will attend a brief orientation in Seminar Hall B.",
            "status": "neutral",
        }
    ],
    "tasks": [
        {
            "id": "preview_task_201",
            "text": "Submit volunteer registration form",
            "deadline": "2026-12-02",
            "source_page": 1,
            "excerpt": "Interested students must fill out the volunteer form by 2 December 2026.",
            "status": "verified",
            "completed": False,
        },
        {
            "id": "preview_task_202",
            "text": "Attend volunteer orientation in Seminar Hall B",
            "deadline": None,
            "source_page": 1,
            "excerpt": "Selected volunteers will attend a brief orientation in Seminar Hall B.",
            "status": "neutral",
            "completed": False,
        },
    ],
}


def get_preview_notice(notice_id: str | None = None) -> dict:
    """Return a fictional notice dict for preview mode."""
    if notice_id == "preview_notice_002":
        return SAMPLE_NOTICE_2
    return SAMPLE_NOTICE


def get_preview_history() -> list[dict]:
    """Return a fictional history list for preview mode."""
    return SAMPLE_HISTORY
