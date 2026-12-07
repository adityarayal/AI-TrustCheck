# AI TrustCheck – Responsible AI Awareness Application

**Tagline:** *Think Before You Trust AI.*

## 1. Project Introduction
AI TrustCheck is a beginner-friendly, full-stack Flask web application designed to help users critically evaluate AI-generated responses and practice responsible AI habits. Instead of blindly trusting fluent AI text, users can inspect individual claims, learn to spot bias and privacy risks, and track a human verification checklist.

> **Important Limitation:** AI TrustCheck does **not** prove whether an AI response is factually true. Both Live Gemini evaluations and Demo Mode heuristics highlight potential issues for human review and verification against reliable primary sources.

---

## 2. Features
- **Authentication & User Isolation:** Secure signup, login, and logout with Werkzeug password hashing (`scrypt`/`pbkdf2`), normalized unique emails, CSRF protection, and login/analyzer rate limiting.
- **Dashboard:** Personalized welcome, summary metrics (analyses run, flagged items, checklist progress, learning progress), daily Responsible AI tip, quick-access cards, and recent analysis previews.
- **AI Response Analyzer (Core Feature):**
  - Powered by the official **Google GenAI Python SDK** (`google-genai`) on the backend.
  - Treats submitted text as untrusted data and requests structured JSON output with claim-by-claim findings, unsupported claims, statements to verify, missing context, and suggested verification steps.
  - Includes a built-in **Fictional Sample** loader, character limits, duplicate-submission prevention, before-and-after highlighted review view, and a clearly labeled **Demo Mode** when no API key is set.
- **Analysis History & PDF Export:** Search and filter saved analyses, inspect full claim breakdowns, export individual reports to PDF (with an explicit accuracy disclaimer), delete individual items, or clear all history with confirmation.
- **Bias Detector:** Four fictional educational scenarios (gender, cultural, age, and socioeconomic bias) paired with inclusive alternatives and an interactive keyboard-accessible quiz.
- **Privacy & Ethics Guide:** Eight practical Do's & Don'ts learning cards, five Responsible AI principles, a clear disclosure of what data is sent to Gemini, and a privacy awareness quiz.
- **AI Verification Checklist:** Interactive 8-point checklist with live progress bar and persistent per-user SQLite storage.
- **Profile & Account Deletion:** Update display name, change password safely, or permanently delete your account and all associated data.

---

## 3. Technology Stack
- **Backend:** Python 3.13, Flask 3.1, Flask-SQLAlchemy, Flask-WTF (CSRF), Flask-Limiter, python-dotenv
- **Database:** SQLite (`instance/trustcheck.db`)
- **AI Integration:** Google Gemini API via `google-genai`
- **PDF Export:** ReportLab
- **Frontend:** HTML5, CSS3 (dark theme), Vanilla JavaScript (`fetch`), Jinja2 templates
- **Testing:** pytest

---

## 4. Project Folder Structure
```text
TrusttAI/
├── app.py                     # Flask app factory, routes, auth, and error handlers
├── config.py                  # Environment-driven configuration & TestingConfig
├── models.py                  # SQLAlchemy models (User, AnalysisHistory, ChecklistProgress, LearningProgress)
├── requirements.txt           # Python package dependencies
├── .env.example               # Placeholder environment variables template
├── .gitignore                 # Excludes .env, .venv, __pycache__, and local SQLite files
├── README.md                  # Setup, usage, security, and testing documentation
├── instance/                  # Local SQLite database directory (created automatically)
├── services/
│   └── gemini_service.py      # Google GenAI SDK integration, JSON schema validation & Demo Mode
├── utils/
│   ├── helpers.py             # Validation helpers, educational content, and checklist items
│   └── pdf_export.py          # ReportLab PDF report generator
├── static/
│   ├── css/style.css          # Dark-theme responsive styles
│   └── js/
│       ├── main.js            # Mobile sidebar drawer & CSRF helper
│       ├── analyzer.js        # Analyzer async fetch, validation & safe DOM rendering
│       ├── checklist.js       # Interactive checklist persistence
│       └── quiz.js            # Accessible interactive quiz logic
├── templates/
│   ├── base.html
│   ├── login.html
│   ├── signup.html
│   ├── dashboard.html
│   ├── analyzer.html
│   ├── history.html
│   ├── analysis_detail.html
│   ├── bias_detector.html
│   ├── privacy_guide.html
│   ├── checklist.html
│   ├── profile.html
│   └── errors/
│       ├── 404.html
│       └── 500.html
└── tests/
    ├── conftest.py
    ├── test_auth_dashboard.py
    ├── test_analyzer_history.py
    ├── test_modules_checklist.py
    └── test_optional_features.py
```

---

## 5. Python Installation Instructions
1. Install Python 3.11+ (tested with Python 3.13) from <https://www.python.org/downloads/>.
2. Verify installation in your terminal:
   ```powershell
   python --version
   ```

---

