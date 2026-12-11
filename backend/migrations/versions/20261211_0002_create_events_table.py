"""Create events table.

Revision ID: 20261211_0002
Revises: 20261210_0001
Create Date: 2026-12-11 07:35:00+00:00

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261211_0002"
down_revision: str | Sequence[str] | None = "20261210_0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create event_category enum, events table, and indexes."""
    event_category_enum = sa.Enum(
        "concert",
        "conference",
        "sports",
        "theatre",
        name="event_category",
    )
    op.create_table(
        "events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("event_code", sa.String(length=50), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("venue", sa.String(length=200), nullable=False),
        sa.Column("category", event_category_enum, nullable=False),
        sa.Column("event_datetime", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ticket_price", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("available_seats", sa.Integer(), nullable=False),
        sa.Column("is_deleted", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("char_length(trim(event_code)) > 0", name="ck_events_code_not_blank"),
        sa.CheckConstraint("char_length(trim(name)) > 0", name="ck_events_name_not_blank"),
        sa.CheckConstraint("char_length(trim(venue)) > 0", name="ck_events_venue_not_blank"),
        sa.CheckConstraint("ticket_price >= 0", name="ck_events_ticket_price_nonnegative"),
        sa.CheckConstraint("available_seats >= 0", name="ck_events_available_seats_nonnegative"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_events_event_code_lower",
        "events",
        [sa.text("lower(event_code)")],
        unique=True,
    )
    op.create_index(op.f("ix_events_category"), "events", ["category"], unique=False)
    op.create_index(op.f("ix_events_event_datetime"), "events", ["event_datetime"], unique=False)
    op.create_index(op.f("ix_events_name"), "events", ["name"], unique=False)
    op.create_index(op.f("ix_events_venue"), "events", ["venue"], unique=False)


def downgrade() -> None:
    """Drop events table and event_category enum."""
    op.drop_index(op.f("ix_events_venue"), table_name="events")
    op.drop_index(op.f("ix_events_name"), table_name="events")
    op.drop_index(op.f("ix_events_event_datetime"), table_name="events")
    op.drop_index(op.f("ix_events_category"), table_name="events")
    op.drop_index("ix_events_event_code_lower", table_name="events")
    op.drop_table("events")
    sa.Enum(name="event_category").drop(op.get_bind(), checkfirst=True)
