# GramaSethu

**GramaSethu is a voice-first civic complaint platform prototype that helps rural communities report and track local infrastructure problems.**

This is a working demonstration for a broken village drinking-water hand pump. It records reports in the project database and sends a mock acknowledgement; it does not file complaints with a real government service.

## Problem

Residents reporting a civic problem are often asked to navigate categories, type a description, identify a landmark and explain how long the issue has continued. Typing or completing a long form can be a barrier, especially when the resident would rather describe the problem aloud.

## Solution

GramaSethu starts with a spoken description. The resident reviews and can edit the transcript. The application extracts issue details, asks for missing information, and presents a summary for explicit confirmation before registration. A complaint ID lets the resident check the stored status.

## Key features

- Voice-first complaint registration using browser speech recognition.
- Editable transcript and typing fallback.
- Follow-up questions for missing location, issue or duration, with voice answers.
- Review and explicit confirmation before registration.
- Unique complaint ID, current status and mock acknowledgement.
- Complaint status lookup.
- Role-based coordinator, technician and district-official access.
- Coordinator assignment, technician status updates and evidence upload, and district-official verification or reopening of completed work.
- Complaint status transitions are validated by the API.
- Mock authority workflow clearly identifies that no real government filing occurs.

## Architecture

```text
Villager
  -> Streamlit UI
  -> Browser Web Speech API (transcript only)
  -> FastAPI complaint preview and follow-up workflow
  -> SQLAlchemy models and PostgreSQL (Docker) or SQLite (local)
  -> Mock authority acknowledgement
  -> Coordinator assignment -> Technician work/evidence
  -> District-official verification -> Complaint status tracking
```

- **Streamlit** renders the villager, status, official and technician screens.
- **Browser Web Speech API** recognizes speech on supported browsers. GramaSethu receives the transcript, not the microphone recording.
- **FastAPI** validates requests, handles sign-in and authorization, runs the complaint workflow and exposes the role-based APIs.
- **LangGraph** orchestrates the deterministic start, extract and validate turns. The client carries follow-up state between requests; there is no persistent graph checkpoint.
- **SQLAlchemy** maps application records to the database. Docker Compose uses **PostgreSQL**; local development can use SQLite.
- **Alembic** applies schema migrations before the API seeds data in Compose.
- The **mock authority** saves a local acknowledgement with a `MOCK-` reference; no external authority is contacted.
- **Docker** packages the Python services. **Docker Compose** starts the database, API and Streamlit UI together.

## Run with Docker

Requirements: Docker Desktop (Linux containers) and Docker Compose. On a clean clone, no `.env` file or external API key is required.

```powershell
git clone https://github.com/pavithra12210608/GramaSethu.git
cd GramaSethu
docker compose up --build
```

Open the actual GramaSethu Streamlit application at **http://localhost:8501**. The FastAPI service is at **http://localhost:8000**; its health endpoint is **http://localhost:8000/health** and API documentation is **http://localhost:8000/docs**. Compose exposes the UI on host port `8501` and the API on `8000` by default. Override with `UI_PORT` or `API_PORT` if those ports are occupied.

Compose starts PostgreSQL, waits for its health check, runs `alembic upgrade head`, seeds the fictional demo village and accounts, then starts the API and UI. PostgreSQL is internal to the Compose network and uses trust authentication for this local demo; this configuration is not suitable for production. The Compose API seeds fresh demo accounts with `Demo123!` unless `DEMO_PASSWORD` is set in the shell or `.env` before startup. This is a public demonstration password, never a production credential.

## Run locally on Windows

