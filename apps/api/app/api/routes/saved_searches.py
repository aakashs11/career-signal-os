import uuid
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db_session
from app.models.saved_search import SavedSearch
from app.schemas.opportunity import OpportunityLiveSearchResult
from app.schemas.saved_search import (
    SavedSearchCreate,
    SavedSearchListResponse,
    SavedSearchPatch,
    SavedSearchRead,
    SavedSearchRunResult,
)
from app.services.live_search import LiveSearchQuery, run_live_search

router = APIRouter(prefix="/saved-searches", tags=["saved-searches"])
DbSession = Annotated[Session, Depends(get_db_session)]


def _get_saved_search(db: Session, saved_search_id: uuid.UUID) -> SavedSearch:
    saved_search = db.get(SavedSearch, saved_search_id)
    if saved_search is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Saved search not found.")
    return saved_search


@router.get("", response_model=SavedSearchListResponse)
def list_saved_searches(
    db: DbSession,
    include_inactive: bool = Query(default=False),
) -> SavedSearchListResponse:
    statement = select(SavedSearch)
    if not include_inactive:
        statement = statement.where(SavedSearch.active.is_(True))
    statement = statement.order_by(SavedSearch.updated_at.desc(), SavedSearch.label.asc())
    items = db.scalars(statement).all()
    return SavedSearchListResponse(items=[SavedSearchRead.model_validate(item) for item in items])


@router.post("", response_model=SavedSearchRead, status_code=status.HTTP_201_CREATED)
def create_saved_search(
    payload: SavedSearchCreate,
    db: DbSession,
) -> SavedSearchRead:
    saved_search = SavedSearch(
        label=payload.label.strip(),
        query=payload.query.strip(),
        location=(payload.location or "").strip() or None,
        country=(payload.country or "").strip() or None,
        remote=payload.remote,
        max_results=payload.max_results,
        source_preference=(payload.source_preference or "").strip() or None,
    )
    db.add(saved_search)
    db.commit()
    db.refresh(saved_search)
    return SavedSearchRead.model_validate(saved_search)


@router.patch("/{saved_search_id}", response_model=SavedSearchRead)
def update_saved_search(
    saved_search_id: uuid.UUID,
    payload: SavedSearchPatch,
    db: DbSession,
) -> SavedSearchRead:
    saved_search = _get_saved_search(db, saved_search_id)
    update_data = payload.model_dump(exclude_unset=True)
    for field in ("label", "query", "location", "country", "source_preference"):
        if field in update_data and update_data[field] is not None:
            update_data[field] = str(update_data[field]).strip() or None

    for key, value in update_data.items():
        setattr(saved_search, key, value)

    if not saved_search.label:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Label is required.")
    if not saved_search.query:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Query is required.")

    db.commit()
    db.refresh(saved_search)
    return SavedSearchRead.model_validate(saved_search)


@router.post("/{saved_search_id}/run", response_model=SavedSearchRunResult)
def run_saved_search(
    saved_search_id: uuid.UUID,
    db: DbSession,
) -> SavedSearchRunResult:
    saved_search = _get_saved_search(db, saved_search_id)
    if not saved_search.active:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Saved search is inactive.")

    result = run_live_search(
        LiveSearchQuery(
            query=saved_search.query,
            location=saved_search.location,
            country=saved_search.country,
            remote=saved_search.remote,
            max_results=saved_search.max_results,
        )
    )
    parsed_result = OpportunityLiveSearchResult.model_validate(result)

    saved_search.last_run_at = datetime.now(UTC)
    saved_search.last_result_count = len(parsed_result.job_results)
    saved_search.last_run_status = (
        "ok" if all(item.status == "ok" for item in parsed_result.source_status) else "partial"
    )
    saved_search.run_count += 1
    db.commit()
    db.refresh(saved_search)

    return SavedSearchRunResult(
        saved_search=SavedSearchRead.model_validate(saved_search),
        result=parsed_result,
    )
