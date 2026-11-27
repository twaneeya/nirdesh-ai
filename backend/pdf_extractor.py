
"""Hybrid PDF text extraction with page-wise Tesseract OCR."""

from __future__ import annotations

import os
import re
import shutil
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pymupdf

from backend import config
from backend.schemas import AnalysisError


@dataclass(frozen=True)
class ExtractedPDF:
    """Page-wise text and extraction confidence metadata."""

    pages: dict[int, str]
    total_pages: int
    empty_pages: list[int]
    total_chars: int
    page_methods: dict[int, str]
    ocr_required_pages: list[int]
    page_confidences: dict[int, float | None] = field(default_factory=dict)
    word_confidences: dict[int, list[float]] = field(default_factory=dict)
    word_confidence_records: dict[int, list[tuple[str, float]]] = field(
        default_factory=dict
    )


class WordConfidenceScores(list[float]):
    """List-compatible confidence scores with their corresponding OCR words."""

    def __init__(self) -> None:
        super().__init__()
        self.records: list[tuple[str, float]] = []


def _image_coverage(page: pymupdf.Page) -> float:
    """Estimate image coverage of a PDF page."""
    page_area = page.rect.width * page.rect.height

    if page_area <= 0:
        return 0.0

    image_area = 0.0

    try:
        for image in page.get_image_info():
            bbox = image.get("bbox")

            if bbox:
                rect = pymupdf.Rect(bbox)
                image_area += max(0.0, rect.width * rect.height)

    except Exception:
        return 0.0

    return min(image_area / page_area, 1.0)


def _has_corrupted_text(text: str) -> bool:
    """Detect obvious corruption in an existing text layer."""
    if not text:
        return False

    replacement_count = text.count("\ufffd")
    unusual_count = sum(
        1
        for char in text
        if ord(char) < 32 and char not in "\n\r\t"
    )

    return (
        replacement_count + unusual_count
    ) / max(len(text), 1) > 0.02


def _page_needs_ocr(text: str, image_coverage: float) -> bool:
    """Decide whether a page should be processed with OCR."""
    usable_chars = len(re.sub(r"\s+", "", text))

    if usable_chars < 50:
        return True

    if image_coverage >= 0.35 and usable_chars < 150:
        return True

    return _has_corrupted_text(text)


def _get_tesseract():
    """Load and configure Tesseract only when OCR is required."""
    try:
        import pytesseract
    except ImportError as exc:
        raise AnalysisError(
            "OCR dependencies are missing. Install the backend requirements "
            "using: pip install -r requirements-backend.txt"
        ) from exc

    configured_path = config.TESSERACT_CMD

    if configured_path and Path(configured_path).is_file():
        executable = str(Path(configured_path))
    else:
        executable = shutil.which(configured_path or "tesseract")

    if not executable:
        raise AnalysisError(
            "Tesseract OCR was not found. Install Tesseract or configure "
            "TESSERACT_CMD in your environment."
        )

    pytesseract.pytesseract.tesseract_cmd = executable

    if config.TESSDATA_PREFIX:
        os.environ["TESSDATA_PREFIX"] = config.TESSDATA_PREFIX

    try:
        pytesseract.get_tesseract_version()
        installed_languages = pytesseract.get_languages(config="")
    except Exception as exc:
        raise AnalysisError(
            "Tesseract could not be started. Check its installation "
            "and TESSERACT_CMD configuration."
        ) from exc

    requested_languages = [
        language.strip()
        for language in config.OCR_LANGUAGES.split("+")
        if language.strip()
    ]

    missing_languages = [
        language
        for language in requested_languages
        if language not in installed_languages
    ]

    if not requested_languages or missing_languages:
        missing = ", ".join(missing_languages) or "no valid language"

        raise AnalysisError(
            f"Required Tesseract language data is unavailable: {missing}. "
            "Install the language data or update OCR_LANGUAGES."
        )

    return pytesseract


