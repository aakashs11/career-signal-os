import uuid

from pydantic import BaseModel, ConfigDict, Field


class CandidateProfileBase(BaseModel):
    name: str = Field(min_length=2, max_length=140)
    headline: str = Field(min_length=5, max_length=240)
    current_role: str = Field(min_length=2, max_length=180)
    strengths: list[str] = Field(default_factory=list)
    priorities: list[str] = Field(default_factory=list)
    dealbreakers: list[str] = Field(default_factory=list)
    preferred_locations: list[str] = Field(default_factory=list)
    default_resume_id: uuid.UUID | None = None


class CandidateProfileUpdate(CandidateProfileBase):
    pass


class CandidateProfileRead(CandidateProfileBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID | None = None
