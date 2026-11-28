import secrets
import hashlib
from io import BytesIO
from pathlib import Path
from datetime import datetime, timezone, timedelta
from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Form
from fastapi.responses import FileResponse
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from sqlalchemy import select, func
from PIL import Image, UnidentifiedImageError
from backend.app.database.session import Base, engine, get_db
from backend.app.models.entities import *
from backend.app.schemas import ComplaintInput, WorkflowTurnInput, WorkflowConfirmInput
from backend.app.core.security import verify_password, create_token, current_user, require_roles
from backend.app.services.speech import speech_service
from backend.app.services.languages import LANGUAGES, VOICE_PRIORITY_LANGUAGES
from backend.app.workflows.complaints import extract_complaint, process_complaint_turn
from backend.app.core.config import settings
from backend.app.integrations.mock_authority import MockWaterAuthority

Base.metadata.create_all(bind=engine)
app = FastAPI(title="GramaSethu API", version="0.1.0", description="Voice-first village water issue reporting prototype")
authority = MockWaterAuthority()

def notify(db, user_id, complaint, message):
    if user_id:
        db.add(Notification(user_id=user_id,complaint_id=complaint.id,message=message))

@app.get("/health")
def health(db: Session = Depends(get_db)):
    db.execute(select(1)); return {"status":"ok", "database":"connected"}

@app.get("/languages")
def languages(): return [{"code":k,"name":v,"voice_supported":False,"voice_priority":k in VOICE_PRIORITY_LANGUAGES} for k,v in LANGUAGES.items()]

@app.post("/auth/token")
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.username == form.username))
    if not user or not user.active or not verify_password(form.password, user.password_hash): raise HTTPException(401, "Incorrect username or password")
    return {"access_token":create_token(user), "token_type":"bearer", "role":user.role.name}

@app.post("/speech/transcribe")
async def transcribe(language: str = Form("te"), text: str = Form(""), audio: UploadFile | None = File(None)):
    raw = await audio.read() if audio else None
    if raw and len(raw) > settings.max_upload_bytes: raise HTTPException(413, "Audio must be under 10 MB")
    if raw and audio:
        checks={"audio/wav":lambda b:len(b)>12 and b.startswith(b"RIFF") and b[8:12]==b"WAVE","audio/x-wav":lambda b:len(b)>12 and b.startswith(b"RIFF") and b[8:12]==b"WAVE","audio/mpeg":lambda b:b.startswith(b"ID3") or (len(b)>1 and b[0]==0xff and b[1]&0xe0==0xe0),"audio/ogg":lambda b:b.startswith(b"OggS"),"audio/webm":lambda b:b.startswith(b"\x1a\x45\xdf\xa3"),"audio/mp4":lambda b:len(b)>12 and b[4:8]==b"ftyp"}
        if audio.content_type not in checks: raise HTTPException(415,"Unsupported audio type")
        if not checks[audio.content_type](raw): raise HTTPException(415,"Audio content does not match its declared type")
    return speech_service.transcribe(raw, language, text or None)

@app.post("/speech/synthesize")
def synthesize(text:str=Form(...),language:str=Form("te")):
    if len(text)>5000: raise HTTPException(413,"Text must be under 5,000 characters")
    return speech_service.synthesize(text,language)

@app.post("/complaints/preview")
def preview(payload: ComplaintInput, db:Session=Depends(get_db)):
    if not payload.transcript.strip(): raise HTTPException(422, "Transcript is required")
    data=extract_complaint(payload.transcript,payload.location,payload.duration).model_dump()
    data["language"]=payload.language
    data["village"]=db.get(Village,payload.village_id).name if db.get(Village,payload.village_id) else ""
    workflow=process_complaint_turn(payload.model_dump())
    if db.get(Village,payload.village_id): workflow["extracted"]["village"]=db.get(Village,payload.village_id).name
    return {"confirmed_required":True,"state":workflow["state"],"missing":workflow["missing"],"question":workflow["question"],"data":workflow["extracted"],"message":"Review and confirm these details before registration."}

@app.post("/complaints/workflow/turn")
def workflow_turn(payload:WorkflowTurnInput,db:Session=Depends(get_db)):
    if not payload.transcript.strip() and not payload.answer.strip(): raise HTTPException(422,"Provide the complaint or an answer to the current question")
    result=process_complaint_turn(payload.model_dump())
    village=db.get(Village,payload.village_id)
    result["extracted"]["village"]=village.name if village else ""
    return result

