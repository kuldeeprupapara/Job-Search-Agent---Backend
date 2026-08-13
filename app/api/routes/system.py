from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.constants import PROVIDER_MODELS
from app.db.models import Job
from app.db.session import get_db

router = APIRouter(prefix="/api", tags=["System"])


@router.get("/health")
def health_check(
    db: Session = Depends(get_db),
) -> dict[str, str]:
    db.execute(text("SELECT 1"))
    return {"status": "ok"}


@router.get("/stats")
def get_stats(
    db: Session = Depends(get_db),
) -> dict[str, int]:
    return {
        "total": db.query(Job).count(),
        "new": db.query(Job).filter(Job.status == "NEW").count(),
        "applied": db.query(Job).filter(Job.status == "APPLIED").count(),
        "interview": db.query(Job).filter(Job.status == "INTERVIEW").count(),
        "offers": db.query(Job).filter(Job.status == "OFFER").count(),
        "high_match": db.query(Job)
        .filter(Job.match_score >= 70)
        .count(),
    }


@router.get("/ai/providers")
def get_ai_providers() -> dict[str, dict[str, dict[str, list[str]]]]:
    return {
        "providers": {
            provider: {"models": models}
            for provider, models in PROVIDER_MODELS.items()
        }
    }