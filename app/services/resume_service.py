import io
import re
from pathlib import Path

from docx import Document
from pypdf import PdfReader

from app.core.constants import (
    ALLOWED_RESUME_CONTENT_TYPES,
    ALLOWED_RESUME_EXTENSIONS,
    MAX_RESUME_SIZE_BYTES,
)


class ResumeValidationError(ValueError):
    pass


class ResumeParser:
    def extract_text(
        self,
        *,
        filename: str,
        content_type: str | None,
        content: bytes,
    ) -> str:
        extension = Path(filename).suffix.lower()

        if extension not in ALLOWED_RESUME_EXTENSIONS:
            raise ResumeValidationError(
                "Only PDF and DOCX resume files are supported."
            )

        if content_type and content_type not in ALLOWED_RESUME_CONTENT_TYPES:
            raise ResumeValidationError(
                "The uploaded file type is not a supported PDF or DOCX document."
            )

        if not content:
            raise ResumeValidationError("The uploaded resume is empty.")

        if len(content) > MAX_RESUME_SIZE_BYTES:
            raise ResumeValidationError(
                "Resume size must not exceed 5 MB."
            )

        try:
            if extension == ".pdf":
                reader = PdfReader(io.BytesIO(content))

                if reader.is_encrypted:
                    raise ResumeValidationError(
                        "Password-protected PDFs are not supported."
                    )

                text = " ".join(
                    page.extract_text() or ""
                    for page in reader.pages
                )

            else:
                document = Document(io.BytesIO(content))
                text = " ".join(
                    paragraph.text
                    for paragraph in document.paragraphs
                )

        except ResumeValidationError:
            raise
        except Exception as exc:
            raise ResumeValidationError(
                "The resume could not be read. Upload a valid PDF or DOCX file."
            ) from exc

        normalized_text = re.sub(r"\s+", " ", text).strip()

        if len(normalized_text) < 50:
            raise ResumeValidationError(
                "No readable text was found. "
                "Scanned/image-only PDFs are not supported yet."
            )

        return normalized_text[:50_000]


class ResumeAnalyzer:
    skill_catalog = (
        "java",
        "spring boot",
        "spring security",
        "microservices",
        "rest api",
        "kafka",
        "redis",
        "postgresql",
        "oracle sql",
        "docker",
        "kubernetes",
        "aws",
        "angular",
        "react",
        "python",
        "fastapi",
        "sql",
        "hibernate",
        "jpa",
    )

    def analyze(self, resume_text: str) -> dict:
        normalized = resume_text.lower()

        skills = [
            skill
            for skill in self.skill_catalog
            if skill in normalized
        ]

        experience_match = re.search(
            r"(\d{1,2})\+?\s*(?:years?|yrs?)",
            normalized,
        )

        years_experience = (
            int(experience_match.group(1))
            if experience_match
            else None
        )

        return {
            "summary": resume_text[:1_500],
            "skills": skills,
            "years_experience": years_experience,
        }