def _run_page_ocr(
    page: pymupdf.Page,
    page_num: int,
    pytesseract: Any,
    started_at: float,
) -> tuple[str, float, list[float]]:
    """Render and OCR one page, returning text and confidence metadata."""
    remaining = (
        config.OCR_TOTAL_TIMEOUT_SECONDS
        - (time.monotonic() - started_at)
    )

    if remaining <= 0:
        raise AnalysisError(
            "The PDF exceeded the total OCR processing time limit."
        )

    dpi = config.OCR_DPI
    scale = dpi / 72.0

    estimated_width = page.rect.width * scale
    estimated_height = page.rect.height * scale
    estimated_pixels = estimated_width * estimated_height

    if estimated_pixels > config.OCR_MAX_PIXELS:
        raise AnalysisError(
            f"Page {page_num} is too large to process safely with OCR. "
            "Please upload a lower-resolution PDF."
        )

    image = None
    pixmap = None

    try:
        from PIL import Image

        pixmap = page.get_pixmap(
            matrix=pymupdf.Matrix(scale, scale),
            colorspace=pymupdf.csRGB,
            alpha=False,
        )

        if pixmap.width * pixmap.height > config.OCR_MAX_PIXELS:
            raise AnalysisError(
                f"Page {page_num} exceeds the configured OCR pixel limit."
            )

        image = Image.frombytes(
            "RGB",
            (pixmap.width, pixmap.height),
            pixmap.samples,
        )

        timeout = min(
            config.OCR_PAGE_TIMEOUT_SECONDS,
            remaining,
        )

        data = pytesseract.image_to_data(
            image,
            lang=config.OCR_LANGUAGES,
            config="--psm 3",
            output_type=pytesseract.Output.DICT,
            timeout=timeout,
        )

        line_parts: dict[tuple[int, int, int], list[str]] = {}
        word_scores = WordConfidenceScores()

        words = data.get("text", [])
        confidences = data.get("conf", [])

        for index, raw_word in enumerate(words):
            word = str(raw_word).strip()

            if not word:
                continue

            try:
                confidence = float(confidences[index])
            except (ValueError, TypeError, IndexError):
                confidence = -1.0

            if confidence >= 0:
                word_scores.append(confidence)
                word_scores.records.append((word, confidence))

            try:
                key = (
                    int(data["block_num"][index]),
                    int(data["par_num"][index]),
                    int(data["line_num"][index]),
                )
            except (KeyError, ValueError, TypeError, IndexError) as exc:
                raise AnalysisError(
                    f"OCR returned invalid word-position data on page {page_num}."
                ) from exc

            line_parts.setdefault(key, []).append(word)

        text_lines = [
            " ".join(line_words)
            for line_words in line_parts.values()
            if line_words
        ]

        extracted_text = "\n".join(text_lines)

        mean_confidence = (
            sum(word_scores) / len(word_scores)
            if word_scores
            else 0.0
        )

        return extracted_text, mean_confidence, word_scores

    except AnalysisError:
        raise

    except Exception as exc:
        message = str(exc).lower()

        if "timeout" in message or "timed out" in message:
            raise AnalysisError(
                f"OCR timed out while processing page {page_num}. "
                "Please try a smaller or clearer PDF."
            ) from exc

        raise AnalysisError(
            f"OCR failed while processing page {page_num}. "
            "Please verify the PDF and Tesseract installation."
        ) from exc

    finally:
        if image is not None:
            image.close()

        if pixmap is not None:
            del pixmap


