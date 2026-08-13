from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.db.models import Job, ResumeProfile


class JobRepository:
    def list_jobs(
        self,
        db: Session,
        *,
        min_score: int = 0,
        limit: int = 100,
        offset: int = 0,
    ) -> list[Job]:
        statement = (
            select(Job)
            .where(Job.match_score >= min_score)
            .order_by(desc(Job.match_score), desc(Job.created_at))
            .offset(offset)
            .limit(limit)
        )
        return list(db.scalars(statement).all())

    def get_by_id(self, db: Session, job_id: int) -> Job | None:
        return db.get(Job, job_id)

    def existing_urls(self, db: Session, urls: set[str]) -> set[str]:
        if not urls:
            return set()

        statement = select(Job.job_url).where(Job.job_url.in_(urls))
        return set(db.scalars(statement).all())

    def add_many(self, db: Session, jobs: list[Job]) -> None:
        db.add_all(jobs)
        db.commit()

    def update_status(self, db: Session, job: Job, status: str) -> Job:
        job.status = status
        db.commit()
        db.refresh(job)
        return job

    def save_cover_letter(
        self,
        db: Session,
        job: Job,
        cover_letter: str,
    ) -> Job:
        job.cover_letter = cover_letter
        db.commit()
        db.refresh(job)
        return job


class ResumeRepository:
    def get_current(self, db: Session) -> ResumeProfile | None:
        statement = (
            select(ResumeProfile)
            .order_by(desc(ResumeProfile.updated_at))
            .limit(1)
        )
        return db.scalar(statement)

    def replace(self, db: Session, profile: ResumeProfile) -> ResumeProfile:
        current_profiles = list(db.scalars(select(ResumeProfile)).all())

        for current in current_profiles:
            db.delete(current)

        db.add(profile)
        db.commit()
        db.refresh(profile)
        return profile