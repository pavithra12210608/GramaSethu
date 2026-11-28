import unittest
from unittest.mock import patch

from frontend.response_feedback import api_error_message, show_api_result


class FakeResponse:
    def __init__(self, ok, payload=None, text="", status_code=409, reason="Conflict"):
        self.ok = ok
        self.payload = payload
        self.text = text
        self.status_code = status_code
        self.reason = reason

    def json(self):
        if self.payload is None:
            raise ValueError("not JSON")
        return self.payload


class FrontendResponseFeedbackTests(unittest.TestCase):
    def test_success_renders_only_success_and_returns_no_streamlit_object(self):
        with patch("frontend.response_feedback.st.success") as success, patch("frontend.response_feedback.st.error") as error:
            result = show_api_result(FakeResponse(True), "Work status updated", "Could not update work")
        self.assertIsNone(result)
        success.assert_called_once_with("Work status updated")
        error.assert_not_called()

    def test_api_failure_renders_fastapi_detail_not_raw_response_text(self):
        response = FakeResponse(False, {"detail": "Complaint is not assigned to you"}, text='{"detail":"internal"}')
        with patch("frontend.response_feedback.st.success") as success, patch("frontend.response_feedback.st.error") as error:
            result = show_api_result(response, "Work status updated", "Could not update work")
        self.assertIsNone(result)
        success.assert_not_called()
        error.assert_called_once_with("Could not update work: Complaint is not assigned to you")

    def test_non_json_api_error_falls_back_to_body_then_http_status(self):
        self.assertEqual(api_error_message(FakeResponse(False, text="Service unavailable")), "Service unavailable")
        self.assertEqual(api_error_message(FakeResponse(False, text="", status_code=503, reason="Unavailable")), "HTTP 503 Unavailable")


if __name__ == "__main__":
    unittest.main()
