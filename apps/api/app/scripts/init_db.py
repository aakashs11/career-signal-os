from sqlalchemy import inspect, text

from app.db.base import Base
from app.db.session import engine
from app.models import (  # noqa: F401
    company,
    company_lead,
    link_analysis,
    opportunity,
    profile,
    report,
    resume,
    role,
    run,
    saved_search,
    score,
    signal,
)


def _ensure_sqlite_opportunity_columns() -> None:
    if not str(engine.url).startswith("sqlite"):
        return

    inspector = inspect(engine)
    if "opportunities" not in inspector.get_table_names():
        return

    existing = {column["name"] for column in inspector.get_columns("opportunities")}
    additions = {
        "resolved_source_url": "ALTER TABLE opportunities ADD COLUMN resolved_source_url VARCHAR(1000)",
        "source_validation_status": (
            "ALTER TABLE opportunities ADD COLUMN source_validation_status "
            "VARCHAR(32) NOT NULL DEFAULT 'pending'"
        ),
        "source_http_status": "ALTER TABLE opportunities ADD COLUMN source_http_status INTEGER",
        "source_checked_at": "ALTER TABLE opportunities ADD COLUMN source_checked_at DATETIME",
        "source_error": "ALTER TABLE opportunities ADD COLUMN source_error VARCHAR(500)",
    }

    with engine.begin() as connection:
        for column_name, ddl in additions.items():
            if column_name not in existing:
                connection.execute(text(ddl))

        connection.execute(
            text(
                """
                UPDATE opportunities
                SET
                  resolved_source_url = COALESCE(resolved_source_url, normalized_url, source_display_url),
                  source_validation_status = CASE
                    WHEN source_kind = 'market_scan' THEN 'synthetic'
                    ELSE COALESCE(source_validation_status, 'pending')
                  END
                """
            )
        )


def _ensure_sqlite_link_analysis_columns() -> None:
    if not str(engine.url).startswith("sqlite"):
        return

    inspector = inspect(engine)
    if "link_analyses" not in inspector.get_table_names():
        return

    existing = {column["name"] for column in inspector.get_columns("link_analyses")}
    additions = {
        "opportunity_id": "ALTER TABLE link_analyses ADD COLUMN opportunity_id CHAR(32)",
    }

    with engine.begin() as connection:
        for column_name, ddl in additions.items():
            if column_name not in existing:
                connection.execute(text(ddl))


def main() -> None:
    Base.metadata.create_all(bind=engine)
    _ensure_sqlite_opportunity_columns()
    _ensure_sqlite_link_analysis_columns()
    print("Database schema initialized.")


if __name__ == "__main__":
    main()
