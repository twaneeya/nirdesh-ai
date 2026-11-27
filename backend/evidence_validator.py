
"""Source evidence and strict Indian date validation for NIRDESH AI."""

from __future__ import annotations

import datetime as dt
import re
import unicodedata
from difflib import SequenceMatcher
from typing import Any

from backend import config


_LIGATURE_MAP = {
    "\ufb00": "ff",
    "\ufb01": "fi",
    "\ufb02": "fl",
    "\ufb03": "ffi",
    "\ufb04": "ffl",
    "\ufb05": "ft",
    "\ufb06": "st",
}

_QUOTE_MAP = {
    "\u2018": "'",
    "\u2019": "'",
    "\u201a": "'",
    "\u201b": "'",
    "\u2032": "'",
    "`": "'",
    "\u201c": '"',
    "\u201d": '"',
    "\u201e": '"',
    "\u201f": '"',
    "\u2033": '"',
}

_DASH_MAP = {
    "\u2010": "-",
    "\u2011": "-",
    "\u2012": "-",
    "\u2013": "-",
    "\u2014": "-",
    "\u2015": "-",
    "\u2212": "-",
}

_CHAR_TRANSLATION = str.maketrans({
    **_LIGATURE_MAP,
    **_QUOTE_MAP,
    **_DASH_MAP,
})

_MONTH_NAMES = {
    "jan": 1, "january": 1,
    "feb": 2, "february": 2,
    "mar": 3, "march": 3,
    "apr": 4, "april": 4,
    "may": 5,
    "jun": 6, "june": 6,
    "jul": 7, "july": 7,
    "aug": 8, "august": 8,
    "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10,
    "nov": 11, "november": 11,
    "dec": 12, "december": 12,
}


def normalize_text(
    text: str,
    *,
    dehyphenate_linebreaks: bool = True,
) -> str:
    """Normalise PDF or excerpt text for reliable evidence matching."""
    if not text:
        return ""

    cleaned = unicodedata.normalize("NFKC", text)
    cleaned = cleaned.translate(_CHAR_TRANSLATION)
    cleaned = re.sub(r"[\u00ad\u200b\u200c\u200d\ufeff]", "", cleaned)

    if dehyphenate_linebreaks:
        cleaned = re.sub(
            r"([A-Za-z0-9])-\s*[\r\n]+\s*([A-Za-z0-9])",
            r"\1\2",
            cleaned,
        )
    else:
        cleaned = re.sub(
            r"([A-Za-z0-9])-\s*[\r\n]+\s*([A-Za-z0-9])",
            r"\1-\2",
            cleaned,
        )

    cleaned = cleaned.lower()
    return re.sub(r"\s+", " ", cleaned).strip()


def _sliding_window_fuzzy_match(
    norm_excerpt: str,
    norm_page: str,
    threshold: float,
) -> tuple[bool, float]:
    """Conservative sliding-window fuzzy match on one page."""
    if len(norm_excerpt) < 15:
        return False, 0.0

    excerpt_words = norm_excerpt.split()
    page_words = norm_page.split()

    if len(excerpt_words) < 3 or len(page_words) < 3:
        return False, 0.0

    target_len = len(excerpt_words)
    excerpt_word_set = set(excerpt_words)
    best_ratio = 0.0

    min_win = max(2, target_len - 2)
    max_win = min(len(page_words), target_len + 2)

    for idx in range(len(page_words)):
        for win_len in range(min_win, max_win + 1):
            if idx + win_len > len(page_words):
                continue

            window_words = page_words[idx:idx + win_len]
            overlap = len(excerpt_word_set.intersection(window_words))

            if overlap / len(excerpt_word_set) < 0.65:
                continue

            candidate = " ".join(window_words)
            len_ratio = min(
                len(candidate),
                len(norm_excerpt),
            ) / max(len(candidate), len(norm_excerpt))

            if len_ratio < 0.80:
                continue

            ratio = SequenceMatcher(
                None,
                norm_excerpt,
                candidate,
            ).ratio()

            best_ratio = max(best_ratio, ratio)

            if best_ratio >= threshold:
                return True, best_ratio

    return False, best_ratio


