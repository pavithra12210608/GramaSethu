import re
from backend.app.schemas import ComplaintData

def extract_complaint(text: str, location: str, duration: str = "Not specified") -> ComplaintData:
    low = text.lower()
    issue = "Broken hand pump" if any(x in low for x in ["pump", "handpump", "hand pump", "నీటి", "బోరు", "చేతి పంపు"]) else "Water source issue"
    priority = "high" if any(x in low for x in ["urgent", "days", "వారం", "అత్యవసరం", "no water"]) else "normal"
    return ComplaintData(issue_type=issue, location=location, duration=duration or "Not specified", priority=priority, description=text)

def complaint_workflow(text: str, location: str, duration: str = "Not specified") -> dict:
    """Small deterministic workflow; LangGraph is an optional orchestration extension."""
    data = extract_complaint(text, location, duration)
    missing = []
    if not location.strip(): missing.append("location")
    return {"complaint": data.model_dump(), "needs_followup": bool(missing), "missing": missing}
