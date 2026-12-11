"""Create bookings table.

Revision ID: 20261211_0003
Revises: 20261211_0002
Create Date: 2026-12-11 08:25:00+00:00

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261211_0003"
down_revision: str | Sequence[str] | None = "20261211_0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create booking_status enum, bookings table, foreign keys, and indexes."""
    booking_status_enum = sa.Enum("CONFIRMED", "CANCELLED", name="booking_status")
    op.create_table(
        "bookings",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("event_id", sa.Uuid(), nullable=False),
        sa.Column("tickets", sa.Integer(), nullable=False),
        sa.Column("ticket_price_at_booking", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("total_price", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column(
            "status",
            booking_status_enum,
            server_default="CONFIRMED",
            nullable=False,
        ),
        sa.Column(
            "booked_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("cancelled_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("tickets >= 1", name="ck_bookings_tickets_positive"),
        sa.CheckConstraint(
            "ticket_price_at_booking >= 0",
            name="ck_bookings_unit_price_nonnegative",
        ),
        sa.CheckConstraint("total_price >= 0", name="ck_bookings_total_price_nonnegative"),
        sa.ForeignKeyConstraint(["event_id"], ["events.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_bookings_booked_at"), "bookings", ["booked_at"], unique=False)
    op.create_index(op.f("ix_bookings_event_id"), "bookings", ["event_id"], unique=False)
    op.create_index("ix_bookings_user_booked_at", "bookings", ["user_id", "booked_at"], unique=False)
    op.create_index(op.f("ix_bookings_user_id"), "bookings", ["user_id"], unique=False)


def downgrade() -> None:
    """Drop bookings table and booking_status enum."""
    op.drop_index(op.f("ix_bookings_user_id"), table_name="bookings")
    op.drop_index("ix_bookings_user_booked_at", table_name="bookings")
    op.drop_index(op.f("ix_bookings_event_id"), table_name="bookings")
    op.drop_index(op.f("ix_bookings_booked_at"), table_name="bookings")
    op.drop_table("bookings")
    sa.Enum(name="booking_status").drop(op.get_bind(), checkfirst=True)
