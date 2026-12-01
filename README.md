# LegalEase PK ⚖️
### Full-Stack AI Legal Assistant, Legal Chatbot & Bilingual Document Generator for Pakistan

LegalEase PK is a production-oriented LegalTech web application engineered specifically for the legal jurisdiction of the Islamic Republic of Pakistan. The platform helps citizens, students, employees, landlords, tenants, freelancers, and small business owners understand complex legal concepts, prepare verified legal document drafts, and organize their agreements in both **English** and **Urdu (اردو)**.

---

## 🌟 Key Features

1. **AI Legal Assistant**
   - Ask complex legal questions grounded in Pakistani Federal and Provincial enactments.
   - Categorized queries: Tenancy, Employment, Commercial Contracts, Notices, and Formalities.
   - Specific jurisdictional awareness: Punjab, Sindh, Khyber Pakhtunkhwa, Balochistan, and Islamabad Capital Territory (ICT).
   - Powered by Groq AI API (`groq` Python SDK) with multi-provider support (Gemini fallback/alternative) and local reference guide.

2. **Conversational Legal Chatbot**
   - Real-time conversational interface with multi-turn context preservation.
   - Message history persisted for authenticated users with user isolation.
   - Supports both English and Urdu with interactive loading indicators and auto-scroll.

3. **12+ Standardized Legal Document Generators**
   - **Rental Agreement / Tenancy Contract (کرایہ نامہ معاہدہ)**
   - **Employment Contract (ملازمت کا معاہدہ)**
   - **Non-Disclosure Agreement - NDA (معاہدہ راز داری)**
   - **Partnership Agreement / Deed (شراکت داری معاہدہ)**
   - **Service Agreement (معاہدہ فراہمی خدمات)**
   - **Freelance Work Agreement (فری لانس معاہدہ)**
   - **Loan Agreement (معاہدہ قرضہ و ادھار)**
   - **Sale Agreement for Movable Property / Vehicle (معاہدہ بیع)**
   - **Formal Legal Notice (قانونی نوٹس)**
   - **Resignation Letter (استعفیٰ نامہ)**
   - **Affidavit Draft (بیان حلفی)**
   - **Authorization Letter / Authority Letter (اختیار نامہ)**

4. **True Bilingual & Right-to-Left (RTL) Support**
   - Complete bilingual interface in English and Urdu.
   - Dynamic RTL styling (`dir="rtl"`) with Urdu typography (Noto Nastaliq Urdu / Tahoma).
   - Independent document drafting language (generate an Urdu agreement while browsing in English or vice versa).

5. **Document Library & Secure Export**
   - Personal user repository with title search, document type filter, and language filter.
   - Live in-browser draft editor with direct saving to the database.
   - Real **PDF export** (using ReportLab with Arabic text reshaping and bidi algorithms for Urdu).
   - Real **Word DOCX export** (using python-docx with professional styling and draft banners).

