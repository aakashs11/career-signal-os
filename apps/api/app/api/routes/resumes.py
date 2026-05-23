import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.db.session import get_db_session
from app.schemas.resume import (
    ResumeDocumentIndexRead,
    ResumeDocumentRead,
    ResumeDocumentUpdate,
    ResumeDuplicateRequest,
    ResumeGenerateResult,
)
from app.services.resumes import ResumeRepository

router = APIRouter(prefix="/resumes", tags=["resumes"])
repository = ResumeRepository()


@router.get("", response_model=list[ResumeDocumentIndexRead])
def list_resumes(db: Session = Depends(get_db_session)) -> list[ResumeDocumentIndexRead]:
    documents = repository.list_documents(db)
    return [ResumeDocumentIndexRead.model_validate(item) for item in documents]


@router.get("/{resume_id}", response_model=ResumeDocumentRead)
def get_resume(resume_id: uuid.UUID, db: Session = Depends(get_db_session)) -> ResumeDocumentRead:
    document = repository.get_document(db, resume_id)
    if document is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found")
    return ResumeDocumentRead(
        **ResumeDocumentIndexRead.model_validate(document).model_dump(),
        content=repository.load_content(document),
    )


@router.put("/{resume_id}", response_model=ResumeDocumentRead)
def update_resume(
    resume_id: uuid.UUID,
    payload: ResumeDocumentUpdate,
    db: Session = Depends(get_db_session),
) -> ResumeDocumentRead:
    document = repository.get_document(db, resume_id)
    if document is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found")
    updated = repository.save_document(
        db,
        resume=document,
        content=payload.content,
        display_name=payload.display_name,
        template_style=payload.template_style,
        linked_opportunity_id=payload.linked_opportunity_id,
    )
    return ResumeDocumentRead(
        **ResumeDocumentIndexRead.model_validate(updated).model_dump(),
        content=repository.load_content(updated),
    )


@router.post("/duplicate", response_model=ResumeDocumentRead, status_code=status.HTTP_201_CREATED)
def duplicate_resume(
    payload: ResumeDuplicateRequest,
    db: Session = Depends(get_db_session),
) -> ResumeDocumentRead:
    source = repository.get_document(db, payload.source_resume_id)
    if source is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Source resume not found")
    try:
        duplicated = repository.duplicate_document(
            db,
            source_resume=source,
            display_name=payload.display_name,
            linked_opportunity_id=payload.linked_opportunity_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return ResumeDocumentRead(
        **ResumeDocumentIndexRead.model_validate(duplicated).model_dump(),
        content=repository.load_content(duplicated),
    )


@router.post("/{resume_id}/generate", response_model=ResumeGenerateResult)
def generate_resume_pdf(
    resume_id: uuid.UUID,
    db: Session = Depends(get_db_session),
) -> ResumeGenerateResult:
    document = repository.get_document(db, resume_id)
    if document is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found")
    generated, tex_source, log = repository.generate_pdf(db, document)
    pdf_url = (
        f"/api/resumes/{generated.id}/pdf" if generated.latest_pdf_path and Path(generated.latest_pdf_path).exists() else None
    )
    return ResumeGenerateResult(
        resume_id=generated.id,
        generated=pdf_url is not None,
        latest_pdf_path=generated.latest_pdf_path,
        pdf_url=pdf_url,
        tex_source=tex_source,
        log_excerpt=log[-4000:],
    )


@router.get("/{resume_id}/pdf")
def get_resume_pdf(resume_id: uuid.UUID, db: Session = Depends(get_db_session)) -> FileResponse:
    document = repository.get_document(db, resume_id)
    if document is None or document.latest_pdf_path is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="PDF not found")
    pdf_path = Path(document.latest_pdf_path)
    if not pdf_path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="PDF not found")
    return FileResponse(pdf_path, media_type="application/pdf", filename=pdf_path.name)
