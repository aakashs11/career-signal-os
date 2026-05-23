import uuid
from collections.abc import Callable
from contextlib import suppress
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models.run import PipelineRun, RunStatus
from app.services.opportunity_projection import OpportunityProjectionService
from app.services.stages.stage_1_company_discovery import run_stage_1
from app.services.stages.stage_2_role_discovery import run_stage_2
from app.services.stages.stage_3_enrichment import run_stage_3
from app.services.stages.stage_4_scoring import run_stage_4
from app.services.stages.stage_5_ranking import run_stage_5
from app.services.stages.stage_6_report import run_stage_6

StageFn = Callable[[Session, PipelineRun], Any]
projection_service = OpportunityProjectionService()


class PipelineOrchestrator:
    stages: tuple[tuple[str, float, StageFn], ...] = (
        ("stage_1_company_discovery", 16.0, run_stage_1),
        ("stage_2_role_discovery", 34.0, run_stage_2),
        ("stage_3_enrichment", 52.0, run_stage_3),
        ("stage_4_scoring", 72.0, run_stage_4),
        ("stage_5_ranking", 88.0, run_stage_5),
        ("stage_6_report", 100.0, run_stage_6),
    )

    def execute(self, run_id: uuid.UUID) -> None:
        with SessionLocal() as db:
            run = db.scalar(select(PipelineRun).where(PipelineRun.id == run_id))
            if run is None:
                return

            run.status = RunStatus.running
            run.current_stage = "starting"
            run.progress_percent = 3.0
            run.notes = "Pipeline execution started"
            db.commit()

            try:
                for stage_name, progress, stage_fn in self.stages:
                    run = db.scalar(select(PipelineRun).where(PipelineRun.id == run_id))
                    if run is None:
                        return

                    run.current_stage = stage_name
                    run.notes = f"Running {stage_name}"
                    db.commit()

                    output = stage_fn(db, run)
                    run.progress_percent = progress
                    run.notes = f"{stage_name} complete ({self._output_count(output)})"
                    db.commit()

                run = db.scalar(select(PipelineRun).where(PipelineRun.id == run_id))
                if run is None:
                    return

                run.status = RunStatus.completed
                run.current_stage = "completed"
                run.progress_percent = 100.0
                run.notes = "All 6 stages completed"
                projection_service.sync_run_opportunities(db, run)
                db.commit()
            except Exception as exc:  # noqa: BLE001
                with suppress(Exception):
                    run = db.scalar(select(PipelineRun).where(PipelineRun.id == run_id))
                    if run is not None:
                        run.status = RunStatus.failed
                        run.notes = f"Pipeline failed: {exc}"
                        db.commit()

    @staticmethod
    def _output_count(output: Any) -> str:
        if isinstance(output, int):
            return f"{output} items"
        return "ok"
