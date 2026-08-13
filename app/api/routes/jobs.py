import logging
from collections.abc import Iterator

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.ai.factory import UnsupportedProviderError, get_provider
from app.db.models import Job
from app.db.repositories import JobRepository, ResumeRepository
from app.db.session import SessionLocal, get_db
from app.schemas.jobs import (
    JobResponse,
    JobScrapeResponse,
    JobStatus,
    JobStatusUpdate,
)
from app.services.cover_letter_service import CoverLetterService
from app.services.job_service import JobService
from app.services.scraper_service import JobScraperService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/jobs", tags=["Jobs"])

job_repository = JobRepository()
resume_repository = ResumeRepository()
job_service = JobService(job_repository)
scraper_service = JobScraperService()
cover_letter_service = CoverLetterService()


def to_job_response(job: Job) -> JobResponse:
    return JobResponse(
        id=job.id,
        title=job.title,
        company=job.company,
        location=job.location,
        job_url=job.job_url,
        description=job.description,
        job_type=job.job_type,
        is_remote=job.is_remote,
        site=job.site,
        match_score=job.match_score,
        matched_skills=[
            skill
            for skill in job.matched_skills.split(",")
            if skill
        ],
        status=JobStatus(job.status),
        date_posted=job.date_posted,
        cover_letter=job.cover_letter,
        created_at=job.created_at,
    )


@router.get("", response_model=list[JobResponse])
def list_jobs(
    min_score: int = Query(0, ge=0, le=100),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
) -> list[JobResponse]:
    jobs = job_repository.list_jobs(
        db,
        min_score=min_score,
        limit=limit,
        offset=offset,
    )
    return [to_job_response(job) for job in jobs]


@router.post("/scrape", response_model=JobScrapeResponse)
def scrape_jobs(
    search_term: str = Query(
        "Java Backend Developer",
        min_length=2,
        max_length=120,
    ),
    location: str = Query("India", min_length=2, max_length=120),
    results: int = Query(30, ge=1, le=100),
    hours_old: int | None = Query(72, ge=1, le=720),
    is_remote: bool | None = Query(None),
    db: Session = Depends(get_db),
) -> JobScrapeResponse:
    try:
        jobs_data = scraper_service.fetch(
            search_term=search_term,
            location=location,
            results_wanted=results,
            hours_old=hours_old,
            is_remote=is_remote,
        )

        resume_profile = resume_repository.get_current(db)

        saved, skipped = job_service.save_scraped_jobs(
            db,
            jobs_data,
            resume_profile,
        )

        return JobScrapeResponse(
            fetched=len(jobs_data),
            saved=saved,
            skipped_duplicates=skipped,
        )

    except Exception as exc:
        logger.exception("Job scraping failed")
        raise HTTPException(
            status_code=502,
            detail="Job scraping failed. Try again later.",
        ) from exc


@router.put("/{job_id}/status", response_model=JobResponse)
def update_job_status(
    job_id: int,
    payload: JobStatusUpdate,
    db: Session = Depends(get_db),
) -> JobResponse:
    job = job_repository.get_by_id(db, job_id)

    if job is None:
        raise HTTPException(status_code=404, detail="Job not found.")

    updated_job = job_repository.update_status(
        db,
        job,
        payload.status.value,
    )
    return to_job_response(updated_job)


@router.post("/{job_id}/cover-letter/stream")
def stream_cover_letter(
    job_id: int,
    x_ai_provider: str = Header(...),
    x_ai_model: str = Header(...),
    x_ai_api_key: str = Header(...),
    x_ai_base_url: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> StreamingResponse:
    job = job_repository.get_by_id(db, job_id)

    if job is None:
        raise HTTPException(status_code=404, detail="Job not found.")

    resume_profile = resume_repository.get_current(db)

    if resume_profile is None:
        raise HTTPException(
            status_code=400,
            detail="Upload a resume before generating a cover letter.",
        )

    try:
        provider = get_provider(x_ai_provider)
    except UnsupportedProviderError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    title = job.title
    company = job.company
    description = job.description

    def generate_and_save() -> Iterator[str]:
        chunks: list[str] = []
        completed = False

        try:
            for chunk in cover_letter_service.stream(
                provider=provider,
                api_key=x_ai_api_key,
                model=x_ai_model,
                base_url=x_ai_base_url,
                job_title=title,
                company=company,
                job_description=description,
                resume_summary=resume_profile.summary,
                resume_skills=[
                    skill
                    for skill in resume_profile.skills_csv.split(",")
                    if skill
                ],
            ):
                chunks.append(chunk)
                yield chunk

            completed = True

        except Exception:
            logger.exception(
                "Cover-letter generation failed for job_id=%s",
                job_id,
            )
            yield "\n\nUnable to generate a cover letter. Please check your AI settings and try again."

        finally:
            final_letter = "".join(chunks).strip()

            if completed and final_letter:
                save_db = SessionLocal()
                try:
                    saved_job = job_repository.get_by_id(
                        save_db,
                        job_id,
                    )
                    if saved_job is not None:
                        job_repository.save_cover_letter(
                            save_db,
                            saved_job,
                            final_letter,
                        )
                except Exception:
                    save_db.rollback()
                    logger.exception(
                        "Could not save cover letter for job_id=%s",
                        job_id,
                    )
                finally:
                    save_db.close()

    return StreamingResponse(
        generate_and_save(),
        media_type="text/plain; charset=utf-8",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/rematch")
def rematch_jobs(
    db: Session = Depends(get_db),
) -> dict[str, int]:
    profile = resume_repository.get_current(db)

    if profile is None:
        raise HTTPException(
            status_code=400,
            detail="Upload a resume before recalculating job matches.",
        )

    updated_count = job_service.rematch_all_jobs(db, profile)
    return {"updated_jobs": updated_count}