# GramaSethu

**Your Voice, Your Village, Your Solution.** A voice-first prototype for reporting a broken village drinking-water hand pump and tracking its repair.

This project is a working prototype, not a government service. Submissions go to a clearly labelled local mock water authority and do not create official government complaints.

## Architecture

- `frontend/app.py`: Streamlit villager, coordinator, technician and district official screens.
- `backend/app/main.py`: FastAPI auth, complaint, workflow, assignment, evidence, notification and escalation APIs.
- `backend/app/workflows/complaints.py`: deterministic extraction plus a small LangGraph turn graph. Follow-up state is client-carried between requests; the graph has no persistent server checkpoint.
- `backend/app/services/speech.py`: STT/TTS provider contract and honest unconfigured provider.
- `backend/app/integrations/mock_authority.py`: database-persisted local authority acknowledgement (`MOCK-` IDs).
- `backend/app/models/entities.py` and `migrations/`: SQLAlchemy schema and Alembic history.

Every submission remains a prototype record. The mock adapter is not a government service.

## Run locally

Requirements: Python 3.12 and Docker Desktop (for PostgreSQL). From the repository root:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
docker compose up -d db
python -m alembic upgrade head
python scripts/seed_data.py
uvicorn backend.app.main:app --reload
```

In another terminal, activate the environment and run:

```powershell
$env:API_URL="http://localhost:8000"
python -m streamlit run frontend/app.py
```

Visit http://localhost:8501. Copy `.env.example` to `.env` and replace every `replace-this-locally` placeholder with private values before starting Compose. `docker compose up --build` starts the database, API, and UI together from a clean checkout. The sample database URL uses the Compose service hostname `db`; for local Python development, change it to `localhost`, or use `DATABASE_URL=sqlite:///./gramasethu.db` if PostgreSQL is unavailable. Configure a private `SECRET_KEY` before shared use. Do not commit `.env`.

`python scripts/seed_data.py` is safe to rerun. Set a private `DEMO_PASSWORD` in `.env` before seeding if the demo accounts need a known login password; otherwise a random password is generated. The app creates missing tables for local convenience, but use Alembic for schema changes and upgrades. Docker runs migrations before seeding and starting the API.

Migration history: `0001_initial` creates the original schema, `0002_evidence_metadata` adds upload metadata, and `0003_public_id_capacity` expands complaint IDs to fit the full random ID. The `0003` downgrade intentionally refuses if longer IDs exist rather than truncating them.

### Environment configuration

`DATABASE_URL`, `SECRET_KEY`, `ACCESS_TOKEN_MINUTES`, `APP_ENV`, `API_URL`, `ESCALATION_HOURS`, `UPLOAD_DIR`, and `MAX_UPLOAD_BYTES` control the app/database. Set `SECRET_KEY` through your local environment or `.env` before shared use. The development fallback is not suitable for shared or production environments.

Provider configuration keys are `SPEECH_PROVIDER`, `SPEECH_API_KEY`, `SPEECH_MODEL`, `BHASHINI_USER_ID`, `BHASHINI_API_KEY`, `LLM_PROVIDER`, `LLM_API_KEY`, and `LLM_MODEL`. The current build includes the provider interface and deterministic fallback, but no live Bhashini/STT/TTS/LLM adapter. Setting credentials does not enable live processing; the UI and API report providers as unavailable and do not synthesize/transcribe content. Uploaded audio is validated before the honest fallback response.

## Demo accounts

All demo accounts are fictional. Set `DEMO_PASSWORD` locally before seeding to assign them a known password; no demo password is stored in the repository.

| Role | Username |
|---|---|
| Villager | `villager1` |
| Village coordinator | `coordinator` |
| District official | `district` |
| Technician | `technician` |

The seeded village is **Demo Lakshmipur**, Telangana. Seed IDs are repeatable; village ID 1 is used by the demo interface.

## API and workflows

Interactive API reference: http://localhost:8000/docs. Main routes include `POST /complaints/preview`, multi-turn `POST /complaints/workflow/turn`, explicitly confirmed `POST /complaints/workflow/confirm`, `GET /complaints/{id}`, `POST /auth/token`, `GET /officials/summary`, assignment, state transition, evidence upload/list/download, notifications and manual overdue escalation. Complaint history requires sign-in. A 128-bit opaque complaint ID serves as the villager's capability for an individual anonymous status lookup; treat it as private. Authenticated villagers only see their own linked complaint records. Complaint status is read from the database. Registration requires confirmation plus location, identifiable issue, and duration; the LangGraph flow asks for missing fields. Matching open incidents at the same normalized source and issue reuse one incident while each submission retains its own complaint ID. A shared incident remains open until every linked complaint is resolved.