@app.post("/complaints/workflow/confirm")
def workflow_confirm(payload:WorkflowConfirmInput,db:Session=Depends(get_db),user:User|None=Depends(current_user)):
    if not payload.confirmed: raise HTTPException(400,"Explicit confirmation is required")
    status=process_complaint_turn(payload.model_dump())
    if status["state"]!="READY_FOR_CONFIRMATION": raise HTTPException(422,{"state":status["state"],"missing":status["missing"],"question":status["question"]})
    data=ComplaintInput(**payload.model_dump())
    result=create_complaint(data,db,user)
    result["workflow_state"]="REGISTERED"
    result["workflow_states"]=["CONFIRMED","REGISTERED"]
    return result

@app.post("/complaints")
def create_complaint(payload: ComplaintInput, db: Session = Depends(get_db), user:User|None=Depends(current_user)):
    if not payload.confirmed: raise HTTPException(400, "Explicit confirmation is required")
    if not payload.location.strip(): raise HTTPException(422,"Location or landmark is required before registration")
    if extract_complaint(payload.transcript,payload.location,payload.duration).issue_type=="Water source issue": raise HTTPException(422,"Issue details are required before registration")
    if not payload.duration.strip() or payload.duration.casefold() in {"not specified","unknown"}: raise HTTPException(422,"Duration is required before registration")
    village = db.get(Village, payload.village_id)
    if not village: raise HTTPException(404, "Village not found")
    if payload.user_id and not db.get(User,payload.user_id): raise HTTPException(404,"User not found")
    if payload.user_id and not user: raise HTTPException(401,"Sign in before associating a complaint with an account")
    if user and user.role.name!="villager": raise HTTPException(403,"Only villagers can register complaints")
    if user and payload.user_id not in (None,user.id): raise HTTPException(403,"Cannot register a complaint for another villager")
    if user and user.village_id!=payload.village_id: raise HTTPException(403,"Village does not match your account scope")
    data = extract_complaint(payload.transcript,payload.location,payload.duration)
    source_words=__import__("re").sub(r"[^\w\s]", " ", payload.location.casefold()).split()
    source = " ".join(word for word in source_words if word not in {"near","by","at","the","a","an","village"})
    incident = db.scalar(select(Incident).where(Incident.village_id==village.id, Incident.source_key==source, Incident.issue_type==data.issue_type, Incident.status=="open"))
    if not incident:
        incident=Incident(village_id=village.id, source_key=source, issue_type=data.issue_type); db.add(incident); db.flush()
    # The opaque ID is also the villager's capability for unauthenticated status lookups.
    public_id="GS-"+secrets.token_hex(16).upper()
    complaint=Complaint(public_id=public_id,user_id=user.id if user else payload.user_id,village_id=village.id,incident_id=incident.id,location=payload.location,category=data.category,issue_type=data.issue_type,language=payload.language,original_text=payload.transcript,normalized_text=data.description,duration=payload.duration,priority=data.priority,status="received")
    db.add(complaint); db.flush()
    db.add(ComplaintHistory(complaint_id=complaint.id,actor_id=user.id if user else payload.user_id,action="confirmed",note="Villager explicitly confirmed registration"))
    db.add(ComplaintHistory(complaint_id=complaint.id,actor_id=user.id if user else payload.user_id,action="received",note="Villager confirmed submission"))
    ref=authority.submit(db,complaint)
    db.add(ComplaintHistory(complaint_id=complaint.id,action="acknowledged",note=f"Mock authority acknowledgement {ref}"))
    notify(db,complaint.user_id,complaint,f"Complaint registered and acknowledged by the mock authority as {ref}.")
    db.commit(); db.refresh(complaint)
    return complaint_json(complaint)

def complaint_json(c):
    submission=c.submissions[-1] if c.submissions else None
    completion=next((ev for ev in reversed(c.evidence) if ev.activity=="work_completed"),None)
    return {"id":c.id,"complaint_id":c.public_id,"village":c.village.name,"location":c.location,"category":c.category,"issue_type":c.issue_type,"language":c.language,"transcript":c.original_text,"duration":c.duration,"priority":c.priority,"status":c.status,"incident_id":c.incident_id,"resolution":{"notes":completion.description,"verified":c.status=="verified","evidence_count":sum(1 for ev in c.evidence if ev.storage_key)} if completion else None,"authority":{"provider":submission.provider,"state":submission.state,"reference_id":submission.reference_id,"is_mock":True} if submission else None,"created_at":c.created_at.isoformat()}

