# NIRDESH AI

> **Turn college notices into clear, personalised action plans.**

NIRDESH AI is an AI-powered college notice understanding application.
Upload a college notice PDF and get a personalised breakdown of deadlines,
eligibility criteria, required documents, and an actionable task checklist.

---

## Table of Contents

1. [What NIRDESH AI Does](#what-nirdesh-ai-does)
2. [Project Structure](#project-structure)
3. [Setup Instructions](#setup-instructions)
4. [Running the Application](#running-the-application)
5. [Backend Integration Contract](#backend-integration-contract)
6. [Team File Sharing Guide](#team-file-sharing-guide)
7. [Running Tests](#running-tests)
8. [Technology Stack](#technology-stack)

---

## What NIRDESH AI Does

Students often receive lengthy or confusing college notices about exams,
registrations, scholarships and events. Important deadlines and requirements
are easy to miss.

NIRDESH AI solves this by:

- Reading the notice PDF automatically
- Extracting deadlines, eligibility criteria, required documents and instructions
- Generating a personalised, actionable task checklist
- Showing the original page and supporting text behind every piece of information
- Letting students mark tasks as complete and track their progress
- Saving a history of previously analysed notices

---

## Project Structure

```
nirdeshai/
├── .streamlit/
│   └── config.toml          # Streamlit theme and colour settings
├── pages/
│   ├── 1_Profile.py         # Screen 2: Student Profile
│   ├── 2_Analysis.py        # Screen 3: Notice Analysis
│   ├── 3_Action_Plan.py     # Screen 4: Personalised Action Plan
│   └── 4_History.py         # Screen 5: Notice History
├── assets/
│   └── styles.css           # Custom CSS for cards, chips, spacing
├── utils/
│   ├── __init__.py
│   └── ui_helpers.py        # Shared display functions used across pages
├── Home.py                  # Screen 1: Home Page (application entry point)
├── backend_interface.py     # Integration contract with the backend
├── requirements.txt         # Python package dependencies
├── .env.example             # Environment variable template (safe to share)
├── .gitignore               # Files Git should never track
└── README.md                # This file
```

---

## Setup Instructions

### Step 1 — Check Python

Open a terminal (PowerShell or Command Prompt) and type:

```
python --version
```

You should see `Python 3.x.x`. This project requires Python 3.9 or later.

### Step 2 — Create the Virtual Environment

A **virtual environment** is a private, isolated space for your project's Python
packages. It keeps this project's libraries completely separate from other
Python programs on your computer — like a dedicated toolbox just for NIRDESH AI.

Navigate to the `nirdeshai` project folder and run:

```
python -m venv .venv
```

This creates a `.venv` folder inside the project. This folder is never shared.

### Step 3 — Activate the Virtual Environment

**Using PowerShell:**
```powershell
.venv\Scripts\Activate.ps1
```

If PowerShell shows a security/execution policy error, use **Command Prompt** instead:
```cmd
.venv\Scripts\activate.bat
```

You will know it worked when you see `(.venv)` at the beginning of your terminal prompt.

> ⚠️ **Important:** Activate the virtual environment every time you open
> a new terminal to work on this project. Without activation,
> Python will not find the installed packages.

### Step 4 — Install Dependencies

With the virtual environment **activated**, run:

```
pip install -r requirements.txt
```

This installs all required libraries. It may take 1–2 minutes on the first run.

---

## Running the Application

With the virtual environment **activated**, run:

```
streamlit run Home.py
```

Your browser will open automatically at: **http://localhost:8501**

If the browser does not open, copy that address and paste it manually.

To stop the application, press **Ctrl + C** in the terminal.

---

## Backend Integration Contract

The file `backend_interface.py` defines the exact interface between
the frontend and the backend. This is the **only file** the frontend
uses to communicate with the backend.

### The Five Functions

| Function | Parameters | Returns | Purpose |
|---|---|---|---|
| `analyse_notice` | `pdf_bytes: bytes`, `student_profile: dict` | `dict` | Analyse a notice PDF |
| `get_history` | none | `list` | Fetch previously analysed notices |
| `save_task_status` | `notice_id: str`, `task_id: str`, `completed: bool` | `bool` | Save task completion |
| `save_profile` | `profile: dict` | `bool` | Save student profile |
| `load_profile` | none | `dict` | Load student profile |

### Two Custom Exceptions

| Exception | When it is raised | What the frontend shows |
|---|---|---|
| `NotConnectedError` | Backend not yet integrated | "The analysis module is not connected yet." |
| `AnalysisError(message)` | Processing failed | Shows the error message |

### How to Connect the Real Backend (For the Backend Developer)

1. Open `backend_interface.py`
2. At the top of the file, import your backend modules
3. Replace the `raise NotConnectedError()` line in each function with the real implementation
4. **Do NOT** change the function signatures (names, parameters, return types)
5. **Do NOT** expose API keys or database credentials in error messages
6. Test by running `streamlit run Home.py` and uploading a real college notice PDF

### Expected Data Format

**`analyse_notice()` must return:**
```python
{
    "id": "unique_notice_id",
    "title": "Notice Title",
    "issuing_authority": "Department/College Name",
    "summary": "Student-friendly plain-language summary",
    "deadlines": [
        {
            "text": "Last date to apply",
            "date": "2026-12-10",        # ISO format YYYY-MM-DD, or None
            "source_page": 2,
            "excerpt": "Applications must be submitted by 10 December 2026",
            "status": "verified"         # "verified" | "needs_check" | "neutral"
        }
    ],
    "eligibility": [ ... ],              # Same format (no "date" key)
    "required_documents": [ ... ],
    "instructions": [ ... ],
    "tasks": [
        {
            "id": "task_001",
            "text": "Submit application form before 10 December",
            "deadline": "2026-12-10",    # ISO date or None
            "source_page": 2,
            "excerpt": "Applications must be submitted by 10 December 2026",
            "status": "verified",
            "completed": False           # Always False initially
        }
    ]
}
```

---

## Team File Sharing Guide

### Safe to share with the team

- All `.py` files
- `requirements.txt`
- `.streamlit/config.toml`
- `assets/` folder
- `.env.example`
- `README.md`

### Never share these files

| File / Folder | Why |
|---|---|
| `.env` | Contains real API keys |
| `.venv/` | Large and machine-specific; each person creates their own |
| `__pycache__/` | Auto-generated; not needed |
| `*.db`, `*.sqlite` | Database files with potentially sensitive data |

### Exchanging via Google Drive

1. Create a zip of only the safe files listed above
2. Never include `.env` or `.venv` in the zip
3. Write a short note in the shared Drive explaining which files changed

---

## Running Tests

```
pytest
```

Test files should be named `test_*.py` and placed in the project root or a `tests/` folder.

---

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.9+ | Primary programming language |
| Streamlit | Frontend and user interface |
| google-genai | Official Gemini AI SDK (backend) |
| PyMuPDF (fitz) | PDF text extraction (backend) |
| SQLite | Database (backend, built into Python) |
| Pydantic | Data validation |
| python-dotenv | Environment variable management |
| pytest | Testing |

---

*NIRDESH AI — College Hackathon Project, 2026*