6. **Authentication & Role-Based Access Control**
   - Secure registration, password hashing (scrypt / pbkdf2), session management via Flask-Login.
   - Strict document ownership checks (User B cannot view or download User A's documents).
   - Dedicated Administrator Dashboard for user role management, template customization, and legal guide publishing.

7. **Legal Knowledge Resources**
   - Curated Pakistani legal guides citing official statutes: Contract Act 1872, Punjab Rented Premises Act 2009, Sindh Rented Premises Ordinance 1979, Standing Orders 1968, Stamp Act 1899, and Registration Act 1908.
   - Direct links to official public repositories (Pakistan Code, Supreme Court, Punjab Laws, Sindh Laws).

---

## 🏛️ Legal Safeguards & Ethical Notice

> **IMPORTANT LEGAL NOTICE:**
> LegalEase PK provides automated general legal information and draft preparation assistance. It is **not** a licensed advocate, solicitor, or law firm and does not create an advocate-client relationship.
> All generated documents are **drafts** intended for review and verification. Under Pakistani law, formal legal transactions often require execution on prescribed non-judicial stamp paper (Stamp Act 1899), attestation before an Oath Commissioner (Oaths Act 1873), or registration before the Sub-Registrar (Registration Act 1908). Always consult a licensed Pakistani advocate for court representation and contested matters.

---

## 💻 Technology Stack

- **Backend**: Python 3.10+, Flask 3.1, Flask-Login, Flask-SQLAlchemy, Flask-Migrate, Flask-WTF.
- **Frontend**: HTML5, CSS3, JavaScript, Bootstrap 5.3, Bootstrap Icons.
- **Database**: MySQL (compatible with XAMPP or standalone service) with seamless fallback to SQLite for local portable runs.
- **AI Integration**: Groq API via official Python SDK (`groq`) as primary provider; Google Gemini API via `google-generativeai` as secondary.
- **Document Generation**: `reportlab`, `python-docx`, `arabic-reshaper`, `python-bidi`.
- **Operating System**: Windows 10/11 compatible with PowerShell setup scripts.

---

## 🪟 Windows Setup Instructions (PowerShell)

### Step 1: Open Terminal in Project Directory
```powershell
cd "C:\Users\HAK3\.gemini\antigravity\scratch\legalease-pk"
```

### Step 2: Create & Activate Virtual Environment
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```
*(If PowerShell restricts script execution, run: `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`)*

### Step 3: Install Required Dependencies
```powershell
python -m pip install -r requirements.txt
```

### Step 4: Configure Environment Variables
Copy `.env.example` to `.env`:
```powershell
Copy-Item .env.example .env
```
Inside `.env`, you can customize:
- `DATABASE_URL`:
  - For SQLite: `sqlite:///legalease_pk.db` (Default)
  - For MySQL (XAMPP): `mysql+pymysql://root:@localhost:3306/legalease_pk`
- `GROQ_API_KEY`: Paste your key from [Groq Console](https://console.groq.com/) (Primary AI Provider).
- `GROQ_MODEL`: Model name (default: `openai/gpt-oss-120b`).
- `GEMINI_API_KEY`: *(Optional secondary/legacy)* Paste your key from [Google AI Studio](https://aistudio.google.com/). *(If no API keys are provided, the app operates in local statutory reference mode).*

### Step 5: Initialize Database & Run Migrations
```powershell
python -m flask --app run.py db upgrade
```

### Step 6: Seed Default Data (Admin, Templates & Guides)
```powershell
python -m flask --app run.py seed
```

### Step 7: Start the Application
```powershell
python run.py
```

### Step 8: Access the Application
Open your web browser and navigate to:
**http://127.0.0.1:5000**

---

## 🔑 Default Accounts (Auto-Seeded)

| Role | Email | Password | Access Level |
| :--- | :--- | :--- | :--- |
| **Administrator** | `admin@legalease.pk` | `AdminPassword123!` | Full Admin Panel, User Roles, Templates, Guides |
| **Regular User** | `user@legalease.pk` | `UserPassword123!` | Dashboard, Document Generator, Chatbot, Library |

---

## 🎙️ Voice Assistant

A floating microphone button (bottom right, or press **Alt+V**) opens the LegalEase voice panel.

- **Speak or type.** Press the mic to talk; the live transcript shows while you speak. Click again to stop.
- **Spoken replies.** Replies are read aloud. Use the mute switch, the Stop button, or the replay icon on a message.
- **Settings** (sliders icon): voice, speed, continuous listening, mute, and auto-open document preview. Settings are saved in the browser.
- **Backend:** the panel calls `sendToAssistant()` in `app/static/js/voice-core.js`, which posts to the existing `/chatbot/message` endpoint. To use a different model, change that adapter only. Add `?voice_mock=1` to the URL to use the offline sample reply without a server.

### Browser support for voice

| Feature | Chrome / Edge | Safari (macOS, iOS) | Firefox |
|---|---|---|---|
| Speech input (mic) | Yes | Yes (recent versions) | No: mic hidden, typing still works |
| Spoken replies | Yes | Yes | Yes |

Microphone access must be allowed in the browser. If it is denied, the panel shows a message with how to fix it. Voice works on `localhost` or over HTTPS only.

## 📄 Document Generator

The **Preview & edit** button on the Review step (`/documents/generate`) and the **Generate document** button in the voice panel open a preview where you can edit the title and sections. Download as PDF, Word (.docx), or Markdown.

- Input is sanitized on the client and again on the server (`app/services/structured_document.py`). HTML tags are removed.
- The endpoint is `POST /documents/api/export/<pdf|docx|md>` with JSON `{"document": {...}, "language": "en"}`.
- Document shape: `title`, `template`, `metadata` (key/value), and `sections` (each with `heading`, `body`, optional `bullets` and `table`).

### Adding a new document template

1. In `app/static/js/document-generator.js`, add an entry to `TEMPLATES` with `id`, `label` (en/ur), `description`, and default `sections`.
2. In `buildDocument()`, add the section layout for the new `id` (follow the `summary` branch).
3. Add the option to the `#doc-template` select in `app/templates/partials/document_preview_modal.html`.
4. Add a test in `tests/js/document-generator.test.js`.

Templates currently change the section layout. Their PDF/DOCX styling comes from the shared renderers in `document_service.py`, so the app's brand and legal banner are the same for every template.

> Generated drafts are for review only. Verify with an enrolled advocate before use.

## 🚀 Deploy to Render

The repository includes `render.yaml`, which defines the web service and a PostgreSQL database.

1. Push this project to a GitHub (or GitLab) repository.
2. In the Render dashboard, choose **New → Blueprint** and select the repository.
3. When prompted, enter the values Render marks as manual:
   - `ADMIN_PASSWORD`: a strong password for the admin account
   - `GROQ_API_KEY`: your Groq key (the AI assistant needs it)
   - `GEMINI_API_KEY`: optional fallback key
4. Click **Apply**. Render builds the app, creates the database, seeds default data, and starts the server with gunicorn.
5. Open the service URL Render shows, and sign in with `ADMIN_EMAIL` and your admin password.

Notes:
- `SECRET_KEY` is generated by Render. Do not reuse the development value.
- Never commit `.env`. Keys belong in the Render dashboard.
- To change environment values later, open the service in Render → **Environment**.

## 🧪 Running Automated Tests

```bash
npm test              # JS unit tests (node:test, no extra dependencies) + Python tests
npm run test:js       # JavaScript only (requires Node 18+)
python -m pytest -q   # Python only
```

The 5 tests in `tests/test_groq_integration.py` call the live Groq API and fail without network access or a valid `GROQ_API_KEY`. They are not part of the offline suite.

### Legacy unittest suite

LegalEase PK includes an automated test suite covering Authentication, Document Drafting, Ownership Isolation, Chatbot, RTL Layout, and Admin Authorization:

```powershell
python tests/test_all_unittest.py
```

All 18 critical tests pass cleanly:
```text
Ran 18 tests in ~60s
OK
```

---

## 📂 Project Directory Structure

```text
legalease-pk/
│
├── app/
│   ├── __init__.py               # Application factory & request hooks
│   ├── extensions.py             # Flask-SQLAlchemy, LoginManager, CSRF, Migrate
│   ├── models.py                 # User, Document, Chat, Template, Resource, AuditLog
│   │
│   ├── auth/                     # Authentication routes & forms
│   ├── main/                     # Home, About, Terms, Privacy, Disclaimer
│   ├── dashboard/                # User dashboard & metrics
│   ├── assistant/                # AI Legal Assistant inquiry page
│   ├── chatbot/                  # Real-time multi-turn conversational chatbot
│   ├── documents/                # Document generator, library, & downloads
│   ├── admin/                    # Protected administration dashboard
│   ├── resources/                # Pakistani legal knowledge repository
│   │
│   ├── services/
│   │   ├── ai_service.py         # Gemini API service & fallback logic
│   │   ├── document_service.py   # DOCX & PDF generators with Urdu RTL shaping
│   │   ├── legal_source_service.py # Pakistani statutes knowledge base
│   │   └── seeder.py             # Database initial seeder
│   │
│   ├── translations/             # Bilingual dictionary (English & Urdu)
│   │   ├── en.py
│   │   └── ur.py
│   │
│   ├── templates/                # Jinja2 HTML5 responsive templates
│   │   ├── base.html
│   │   ├── index.html
│   │   ├── auth/
│   │   ├── dashboard/
│   │   ├── assistant/
│   │   ├── chatbot/
│   │   ├── documents/
│   │   ├── admin/
│   │   ├── resources/
│   │   └── errors/
│   │
│   └── static/
│       ├── css/
│       │   ├── style.css         # Deep navy (#0F2942) & Gold (#D4AF37) theme
│       │   └── rtl.css           # Right-to-Left Urdu layout stylesheet
│       └── js/
│           ├── main.js
│           └── chat.js           # AJAX async chatbot client
│
├── migrations/                   # Alembic database migrations
├── tests/
│   └── test_all_unittest.py      # Automated test suite
├── config.py                     # Development, Testing, Production configs
├── requirements.txt              # Production Python dependencies
├── .env.example                  # Template environment variables
├── .gitignore                    # Git ignore file
├── run.py                        # Application entry point
└── README.md                     # Comprehensive documentation
```

---

## ⚖️ License & Ethical Declaration
Dedicated to promoting legal literacy, equal access to justice, and technological empowerment across Pakistan.