def match_excerpt_on_page(
    excerpt: str | None,
    source_page: int | None,
    pages_by_num: dict[int, str],
    threshold: float | None = None,
) -> tuple[bool, str]:
    """Check whether an excerpt appears on its cited page."""
    if (
        source_page is None
        or not isinstance(source_page, int)
        or isinstance(source_page, bool)
    ):
        return False, "invalid_page"

    if source_page not in pages_by_num:
        return False, "invalid_page"

    if not excerpt or not isinstance(excerpt, str):
        return False, "missing_excerpt"

    norm_excerpt = normalize_text(excerpt)
    norm_excerpt_hyphen = normalize_text(
        excerpt,
        dehyphenate_linebreaks=False,
    )

    if len(re.sub(r"\s+", "", norm_excerpt)) < 5:
        return False, "missing_excerpt"

    page_text = pages_by_num[source_page]

    page_variants = (
        normalize_text(page_text),
        normalize_text(page_text, dehyphenate_linebreaks=False),
    )

    for excerpt_var in (norm_excerpt, norm_excerpt_hyphen):
        for page_var in page_variants:
            if excerpt_var and excerpt_var in page_var:
                return True, "exact"

    if re.search(r"[A-Za-z]-\s*[\r\n]+\s*[A-Za-z]", page_text):
        folded_excerpt = re.sub(
            r"(?<=[a-z])-(?=[a-z])",
            "",
            norm_excerpt,
        )
        folded_page = re.sub(
            r"(?<=[a-z])-(?=[a-z])",
            "",
            page_variants[0],
        )

        if folded_excerpt and folded_excerpt in folded_page:
            return True, "exact"

    effective_threshold = (
        config.EVIDENCE_SIMILARITY_THRESHOLD
        if threshold is None
        else threshold
    )

    for excerpt_var in (norm_excerpt, norm_excerpt_hyphen):
        for page_var in page_variants:
            matched, _ = _sliding_window_fuzzy_match(
                excerpt_var,
                page_var,
                effective_threshold,
            )

            if matched:
                return True, "fuzzy"

    return False, "not_found"


def _confidence_threshold(name: str, default: float) -> float:
    """Read a confidence threshold with a safe fallback."""
    value = getattr(config, name, default)

    try:
        value = float(value)
    except (TypeError, ValueError):
        return default

    if not 0 <= value <= 100:
        return default

    return value


def _normalise_confidence_word(word: str) -> str:
    """Normalise an OCR word for comparison with excerpt tokens."""
    normalised = normalize_text(word)
    return re.sub(r"^[^\w]+|[^\w]+$", "", normalised)


def _confidence_check(
    excerpt: str,
    source_page: int | None,
    page_methods: dict[int, str] | None,
    page_confidences: dict[int, float | None] | None,
    word_confidence_records: dict[
        int, list[tuple[str, float]]
    ] | None,
) -> bool:
    """Return True only when OCR confidence is sufficient for verification.

    Native PyMuPDF pages do not require OCR confidence scores.
    OCR pages require:
    - Minimum page confidence.
    - Minimum confidence for every excerpt word.
    - A stricter threshold for date and number tokens.
    """
    if source_page is None:
        return False

    if not page_methods or page_methods.get(source_page) != "tesseract":
        return True

    page_threshold = _confidence_threshold(
        "OCR_MIN_PAGE_CONFIDENCE",
        80.0,
    )
    word_threshold = _confidence_threshold(
        "OCR_MIN_WORD_CONFIDENCE",
        70.0,
    )
    strict_threshold = _confidence_threshold(
        "OCR_MIN_DATE_TOKEN_CONFIDENCE",
        90.0,
    )

    page_confidence = (page_confidences or {}).get(source_page)

    if page_confidence is None or page_confidence < page_threshold:
        return False

    records = (word_confidence_records or {}).get(source_page, [])

    if not records:
        return False

    excerpt_tokens = [
        token
        for token in (
            _normalise_confidence_word(word)
            for word in normalize_text(excerpt).split()
        )
        if token
    ]

    ocr_tokens: list[tuple[str, float]] = []

    for word, confidence in records:
        token = _normalise_confidence_word(str(word))

        if not token:
            continue

        try:
            score = float(confidence)
        except (TypeError, ValueError):
            return False

        ocr_tokens.append((token, score))

    if not excerpt_tokens or not ocr_tokens:
        return False

    # Find the best contiguous OCR token sequence corresponding
    # to the excerpt. Missing or unrecognised words fail safely.
    best_start: int | None = None
    best_ratio = 0.0

    for start in range(len(ocr_tokens)):
        candidate = [
            token
            for token, _ in ocr_tokens[start:start + len(excerpt_tokens)]
        ]

        if not candidate:
            continue

        ratio = SequenceMatcher(
            None,
            excerpt_tokens,
            candidate,
        ).ratio()

        if ratio > best_ratio:
            best_ratio = ratio
            best_start = start

    if best_start is None or best_ratio < 0.90:
        return False

    matched_records = ocr_tokens[
        best_start:best_start + len(excerpt_tokens)
    ]

    if len(matched_records) != len(excerpt_tokens):
        return False

    for token, (_, confidence) in zip(
        excerpt_tokens,
        matched_records,
    ):
        required_threshold = (
            strict_threshold
            if re.search(r"\d", token)
            else word_threshold
        )

        if confidence < required_threshold:
            return False

    return True


