from collections.abc import Iterator

from app.ai.base import AIProvider


class CoverLetterService:
    def build_prompt(
        self,
        *,
        job_title: str,
        company: str,
        job_description: str,
        resume_summary: str,
        resume_skills: list[str],
    ) -> str:
        skills = ", ".join(resume_skills) or "Not specified"

        return f"""
Write a tailored, professional cover letter for this application.

Job title: {job_title}
Company: {company}

Job description:
{job_description[:4000] or "No job description was provided."}

Candidate resume summary:
{resume_summary[:2500]}

Candidate verified skills:
{skills}

Requirements:
- Write 220 to 300 words.
- Use exactly four short paragraphs.
- Start with "Dear Hiring Manager,".
- Explain why the candidate fits this specific role.
- Use only information in the supplied resume summary and verified skills.
- Do not invent employers, degrees, achievements, metrics, or certifications.
- Do not use placeholders such as [Name] or [Company].
- Return only the cover-letter text.
""".strip()

    def stream(
        self,
        *,
        provider: AIProvider,
        api_key: str,
        model: str,
        base_url: str | None,
        job_title: str,
        company: str,
        job_description: str,
        resume_summary: str,
        resume_skills: list[str],
    ) -> Iterator[str]:
        prompt = self.build_prompt(
            job_title=job_title,
            company=company,
            job_description=job_description,
            resume_summary=resume_summary,
            resume_skills=resume_skills,
        )

        yield from provider.stream(
            prompt=prompt,
            api_key=api_key,
            model=model,
            base_url=base_url,
        )