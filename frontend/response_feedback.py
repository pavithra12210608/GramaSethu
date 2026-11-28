"""Streamlit-safe formatting for API response feedback."""
import json

import streamlit as st


def api_error_message(response) -> str:
    """Extract FastAPI's useful detail without displaying raw response objects."""
    try:
        payload = response.json()
    except ValueError:
        payload = None

    if isinstance(payload, dict) and payload.get("detail") is not None:
        detail = payload["detail"]
        return detail if isinstance(detail, str) else json.dumps(detail, ensure_ascii=False)

    body = (getattr(response, "text", "") or "").strip()
    if body:
        return body
    reason = getattr(response, "reason", "")
    status = getattr(response, "status_code", "unknown")
    return f"HTTP {status} {reason}".strip()


def show_api_result(response, success_message: str, failure_prefix: str) -> None:
    """Render one response via statement calls and return no DeltaGenerator."""
    if response.ok:
        st.success(success_message)
        return
    st.error(f"{failure_prefix}: {api_error_message(response)}")
