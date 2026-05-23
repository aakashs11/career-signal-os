from __future__ import annotations

import hashlib
import importlib.util
import shutil
import uuid
from functools import lru_cache
from pathlib import Path
from types import ModuleType
from typing import Any

import yaml
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.resume import ResumeDocument

settings = get_settings()


class ResumeRepository:
    def __init__(self) -> None:
        self.library_root = Path(settings.resume_library_root).expanduser()
        self.data_root = Path(settings.resume_data_root).expanduser()
        self.output_root = Path(settings.resume_output_root).expanduser()
        self.data_root.mkdir(parents=True, exist_ok=True)
        self.output_root.mkdir(parents=True, exist_ok=True)

    def sync_documents(self, db: Session) -> list[ResumeDocument]:
        docs: list[ResumeDocument] = []
        for path in sorted(self.data_root.glob("*.y*ml")):
            file_hash = self._hash_file(path)
            existing = db.scalar(select(ResumeDocument).where(ResumeDocument.canonical_path == str(path)))
            if existing is None:
                existing = ResumeDocument(
                    display_name=path.stem.replace("_", " ").title(),
                    canonical_path=str(path),
                    template_style="professional",
                    latest_pdf_path=None,
                    file_hash=file_hash,
                    is_archived=False,
                )
                db.add(existing)
            else:
                existing.file_hash = file_hash
                existing.display_name = existing.display_name or path.stem.replace("_", " ").title()
            docs.append(existing)
        db.commit()
        for doc in docs:
            db.refresh(doc)
        return docs

    def list_documents(self, db: Session) -> list[ResumeDocument]:
        self.sync_documents(db)
        return list(db.scalars(select(ResumeDocument).order_by(ResumeDocument.updated_at.desc())).all())

    def get_document(self, db: Session, resume_id: uuid.UUID) -> ResumeDocument | None:
        self.sync_documents(db)
        return db.scalar(select(ResumeDocument).where(ResumeDocument.id == resume_id))

    def load_content(self, resume: ResumeDocument) -> dict[str, Any]:
        path = Path(resume.canonical_path)
        with path.open("r", encoding="utf-8") as handle:
            return yaml.safe_load(handle) or {}

    def save_document(
        self,
        db: Session,
        *,
        resume: ResumeDocument,
        content: dict[str, Any],
        display_name: str | None,
        template_style: str | None,
        linked_opportunity_id: uuid.UUID | None,
    ) -> ResumeDocument:
        path = Path(resume.canonical_path)
        with path.open("w", encoding="utf-8") as handle:
            yaml.safe_dump(content, handle, default_flow_style=False, allow_unicode=True, sort_keys=False)
        resume.file_hash = self._hash_file(path)
        if display_name is not None:
            resume.display_name = display_name
        if template_style is not None:
            resume.template_style = template_style
        resume.linked_opportunity_id = linked_opportunity_id
        db.add(resume)
        db.commit()
        db.refresh(resume)
        return resume

    def duplicate_document(
        self,
        db: Session,
        *,
        source_resume: ResumeDocument,
        display_name: str,
        linked_opportunity_id: uuid.UUID | None,
    ) -> ResumeDocument:
        source_path = Path(source_resume.canonical_path)
        target_name = _safe_filename(display_name)
        if not target_name.endswith((".yaml", ".yml")):
            target_name += ".yaml"
        target_path = self.data_root / target_name
        if target_path.exists():
            raise ValueError("A resume file with that name already exists")
        shutil.copy2(source_path, target_path)
        document = ResumeDocument(
            display_name=display_name,
            canonical_path=str(target_path),
            parent_resume_id=source_resume.id,
            linked_opportunity_id=linked_opportunity_id,
            template_style=source_resume.template_style,
            latest_pdf_path=None,
            file_hash=self._hash_file(target_path),
            is_archived=False,
        )
        db.add(document)
        db.commit()
        db.refresh(document)
        return document

    def generate_pdf(self, db: Session, resume: ResumeDocument) -> tuple[ResumeDocument, str, str]:
        content = self.load_content(resume)
        generator = _load_resume_generator(self.library_root)
        template_name = _template_name_from_style(resume.template_style)
        pdf_bytes, tex_source, log = generator.generate_pdf(content, template_name=template_name)
        if pdf_bytes is None:
            return resume, tex_source, log

        output_path = self.output_root / f"{_safe_filename(Path(resume.canonical_path).stem)}_resume.pdf"
        output_path.write_bytes(pdf_bytes)
        resume.latest_pdf_path = str(output_path)
        db.add(resume)
        db.commit()
        db.refresh(resume)
        return resume, tex_source, log

    @staticmethod
    def _hash_file(path: Path) -> str:
        digest = hashlib.sha256()
        digest.update(path.read_bytes())
        return digest.hexdigest()


@lru_cache(maxsize=1)
def _load_resume_generator(library_root: Path) -> ModuleType:
    generator_path = library_root / "resume_generator.py"
    if not generator_path.exists():
        raise FileNotFoundError(f"resume_generator.py not found at {generator_path}")
    spec = importlib.util.spec_from_file_location("jobflow_resume_generator", generator_path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Unable to load resume generator module")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _template_name_from_style(style: str) -> str:
    if style == "classic":
        return "resume_classic.tex.j2"
    if style == "jake_new":
        return "resume_jake_new.tex.j2"
    return "resume.tex.j2"


def _safe_filename(value: str) -> str:
    compact = "_".join(value.strip().split()).lower()
    return "".join(ch for ch in compact if ch.isalnum() or ch in {"_", "-", "."}) or "resume"
