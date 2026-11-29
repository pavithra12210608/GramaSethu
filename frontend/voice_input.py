"""Browser speech-recognition component and safe result handling."""

from pathlib import Path
from typing import Any, MutableMapping

import streamlit.components.v1 as components


_COMPONENT_DIR = Path(__file__).with_name("voice_component")
_speech_component = components.declare_component(
    "gramasethu_browser_speech", path=str(_COMPONENT_DIR)
)

SPEECH_LOCALES = {
    "en": "en-IN",
    "as": "as-IN",
    "bn": "bn-IN",
    "brx": "brx-IN",
    "doi": "doi-IN",
    "gu": "gu-IN",
    "hi": "hi-IN",
    "kn": "kn-IN",
    "ks": "ks-IN",
    "kok": "kok-IN",
    "mai": "mai-IN",
    "ml": "ml-IN",
    "mni": "mni-IN",
    "mr": "mr-IN",
    "ne": "ne-IN",
    "or": "or-IN",
    "pa": "pa-IN",
    "sa": "sa-IN",
    "sat": "sat-IN",
    "sd": "sd-IN",
    "ta": "ta-IN",
    "te": "te-IN",
    "ur": "ur-IN",
}


def speech_locale(language: str) -> str | None:
    """Return the browser locale for a supported app language, if mapped."""
    return SPEECH_LOCALES.get((language or "").lower())


def voice_input(language: str, key: str, button_label: str = "🎤 Speak") -> Any:
    """Render the microphone component and return its latest browser event."""
    locale = speech_locale(language)
    return _speech_component(
        language=locale or "",
        supported=locale is not None,
        button_label=button_label,
        key=key,
        default=None,
    )


def normalize_voice_event(value: Any) -> dict[str, str] | None:
    """Validate the JSON event returned by the browser component."""
    if not isinstance(value, dict):
        return None
    event_id = str(value.get("event_id", "")).strip()
    status = str(value.get("status", "")).strip().lower()
    if not event_id or status not in {"result", "error", "empty"}:
        return None

    event = {"event_id": event_id, "status": status}
    if status == "result":
        transcript = str(value.get("transcript", "")).strip()
        if not transcript:
            return {"event_id": event_id, "status": "empty"}
        event["transcript"] = transcript[:3000]
    if status in {"error", "empty"}:
        event["message"] = str(value.get("message", "No speech was recognized. Please try again."))[:240]
    return event


def apply_voice_event(
    value: Any,
    state: MutableMapping[str, Any],
    component_key: str,
    transcript_key: str,
) -> dict[str, str] | None:
    """Apply each browser event once and place recognized speech in a text field."""
    event = normalize_voice_event(value)
    if not event:
        return None
    event_state_key = f"_{component_key}_last_event"
    if state.get(event_state_key) == event["event_id"]:
        return None

    state[event_state_key] = event["event_id"]
    if event["status"] == "result":
        state[transcript_key] = event["transcript"]
    return event
