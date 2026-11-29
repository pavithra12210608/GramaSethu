import re
from typing import TypedDict, Literal
from typing import Protocol
from langgraph.graph import StateGraph, START, END
from backend.app.schemas import ComplaintData

class ComplaintUnderstandingProvider(Protocol):
    """Contract for an optional structured LLM provider."""
    name: str
    def extract(self, text: str, location: str, duration: str) -> ComplaintData: ...

def extract_complaint(text: str, location: str, duration: str = "Not specified") -> ComplaintData:
    low = text.lower()
    if any(x in low for x in ["pump", "handpump", "hand pump", "బోరు", "చేతి పంపు"]): issue = "Broken hand pump"
    elif any(x in low for x in ["pipe", "pipeline", "leak", "పైపు", "లీక్"]): issue = "Leaking water pipeline"
    elif any(x in low for x in ["dirty water", "contaminated", "unsafe water", "కలుషిత"]): issue = "Water quality concern"
    else: issue = "Water source issue"
    priority = "high" if any(x in low for x in ["urgent", "days", "వారం", "అత్యవసరం", "no water"]) else "normal"
    asset="Hand pump" if "pump" in low or "పంపు" in low else "Pipeline" if "pipe" in low or "leak" in low else "Water source"
    return ComplaintData(issue_type=issue, asset=asset, location=location or "", landmark=location or "", duration=duration or "Not specified", priority=priority, urgency=priority, description=text)

def infer_duration(text: str) -> str:
    patterns=(
        r"\bsince\s+(?:last\s+week|last\s+month|yesterday|today|last\s+night|monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b",
        r"\bfor\s+(?:\d+|a|one|two|three|four|five)\s+(?:hours?|days?|weeks?|months?)\b",
        r"\b(?:\d+|one|two|three|four|five)\s+(?:hours?|days?|weeks?|months?)\s+ago\b",
        r"\b(?:today|yesterday)\b",
    )
    for pattern in patterns:
        match=re.search(pattern,text,flags=re.I)
        if match: return match.group(0)
    return ""

def infer_location(text: str) -> str:
    """Extract a short landmark phrase from common spoken English descriptions."""
    pattern=(
        r"\b(?:near|beside|by|opposite|at|next\s+to|in\s+front\s+of)\s+"
        r"(?:(?:the|a|an)\s+)?(.+?)"
        r"(?=\s+(?:has|have|had|is|are|was|were|isn't|aren't|hasn't|since|for)\b|[,.;!?]|$)"
    )
    match=re.search(pattern,text,flags=re.I)
    if not match:
        return ""
    return re.sub(r"\s+", " ", match.group(1)).strip()[:255]

class ComplaintTurn(TypedDict, total=False):
    village_id: int
    language: str
    transcript: str
    location: str
    duration: str
    answer: str
    answer_for: str | None
    extracted: dict
    missing: list[str]
    state: str
    question: str
    phase: str

def _start_turn(state: ComplaintTurn) -> ComplaintTurn:
    return {**state,"phase":"START"}

def _collect_turn(state: ComplaintTurn) -> ComplaintTurn:
    answer=state.get("answer","").strip()
    field=state.get("answer_for")
    transcript=state.get("transcript","").strip()
    location=state.get("location","").strip()
    duration=state.get("duration","").strip()
    if answer and field=="location": location=answer
    elif answer and field=="duration": duration=answer
    elif answer and field=="issue": transcript=(transcript+" "+answer).strip()
    if not location:
        location=infer_location(transcript)
    if not duration or duration.casefold() in {"not specified","unknown"}:
        duration=infer_duration(transcript)
    extracted=extract_complaint(transcript,location,duration or "Not specified").model_dump()
    extracted["language"]=state.get("language","te")
    return {**state,"phase":"COLLECTING","transcript":transcript,"location":location,"duration":duration,"extracted":extracted}

def _validate_turn(state: ComplaintTurn) -> ComplaintTurn:
    data=state["extracted"]
    missing=[]
    if not state.get("location","").strip(): missing.append("location")
    if data["issue_type"]=="Water source issue": missing.append("issue")
    if not state.get("duration","").strip(): missing.append("duration")
    next_state="NEEDS_LOCATION" if "location" in missing else "NEEDS_ISSUE" if "issue" in missing else "NEEDS_DURATION" if "duration" in missing else "READY_FOR_CONFIRMATION"
    questions={"location":"Where is the problem? Please share a location or landmark.","issue":"What is broken or not working?","duration":"How long has this issue been happening?","ready":"Review these details and confirm when they are correct."}
    question=questions[missing[0]] if missing else questions["ready"]
    return {**state,"missing":missing,"state":next_state,"phase":next_state,"question":question}

_builder=StateGraph(ComplaintTurn)
_builder.add_node("start",_start_turn)
_builder.add_node("collect",_collect_turn)
_builder.add_node("validate",_validate_turn)
_builder.add_edge(START,"start")
_builder.add_edge("start","collect")
_builder.add_edge("collect","validate")
_builder.add_edge("validate",END)
complaint_turn_graph=_builder.compile()

def process_complaint_turn(payload: dict) -> dict:
    state=complaint_turn_graph.invoke(payload)
    return {key:state[key] for key in ("state","phase","missing","question","extracted","transcript","location","duration","language","village_id") if key in state}

def complaint_workflow(text: str, location: str, duration: str = "Not specified") -> dict:
    """Small deterministic workflow; LangGraph is an optional orchestration extension."""
    data = extract_complaint(text, location, duration)
    missing = []
    if not location.strip(): missing.append("location")
    if data.issue_type == "Water source issue": missing.append("issue")
    return {"state":"NEEDS_LOCATION" if "location" in missing else "NEEDS_ISSUE" if "issue" in missing else "READY_FOR_CONFIRMATION", "complaint": data.model_dump(), "needs_followup": bool(missing), "missing": missing, "question": "Where is the hand pump? Please share a location or landmark." if "location" in missing else "What is broken or not working?" if "issue" in missing else "Please confirm these complaint details."}
