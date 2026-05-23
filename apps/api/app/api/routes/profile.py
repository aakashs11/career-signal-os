from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db_session
from app.schemas.profile import CandidateProfileRead, CandidateProfileUpdate
from app.services.candidate_profile import (
    get_or_create_candidate_profile,
    update_candidate_profile,
)

router = APIRouter(prefix="/profile", tags=["profile"])


@router.get("", response_model=CandidateProfileRead)
def get_profile(db: Session = Depends(get_db_session)) -> CandidateProfileRead:
    return CandidateProfileRead.model_validate(get_or_create_candidate_profile(db))


@router.put("", response_model=CandidateProfileRead)
def put_profile(
    payload: CandidateProfileUpdate,
    db: Session = Depends(get_db_session),
) -> CandidateProfileRead:
    return CandidateProfileRead.model_validate(update_candidate_profile(db, payload))
