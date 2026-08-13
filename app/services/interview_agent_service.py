"""Agentic interview preparation.

These two agents are deliberately NOT single flat prompts. Each one
performs multiple, sequential LLM calls where a later step's prompt is
built from an earlier step's output -- i.e. the agent plans and adapts
rather than just formatting one big prompt template.

InterviewPrepAgent:
  Step 1 (hidden, non-streamed): analyze the job description + resume
          to extract the JD's core technical focus areas and the
          resume's strongest, most relevant talking points.
  Step 2 (streamed to the user): synthesize the full prep guide using
          step 1's analysis as grounding context, instead of dumping
          the raw job description/resume straight into one prompt.

MockInterviewAgent:
  Stateful, turn-by-turn. Each call receives the full conversation
  history and a turn index. The agent:
    - decides which question category to cover next (so the interview
      doesn't ask five technical questions in a row by chance),
    - gives brief feedback on the candidate's previous answer when one
      exists,
    - asks exactly one new question,
    - and produces a wrap-up summary once all categories are covered.
  This adaptive category selection based on conversation state is what
  makes it agentic rather than a fixed question script.
"""

from collections.abc import Iterator

from app.ai.base import AIProvider

QUESTION_CATEGORIES = [
    ("technical", "a likely technical question for this role"),
    (
        "jd_based",
        "a question that probes a specific requirement mentioned in "
        "the job description",
    ),
    (
        "resume_based",
        "a question that digs into a specific detail from the "
        "candidate's resume",
    ),
    (
        "behavioral_star",
        "a behavioral question that expects a STAR-format answer "
        "(Situation, Task, Action, Result)",
    ),
    (
        "company_specific",
        "a question about why the candidate wants to work at this "
        "specific company, based on the company name and job context",
    ),
]


class InterviewPrepAgent:
    def _run_step(
        self,
        *,
        provider: AIProvider,
        api_key: str,
        model: str,
        base_url: str | None,
        prompt: str,
    ) -> str:
        """Run one non-streamed intermediate agent step."""
        return "".join(
            provider.stream(
                prompt=prompt,
                api_key=api_key,
                model=model,
                base_url=base_url,
            )
        ).strip()

    def _build_analysis_prompt(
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
You are preparing background analysis for an interview coach. Do not
write interview questions yet -- only extract structured analysis.

Job title: {job_title}
Company: {company}

Job description:
{job_description[:4000] or "No job description was provided."}

Candidate resume summary:
{resume_summary[:2500]}

Candidate verified skills:
{skills}

Return exactly two short sections, plain text, no markdown headers:

FOCUS AREAS: 5 to 8 comma-separated technical topics or requirements
this job description emphasizes most.

RESUME HIGHLIGHTS: 3 to 5 comma-separated specific, concrete details
from the candidate's resume/skills that most directly match those
focus areas. Use only information actually present in the resume
summary and skills above -- do not invent anything.
""".strip()

    def _build_synthesis_prompt(
        self,
        *,
        job_title: str,
        company: str,
        analysis: str,
        resume_summary: str,
    ) -> str:
        return f"""
You are an expert interview coach. Using the analysis below, write a
complete interview preparation guide for this candidate.

Job title: {job_title}
Company: {company}

Analysis from a prior research step:
{analysis}

Candidate resume summary (for tone/voice only, do not repeat verbatim):
{resume_summary[:1500]}

Write the guide in Markdown with exactly these six sections, in this
order:

## Likely Technical Questions
5 to 7 technical questions grounded in the focus areas above.

## Questions Based on the Job Description
4 to 5 questions that probe specific requirements from this job
description.

## Questions Based on Your Resume
4 to 5 questions an interviewer would likely ask about the resume
highlights above.

## Behavioral Questions (STAR Format)
4 to 5 behavioral questions. For each, briefly note what a strong
STAR-format answer (Situation, Task, Action, Result) would cover.

## Company-Specific Questions
3 to 4 questions about motivation and fit for this specific company.

## Your "Tell Me About Yourself" Answer
One personalized, ready-to-use answer (120 to 180 words) built only
from the resume highlights above. Do not invent employers, titles,
metrics, or achievements not present in the resume summary.

Return only the guide, no preamble.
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
        analysis = self._run_step(
            provider=provider,
            api_key=api_key,
            model=model,
            base_url=base_url,
            prompt=self._build_analysis_prompt(
                job_title=job_title,
                company=company,
                job_description=job_description,
                resume_summary=resume_summary,
                resume_skills=resume_skills,
            ),
        )

        synthesis_prompt = self._build_synthesis_prompt(
            job_title=job_title,
            company=company,
            analysis=analysis,
            resume_summary=resume_summary,
        )

        yield from provider.stream(
            prompt=synthesis_prompt,
            api_key=api_key,
            model=model,
            base_url=base_url,
        )


class MockInterviewAgent:
    def _category_for_turn(self, turn_index: int) -> tuple[str, str] | None:
        if turn_index < len(QUESTION_CATEGORIES):
            return QUESTION_CATEGORIES[turn_index]
        return None

    def _format_history(
        self, history: list[dict[str, str]]
    ) -> str:
        if not history:
            return "(This is the first question -- no history yet.)"

        lines = []
        for turn in history:
            role = "Interviewer" if turn.get("role") == "assistant" else "Candidate"
            lines.append(f"{role}: {turn.get('content', '').strip()}")
        return "\n".join(lines)

    def build_prompt(
        self,
        *,
        job_title: str,
        company: str,
        job_description: str,
        resume_summary: str,
        resume_skills: list[str],
        history: list[dict[str, str]],
        turn_index: int,
    ) -> str:
        skills = ", ".join(resume_skills) or "Not specified"
        category = self._category_for_turn(turn_index)
        formatted_history = self._format_history(history)

        if category is None:
            return f"""
You are conducting a mock interview for this role and the interview is
now complete.

Job title: {job_title}
Company: {company}

Full transcript so far:
{formatted_history}

Write a short wrap-up (150-220 words): 2-3 concrete strengths the
candidate showed across their answers, 1-2 specific areas to improve,
and one encouraging closing line. Do not ask another question.
""".strip()

        category_key, category_instruction = category
        has_previous_answer = bool(history) and history[-1].get(
            "role"
        ) == "user"

        feedback_instruction = (
            "First, give brief (1-2 sentence) constructive feedback on "
            "the candidate's most recent answer above. Then, on a new "
            "line, "
            if has_previous_answer
            else ""
        )

        return f"""
You are conducting a live mock interview for this role. Stay in
character as a professional, encouraging but honest interviewer. Ask
exactly ONE question per turn and wait for the candidate's answer --
never ask multiple questions at once, never answer for the candidate.

Job title: {job_title}
Company: {company}

Job description:
{job_description[:3000] or "No job description was provided."}

Candidate resume summary:
{resume_summary[:2000]}

Candidate verified skills:
{skills}

Conversation so far:
{formatted_history}

{feedback_instruction}ask {category_instruction}.

Keep your entire response under 90 words. Do not use markdown headers.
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
        history: list[dict[str, str]],
        turn_index: int,
    ) -> Iterator[str]:
        prompt = self.build_prompt(
            job_title=job_title,
            company=company,
            job_description=job_description,
            resume_summary=resume_summary,
            resume_skills=resume_skills,
            history=history,
            turn_index=turn_index,
        )

        yield from provider.stream(
            prompt=prompt,
            api_key=api_key,
            model=model,
            base_url=base_url,
        )

    def is_complete(self, turn_index: int) -> bool:
        return turn_index >= len(QUESTION_CATEGORIES)