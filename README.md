# GramaSethu

**Your Voice, Your Village, Your Solution.** A voice-first prototype for reporting a broken village drinking-water hand pump and tracking its repair.

This project is a working prototype, not a government service. Submissions go to a clearly labelled local mock water authority and do not create official government complaints.

## Run locally

Requirements: Python 3.12 and Docker Desktop (for PostgreSQL). From the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
docker compose up -d db
alembic upgrade head
python scripts/seed_data.py
uvicorn backend.app.main:app --reload
```

In another terminal, activate the environment and run:

```powershell
$env:API_URL="http://localhost:8000"
streamlit run frontend/app.py
```

Visit http://localhost:8501. The default `.env` points at the Docker PostgreSQL service. If PostgreSQL is not available, the application defaults to a local SQLite database for development. `docker compose up --build` starts the database, API, and UI together.

## Demo accounts

All demo accounts use password `removed from repository` and are fictional. Change/remove these before any deployment.

| Role | Username |
|---|---|
| Villager | `villager1` |
| Village coordinator | `coordinator` |
| District official | `district` |
| Technician | `technician` |

The seeded village is **Demo Lakshmipur**, Telangana. Seed IDs are repeatable; village ID 1 is used by the demo interface.

## API and workflows

Interactive API reference: http://localhost:8000/docs. Main routes include `POST /complaints/preview`, confirmed `POST /complaints`, `GET /complaints/{id}`, `POST /auth/token`, `GET /officials/summary`, assignment, status updates, and overdue escalation. Complaint history requires sign-in. A 128-bit opaque complaint ID serves as the villager's capability for an individual status lookup; treat it as private. Complaint status is read from the database. A confirmation is required before registration. Matching open incidents at the same normalized source reuse one incident while each submission retains its own complaint ID.

The mock authority stores submission request, acknowledgement, and reference ID in `external_submissions`; its references begin `MOCK-`. Mock responses never imply government filing. Routing rules are represented in `authority_routing`. The prototype provides role-checked official APIs and a basic official dashboard.

## Languages and voice

The selector/catalog includes all 22 Eighth Schedule languages plus English. Language preferences are stored on seeded user records and a selected language is recorded on each complaint. The interface can record and replay a clip, but speech recognition and speech synthesis are **not configured**. The prototype does **not** claim to transcribe uploaded audio. With no configured Bhashini/provider credentials, the transcription endpoint truthfully asks for text. The working text fallback and transcript editing are available in every language. Telugu and English are prioritized for future live voice integration. No language-specific translation is fabricated.

`SpeechService` and mock authority adapter are isolated so provider implementations can be configured later. Put credentials only in `.env`; see `.env.example`. No external AI key is required.

## Tests

```powershell
python -m pytest -q
```

Tests are also standard-library `unittest` tests, so this works without pytest if needed:

```powershell
python -m unittest discover -s tests -v
```

Tests cover extraction preview, required confirmation, complaint/status retrieval, duplicate incident linking, mock acknowledgement, role authorization, technician assignment, repair/resolution verification, and honest speech fallback. For a clean database-backed run, start PostgreSQL, apply migrations, then seed first.

## Structure

```text
backend/app/{api,core,database,integrations,models,services,workflows}
frontend/app.py
migrations/                 Alembic environment and initial schema revision
scripts/seed_data.py        Fictional role and village data
tests/test_workflow.py
docker-compose.yml          PostgreSQL, API, Streamlit
```

## Current prototype scope

Implemented: FastAPI, Streamlit villager submission/status flow, official login/dashboard, SQLAlchemy records, PostgreSQL configuration, SQLite development fallback, Alembic schema, fictional seed accounts, JWT/role checks, deterministic complaint extraction, incident linking, mock authority receipt, assignment/status/evidence records, escalation endpoint, and language catalog.

Not yet implemented: live Bhashini/LLM integration (requires provider credentials and language-specific configuration), actual audio capture/transcription and TTS, full conversational LangGraph recovery, automatic scheduled escalation, real government routing/submission, photo/audio evidence uploads, village-scoped official policy refinement, and comprehensive production-hardening. These limitations are not represented as completed features.