def _build_iso_date(
    year: int,
    month: int,
    day: int,
) -> str | None:
    """Validate calendar correctness and return YYYY-MM-DD."""
    if not (1900 <= year <= 2100):
        return None

    try:
        return dt.date(year, month, day).isoformat()
    except ValueError:
        return None


def extract_dates_from_text(text: str) -> list[str]:
    """Extract unambiguous full dates using Indian day-first rules."""
    if not text:
        return []

    norm = unicodedata.normalize(
        "NFKC",
        text,
    ).translate(_CHAR_TRANSLATION)

    found: list[str] = []
    occupied_spans: list[tuple[int, int]] = []

    def overlaps(start: int, end: int) -> bool:
        return any(
            not (end <= s or start >= e)
            for s, e in occupied_spans
        )

    # ISO: YYYY-MM-DD
    for match in re.finditer(
        r"\b((?:19|20)\d{2})-(\d{1,2})-(\d{1,2})\b",
        norm,
    ):
        iso = _build_iso_date(
            int(match.group(1)),
            int(match.group(2)),
            int(match.group(3)),
        )

        if iso:
            found.append(iso)
            occupied_spans.append(match.span())

    # Indian numeric date: DD/MM/YYYY, DD-MM-YYYY, DD.MM.YYYY
    for match in re.finditer(
        r"\b(\d{1,2})[./-](\d{1,2})[./-]((?:19|20)\d{2})\b",
        norm,
    ):
        if overlaps(*match.span()):
            continue

        iso = _build_iso_date(
            int(match.group(3)),
            int(match.group(2)),
            int(match.group(1)),
        )

        if iso:
            found.append(iso)
            occupied_spans.append(match.span())

    month_pattern = "|".join(
        sorted(_MONTH_NAMES, key=len, reverse=True)
    )

    # DD Month YYYY
    for match in re.finditer(
        rf"\b(\d{{1,2}})(?:st|nd|rd|th)?\s+"
        rf"(?:of\s+)?({month_pattern})\.?,?\s+"
        rf"((?:19|20)\d{{2}})\b",
        norm,
        flags=re.IGNORECASE,
    ):
        if overlaps(*match.span()):
            continue

        iso = _build_iso_date(
            int(match.group(3)),
            _MONTH_NAMES[match.group(2).lower()],
            int(match.group(1)),
        )

        if iso:
            found.append(iso)
            occupied_spans.append(match.span())

    # Month DD, YYYY
    for match in re.finditer(
        rf"\b({month_pattern})\.?\s+"
        rf"(\d{{1,2}})(?:st|nd|rd|th)?,?\s+"
        rf"((?:19|20)\d{{2}})\b",
        norm,
        flags=re.IGNORECASE,
    ):
        if overlaps(*match.span()):
            continue

        iso = _build_iso_date(
            int(match.group(3)),
            _MONTH_NAMES[match.group(1).lower()],
            int(match.group(2)),
        )

        if iso:
            found.append(iso)
            occupied_spans.append(match.span())

    return list(dict.fromkeys(found))


def parse_explicit_date(raw_date: str | None) -> str | None:
    """Parse a full date string into strict ISO format."""
    if not raw_date or not isinstance(raw_date, str):
        return None

    stripped = raw_date.strip()

    if not stripped:
        return None

    extracted = extract_dates_from_text(stripped)

    if len(extracted) == 1:
        return extracted[0]

    return None


