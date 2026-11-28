from datetime import datetime, timezone
from sqlalchemy import String, Text, DateTime, ForeignKey, Boolean, Integer, Float, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.database.session import Base

def now(): return datetime.now(timezone.utc)

class Role(Base):
    __tablename__ = "roles"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(32), unique=True)

class Village(Base):
    __tablename__ = "villages"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True)
    district: Mapped[str] = mapped_column(String(120), default="Demo District")
    state: Mapped[str] = mapped_column(String(120), default="Telangana")

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    username: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role_id: Mapped[int] = mapped_column(ForeignKey("roles.id"))
    village_id: Mapped[int | None] = mapped_column(ForeignKey("villages.id"), nullable=True)
    language: Mapped[str] = mapped_column(String(10), default="te")
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    role: Mapped[Role] = relationship()
    village: Mapped[Village | None] = relationship()

class Household(Base):
    __tablename__ = "households"
    id: Mapped[int] = mapped_column(primary_key=True)
    village_id: Mapped[int] = mapped_column(ForeignKey("villages.id"))
    label: Mapped[str] = mapped_column(String(80))

class ServiceCategory(Base):
    __tablename__ = "service_categories"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80), unique=True)

class Incident(Base):
    __tablename__ = "incidents"
    id: Mapped[int] = mapped_column(primary_key=True)
    village_id: Mapped[int] = mapped_column(ForeignKey("villages.id"))
    source_key: Mapped[str] = mapped_column(String(180), index=True)
    issue_type: Mapped[str] = mapped_column(String(100))
    status: Mapped[str] = mapped_column(String(40), default="open")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

class Complaint(Base):
    __tablename__ = "complaints"
    __table_args__ = (Index("ix_complaint_village_status", "village_id", "status"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    public_id: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    village_id: Mapped[int] = mapped_column(ForeignKey("villages.id"))
    incident_id: Mapped[int | None] = mapped_column(ForeignKey("incidents.id"), nullable=True)
    location: Mapped[str] = mapped_column(String(255))
    category: Mapped[str] = mapped_column(String(80), default="Water")
    issue_type: Mapped[str] = mapped_column(String(100))
    language: Mapped[str] = mapped_column(String(10), default="te")
    original_text: Mapped[str] = mapped_column(Text)
    normalized_text: Mapped[str] = mapped_column(Text)
    duration: Mapped[str] = mapped_column(String(120), default="Not specified")
    priority: Mapped[str] = mapped_column(String(20), default="normal")
    status: Mapped[str] = mapped_column(String(40), default="received")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)
    village: Mapped[Village] = relationship()
    incident: Mapped[Incident | None] = relationship()
    submissions: Mapped[list["ExternalSubmission"]] = relationship(order_by="ExternalSubmission.id")
    evidence: Mapped[list["ResolutionEvidence"]] = relationship(order_by="ResolutionEvidence.id")

class Assignment(Base):
    __tablename__ = "assignments"
    id: Mapped[int] = mapped_column(primary_key=True)
    complaint_id: Mapped[int] = mapped_column(ForeignKey("complaints.id"))
    technician: Mapped[str] = mapped_column(String(120))
    assigned_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    status: Mapped[str] = mapped_column(String(40), default="assigned")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

class ComplaintHistory(Base):
    __tablename__ = "complaint_history"
    id: Mapped[int] = mapped_column(primary_key=True)
    complaint_id: Mapped[int] = mapped_column(ForeignKey("complaints.id"))
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    action: Mapped[str] = mapped_column(String(80))
    note: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

class AuthorityLevel(Base):
    __tablename__ = "authority_levels"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    level: Mapped[int] = mapped_column(Integer)

class AuthorityRouting(Base):
    __tablename__ = "authority_routing"
    id: Mapped[int] = mapped_column(primary_key=True)
    category: Mapped[str] = mapped_column(String(80))
    authority_name: Mapped[str] = mapped_column(String(120))
    target_level: Mapped[int] = mapped_column(Integer, default=1)

class ExternalSubmission(Base):
    __tablename__ = "external_submissions"
    id: Mapped[int] = mapped_column(primary_key=True)
    complaint_id: Mapped[int] = mapped_column(ForeignKey("complaints.id"))
    provider: Mapped[str] = mapped_column(String(80), default="Mock Water Department")
    reference_id: Mapped[str] = mapped_column(String(40), unique=True)
    state: Mapped[str] = mapped_column(String(40))
    request_json: Mapped[str] = mapped_column(Text)
    response_json: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

class Notification(Base):
    __tablename__ = "notifications"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    complaint_id: Mapped[int] = mapped_column(ForeignKey("complaints.id"))
    message: Mapped[str] = mapped_column(Text)
    read: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

class ResolutionEvidence(Base):
    __tablename__ = "resolution_evidence"
    id: Mapped[int] = mapped_column(primary_key=True)
    complaint_id: Mapped[int] = mapped_column(ForeignKey("complaints.id"))
    description: Mapped[str] = mapped_column(Text)
    storage_key: Mapped[str | None] = mapped_column(String(255), nullable=True)
    original_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    content_type: Mapped[str | None] = mapped_column(String(120), nullable=True)
    size_bytes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    uploader_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", name="fk_evidence_uploader"), nullable=True)
    activity: Mapped[str] = mapped_column(String(40), default="resolution")
    verified: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