The mock authority stores submission request, acknowledgement, and reference ID in `external_submissions`; its references begin `MOCK-`. Mock responses never imply government filing. Routing rules are represented in `authority_routing`. The prototype provides role-checked official APIs and a basic official dashboard. Notifications are in-app database records only; no SMS, email, or WhatsApp is sent. Escalation is a manual district-official endpoint; no background scheduler is configured.

## Languages and voice

The selector/catalog includes all 22 Eighth Schedule languages plus English. Language preferences are stored on seeded user records and a selected language is recorded on each complaint. The interface can record and replay a clip, but speech recognition and speech synthesis are **not configured**. The prototype does **not** claim to transcribe uploaded audio. With no configured Bhashini/provider credentials, the transcription endpoint truthfully asks for text. The working text fallback and transcript editing are available in every language. Telugu and English are prioritized for future live voice integration. No language-specific translation is fabricated.

`SpeechProvider` defines transcription and synthesis contracts with an explicit unconfigured provider. Speech uploads are type/size checked and the service reports that transcription is unavailable until an actual provider adapter is installed; credentials alone do not enable a provider. TTS similarly returns no audio when unavailable. No LLM integration is implemented yet; deterministic extraction is used. Put credentials only in `.env`; see `.env.example`.

## Technician and evidence workflow

Coordinators assign by seeded technician username (`technician`). Technicians see only assigned work and can accept/reject, start work, upload photo/audio evidence and mark work completed. District officials separately verify or reopen completed work. Invalid state transitions are rejected. Evidence is stored under `UPLOAD_DIR` with generated content hashes; downloads require authorization and are scoped to the complaint. Supported evidence is JPEG/PNG/WebP and WAV/MP3/OGG, up to `MAX_UPLOAD_BYTES`.

## Hackathon demo walkthrough

1. In **Report a water problem**, choose Telugu or English, record/replay if desired, and type or edit the transcript. Live speech recognition is unavailable in this build.
2. Submit a complaint with missing fields to see the follow-up graph ask for location, issue or duration. Answer each question, review the structured details and explicitly confirm.
3. Keep the displayed `GS-...` complaint ID and `MOCK-...` acknowledgement. The status screen fetches current database status by that private ID.
4. Open **Official dashboard**, sign in as `coordinator`, and assign a complaint to technician username `technician`.
5. Open **Technician workspace**, sign in as `technician`, accept the assignment, start work, upload an evidence image/audio clip, then mark work completed.
6. Open the official dashboard as `district`. Review the uploaded evidence in the complaint details and select **Verify and close**. The villager status screen then reports `Verified`.

The API exposes the same flow at `/docs`, including preview, multi-turn `POST /complaints/workflow/turn`, confirmation `POST /complaints/workflow/confirm`, assignment, status transitions, evidence and escalation. The workflow state is carried by the client across turns; durable conversation checkpoints are not implemented.

## Tests

```powershell
python -m pytest -q
```

Tests are also standard-library `unittest` tests, so this works without pytest if needed:

```powershell
python -m unittest discover -s tests -v
```

Tests cover login for every seeded role and bad passwords; complaint preview, confirmation and retrieval; duplicate normalization and distinct issues; cross-village and cross-villager access; technician assignment/ownership and invalid transitions; file content/path/auth checks; evidence-gated official verification; overdue escalation idempotence; scoped notifications; mock acknowledgements; the multi-turn graph; deterministic extraction; and honest STT/TTS fallback. For a clean database-backed run, start PostgreSQL, apply migrations, then seed first.

## Structure

```text
backend/app/{api,core,database,integrations,models,services,workflows}
frontend/app.py
migrations/                 Alembic environment and three additive revisions
scripts/seed_data.py        Fictional role and village data
tests/test_workflow.py
docker-compose.yml          PostgreSQL, API, Streamlit
```

## Future enhancements and current limitations

Implemented: FastAPI, Streamlit villager submission/status flow, coordinator/technician/district screens, SQLAlchemy records, PostgreSQL configuration, SQLite development fallback, Alembic schema with additive evidence metadata revision, fictional seed accounts, JWT/role checks, deterministic complaint extraction and a LangGraph multi-turn missing-field flow, incident linking including closed-incident separation, persisted mock authority receipt, assignment/state transition enforcement, scoped evidence upload/review/download, notifications, and manual overdue escalation.

Not yet implemented: live Bhashini/LLM/STT/TTS adapters or transcription from recorded audio, server-side multi-turn recovery, automatic scheduled escalation, real government routing/submission, comprehensive district jurisdiction policy, and production hardening. No external notification delivery is present. The app does not claim these capabilities.

Potential next steps are real provider adapters with language coverage tests, server-side conversation checkpoints, configurable jurisdiction policies, an escalation scheduler, and deployment-grade secret rotation, monitoring, and retention controls.
