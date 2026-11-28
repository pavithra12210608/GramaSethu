from backend.app.services.languages import VOICE_PRIORITY_LANGUAGES
from typing import Protocol

class SpeechProvider(Protocol):
    """Provider contract. Implementations must return only provider-produced media/text."""
    name: str
    def transcribe(self, audio: bytes, language: str) -> dict: ...
    def synthesize(self, text: str, language: str) -> dict: ...

class UnconfiguredSpeechProvider:
    name = "unconfigured"
    def transcribe(self, audio: bytes, language: str) -> dict:
        return {"text":"","provider":self.name,"voice_available":False,"message":"Speech provider is not configured. Please enter/edit the transcript manually."}
    def synthesize(self, text: str, language: str) -> dict:
        return {"audio":None,"provider":self.name,"voice_available":False,"message":"Speech synthesis provider is not configured."}

class SpeechService:
    """Honest offline text fallback; browser Web Speech can provide live voice where available."""
    def __init__(self, provider: SpeechProvider | None = None):
        self.provider=provider or UnconfiguredSpeechProvider()
    def transcribe(self, audio: bytes | None, language: str, fallback_text: str | None = None) -> dict:
        if fallback_text and fallback_text.strip(): return {"text": fallback_text.strip(), "provider": "user-corrected-text", "voice_available": False}
        if audio: return self.provider.transcribe(audio, language)
        return {"text": "", "provider": "text-fallback", "voice_available": False, "priority_language": language in VOICE_PRIORITY_LANGUAGES, "message": "Type your complaint. Voice transcription is not configured."}
    def synthesize(self, text: str, language: str) -> dict:
        if not text.strip(): return {"audio":None,"provider":"none","voice_available":False,"message":"Text is required."}
        return self.provider.synthesize(text,language)

speech_service = SpeechService()
