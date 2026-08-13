from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ResumeProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    original_filename: str
    content_type: str
    file_size_bytes: int
    summary: str
    skills: list[str] = Field(default_factory=list)
    years_experience: int | None
    updated_at: datetime


class ResumeUploadResponse(BaseModel):
    message: str
    profile: ResumeProfileResponse


class ProviderTestRequest(BaseModel):
    provider: str
    model: str
    api_key: str = Field(min_length=1, max_length=500)
    base_url: str | None = None


class ProviderTestResponse(BaseModel):
    ok: bool
    message: str