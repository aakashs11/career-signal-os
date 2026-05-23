import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db.session import get_db_session
from app.models.company import Company
from app.models.report import GeneratedReport
from app.models.role import Role
from app.models.run import PipelineRun
from app.schemas.company import CompanyListResponse, CompanyRead
from app.schemas.report import ReportRead
from app.schemas.role import RoleListResponse, RoleRead
from app.schemas.run import RunCreate, RunListResponse, RunRead
from app.services.orchestrator import PipelineOrchestrator

router = APIRouter(prefix="/runs", tags=["runs"])
orchestrator = PipelineOrchestrator()


@router.post("", response_model=RunRead, status_code=status.HTTP_201_CREATED)
def create_run(
    payload: RunCreate,
    background_tasks: BackgroundTasks,
    auto_start: bool = Query(default=True),
    db: Session = Depends(get_db_session),
) -> RunRead:
    run = PipelineRun(
        label=payload.label,
        hard_constraints=payload.hard_constraints.model_dump(),
        rubric_weights=payload.rubric_weights,
    )
    db.add(run)
    db.commit()
    db.refresh(run)

    if auto_start:
        background_tasks.add_task(orchestrator.execute, run.id)

    return RunRead.model_validate(run)


@router.post("/{run_id}/execute", response_model=RunRead)
def execute_run(
    run_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db_session),
) -> RunRead:
    run = db.scalar(select(PipelineRun).where(PipelineRun.id == run_id))
    if run is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Run not found")

    background_tasks.add_task(orchestrator.execute, run.id)
    return RunRead.model_validate(run)


@router.get("", response_model=RunListResponse)
def list_runs(db: Session = Depends(get_db_session)) -> RunListResponse:
    items = db.scalars(select(PipelineRun).order_by(PipelineRun.created_at.desc())).all()
    return RunListResponse(items=[RunRead.model_validate(item) for item in items])


@router.get("/{run_id}", response_model=RunRead)
def get_run(run_id: uuid.UUID, db: Session = Depends(get_db_session)) -> RunRead:
    run = db.scalar(select(PipelineRun).where(PipelineRun.id == run_id))
    if run is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Run not found")
    return RunRead.model_validate(run)


@router.get("/{run_id}/companies", response_model=CompanyListResponse)
def list_run_companies(run_id: uuid.UUID, db: Session = Depends(get_db_session)) -> CompanyListResponse:
    items = db.scalars(select(Company).where(Company.run_id == run_id).order_by(Company.name)).all()
    return CompanyListResponse(items=[CompanyRead.model_validate(item) for item in items])


@router.get("/{run_id}/roles", response_model=RoleListResponse)
def list_run_roles(
    run_id: uuid.UUID,
    limit: int = Query(default=200, ge=1, le=1000),
    db: Session = Depends(get_db_session),
) -> RoleListResponse:
    items = db.scalars(
        select(Role)
        .options(selectinload(Role.signal), selectinload(Role.score))
        .where(Role.run_id == run_id)
        .order_by(Role.created_at.desc())
        .limit(limit)
    ).all()
    return RoleListResponse(items=[RoleRead.model_validate(item) for item in items])


@router.get("/{run_id}/report", response_model=ReportRead)
def get_run_report(run_id: uuid.UUID, db: Session = Depends(get_db_session)) -> ReportRead:
    report = db.scalar(select(GeneratedReport).where(GeneratedReport.run_id == run_id))
    if report is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not ready")
    return ReportRead(markdown_body=report.markdown_body)
