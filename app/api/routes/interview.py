import logging
from collections.abc import Iterator

from fastapi import APIRouter, Depends, Header, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.ai.factory import UnsupportedProviderError, get_provider
from app.db.repositories import JobRepository, ResumeRepository
from app.db.session import get_db
from app.schemas.interview import MockInterviewTurnRequest
from app.services.interview_agent_service import (
    InterviewPrepAgent,
    MockInterviewAgent,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/jobs", tags=["Interview"])

job_repository = JobRepository()
resume_repository = ResumeRepository()
prep_agent = InterviewPrepAgent()
mock_agent = MockInterviewAgent()


def _get_job_and_resume(db: Session, job_id: int):
    job = job_repository.get_by_id(db, job_id)

    if job is None:
        raise HTTPException(status_code=404, detail="Job not found.")

    resume_profile = resume_repository.get_current(db)

    if resume_profile is None:
        raise HTTPException(
            status_code=400,
            detail="Upload a resume before generating interview prep.",
        )

    return job, resume_profile


def _resolve_provider(provider_name: str):
    try:
        return get_provider(provider_name)
    except UnsupportedProviderError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


def _stream_with_fallback(chunks: Iterator[str]) -> Iterator[str]:
    try:
        yield from chunks
    except Exception:
        logger.exception("Interview agent generation failed")
        yield (
            "\n\nUnable to generate a response right now. "
            "Please check your AI settings and try again."
        )


@router.post("/{job_id}/interview-prep/stream")
def stream_interview_prep(
    job_id: int,
    x_ai_provider: str = Header(...),
    x_ai_model: str = Header(...),
    x_ai_api_key: str = Header(...),
    x_ai_base_url: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> StreamingResponse:
    job, resume_profile = _get_job_and_resume(db, job_id)
    provider = _resolve_provider(x_ai_provider)

    skills = [
        skill for skill in resume_profile.skills_csv.split(",") if skill
    ]

    chunks = prep_agent.stream(
        provider=provider,
        api_key=x_ai_api_key,
        model=x_ai_model,
        base_url=x_ai_base_url,
        job_title=job.title,
        company=job.company,
        job_description=job.description,
        resume_summary=resume_profile.summary,
        resume_skills=skills,
    )

    return StreamingResponse(
        _stream_with_fallback(chunks),
        media_type="text/plain; charset=utf-8",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.post("/{job_id}/mock-interview/stream")
def stream_mock_interview_turn(
    job_id: int,
    payload: MockInterviewTurnRequest,
    x_ai_provider: str = Header(...),
    x_ai_model: str = Header(...),
    x_ai_api_key: str = Header(...),
    x_ai_base_url: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> StreamingResponse:
    job, resume_profile = _get_job_and_resume(db, job_id)
    provider = _resolve_provider(x_ai_provider)

    skills = [
        skill for skill in resume_profile.skills_csv.split(",") if skill
    ]
    history = [
        {"role": m.role, "content": m.content} for m in payload.history
    ]

    chunks = mock_agent.stream(
        provider=provider,
        api_key=x_ai_api_key,
        model=x_ai_model,
        base_url=x_ai_base_url,
        job_title=job.title,
        company=job.company,
        job_description=job.description,
        resume_summary=resume_profile.summary,
        resume_skills=skills,
        history=history,
        turn_index=payload.turn_index,
    )

    return StreamingResponse(
        _stream_with_fallback(chunks),
        media_type="text/plain; charset=utf-8",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "X-Interview-Complete": str(
                mock_agent.is_complete(payload.turn_index)
            ).lower(),
        },
    )