Use Python 3.12 and PowerShell. For a clean local database, run these commands from the project root:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:DATABASE_URL = "sqlite:///./gramasethu.db"
$env:DEMO_PASSWORD = "Demo123!"
python -m alembic upgrade head
python scripts/seed_data.py
uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000
```

In a second PowerShell window, from the project root:

```powershell
.\.venv\Scripts\Activate.ps1
$env:API_URL = "http://localhost:8000"
python -m streamlit run frontend/app.py --server.address 0.0.0.0 --server.port 8501
```

Open **http://localhost:8501**. These commands are for an empty/new local database. The app does not delete or recreate an existing database. If an account already exists, `scripts/seed_data.py` does not reset its password.

## Demo credentials

These fictional accounts are for the demonstration only. **Never use these credentials in production.** They are created with the configured `DEMO_PASSWORD`; a clean Docker startup defaults to the public demo password below.

| Role | Username | Password |
|---|---|---|
| Villager | `villager1` | `Demo123!` |
| Coordinator | `coordinator` | `Demo123!` |
| Technician | `technician` | `Demo123!` |
| District official | `district` | `Demo123!` |

For local Python seeding, set `$env:DEMO_PASSWORD = "Demo123!"` before `python scripts/seed_data.py`. The script creates these accounts if absent. It deliberately does not replace passwords on accounts already in the database.

## How to demonstrate the application

1. Open **http://localhost:8501** and choose **Report a water problem** in the sidebar.
2. Press **🎤 Speak your complaint** and say: “Our village hand pump near the school has not been working since yesterday.” Review or edit the transcript and select **Review my complaint**.
3. If a detail is missing, use the displayed follow-up. Press **🎤 Speak your answer** or type a response; for the location, say: “Near the village school.” Continue until the summary is ready.
4. Review the issue, village, location, duration and priority. Select **Confirm and register**. Show the generated complaint ID and status.
5. Choose **Check complaint status**, enter the ID and retrieve the stored status.
6. For the staff flow, choose **Official dashboard** and sign in as `district`. Open a completed complaint with evidence to verify it or reopen it. The `coordinator` account can assign eligible complaints to the `technician` account.
7. Choose **Technician workspace**, sign in as `technician`, open an assigned complaint, select an allowed next action, add a work note and select **Update work**. The technician can also upload supported photo/audio evidence.

The available technician actions depend on complaint status. The API allows a technician to accept or reject assigned work, start accepted work, mark in-progress work completed, and resume reopened work. A district official can verify or reopen completed work. Only show transitions that are available for the complaint used in the demo.

## Voice feature and fallback

Voice input uses the browser **Web Speech API** (`SpeechRecognition` or `webkitSpeechRecognition`). A current Chrome or compatible browser, microphone permission and a secure context are required; `localhost` is accepted for local demos. No paid speech API key is required for the basic flow. Recognition availability can vary by browser, locale and network, so it is not guaranteed to work offline. The application passes the selected language's Indian locale to the browser where mapped.

If browser speech recognition or the selected locale is unavailable, the UI explains the issue and keeps the text input usable. The transcript is sent to the complaint API; microphone audio is not uploaded to or stored by GramaSethu. The browser speech service may itself process audio externally. The backend `/speech/transcribe` endpoint is an optional, unconfigured provider path and is not used by the villager browser voice flow.

## Environment variables

The application is designed to start in demo/development mode without external API keys. The optional `.env.example` contains placeholders; copy it to `.env` only when you want local overrides. Never commit `.env` or real secrets.

| Variable | Used by | Meaning and default |
|---|---|---|
| `DATABASE_URL` | API/Alembic | Database URL; Python app defaults to `sqlite:///./gramasethu.db`. Compose sets the API's URL to its `db` service. |
| `COMPOSE_DATABASE_URL` | Compose | Optional API database URL override; defaults to the internal Compose PostgreSQL service. |
| `POSTGRES_USER`, `POSTGRES_DB` | Compose | PostgreSQL initialization values; default to `gramasethu`. |
| `API_PORT`, `UI_PORT` | Compose | Host ports; default to `8000` and `8501`. |
| `DEMO_PASSWORD` | API seeding/local seed | Password assigned when demo accounts are first created; Compose defaults to the public demo-only `Demo123!`. |
| `SECRET_KEY` | API | Optional JWT signing key. If unset, a random process-local key is generated; tokens do not survive API restarts. Set a private stable value for a shared deployment. |
| `ACCESS_TOKEN_MINUTES` | API | JWT lifetime in minutes; default `720`. |
| `API_URL` | Streamlit | API base URL; frontend defaults to `http://localhost:8000`. Compose sets it to `http://api:8000` inside the network. |
| `ESCALATION_HOURS` | API | Overdue escalation threshold; default `72`. Escalation is manually triggered. |
| `UPLOAD_DIR`, `MAX_UPLOAD_BYTES` | API | Evidence storage directory and upload limit; defaults to `uploads` and `10000000` bytes. |

## Testing

Run from the project root:

```powershell
python -m pytest -q
python -m compileall -q backend frontend scripts migrations tests
docker compose config --quiet
```

Pytest covers API workflow, authorization, evidence, tracking and voice event/payload behavior. The test suite uses an isolated temporary SQLite database so it does not alter the local `gramasethu.db` testing data. `compileall` checks Python syntax. Compose config checks that the Compose file and variable interpolation parse; it does not start containers.

## Current limitations

- This is a focused prototype for a seeded village and water-pump reporting scenario.
- The authority adapter is a local mock; no real government complaint is filed.
- Browser speech support, Indian-language coverage and network availability vary. Typing remains available.
- Complaint extraction is deterministic and does not use an LLM.
- Notifications are stored in the app; no SMS, email or WhatsApp is sent.
- Escalation is manually invoked; no scheduler runs in the background.
- A production launch would need field testing, a real service-owner agreement/integration, privacy review, and stronger deployment authentication, secret management and database security.

## Hackathon demo: what to look for

**Voice complaint -> transcript -> follow-up -> confirmation -> registration -> complaint ID -> status -> official dashboard -> technician workflow.** The pitch deck and timed product demo script are in `docs/round2-pitch-deck.md` and `docs/round2-demo-script.md`; the text-based pitch deck PDF is `output/pdf/gramasethu-round2-pitch-deck.pdf`.

## Project structure

```text
backend/                    FastAPI, models, services and complaint workflow
frontend/                   Streamlit screens and browser speech component
migrations/                 Alembic database migrations
scripts/                    Demo data seeding
tests/                      Isolated API and frontend regression tests
docs/                       Pitch-deck source and demo script
output/pdf/                 Reviewer pitch-deck PDF
Dockerfile                  Python image used by API and UI services
docker-compose.yml           PostgreSQL, API and Streamlit services
```
