import secrets
from datetime import datetime, timezone, timedelta
from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Form
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from sqlalchemy import select
from backend.app.database.session import Base, engine, get_db
from backend.app.models.entities import *
from backend.app.schemas import ComplaintInput
from backend.app.core.security import verify_password, create_token, current_user, require_roles
from backend.app.services.speech import speech_service
from backend.app.services.languages import LANGUAGES, VOICE_PRIORITY_LANGUAGES
from backend.app.workflows.complaints import extract_complaint
from backend.app.integrations.mock_authority import MockWaterAuthority

Base.metadata.create_all(bind=engine)
app = FastAPI(title="GramaSethu API", version="0.1.0", description="Voice-first village water issue reporting prototype")
authority = MockWaterAuthority()

@app.get("/health")
def health(db: Session = Depends(get_db)):
    db.execute(select(1)); return {"status":"ok", "database":"connected"}

@app.get("/languages")
def languages(): return [{"code":k,"name":v,"voice_supported":False,"voice_priority":k in VOICE_PRIORITY_LANGUAGES} for k,v in LANGUAGES.items()]

@app.post("/auth/token")
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.username == form.username))
    if not user or not verify_password(form.password, user.password_hash): raise HTTPException(401, "Incorrect username or password")
    return {"access_token":create_token(user), "token_type":"bearer", "role":user.role.name}

@app.post("/speech/transcribe")
async def transcribe(language: str = Form("te"), text: str = Form(""), audio: UploadFile | None = File(None)):
    raw = await audio.read() if audio else None
    if raw and len(raw) > 10_000_000: raise HTTPException(413, "Audio must be under 10 MB")
    return speech_service.transcribe(raw, language, text or None)

@app.post("/complaints/preview")
def preview(payload: ComplaintInput):
    if not payload.transcript.strip(): raise HTTPException(422, "Transcript is required")
    return {"confirmed_required":True, "data":extract_complaint(payload.transcript,payload.location,payload.duration).model_dump(), "message":"Review and confirm these details before registration."}

@app.post("/complaints")
def create_complaint(payload: ComplaintInput, db: Session = Depends(get_db)):
    if not payload.confirmed: raise HTTPException(400, "Explicit confirmation is required")
    village = db.get(Village, payload.village_id)
    if not village: raise HTTPException(404, "Village not found")
    if payload.user_id and not db.get(User,payload.user_id): raise HTTPException(404,"User not found")
    data = extract_complaint(payload.transcript,payload.location,payload.duration)
    source = " ".join(payload.location.lower().split())
    incident = db.scalar(select(Incident).where(Incident.village_id==village.id, Incident.source_key==source, Incident.issue_type==data.issue_type, Incident.status=="open"))
    if not incident:
        incident=Incident(village_id=village.id, source_key=source, issue_type=data.issue_type); db.add(incident); db.flush()
    # The opaque ID is also the villager's capability for unauthenticated status lookups.
    public_id="GS-"+secrets.token_hex(16).upper()
    complaint=Complaint(public_id=public_id,user_id=payload.user_id,village_id=village.id,incident_id=incident.id,location=payload.location,category=data.category,issue_type=data.issue_type,language=payload.language,original_text=payload.transcript,normalized_text=data.description,duration=data.duration,priority=data.priority,status="received")
    db.add(complaint); db.flush()
    db.add(ComplaintHistory(complaint_id=complaint.id,actor_id=payload.user_id,action="received",note="Villager confirmed submission"))
    ref=authority.submit(db,complaint)
    db.add(ComplaintHistory(complaint_id=complaint.id,action="acknowledged",note=f"Mock authority acknowledgement {ref}"))
    db.commit(); db.refresh(complaint)
    return complaint_json(complaint)

def complaint_json(c):
    return {"id":c.id,"complaint_id":c.public_id,"village":c.village.name,"location":c.location,"category":c.category,"issue_type":c.issue_type,"language":c.language,"transcript":c.original_text,"duration":c.duration,"priority":c.priority,"status":c.status,"incident_id":c.incident_id,"created_at":c.created_at.isoformat()}

