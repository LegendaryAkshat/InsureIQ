"""Only model-level and aggregate information belongs in this database."""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None


def upgrade() -> None:
    for table in ("models", "experiments"):
        op.create_table(
            table,
            sa.Column("version", sa.String(80), primary_key=True),
            sa.Column("summary", sa.JSON(), nullable=False),
        )
    op.create_table(
        "api_metrics",
        sa.Column("day", sa.Date(), primary_key=True),
        sa.Column("route", sa.String(80), primary_key=True),
        sa.Column("status", sa.Integer(), primary_key=True),
        sa.Column("requests", sa.BigInteger(), nullable=False),
        sa.Column("total_ms", sa.Double(), nullable=False),
    )
    op.create_table(
        "drift_reports",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("version", sa.String(80), nullable=False),
        sa.Column("window", sa.String(100), nullable=False),
        sa.Column("statistics", sa.JSON(), nullable=False),
    )


def downgrade() -> None:
    for name in ("drift_reports", "api_metrics", "experiments", "models"):
        op.drop_table(name)
