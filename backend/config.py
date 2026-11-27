
"""Configuration and environment loading for NIRDESH AI backend."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

from backend.schemas import AnalysisError

BACKEND_DIR: Path = Path(__file__).resolve().parent
PROJECT_ROOT: Path = BACKEND_DIR.parent
DATA_DIR: Path = PROJECT_ROOT / "data"
DB_PATH: Path = DATA_DIR / "nirdesh_ai.db"
ENV_PATH: Path = PROJECT_ROOT / ".env"

load_dotenv(dotenv_path=ENV_PATH, override=False)


def _get_int_env(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        value = int(raw.strip())
        return value if value > 0 else default
    except ValueError:
        return default


def _get_float_env(name: str, default: float) -> float:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        value = float(raw.strip())
        return value if value > 0 else default
    except ValueError:
        return default


MAX_PDF_PAGES: int = _get_int_env("NIRDESH_MAX_PDF_PAGES", 25)
MAX_EXTRACTED_CHARS: int = _get_int_env("NIRDESH_MAX_EXTRACTED_CHARS", 120_000)
MAX_GEMINI_INPUT_CHARS: int = _get_int_env("NIRDESH_MAX_GEMINI_INPUT_CHARS", 100_000)
GEMINI_TIMEOUT_SECONDS: float = _get_float_env("NIRDESH_GEMINI_TIMEOUT", 60.0)
GEMINI_TEMPERATURE: float = 0.1
EVIDENCE_SIMILARITY_THRESHOLD: float = 0.92

# OCR configuration
TESSERACT_CMD: str = (
    os.getenv("TESSERACT_CMD", "").strip()
    or r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)
TESSDATA_PREFIX: str = os.getenv("TESSDATA_PREFIX", "").strip()
OCR_LANGUAGES: str = os.getenv("OCR_LANGUAGES", "eng").strip() or "eng"
OCR_DPI: int = _get_int_env("NIRDESH_OCR_DPI", 200)
OCR_MAX_PAGES: int = _get_int_env("NIRDESH_OCR_MAX_PAGES", 10)
OCR_PAGE_TIMEOUT_SECONDS: float = _get_float_env("NIRDESH_OCR_PAGE_TIMEOUT", 15.0)
OCR_TOTAL_TIMEOUT_SECONDS: float = _get_float_env("NIRDESH_OCR_TOTAL_TIMEOUT", 90.0)
OCR_MAX_PIXELS: int = _get_int_env("NIRDESH_OCR_MAX_PIXELS", 20_000_000)
OCR_MIN_WORD_CONFIDENCE: float = _get_float_env("NIRDESH_OCR_MIN_WORD_CONFIDENCE", 70.0)
OCR_MIN_PAGE_CONFIDENCE = _get_float_env(
    "NIRDESH_OCR_MIN_PAGE_CONFIDENCE", 80.0
)

OCR_MIN_DATE_TOKEN_CONFIDENCE = _get_float_env(
    "NIRDESH_OCR_MIN_DATE_TOKEN_CONFIDENCE", 90.0
)


def get_gemini_config() -> tuple[str, str]:
    load_dotenv(dotenv_path=ENV_PATH, override=False)

    api_key = (os.getenv("GEMINI_API_KEY") or "").strip()
    model_name = (os.getenv("GEMINI_MODEL") or "").strip()

    missing: list[str] = []

    if not api_key or api_key == "your_api_key_here":
        missing.append("GEMINI_API_KEY")

    if not model_name or model_name == "your_available_gemini_model":
        missing.append("GEMINI_MODEL")

    if missing:
        missing_str = ", ".join(missing)
        raise AnalysisError(
            f"Missing required AI configuration: {missing_str}. "
            "Please configure it in your .env file before analysing notices."
        )

    return api_key, model_name
