# GramaSethu Round 2 product demo

Target runtime: **2 minutes 45 seconds** (maximum allowed: 3 minutes). Record the real application in a current Chrome-compatible browser at `http://localhost:8501`. Allow microphone access before recording and check the connection. Use the public demo accounts for staff screens; do not show passwords on screen.

## Timed walkthrough

### 0:00-0:15 - Problem

**Say:** “Reporting a broken village hand pump can mean filling out a form and typing details. GramaSethu lets a resident start by speaking.”

**Show:** Open the report screen and the microphone control.

### 0:15-0:25 - Introduce

**Say:** “This is GramaSethu, a voice-first civic complaint prototype for rural communities. This demo records a local report; it is not a government filing.”

### 0:25-1:35 - Voice, follow-up and confirmation

1. Press **🎤 Speak your complaint** and say: “The village hand pump has not been working.”
2. Show the transcript in the editable field and select **Review my complaint**.
3. Show the missing-location question. Press **🎤 Speak your answer** and say: “Near the village school.”
4. Continue. If asked how long, press **🎤 Speak your answer** and say: “Since yesterday.”
5. Show the issue, village, location, duration and priority in the summary. Select **Confirm and register**.
6. Pause on the generated complaint ID and status.

### 1:35-1:50 - Track

**Show:** Open **Check complaint status**, enter the generated complaint ID and show the status retrieved from the database.

**Say:** “The resident can use this ID to check the latest recorded status.”

### 1:50-2:30 - Staff workflow

**Show:** In **Official dashboard**, sign in as `district`, expand an eligible completed complaint, and show the evidence review/verification control. Then show an assigned complaint in **Technician workspace**, including its current status, available next action and work note. If time and data allow, demonstrate **Update work**.

**Say:** “Coordinators assign eligible complaints. Technicians record work and evidence. District officials can verify or reopen completed work.”

### 2:30-2:45 - Close

**Say:** “Speak, review, confirm and track: GramaSethu makes the first step in reporting a village water problem a short conversation.”

## Recording notes

- Keep the actual speech interaction and resulting transcript visible; the product demo is the evidence.
- English (India) is the default tested locale. Locale support varies.
- Browser speech recognition requires microphone permission and may need internet. The browser service may process speech externally; GramaSethu receives the transcript, not the audio recording.
- If recognition fails, show the clear fallback and type the response only if needed; do not present typing as speech recognition.
- Do not claim that the mock authority files a government complaint or that external partnerships exist.
- The team must record the video and upload it publicly or as an unlisted YouTube video; keep the final video under 3 minutes.