@app.get("/complaints/{public_id}")
def get_complaint(public_id: str, db: Session=Depends(get_db), user: User|None=Depends(current_user)):
    c=db.scalar(select(Complaint).where(Complaint.public_id==public_id))
    if not c: raise HTTPException(404,"Complaint not found")
    if user: c=complaint_for_actor(public_id,db,user)
    return complaint_json(c)

@app.get("/complaints")
def list_complaints(status: str|None=None, db: Session=Depends(get_db), user: User|None=Depends(current_user)):
    if not user: raise HTTPException(401,"Sign in to view complaint history")
    q=select(Complaint)
    if status: q=q.where(Complaint.status==status)
    if user and user.role.name=="villager": q=q.where(Complaint.user_id==user.id)
    elif user and user.village_id and user.role.name=="coordinator": q=q.where(Complaint.village_id==user.village_id)
    elif user and user.role.name=="technician":
        latest=select(func.max(Assignment.id).label("latest_id")).group_by(Assignment.complaint_id).subquery()
        q=q.join(Assignment,Assignment.complaint_id==Complaint.id).join(latest,Assignment.id==latest.c.latest_id).where(Assignment.technician==user.username)
    return [complaint_json(c) for c in db.scalars(q.order_by(Complaint.created_at.desc())).all()]

@app.post("/complaints/{public_id}/assign")
def assign(public_id:str, technician:str, db:Session=Depends(get_db), user:User=Depends(require_roles("coordinator","district_official"))):
    c=db.scalar(select(Complaint).where(Complaint.public_id==public_id))
    if not c: raise HTTPException(404,"Complaint not found")
    if user.role.name=="coordinator" and user.village_id!=c.village_id: raise HTTPException(403,"Complaint is outside your village scope")
    if c.status not in {"received","acknowledged","escalated","reopened","rejected"}: raise HTTPException(409,"Complaint is not in an assignable state")
    tech=db.scalar(select(User).where(User.username==technician,User.active.is_(True)))
    if not tech or tech.role.name!="technician": raise HTTPException(404,"Active technician account not found")
    if tech.village_id not in (None,c.village_id): raise HTTPException(403,"Technician is outside this village scope")
    c.status="assigned"; db.add(Assignment(complaint_id=c.id,technician=technician,assigned_by=user.id)); db.add(ComplaintHistory(complaint_id=c.id,actor_id=user.id,action="assigned",note=technician)); notify(db,tech.id,c,"A complaint has been assigned to you."); notify(db,c.user_id,c,"A technician has been assigned."); db.commit(); return complaint_json(c)

@app.patch("/complaints/{public_id}/status")
def update_status(public_id:str, status:str, comment:str="", db:Session=Depends(get_db), user:User=Depends(require_roles("coordinator","technician","district_official"))):
    allowed={"accepted","rejected","in_progress","work_completed","verified","reopened","escalated"}
    if status not in allowed: raise HTTPException(400,"Unsupported status")
    c=db.scalar(select(Complaint).where(Complaint.public_id==public_id))
    if not c: raise HTTPException(404,"Complaint not found")
    if user.role.name=="coordinator" and user.village_id!=c.village_id: raise HTTPException(403,"Complaint is outside your village scope")
    assignment=db.scalar(select(Assignment).where(Assignment.complaint_id==c.id).order_by(Assignment.id.desc()))
    if user.role.name=="technician" and (not assignment or assignment.technician!=user.username): raise HTTPException(403,"Complaint is not assigned to you")
    transitions={"assigned":{"accepted","rejected","escalated"},"accepted":{"in_progress","rejected"},"in_progress":{"work_completed"},"work_completed":{"verified","reopened"},"reopened":{"in_progress"},"received":{"escalated"},"acknowledged":{"escalated"},"escalated":{"assigned"}}
    if user.role.name=="technician" and status in {"verified","escalated"}: raise HTTPException(403,"Technicians cannot verify or escalate complaints")
    if user.role.name=="district_official" and status not in {"verified","reopened","escalated"}: raise HTTPException(403,"District officials may verify, reopen or escalate")
    if user.role.name=="coordinator" and status!="escalated": raise HTTPException(403,"Coordinators may escalate; work states belong to the assigned technician and verification to district officials")
    if status not in transitions.get(c.status,set()): raise HTTPException(409,f"Invalid transition: {c.status} to {status}")
    previous=c.status; c.status=status; db.add(ComplaintHistory(complaint_id=c.id,actor_id=user.id,action=status,note=f"{previous} -> {status}; {comment}"));
    notify(db,c.user_id,c,f"Complaint status changed to {status.replace('_',' ')}.")
    if status=="work_completed": db.add(ResolutionEvidence(complaint_id=c.id,description=comment or "Technician marked work completed",uploader_id=user.id,activity="work_completed"))
    if status=="verified":
        evidence=db.scalars(select(ResolutionEvidence).where(ResolutionEvidence.complaint_id==c.id,ResolutionEvidence.storage_key.is_not(None))).all()
        if not evidence: raise HTTPException(400,"Technician evidence must be uploaded before verification")
        for ev in evidence: ev.verified=True
        if c.incident:
            unresolved=db.scalar(select(func.count(Complaint.id)).where(Complaint.incident_id==c.incident_id,Complaint.id!=c.id,Complaint.status.not_in(("verified","resolved"))))
            if unresolved==0: c.incident.status="resolved"
    elif status=="reopened" and c.incident:
        c.incident.status="open"
    db.commit(); return complaint_json(c)