## 6. Virtual Environment Setup
From the project root (`c:\TrusttAI`):
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```
*(On macOS/Linux: `python3 -m venv .venv && source .venv/bin/activate`)*

---

## 7. Dependency Installation
With the virtual environment activated:
```powershell
pip install -r requirements.txt
```

---

## 8. Gemini API Key Setup
1. Visit Google AI Studio (<https://aistudio.google.com/>) and create an API key.
2. Keep your key secret—never place it in frontend JavaScript, templates, or version control.
3. Configure `GEMINI_API_KEY` and `GEMINI_MODEL` inside your local `.env` file.

---

## 9. `.env` Configuration Example
Copy `.env.example` to `.env`:
```powershell
Copy-Item .env.example .env
```
Edit `.env` with your own values:
```env
FLASK_SECRET_KEY=replace-with-a-long-random-secret-key
FLASK_ENV=development
FLASK_DEBUG=0
SESSION_COOKIE_SECURE=0

# Leave GEMINI_API_KEY empty to run in Demo Mode
GEMINI_API_KEY=your-google-gemini-api-key-here
GEMINI_MODEL=gemini-2.5-flash
GEMINI_TIMEOUT_SECONDS=25
```
Generate a strong `FLASK_SECRET_KEY` with Python:
```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

---

## 10. Database Initialization
The SQLite database (`instance/trustcheck.db`) is created automatically inside `instance/` when `create_app()` runs on startup (`db.create_all()`). No separate migration command is required for initial local setup.

---

## 11. How to Run the Flask Application
```powershell
.\.venv\Scripts\python.exe app.py
```
Then open `http://127.0.0.1:5000` in your browser, create an account on the Signup page, and sign in.

---

## 12. Demo Mode Instructions
If `GEMINI_API_KEY` is empty or omitted in `.env`, AI TrustCheck automatically activates **Demo Mode**:
- The Response Analyzer displays a clear **Demo Mode Active** banner.
- Analysis results use local pattern heuristics and are clearly labeled as **Demo Mode (Sample Heuristic)** rather than live Gemini output.
- Click **Example Input (Fictional Sample)** on the Response Analyzer page to test with a built-in fictional sample.

---

## 13. How to Run Tests
Run the automated test suite (which uses an isolated in-memory SQLite database and mocked Gemini responses):
```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

**Expected output:** `17 passed` with no errors or warnings.

The 17 tests cover:

| Test File | What Is Tested |
|---|---|
| `test_auth_dashboard.py` | Login/signup page rendering, protected-page redirect, password hashing, email normalization, duplicate-email rejection, invalid credentials, logout, CSRF rejection, 404 page |
| `test_analyzer_history.py` | Input validation, Demo Mode heuristic fallback, mocked live Gemini response, malformed JSON / timeout error handling, JSON schema normalization, history ownership isolation, search, and delete |
| `test_modules_checklist.py` | Bias Detector and Privacy Guide page rendering, checklist save/restore/reset per-user, learning progress quiz save and validation |
| `test_optional_features.py` | PDF export content and ownership enforcement, profile name/password update, account deletion cascade |

> **Note:** No real Gemini API key is needed to run the tests. Live Gemini calls are mocked using `unittest.mock.patch`.

---

## 14. Common Errors and Troubleshooting
- **`GEMINI_API_KEY` authentication failed / 401 or 403:** Verify your API key in `.env` has no extra quotes or spaces and is active in Google AI Studio.
- **Gemini request timed out:** Increase `GEMINI_TIMEOUT_SECONDS` in `.env` or retry with shorter input text.
- **CSRF token expired or missing:** Refresh the page before submitting forms if your session was cleared or expired.
- **Too many requests (HTTP 429):** Wait one minute before retrying login or analysis requests (rate limiting is enabled to protect the app).

---

## 15. Privacy and Security Notes
- Passwords are always hashed with Werkzeug before storage and never stored in plain text.
- Session cookies use `HttpOnly` and `SameSite=Lax` (enable `SESSION_COOKIE_SECURE=1` behind HTTPS in production).
- CSRF protection is enforced on all forms and JSON state-changing API endpoints.
- Every history record, PDF export, and checklist entry verifies ownership against the logged-in user's ID.
- All user-submitted and model-generated text is safely escaped in templates and rendered with `textContent` in JavaScript.
- **Reminder:** Do not submit passwords, OTPs, personal IDs, financial details, or confidential files to the analyzer.

---

## 16. What the Application Sends to Google Gemini
- **When `GEMINI_API_KEY` is configured (Live Mode):** The Flask backend sends **only** the optional `original_prompt` and the submitted `ai_response` text entered in the Response Analyzer to Google's Gemini API (`GEMINI_MODEL`) for evaluation. Your name, email address, password hash, checklist progress, and past history records are **never** sent to Gemini.
- **When `GEMINI_API_KEY` is not configured (Demo Mode):** Nothing is sent to Google's Gemini API; evaluation runs locally on the server.
