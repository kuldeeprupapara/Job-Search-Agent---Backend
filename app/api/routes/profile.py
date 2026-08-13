from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.ai.factory import UnsupportedProviderError, get_provider
from app.core.constants import MAX_RESUME_SIZE_BYTES
from app.db.models import ResumeProfile
from app.db.repositories import ResumeRepository
from app.db.session import get_db
from app.schemas.profile import (
    ProviderTestRequest,
    ProviderTestResponse,
    ResumeProfileResponse,
    ResumeUploadResponse,
)
from app.services.resume_service import (
    ResumeAnalyzer,
    ResumeParser,
    ResumeValidationError,
)

router = APIRouter(prefix="/api/profile", tags=["Profile"])

resume_repository = ResumeRepository()
resume_parser = ResumeParser()
resume_analyzer = ResumeAnalyzer()


def to_profile_response(profile: ResumeProfile) -> ResumeProfileResponse:
    return ResumeProfileResponse(
        id=profile.id,
        original_filename=profile.original_filename,
        content_type=profile.content_type,
        file_size_bytes=profile.file_size_bytes,
        summary=profile.summary,
        skills=[
            skill for skill in profile.skills_csv.split(",")
            if skill
        ],
        years_experience=profile.years_experience,
        updated_at=profile.updated_at,
    )


@router.get("/resume", response_model=ResumeProfileResponse | None)
def get_resume_profile(
    db: Session = Depends(get_db),
) -> ResumeProfile | None:
    return resume_repository.get_current(db)


@router.post("/resume", response_model=ResumeUploadResponse)
async def upload_resume(
    resume: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> ResumeUploadResponse:
    content = await resume.read(MAX_RESUME_SIZE_BYTES + 1)

    if len(content) > MAX_RESUME_SIZE_BYTES:
        raise HTTPException(
            status_code=413,
            detail="Resume size must not exceed 5 MB.",
        )

    try:
        text = resume_parser.extract_text(
            filename=resume.filename or "resume",
            content_type=resume.content_type,
            content=content,
        )
        analysis = resume_analyzer.analyze(text)

        profile = ResumeProfile(
            original_filename=resume.filename or "resume",
            content_type=resume.content_type or "",
            file_size_bytes=len(content),
            extracted_text=text,
            summary=analysis["summary"],
            skills_csv=",".join(analysis["skills"]),
            years_experience=analysis["years_experience"],
        )

        saved_profile = resume_repository.replace(db, profile)

        return ResumeUploadResponse(
            message="Resume uploaded and analyzed successfully.",
            profile=to_profile_response(saved_profile),
        )

    except ResumeValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/provider/test", response_model=ProviderTestResponse)
def test_ai_provider(
    request: ProviderTestRequest,
) -> ProviderTestResponse:
    try:
        provider = get_provider(request.provider)
        provider.test_connection(
            api_key=request.api_key,
            model=request.model,
            base_url=request.base_url,
        )

        return ProviderTestResponse(
            ok=True,
            message=f"{request.provider.title()} connection succeeded.",
        )

    except UnsupportedProviderError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    except Exception as exc:
        raise HTTPException(
            status_code=400,
            detail=f"Provider test failed: {exc}",
        ) from exc