@app.post("/complaints/escalate-overdue")
def escalate_overdue(db:Session=Depends(get_db),user:User=Depends(require_roles("district_official"))):
    cutoff=datetime.now(timezone.utc)-timedelta(hours=settings.escalation_hours); count=0
    for c in db.scalars(select(Complaint).where(Complaint.status.in_(["received","acknowledged"]))).all():
        created=c.created_at.replace(tzinfo=timezone.utc) if c.created_at.tzinfo is None else c.created_at
        if created<cutoff: c.status="escalated"; db.add(ComplaintHistory(complaint_id=c.id,actor_id=user.id,action="escalated",note=f"Overdue threshold of {settings.escalation_hours} hours")); notify(db,c.user_id,c,"Your complaint has been escalated because it is overdue."); count+=1
    db.commit(); return {"escalated":count}

@app.get("/officials/summary")
def summary(db:Session=Depends(get_db), user:User=Depends(require_roles("coordinator","district_official"))):
    q=select(Complaint)
    if user.role.name=="coordinator": q=q.where(Complaint.village_id==user.village_id)
    rows=db.scalars(q).all()
    return {"total":len(rows),"pending":sum(c.status in ("received","acknowledged","assigned","in_progress") for c in rows),"escalated":sum(c.status=="escalated" for c in rows),"resolved":sum(c.status in ("resolved","verified") for c in rows),"complaints":[complaint_json(c) for c in rows]}

def complaint_for_actor(public_id, db, user):
    c=db.scalar(select(Complaint).where(Complaint.public_id==public_id))
    if not c: raise HTTPException(404,"Complaint not found")
    if user.role.name=="villager" and c.user_id!=user.id: raise HTTPException(403,"This complaint belongs to another villager")
    if user.role.name=="coordinator" and c.village_id!=user.village_id: raise HTTPException(403,"Complaint is outside your village scope")
    if user.role.name=="technician":
        a=db.scalar(select(Assignment).where(Assignment.complaint_id==c.id,Assignment.technician==user.username).order_by(Assignment.id.desc()))
        if not a: raise HTTPException(403,"Complaint is not assigned to you")
    return c

