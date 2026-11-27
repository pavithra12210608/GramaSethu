import json, uuid
from backend.app.models.entities import ExternalSubmission

class MockWaterAuthority:
    name = "Mock Water Department (demonstration only)"
    def submit(self, db, complaint):
        ref = "MOCK-" + uuid.uuid4().hex[:10].upper()
        request = {"complaint_id": complaint.public_id, "category": complaint.category, "location": complaint.location}
        response = {"acknowledged": True, "reference_id": ref, "message": "Accepted by GramaSethu mock authority adapter; not a government filing."}
        db.add(ExternalSubmission(complaint_id=complaint.id, reference_id=ref, state="acknowledged", request_json=json.dumps(request), response_json=json.dumps(response)))
        complaint.status = "acknowledged"
        return ref
