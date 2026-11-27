"""End-to-end notice processing, personalisation, task generation, and persistence."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

from backend import database
from backend.evidence_validator import (
    parse_explicit_date,
    validate_deadline_item,
    validate_extracted_item,
)
from backend.gemini_service import analyse_with_gemini
from backend.pdf_extractor import extract_pdf_pages
from backend.schemas import AnalysisError, NoticeOutput, normalize_profile

# Unprovided personal attributes that cannot be satisfied from the 4-field profile.
_UNPROVIDED_ATTR_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\b(?:cgpa|sgpa|gpa|percentage|percent|marks|score|grade)\b", re.I),
    re.compile(r"\b(?:income|salary|stipend|family\s+income|annual\s+income)\b", re.I),
    re.compile(
        r"\b(?:category|caste|sc|st|obc|ews|pwd|divyang|minority|domicile|resident)\b",
        re.I,
    ),
    re.compile(r"\b(?:attendance|backlog|backlogs|arrear|arrears|kt|atkt)\b", re.I),
    re.compile(r"\b(?:hostel|hosteller|day\s+scholar|scholarship|fee\s+receipt)\b", re.I),
    re.compile(r"\b(?:age\s+limit|below\s+\d+\s+years|gender|female\s+only|male\s+only)\b", re.I),
)

_YEAR_ALIASES: dict[int, tuple[str, ...]] = {
    1: ("1st year", "first year", "1st yr", "first-year", "1st-year", "year 1", "i year", "sem 1", "sem 2", "semester 1", "semester 2"),
    2: ("2nd year", "second year", "2nd yr", "second-year", "2nd-year", "year 2", "ii year", "sem 3", "sem 4", "semester 3", "semester 4"),
    3: ("3rd year", "third year", "3rd yr", "third-year", "3rd-year", "year 3", "iii year", "sem 5", "sem 6", "semester 5", "semester 6"),
    4: ("4th year", "fourth year", "4th yr", "fourth-year", "4th-year", "year 4", "iv year", "final year", "sem 7", "sem 8", "semester 7", "semester 8"),
}

_COURSE_ALIASES: dict[str, tuple[str, ...]] = {
    "btech": ("b.tech", "btech", "b. tech", "bachelor of technology", "b.e.", "b.e", "be "),
    "mtech": ("m.tech", "mtech", "m. tech", "master of technology", "m.e.", "m.e"),
    "bca": ("bca", "b.c.a", "bachelor of computer applications"),
    "mca": ("mca", "m.c.a", "master of computer applications"),
    "bba": ("bba", "b.b.a", "bachelor of business administration"),
    "mba": ("mba", "m.b.a", "master of business administration"),
    "bsc": ("b.sc", "bsc", "bachelor of science"),
    "msc": ("m.sc", "msc", "master of science"),
    "bcom": ("b.com", "bcom", "bachelor of commerce"),
    "mcom": ("m.com", "mcom", "master of commerce"),
    "ba": ("b.a.", "b.a", "bachelor of arts"),
    "ma": ("m.a.", "m.a", "master of arts"),
    "phd": ("ph.d", "phd", "doctor of philosophy"),
    "diploma": ("diploma", "polytechnic"),
}

_BRANCH_ALIASES: dict[str, tuple[str, ...]] = {
    "it": ("information technology", "b.tech it", "btech it", " it ", "(it)", "it,", "it."),
    "cse": ("computer science", "computer science and engineering", "cse", "cs&e", "comp sci"),
    "ece": ("electronics and communication", "electronics & communication", "ece"),
    "eee": ("electrical and electronics", "electrical & electronics", "eee"),
    "ee": ("electrical engineering", " ee ", "(ee)"),
    "me": ("mechanical engineering", "mechanical", " me ", "(me)"),
    "ce": ("civil engineering", "civil", " ce ", "(ce)"),
    "aids": ("artificial intelligence and data science", "ai & ds", "aids"),
    "aiml": ("artificial intelligence and machine learning", "ai & ml", "aiml"),
}


def generate_notice_id(pdf_bytes: bytes, student_profile: dict[str, Any] | None) -> str:
    """Generate a deterministic SHA-256 notice ID from PDF bytes and profile."""
    normalized = normalize_profile(student_profile)
    profile_serialised = json.dumps(
        normalized,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")

    digest = hashlib.sha256()
    digest.update(pdf_bytes)
    digest.update(b"\n--NIRDESH-PROFILE--\n")
    digest.update(profile_serialised)
    return digest.hexdigest()


def _detect_years_in_text(text: str) -> set[int]:
    lowered = f" {text.lower()} "
    matched: set[int] = set()
    for year_num, phrases in _YEAR_ALIASES.items():
        if any(p in lowered for p in phrases):
            matched.add(year_num)
    # Also check bare digit year like "2" if passed in student profile
    stripped = text.strip().lower()
    if stripped in {"1", "i", "first", "1st"}:
        matched.add(1)
    elif stripped in {"2", "ii", "second", "2nd"}:
        matched.add(2)
    elif stripped in {"3", "iii", "third", "3rd"}:
        matched.add(3)
    elif stripped in {"4", "iv", "fourth", "4th"}:
        matched.add(4)
    return matched


def _detect_courses_in_text(text: str) -> set[str]:
    lowered = f" {text.lower()} "
    matched: set[str] = set()
    for canonical, aliases in _COURSE_ALIASES.items():
        for alias in aliases:
            if alias in lowered:
                matched.add(canonical)
                break
    return matched


def _detect_branches_in_text(text: str) -> set[str]:
    lowered = f" {text.lower()} "
    matched: set[str] = set()
    for canonical, aliases in _BRANCH_ALIASES.items():
        for alias in aliases:
            if alias in lowered:
                matched.add(canonical)
                break
    # Also handle short branch code when profile itself is just "IT" or "CSE"
    stripped = text.strip().lower()
    if stripped in _BRANCH_ALIASES:
        matched.add(stripped)
    return matched


def evaluate_eligibility_personalisation(
    item: dict[str, Any],
    student_profile: dict[str, str],
) -> str:
    """Determine 'yes', 'no', or 'unknown' without inventing missing profile data."""
    profile = normalize_profile(student_profile)
    gemini_choice = str(item.get("applies_to_student") or "unknown").lower()
    if gemini_choice not in ("yes", "no", "unknown"):
        gemini_choice = "unknown"

    combined_text = f"{item.get('text', '')} {item.get('excerpt', '')}".strip()

    # If the entire student profile is blank, we cannot conclude yes or no safely
    if not any(profile.values()):
        return "unknown"

    # 1. Deterministic check for clear mismatches (course, year, branch)
    req_courses = _detect_courses_in_text(combined_text)
    prof_courses = _detect_courses_in_text(profile["course"]) if profile["course"] else set()
    if req_courses and prof_courses and not req_courses.intersection(prof_courses):
        return "no"

    req_years = _detect_years_in_text(combined_text)
    prof_years = (
        _detect_years_in_text(profile["academic_year"])
        if profile["academic_year"]
        else set()
    )
    if req_years and prof_years and not req_years.intersection(prof_years):
        return "no"

    req_branches = _detect_branches_in_text(combined_text)
    prof_branches = (
        _detect_branches_in_text(profile["branch"]) if profile["branch"] else set()
    )
    if req_branches and prof_branches and not req_branches.intersection(prof_branches):
        return "no"

    # 2. If requirement demands attributes absent from the 4-field profile, never say "yes"
    if any(pattern.search(combined_text) for pattern in _UNPROVIDED_ATTR_PATTERNS):
        return "no" if gemini_choice == "no" else "unknown"

    # 3. If requirement mentions course/year/branch that is missing from student's profile
    if req_courses and not prof_courses:
        return "unknown"
    if req_years and not prof_years:
        return "unknown"
    if req_branches and not prof_branches:
        return "unknown"

    # 4. If requirement explicitly mentions college/institute when student college is empty
    if re.search(r"\b(?:college|institute|university|campus)\b", combined_text, re.I):
        if not profile["college"] and not (req_courses or req_years or req_branches):
            return "unknown"

    # 5. Deterministic positive match when all mentioned course/year/branch match profile
    mentioned_dimensions = 0
    matched_dimensions = 0
    if req_courses:
        mentioned_dimensions += 1
        if req_courses.intersection(prof_courses):
            matched_dimensions += 1
    if req_years:
        mentioned_dimensions += 1
        if req_years.intersection(prof_years):
            matched_dimensions += 1
    if req_branches:
        mentioned_dimensions += 1
        if req_branches.intersection(prof_branches):
            matched_dimensions += 1

    if mentioned_dimensions > 0 and mentioned_dimensions == matched_dimensions:
        # All explicitly mentioned dimensions matched and no unprovided attrs detected
        if item.get("status") == "needs_check" and gemini_choice == "unknown":
            return "unknown"
        return "yes"

    # If Gemini returned "yes" but couldn't be verified against any non-empty profile field
    if gemini_choice == "yes" and item.get("status") == "needs_check":
        return "unknown"

    return gemini_choice


def _generate_task_id(
    norm_task_text: str,
    source_page: int | None,
    deadline: str | None,
    seen_ids: set[str],
) -> str:
    """Create a stable deterministic task ID within a notice."""
    payload = f"{norm_task_text}|{source_page or ''}|{deadline or ''}".encode("utf-8")
    base = f"task_{hashlib.sha256(payload).hexdigest()[:12]}"
    candidate = base
    suffix = 2
    while candidate in seen_ids:
        candidate = f"{base}_{suffix}"
        suffix += 1
    seen_ids.add(candidate)
    return candidate


def process_notice(
    pdf_bytes: bytes,
    student_profile: dict[str, Any] | None,
    *,
    db_path: Path | str | None = None,
    gemini_client: Any | None = None,
) -> dict[str, Any]:
    """Run the full NIRDESH AI notice analysis pipeline and persist to SQLite."""
    normalized_profile = normalize_profile(student_profile)
    extracted_pdf = extract_pdf_pages(pdf_bytes)
    notice_id = generate_notice_id(pdf_bytes, normalized_profile)

    ai_result = analyse_with_gemini(
        pages=extracted_pdf.pages,
        student_profile=normalized_profile,
        client=gemini_client,
    )

    pages_by_num = extracted_pdf.pages

    validated_deadlines = [
        validate_deadline_item(
            deadline.model_dump(),
            pages_by_num,
            page_methods=extracted_pdf.page_methods,
            page_confidences=extracted_pdf.page_confidences,
            word_confidence_records=extracted_pdf.word_confidence_records,
        )
        for deadline in ai_result.deadlines
    ]
    validated_deadline_dates: set[str] = {
        d["date"] for d in validated_deadlines if d.get("date")
    }

    validated_eligibility: list[dict[str, Any]] = []
    for item in ai_result.eligibility:
        raw_dict = item.model_dump()
        if not (raw_dict.get("text") or "").strip():
            continue
        base_validated = validate_extracted_item(
            raw_dict,
            pages_by_num,
            page_methods=extracted_pdf.page_methods,
            page_confidences=extracted_pdf.page_confidences,
            word_confidence_records=extracted_pdf.word_confidence_records,
        )
        base_validated["applies_to_student"] = evaluate_eligibility_personalisation(
            {**base_validated, "applies_to_student": raw_dict.get("applies_to_student", "unknown")},
            normalized_profile,
        )
        validated_eligibility.append(base_validated)

    validated_documents = [
        validate_extracted_item(
             doc.model_dump(),
             pages_by_num,
             page_methods=extracted_pdf.page_methods,
             page_confidences=extracted_pdf.page_confidences,
             word_confidence_records=extracted_pdf.word_confidence_records,
         )
         for doc in ai_result.required_documents
   ]

    validated_instructions = [
        validate_extracted_item(
            instruction.model_dump(),
            pages_by_num,
            page_methods=extracted_pdf.page_methods,
            page_confidences=extracted_pdf.page_confidences,
            word_confidence_records=extracted_pdf.word_confidence_records,
        )
        for instruction in ai_result.instructions
    ]

    validated_tasks: list[dict[str, Any]] = []
    seen_task_texts: set[str] = set()
    seen_task_ids: set[str] = set()

    for task in ai_result.tasks:
        raw_task = task.model_dump()
        task_text = str(raw_task.get("text") or "").strip()
        if not task_text:
            continue

        norm_task_text = re.sub(r"\s+", " ", task_text.lower()).strip()
        if norm_task_text in seen_task_texts:
            continue
        seen_task_texts.add(norm_task_text)

        evidence_checked = validate_extracted_item(
            raw_task,
            pages_by_num,
            page_methods=extracted_pdf.page_methods,
            page_confidences=extracted_pdf.page_confidences,
            word_confidence_records=extracted_pdf.word_confidence_records,
        )
        # Task deadline must correspond to a validated deadline item from the same notice
        raw_deadline = raw_task.get("deadline")
        parsed_task_deadline = parse_explicit_date(raw_deadline) if raw_deadline else None
        if parsed_task_deadline and parsed_task_deadline in validated_deadline_dates:
            final_deadline: str | None = parsed_task_deadline
        else:
            final_deadline = None
            if raw_deadline is not None:
                # Claimed a deadline not supported by validated deadlines
                evidence_checked["status"] = "needs_check"

        task_id = _generate_task_id(
            norm_task_text=norm_task_text,
            source_page=evidence_checked["source_page"],
            deadline=final_deadline,
            seen_ids=seen_task_ids,
        )

        validated_tasks.append(
            {
                "id": task_id,
                "text": task_text,
                "deadline": final_deadline,
                "source_page": evidence_checked["source_page"],
                "excerpt": evidence_checked["excerpt"],
                "status": evidence_checked["status"],
                "completed": False,
            }
        )

    notice_payload = NoticeOutput(
        id=notice_id,
        title=(ai_result.title or "").strip() or "Untitled Notice",
        issuing_authority=(ai_result.issuing_authority or "").strip(),
        summary=(ai_result.summary or "").strip(),
        deadlines=validated_deadlines,
        eligibility=validated_eligibility,
        required_documents=validated_documents,
        instructions=validated_instructions,
        tasks=validated_tasks,
    ).model_dump()

    try:
        return database.save_notice(notice_payload, db_path=db_path)
    except AnalysisError:
        raise
    except Exception as exc:
        raise AnalysisError("Failed to persist analysed notice.") from exc