def _excerpt_has_ambiguous_or_partial_date(text: str) -> bool:
    """Detect partial dates or dates with two-digit years."""
    norm = unicodedata.normalize(
        "NFKC",
        text,
    ).translate(_CHAR_TRANSLATION).lower()

    if re.search(r"\b\d{1,2}[./-]\d{1,2}[./-]\d{2}\b", norm):
        return True

    month_pattern = "|".join(
        sorted(_MONTH_NAMES, key=len, reverse=True)
    )

    if re.search(
        rf"\b\d{{1,2}}(?:st|nd|rd|th)?\s+"
        rf"(?:of\s+)?(?:{month_pattern})\b"
        rf"(?!\.?,?\s+(?:19|20)\d{{2}})",
        norm,
    ):
        return True

    if re.search(r"\b\d{1,2}[./-]\d{1,2}\b(?![./-]\d)", norm):
        return True

    return False


def validate_deadline_item(
    item: dict[str, Any],
    pages_by_num: dict[int, str],
    *,
    page_methods: dict[int, str] | None = None,
    page_confidences: dict[int, float | None] | None = None,
    word_confidence_records: dict[
        int, list[tuple[str, float]]
    ] | None = None,
) -> dict[str, Any]:
    """Validate evidence, OCR confidence and strict Indian date rules."""
    text = str(item.get("text") or "").strip()
    source_page = item.get("source_page")
    excerpt = str(item.get("excerpt") or "").strip()
    raw_status = str(item.get("status") or "needs_check")
    raw_date = item.get("date")

    matched, _ = match_excerpt_on_page(
        excerpt,
        source_page,
        pages_by_num,
    )

    confidence_ok = (
        matched
        and _confidence_check(
            excerpt,
            source_page,
            page_methods,
            page_confidences,
            word_confidence_records,
        )
    )

    parsed_input_date = parse_explicit_date(raw_date)
    excerpt_dates = extract_dates_from_text(excerpt)

    validated_date: str | None = None
    date_verified = False

    if matched and parsed_input_date is not None:
        if parsed_input_date in excerpt_dates:
            validated_date = parsed_input_date
            date_verified = True

    elif matched and raw_date is None:
        if (
            len(excerpt_dates) == 1
            and not _excerpt_has_ambiguous_or_partial_date(excerpt)
        ):
            validated_date = excerpt_dates[0]
            date_verified = True

    if (
        raw_status == "needs_check"
        or not matched
        or not confidence_ok
        or not date_verified
    ):
        final_status = "needs_check"
        if not confidence_ok:
            validated_date = None

    elif raw_status == "neutral":
        final_status = "neutral"

    else:
        final_status = "verified"

    valid_page = (
        source_page
        if isinstance(source_page, int)
        and not isinstance(source_page, bool)
        else None
    )

    return {
        "text": text,
        "source_page": valid_page,
        "excerpt": excerpt,
        "status": final_status,
        "date": validated_date,
    }


def validate_extracted_item(
    item: dict[str, Any],
    pages_by_num: dict[int, str],
    *,
    page_methods: dict[int, str] | None = None,
    page_confidences: dict[int, float | None] | None = None,
    word_confidence_records: dict[
        int, list[tuple[str, float]]
    ] | None = None,
) -> dict[str, Any]:
    """Validate source page, excerpt presence and OCR confidence."""
    text = str(item.get("text") or "").strip()
    source_page = item.get("source_page")
    excerpt = str(item.get("excerpt") or "").strip()
    raw_status = str(item.get("status") or "needs_check")

    matched, _ = match_excerpt_on_page(
        excerpt,
        source_page,
        pages_by_num,
    )

    confidence_ok = (
        matched
        and _confidence_check(
            excerpt,
            source_page,
            page_methods,
            page_confidences,
            word_confidence_records,
        )
    )

    if (
        not matched
        or not confidence_ok
        or raw_status == "needs_check"
    ):
        final_status = "needs_check"

    elif raw_status == "neutral":
        final_status = "neutral"

    else:
        final_status = "verified"

    valid_page = (
        source_page
        if isinstance(source_page, int)
        and not isinstance(source_page, bool)
        else None
    )

    return {
        "text": text,
        "source_page": valid_page,
        "excerpt": excerpt,
        "status": final_status,
    }
