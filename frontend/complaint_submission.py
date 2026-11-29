"""Build the API registration payload from the confirmed complaint draft."""


def build_registration_payload(draft: dict) -> dict:
    """Select the registration fields from the same draft shown for confirmation."""
    fields = ("village_id", "language", "transcript", "location", "duration")
    payload = {field: draft[field] for field in fields}
    if draft.get("user_id") is not None:
        payload["user_id"] = draft["user_id"]
    payload["confirmed"] = True
    return payload