def extract_pdf_pages(pdf_bytes: bytes) -> ExtractedPDF:
    """Extract native text first and OCR only pages that need it."""
    if not isinstance(pdf_bytes, (bytes, bytearray, memoryview)):
        raise AnalysisError(
            "Invalid PDF input: expected PDF file bytes."
        )

    raw_bytes = bytes(pdf_bytes)

    if not raw_bytes:
        raise AnalysisError("The uploaded PDF file is empty.")

    doc: pymupdf.Document | None = None

    try:
        doc = pymupdf.open(
            stream=raw_bytes,
            filetype="pdf",
        )

    except Exception as exc:
        raise AnalysisError(
            "Unable to read the uploaded file as a valid PDF. "
            "Please verify the file is not corrupted."
        ) from exc

    try:
        if doc.is_encrypted and doc.needs_pass:
            raise AnalysisError(
                "This PDF is password-protected or encrypted. "
                "Please upload an unlocked PDF."
            )

        total_pages = len(doc)

        if total_pages == 0:
            raise AnalysisError(
                "The uploaded PDF contains no pages."
            )

        if total_pages > config.MAX_PDF_PAGES:
            raise AnalysisError(
                f"This notice has {total_pages} pages, which exceeds the "
                f"current MVP limit of {config.MAX_PDF_PAGES} pages."
            )

        pages: dict[int, str] = {}
        page_methods: dict[int, str] = {}
        page_confidences: dict[int, float | None] = {}
        word_confidences: dict[int, list[float]] = {}
        word_confidence_records: dict[
            int, list[tuple[str, float]]
        ] = {}

        ocr_required_pages: list[int] = []

        # First pass: extract native PDF text page by page.
        for idx in range(total_pages):
            page_num = idx + 1

            try:
                page = doc.load_page(idx)
                text = page.get_text("text") or ""
                image_coverage = _image_coverage(page)

            except Exception as exc:
                raise AnalysisError(
                    f"Failed to extract text from page {page_num} of the PDF."
                ) from exc

            pages[page_num] = text
            page_methods[page_num] = "pymupdf"
            page_confidences[page_num] = None
            word_confidences[page_num] = []
            word_confidence_records[page_num] = []

            if _page_needs_ocr(text, image_coverage):
                ocr_required_pages.append(page_num)

        if len(ocr_required_pages) > config.OCR_MAX_PAGES:
            raise AnalysisError(
                f"This PDF requires OCR on {len(ocr_required_pages)} pages, "
                f"which exceeds the configured limit of "
                f"{config.OCR_MAX_PAGES} pages."
            )

        # Second pass: OCR only pages that need it.
        if ocr_required_pages:
            pytesseract = _get_tesseract()
            ocr_started_at = time.monotonic()

            for page_num in ocr_required_pages:
                if (
                    time.monotonic() - ocr_started_at
                    >= config.OCR_TOTAL_TIMEOUT_SECONDS
                ):
                    raise AnalysisError(
                        "The PDF exceeded the total OCR processing time limit."
                    )

                page = doc.load_page(page_num - 1)

                ocr_text, mean_confidence, word_scores = _run_page_ocr(
                    page,
                    page_num,
                    pytesseract,
                    ocr_started_at,
                )

                if ocr_text.strip():
                    pages[page_num] = ocr_text
                    page_methods[page_num] = "tesseract"
                    page_confidences[page_num] = mean_confidence
                    word_confidences[page_num] = list(word_scores)

                    word_confidence_records[page_num] = list(
                        getattr(word_scores, "records", [])
                    )

        total_chars = sum(
            len(text)
            for text in pages.values()
        )

        if total_chars > config.MAX_EXTRACTED_CHARS:
            raise AnalysisError(
                f"This notice's extracted text ({total_chars:,} characters) "
                f"exceeds the current MVP processing limit of "
                f"{config.MAX_EXTRACTED_CHARS:,} characters."
            )

        empty_pages = [
            page_num
            for page_num, text in pages.items()
            if not re.sub(r"\s+", "", text)
        ]

        non_whitespace_chars = sum(
            len(re.sub(r"\s+", "", text))
            for text in pages.values()
        )

        if non_whitespace_chars < 5:
            raise AnalysisError(
                "No usable text could be extracted from this PDF, even after "
                "OCR. Please upload a clearer or text-based PDF."
            )

        return ExtractedPDF(
            pages=pages,
            total_pages=total_pages,
            empty_pages=empty_pages,
            total_chars=total_chars,
            page_methods=page_methods,
            ocr_required_pages=ocr_required_pages,
            page_confidences=page_confidences,
            word_confidences=word_confidences,
            word_confidence_records=word_confidence_records,
        )

    finally:
        if doc is not None:
            doc.close()


def format_pages_for_prompt(pages: dict[int, str]) -> str:
    """Format 1-indexed pages clearly for Gemini prompt input."""
    sections: list[str] = []

    for page_num in sorted(pages.keys()):
        page_text = pages[page_num].strip()

        if not page_text:
            page_text = "[NO EXTRACTABLE TEXT ON THIS PAGE]"

        sections.append(
            f"--- PAGE {page_num} ---\n{page_text}"
        )

    return "\n\n".join(sections)
