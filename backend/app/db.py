from datetime import UTC, date, datetime
from typing import Any

from sqlalchemy import JSON, BigInteger, String, create_engine, select, text
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from .predictor import Predictor


class Base(DeclarativeBase):
    pass


class ModelRow(Base):
    __tablename__ = "models"
    version: Mapped[str] = mapped_column(String(80), primary_key=True)
    summary: Mapped[dict[str, Any]] = mapped_column(JSON)


class Experiment(Base):
    __tablename__ = "experiments"
    version: Mapped[str] = mapped_column(String(80), primary_key=True)
    summary: Mapped[dict[str, Any]] = mapped_column(JSON)


class Metric(Base):
    __tablename__ = "api_metrics"
    day: Mapped[date] = mapped_column(primary_key=True)
    route: Mapped[str] = mapped_column(String(80), primary_key=True)
    status: Mapped[int] = mapped_column(primary_key=True)
    requests: Mapped[int] = mapped_column(BigInteger)
    total_ms: Mapped[float]


class Drift(Base):
    __tablename__ = "drift_reports"
    id: Mapped[int] = mapped_column(primary_key=True)
    version: Mapped[str] = mapped_column(String(80))
    window: Mapped[str] = mapped_column(String(100))
    statistics: Mapped[dict[str, float]] = mapped_column(JSON)


class Store:
    def __init__(self, url: str):
        self.engine = create_engine(url, pool_pre_ping=True, hide_parameters=True)
        self.insert = (
            pg_insert if self.engine.dialect.name == "postgresql" else sqlite_insert
        )

    def check(self) -> None:
        with self.engine.connect() as conn:
            if conn.scalar(text("SELECT version_num FROM alembic_version")) != "0001":
                raise RuntimeError("Migration required")

    def register(self, predictor: Predictor) -> None:
        self.check()
        with self.engine.begin() as conn:
            for table, summary in [
                (ModelRow, predictor.metadata),
                (Experiment, predictor.metrics),
            ]:
                stmt = self.insert(table).values(
                    version=predictor.model.version, summary=summary
                )
                conn.execute(
                    stmt.on_conflict_do_update(
                        index_elements=["version"], set_={"summary": summary}
                    )
                )

    def record(self, route: str, status: int, ms: float) -> None:
        stmt = self.insert(Metric).values(
            day=datetime.now(UTC).date(),
            route=route,
            status=status,
            requests=1,
            total_ms=ms,
        )
        with self.engine.begin() as conn:
            conn.execute(
                stmt.on_conflict_do_update(
                    index_elements=["day", "route", "status"],
                    set_={
                        "requests": Metric.requests + 1,
                        "total_ms": Metric.total_ms + ms,
                    },
                )
            )

    def latest(self, version: str) -> dict[str, Any]:
        with Session(self.engine) as session:
            row = session.scalar(
                select(Drift)
                .where(Drift.version == version)
                .order_by(Drift.id.desc())
                .limit(1)
            )
            return {
                "version": version,
                "window": row.window if row else None,
                "statistics": row.statistics if row else {},
            }
