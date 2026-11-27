from pydantic import BaseModel, Field

class ComplaintInput(BaseModel):
    village_id: int = 1
    user_id: int | None = None
    language: str = "te"
    transcript: str = Field(min_length=8, max_length=3000)
    location: str = Field(min_length=2, max_length=255)
    duration: str = Field(default="Not specified", max_length=120)
    confirmed: bool = False

class ComplaintData(BaseModel):
    category: str = "Water"
    issue_type: str
    location: str
    duration: str
    priority: str
    description: str