@app.post("/complaints/{public_id}/evidence", status_code=201)
async def upload_evidence(public_id:str, file:UploadFile=File(...), description:str=Form(""), db:Session=Depends(get_db), user:User=Depends(require_roles("technician"))):
    c=complaint_for_actor(public_id,db,user)
    if c.status not in {"accepted","in_progress"}: raise HTTPException(409,"Evidence can be added after accepting the assignment")
    original_name=file.filename or "evidence"
    if original_name in {".",".."} or "/" in original_name or "\\" in original_name or any(ord(ch)<32 for ch in original_name):
        raise HTTPException(400,"Evidence filename must be a plain filename without path components")
    allowed={"image/jpeg":".jpg","image/png":".png","image/webp":".webp","audio/wav":".wav","audio/mpeg":".mp3","audio/ogg":".ogg"}
    if file.content_type not in allowed: raise HTTPException(415,"Only JPEG, PNG, WebP photos and WAV, MP3, OGG audio are allowed")
    data=await file.read(settings.max_upload_bytes+1)
    if not data or len(data)>settings.max_upload_bytes: raise HTTPException(413,"Evidence must be non-empty and under 10 MB")
    signatures={"image/jpeg":lambda b:b.startswith(b"\xff\xd8\xff"),"image/png":lambda b:b.startswith(b"\x89PNG\r\n\x1a\n"),"image/webp":lambda b:len(b)>12 and b[0:4]==b"RIFF" and b[8:12]==b"WEBP","audio/wav":lambda b:b.startswith(b"RIFF") and b[8:12]==b"WAVE","audio/x-wav":lambda b:b.startswith(b"RIFF") and b[8:12]==b"WAVE","audio/mpeg":lambda b:b.startswith(b"ID3") or (len(b)>1 and b[0]==0xff and b[1]&0xe0==0xe0),"audio/ogg":lambda b:b.startswith(b"OggS")}
    if not signatures[file.content_type](data): raise HTTPException(415,"File contents do not match the declared media type")
    if file.content_type.startswith("image/"):
        try:
            image=Image.open(BytesIO(data))
            expected={"image/jpeg":"JPEG","image/png":"PNG","image/webp":"WEBP"}[file.content_type]
            if image.format!=expected: raise HTTPException(415,"Image format does not match the declared media type")
            if image.width*image.height>40_000_000: raise HTTPException(413,"Image dimensions are too large")
            image.verify()
        except HTTPException: raise
        except (UnidentifiedImageError,OSError,Image.DecompressionBombError): raise HTTPException(415,"Image file is damaged or invalid")
    digest=hashlib.sha256(data).hexdigest(); root=Path(settings.upload_dir).resolve(); root.mkdir(parents=True,exist_ok=True)
    key=f"{digest}{allowed[file.content_type]}"; dest=(root/key).resolve()
    if dest.parent!=root: raise HTTPException(400,"Invalid evidence path")
    if not dest.exists(): dest.write_bytes(data)
    ev=ResolutionEvidence(complaint_id=c.id,description=description[:2000],storage_key=key,original_name=original_name[:255],content_type=file.content_type,size_bytes=len(data),uploader_id=user.id,activity="technician_evidence")
    db.add(ev); db.commit(); db.refresh(ev)
    return evidence_json(ev)

def evidence_json(e):
    return {"id":e.id,"description":e.description,"filename":e.original_name,"content_type":e.content_type,"size_bytes":e.size_bytes,"activity":e.activity,"verified":e.verified,"created_at":e.created_at.isoformat()}

@app.get("/complaints/{public_id}/evidence")
def list_evidence(public_id:str, db:Session=Depends(get_db), user:User=Depends(current_user)):
    if not user: raise HTTPException(401,"Sign in required")
    c=complaint_for_actor(public_id,db,user)
    return [evidence_json(e) for e in db.scalars(select(ResolutionEvidence).where(ResolutionEvidence.complaint_id==c.id).order_by(ResolutionEvidence.created_at)).all()]

@app.get("/complaints/{public_id}/evidence/{evidence_id}/file")
def get_evidence_file(public_id:str,evidence_id:int,db:Session=Depends(get_db),user:User=Depends(current_user)):
    if not user: raise HTTPException(401,"Sign in required")
    c=complaint_for_actor(public_id,db,user); e=db.scalar(select(ResolutionEvidence).where(ResolutionEvidence.id==evidence_id,ResolutionEvidence.complaint_id==c.id))
    if not e or not e.storage_key: raise HTTPException(404,"Evidence file not found")
    root=Path(settings.upload_dir).resolve(); path=(root/e.storage_key).resolve()
    if path.parent!=root or not path.is_file(): raise HTTPException(404,"Evidence file not found")
    return FileResponse(path,media_type=e.content_type,filename=e.original_name)

@app.get("/notifications")
def list_notifications(db:Session=Depends(get_db),user:User=Depends(current_user)):
    if not user: raise HTTPException(401,"Sign in required")
    rows=db.scalars(select(Notification).where(Notification.user_id==user.id).order_by(Notification.created_at.desc()).limit(100)).all()
    return [{"id":n.id,"complaint_id":db.get(Complaint,n.complaint_id).public_id,"message":n.message,"read":n.read,"created_at":n.created_at.isoformat()} for n in rows]