@app.get("/complaints/{public_id}")
def get_complaint(public_id: str, db: Session=Depends(get_db), user: User|None=Depends(current_user)):
    c=db.scalar(select(Complaint).where(Complaint.public_id==public_id))
    if not c: raise HTTPException(404,"Complaint not found")
    if user and user.role.name=="villager" and c.user_id not in (None,user.id): raise HTTPException(403,"This complaint belongs to another villager")
    return complaint_json(c)

@app.get("/complaints")
def list_complaints(status: str|None=None, db: Session=Depends(get_db), user: User|None=Depends(current_user)):
    if not user: raise HTTPException(401,"Sign in to view complaint history")
    q=select(Complaint)
    if status: q=q.where(Complaint.status==status)
    if user and user.role.name=="villager": q=q.where(Complaint.user_id==user.id)
    elif user and user.village_id and user.role.name in ("coordinator","technician"): q=q.where(Complaint.village_id==user.village_id)
    return [complaint_json(c) for c in db.scalars(q.order_by(Complaint.created_at.desc())).all()]

@app.post("/complaints/{public_id}/assign")
def assign(public_id:str, technician:str, db:Session=Depends(get_db), user:User=Depends(require_roles("coordinator","district_official"))):
    c=db.scalar(select(Complaint).where(Complaint.public_id==public_id))
    if not c: raise HTTPException(404,"Complaint not found")
    c.status="assigned"; db.add(Assignment(complaint_id=c.id,technician=technician,assigned_by=user.id)); db.add(ComplaintHistory(complaint_id=c.id,actor_id=user.id,action="assigned",note=technician)); db.commit(); return complaint_json(c)

@app.patch("/complaints/{public_id}/status")
def update_status(public_id:str, status:str, db:Session=Depends(get_db), user:User=Depends(require_roles("coordinator","technician","district_official"))):
    allowed={"in_progress","resolved","escalated","verified"}
    if status not in allowed: raise HTTPException(400,"Unsupported status")
    c=db.scalar(select(Complaint).where(Complaint.public_id==public_id))
    if not c: raise HTTPException(404,"Complaint not found")
    c.status=status; db.add(ComplaintHistory(complaint_id=c.id,actor_id=user.id,action=status));
    if status=="resolved": db.add(ResolutionEvidence(complaint_id=c.id,description="Marked repaired; awaiting villager verification"))
    if status=="verified":
        ev=db.scalar(select(ResolutionEvidence).where(ResolutionEvidence.complaint_id==c.id).order_by(ResolutionEvidence.id.desc()))
        if not ev: raise HTTPException(400,"Mark work resolved before verification")
        ev.verified=True
    db.commit(); return complaint_json(c)

@app.post("/complaints/escalate-overdue")
def escalate_overdue(db:Session=Depends(get_db),user:User=Depends(require_roles("district_official"))):
    cutoff=datetime.now(timezone.utc)-timedelta(hours=72); count=0
    for c in db.scalars(select(Complaint).where(Complaint.status.in_(["received","acknowledged"]))).all():
        created=c.created_at.replace(tzinfo=timezone.utc) if c.created_at.tzinfo is None else c.created_at
        if created<cutoff: c.status="escalated"; db.add(ComplaintHistory(complaint_id=c.id,actor_id=user.id,action="escalated",note="Overdue threshold")); count+=1
    db.commit(); return {"escalated":count}

@app.get("/officials/summary")
def summary(db:Session=Depends(get_db), user:User=Depends(require_roles("coordinator","district_official"))):
    rows=db.scalars(select(Complaint)).all()
    return {"total":len(rows),"pending":sum(c.status in ("received","acknowledged","assigned","in_progress") for c in rows),"escalated":sum(c.status=="escalated" for c in rows),"resolved":sum(c.status in ("resolved","verified") for c in rows),"complaints":[complaint_json(c) for c in rows]}
