from backend.app.services.languages import VOICE_PRIORITY_LANGUAGES

class SpeechService:
    """Honest offline text fallback; browser Web Speech can provide live voice where available."""
    def transcribe(self, audio: bytes | None, language: str, fallback_text: str | None = None) -> dict:
        if fallback_text and fallback_text.strip(): return {"text": fallback_text.strip(), "provider": "user-corrected-text", "voice_available": False}
        if audio: return {"text": "", "provider": "unconfigured", "voice_available": False, "message": "No speech recognition credentials are configured. Enter or correct the transcript as text."}
        return {"text": "", "provider": "text-fallback", "voice_available": False, "priority_language": language in VOICE_PRIORITY_LANGUAGES, "message": "Type your complaint. Voice transcription is not configured."}

speech_service = SpeechService()
