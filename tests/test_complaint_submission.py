import unittest

from fastapi.testclient import TestClient

from backend.app.main import app
from frontend.complaint_submission import build_registration_payload
from scripts.seed_data import seed


client = TestClient(app)


class ComplaintRegistrationPayloadTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        seed()

    def test_final_payload_uses_location_shown_in_confirmation_draft(self):
        cases = (
            ("Our village hand pump near the School has not been working since yesterday", ""),
            ("The hand pump is broken since yesterday", "Near the village school"),
        )
        for transcript, supplied_location in cases:
            with self.subTest(supplied_location=supplied_location):
                preview_response = client.post("/complaints/preview", json={
                    "village_id": 1,
                    "language": "en",
                    "transcript": transcript,
                    "location": supplied_location,
                    "duration": "Not specified",
                })
                self.assertEqual(preview_response.status_code, 200, preview_response.text)
                summary = preview_response.json()["data"]
                expected_location = "School" if not supplied_location else supplied_location
                self.assertEqual(summary["location"], expected_location)

                confirmation_draft = {
                    **summary,
                    "village_id": 1,
                    "language": "en",
                    "transcript": transcript,
                    "confirmed": False,
                }
                final_request = build_registration_payload(confirmation_draft)
                registration_response = client.post("/complaints/workflow/confirm", json=final_request)

                self.assertEqual(final_request["location"], summary["location"])
                self.assertEqual(final_request["village_id"], confirmation_draft["village_id"])
                self.assertEqual(final_request["transcript"], confirmation_draft["transcript"])
                self.assertEqual(final_request["duration"], summary["duration"])
                self.assertTrue(final_request["confirmed"])
                self.assertEqual(registration_response.status_code, 200, registration_response.text)
                self.assertEqual(registration_response.json()["location"], summary["location"])


if __name__ == "__main__":
    unittest.main()
