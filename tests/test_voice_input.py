import unittest
from pathlib import Path

from frontend.voice_input import SPEECH_LOCALES, apply_voice_event, normalize_voice_event, speech_locale


class BrowserVoiceInputTests(unittest.TestCase):
    def test_english_india_is_the_default_speech_locale(self):
        self.assertEqual(speech_locale("en"), "en-IN")
        self.assertIsNone(speech_locale("unknown"))

    def test_selected_indian_language_uses_its_browser_locale(self):
        self.assertEqual(speech_locale("te"), "te-IN")
        self.assertEqual(speech_locale("hi"), "hi-IN")

    def test_each_application_language_has_an_indian_browser_locale(self):
        application_languages = {
            "as", "bn", "brx", "doi", "gu", "hi", "kn", "ks", "kok", "mai", "ml", "mni",
            "mr", "ne", "or", "pa", "sa", "sat", "sd", "ta", "te", "ur", "en",
        }
        self.assertEqual(set(SPEECH_LOCALES), application_languages)
        self.assertTrue(all(locale.endswith("-IN") for locale in SPEECH_LOCALES.values()))

    def test_recognized_transcript_is_applied_once_to_the_text_fallback(self):
        state = {}
        value = {"event_id": "voice-1", "status": "result", "transcript": "Hand pump is broken"}

        event = apply_voice_event(value, state, "complaint_voice", "complaint_transcript")

        self.assertEqual(event["transcript"], "Hand pump is broken")
        self.assertEqual(state["complaint_transcript"], "Hand pump is broken")
        self.assertIsNone(apply_voice_event(value, state, "complaint_voice", "complaint_transcript"))

    def test_empty_or_malformed_recognition_is_not_treated_as_transcription(self):
        empty = normalize_voice_event({"event_id": "voice-2", "status": "result", "transcript": "  "})
        malformed = normalize_voice_event({"status": "result", "transcript": "hand pump"})

        self.assertEqual(empty["status"], "empty")
        self.assertIsNone(malformed)

    def test_villager_ui_does_not_post_recorded_audio_to_transcription_api(self):
        app_source = (Path(__file__).parents[1] / "frontend" / "app.py").read_text(encoding="utf-8")
        self.assertNotIn("/speech/transcribe", app_source)
        self.assertIn("Speak your complaint", app_source)
        self.assertIn("Speak your answer", app_source)


if __name__ == "__main__":
    unittest.main()
