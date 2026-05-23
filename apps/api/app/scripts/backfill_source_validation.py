from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import select

from app.db.session import SessionLocal
from app.models.opportunity import (
    ApplicationStatus,
    Opportunity,
    OpportunitySourceKind,
    OpportunityWorkflowStatus,
    SourceValidationStatus,
)
from app.services.link_analysis.source_validation import validate_public_job_url


def main() -> None:
    with SessionLocal() as db:
        opportunities = db.scalars(
            select(Opportunity).where(
                Opportunity.source_kind == OpportunitySourceKind.manual_link,
                Opportunity.source_validation_status == SourceValidationStatus.pending,
            )
        ).all()

        updated = 0
        for opportunity in opportunities:
            validation = validate_public_job_url(opportunity.source_display_url)
            opportunity.resolved_source_url = validation.resolved_url
            opportunity.source_display_url = validation.resolved_url
            opportunity.source_vendor = validation.source_vendor or opportunity.source_vendor
            opportunity.source_validation_status = validation.source_validation_status
            opportunity.source_http_status = validation.source_http_status
            opportunity.source_checked_at = datetime.now(UTC)
            opportunity.source_error = validation.source_error
            if validation.source_validation_status == SourceValidationStatus.broken:
                opportunity.workflow_status = OpportunityWorkflowStatus.archived
                if opportunity.application_record is not None:
                    opportunity.application_record.status = ApplicationStatus.archived
            db.add(opportunity)
            updated += 1

        db.commit()
        print(f"Revalidated {updated} manual-link opportunities.")


if __name__ == "__main__":
    main()
