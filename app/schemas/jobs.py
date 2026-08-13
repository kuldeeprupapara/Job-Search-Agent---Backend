from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class JobStatus(str, Enum):
    NEW = "NEW"
    APPLIED = "APPLIED"
    INTERVIEW = "INTERVIEW"
    OFFER = "OFFER"
    REJECTED = "REJECTED"


class JobStatusUpdate(BaseModel):
    status: JobStatus


class JobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    company: str
    location: str
    job_url: str
    description: str
    job_type: str
    is_remote: bool
    site: str
    match_score: int = Field(ge=0, le=100)
    matched_skills: list[str] = Field(default_factory=list)
    status: JobStatus
    date_posted: datetime | None
    cover_letter: str
    created_at: datetime


class JobScrapeResponse(BaseModel):
    fetched: int
    saved: int
    skipped_duplicates: int