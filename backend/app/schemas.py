from pydantic import BaseModel, Field

class ComplaintInput(BaseModel):
    village_id: int = 1
    user_id: int | None = None
    language: str = "te"
    transcript: str = Field(min_length=8, max_length=3000)
    location: str = Field(default="", max_length=255)
    duration: str = Field(default="Not specified", max_length=120)
    confirmed: bool = False

class ComplaintData(BaseModel):
    category: str = "Water"
    issue_type: str
    asset: str = "Hand pump"
    village: str = ""
    location: str
    landmark: str = ""
    duration: str
    priority: str
    urgency: str = "normal"
    language: str = ""
    description: str

class WorkflowTurnInput(BaseModel):
    village_id: int = 1
    language: str = "te"
    transcript: str = Field(default="", max_length=3000)
    location: str = Field(default="", max_length=255)
    duration: str = Field(default="", max_length=120)
    answer: str = Field(default="", max_length=500)
    answer_for: str | None = None

class WorkflowConfirmInput(BaseModel):
    village_id: int = 1
    user_id: int | None = None
    language: str = "te"
    transcript: str = Field(min_length=8, max_length=3000)
    location: str = Field(min_length=2, max_length=255)
    duration: str = Field(min_length=1, max_length=120)
    confirmed: bool = False
