from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db_session
from app.schemas.opportunity import LibrarySummaryRead
from app.services.opportunity_projection import OpportunityProjectionService

router = APIRouter(prefix="/library", tags=["library"])
service = OpportunityProjectionService()


@router.get("/summary", response_model=LibrarySummaryRead)
def get_library_summary(db: Session = Depends(get_db_session)) -> LibrarySummaryRead:
    return LibrarySummaryRead(**service.get_library_summary(db))
