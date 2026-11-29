# GramaSethu - Round 2 pitch deck

## Slide 1 - GramaSethu

**Voice-first civic services**

Report a broken village water pump by speaking, then review, confirm and track the complaint.

Public infrastructure and civic services | Working prototype

## Slide 2 - The problem

A civic report can ask a resident to choose a category, type what happened, add a landmark and explain how long the problem has continued.

For a broken hand pump, that form-filling can become the first barrier between noticing a problem and getting it to the right local team.

## Slide 3 - The users

- **Villager:** reports a problem and checks its status.
- **Coordinator:** routes the report to a technician.
- **Technician:** records work and evidence.
- **District official:** reviews evidence and verifies the resolution.

The first prototype flow is for a villager reporting a broken hand pump near a school.

The pilot starts with one village and one civic service. The same conversation pattern could extend to more villages or service categories after local-language, routing and field validation; this prototype makes no population or impact estimate.

## Slide 4 - Why voice

- Start with the resident's own description.
- Ask only for details that are still missing.
- Let the resident review and edit the transcript.
- Require confirmation before registration.

The goal is to replace a long first form with a short, reviewable conversation.

## Slide 5 - How the flow works

**Speak** -> **Transcribe** -> **Extract details** -> **Ask follow-up by voice** -> **Review** -> **Confirm** -> **Register and track**

Example: "The hand pump near the village school has been broken since last week."

The prototype extracts the issue, landmark and duration, then displays the summary before it creates a complaint.

## Slide 6 - Working prototype

- Browser microphone control uses speech recognition.
- English (India) is selected by default.
- Missing location, issue or duration can be answered by speaking again.
- The existing complaint API registers only after explicit confirmation.
- The resident receives a complaint ID, current status and mock acknowledgement.

No real government complaint is filed.

## Slide 7 - Technology and dependencies

- **Streamlit:** voice capture UI, transcript review and status.
- **Browser Web Speech API:** English (India) speech recognition; no private API key.
- **FastAPI + existing workflow:** deterministic extraction, clarification and confirmation.
- **SQLAlchemy + PostgreSQL:** complaint records, with Alembic migrations.
- **Mock authority:** local acknowledgement for demonstration.

Run locally with `docker compose up --build`. Voice needs a supported browser, microphone permission and internet access; speech recognition is not offline.

There is no required paid speech or LLM provider. If browser speech recognition is unavailable or its network service changes cost or availability, residents can type or edit the transcript and continue. If the local API or database is unavailable, registration cannot complete until it is restored; the app does not silently file elsewhere.

## Slide 8 - Limitations

- Browser and language support vary; English (India) is the tested locale.
- The browser speech service may process audio externally. GramaSethu receives only the transcript.
- Speech recognition can be unavailable or change terms independently of this project; typing is the current fallback, and no paid speech integration is configured.
- API/database availability is required to register and retrieve complaints.
- One seeded demo village and a focused hand-pump scenario.
- Deterministic extraction, not an AI service.
- Mock authority, no government integration or external notifications.
- The current flow is a prototype, not yet field-tested.

## Slide 9 - Launch plan

1. **Listen:** review the flow with residents and local service staff.
2. **Test:** try different phones, accents, noise levels and correction needs.
3. **Pilot:** use one village and one service category; observe completion and follow-up points.
4. **Improve:** simplify questions and add language support only after testing it with speakers.
5. **Partner:** connect real routing only with local authority agreement, privacy rules and service ownership.

Success measures for a pilot: whether residents can complete a report, how often transcripts need correction, and whether staff can act on the location and issue details.
