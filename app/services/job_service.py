from sqlalchemy.orm import Session

from app.db.models import Job, ResumeProfile
from app.db.repositories import JobRepository


class JobService:
    def __init__(self, repository: JobRepository) -> None:
        self.repository = repository

    def calculate_match(
        self,
        *,
        title: str,
        description: str,
        profile: ResumeProfile | None,
    ) -> tuple[int, list[str]]:
        if profile is None:
            return 0, []

        job_text = f"{title} {description}".lower()
        skills = [
            skill.strip()
            for skill in profile.skills_csv.split(",")
            if skill.strip()
        ]

        matched_skills = [
            skill
            for skill in skills
            if skill.lower() in job_text
        ]

        score = min(100, len(matched_skills) * 12)

        if any(
            term in title.lower()
            for term in ("java", "backend", "software engineer", "spring")
        ):
            score = min(100, score + 15)

        if "remote" in job_text:
            score = min(100, score + 5)

        return score, matched_skills

    def save_scraped_jobs(
        self,
        db: Session,
        jobs_data: list[dict],
        resume_profile: ResumeProfile | None,
    ) -> tuple[int, int]:
        urls = {
            item["job_url"]
            for item in jobs_data
            if item.get("job_url")
        }

        existing_urls = self.repository.existing_urls(db, urls)

        jobs_to_save: list[Job] = []
        processed_urls = set(existing_urls)
        skipped = 0

        for item in jobs_data:
            url = item.get("job_url")

            if not url or url in processed_urls:
                skipped += 1
                continue

            processed_urls.add(url)

            score, matched_skills = self.calculate_match(
                title=item["title"],
                description=item.get("description", ""),
                profile=resume_profile,
            )

            jobs_to_save.append(
                Job(
                    **item,
                    match_score=score,
                    matched_skills=",".join(matched_skills),
                )
            )

        if jobs_to_save:
            self.repository.add_many(db, jobs_to_save)

        return len(jobs_to_save), skipped

    def rematch_all_jobs(
        self,
        db: Session,
        profile: ResumeProfile,
    ) -> int:
        jobs = self.repository.list_jobs(db, limit=500)

        for job in jobs:
            score, matched_skills = self.calculate_match(
                title=job.title,
                description=job.description,
                profile=profile,
            )
            job.match_score = score
            job.matched_skills = ",".join(matched_skills)

        db.commit()
        return len(jobs)