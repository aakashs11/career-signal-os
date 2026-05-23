from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models.profile import CandidateProfile
from app.schemas.profile import CandidateProfileRead, CandidateProfileUpdate

DEFAULT_CANDIDATE_PROFILE = CandidateProfileRead(
    name="Aakash Singh",
    headline="Applied AI engineer focused on explainable, product-facing LLM systems",
    current_role="AI Engineer IV at Samsara",
    strengths=[
        "RAG systems and retrieval quality",
        "LLM evaluation frameworks",
        "Agent orchestration and simulation",
        "Python product engineering",
        "Enterprise knowledge assistants",
    ],
    priorities=[
        "High-quality decisions over application volume",
        "Bangalore or Mumbai roles",
        "Protected evenings and sustainable workload",
        "Product ownership on user-facing AI systems",
    ],
    dealbreakers=[
        "Regular US/EU night overlap",
        "Client-facing or forward-deployed support",
        "Support-heavy maintenance roles",
        "Compensation below 40 LPA without upside",
    ],
    preferred_locations=["Bangalore", "Mumbai", "Remote in IST"],
    default_resume_id=None,
)


def get_or_create_candidate_profile(db: Session) -> CandidateProfile:
    profile = db.scalar(select(CandidateProfile).order_by(CandidateProfile.created_at.asc()))
    if profile is not None:
        return profile

    profile = CandidateProfile(**DEFAULT_CANDIDATE_PROFILE.model_dump())
    db.add(profile)
    db.commit()
    db.refresh(profile)
    return profile


def update_candidate_profile(db: Session, payload: CandidateProfileUpdate) -> CandidateProfile:
    profile = get_or_create_candidate_profile(db)
    for field, value in payload.model_dump().items():
        setattr(profile, field, value)
    db.add(profile)
    db.commit()
    db.refresh(profile)
    return profile


def build_candidate_profile_prompt(db: Session | None = None) -> str:
    try:
        if db is None:
            with SessionLocal() as session:
                profile = CandidateProfileRead.model_validate(get_or_create_candidate_profile(session))
        else:
            profile = CandidateProfileRead.model_validate(get_or_create_candidate_profile(db))
    except SQLAlchemyError:
        profile = DEFAULT_CANDIDATE_PROFILE.model_copy(deep=True)

    strengths = "\n".join(f"- {item}" for item in profile.strengths)
    priorities = "\n".join(f"- {item}" for item in profile.priorities)
    dealbreakers = "\n".join(f"- {item}" for item in profile.dealbreakers)

    return (
        f"Candidate: {profile.name}\n"
        f"Headline: {profile.headline}\n"
        f"Current role: {profile.current_role}\n"
        "Strengths:\n"
        f"{strengths}\n"
        "Priorities:\n"
        f"{priorities}\n"
        "Dealbreakers:\n"
        f"{dealbreakers}"
    )
