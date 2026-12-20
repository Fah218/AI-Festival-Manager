"""Event master model (separated from per-version scheduling data)."""

from __future__ import annotations

from decimal import Decimal
from typing import Optional, TYPE_CHECKING

from sqlalchemy import JSON, CheckConstraint, ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, TimestampMixin

if TYPE_CHECKING:
    from .change_log import ChangeLog
    from .crisis import Crisis
    from .festival import Festival
    from .financial_transaction import FinancialTransaction
    from .schedule import ScheduleEntry


class Event(TimestampMixin, Base):
    """Master definition of a festival event (preserves E01-E30 IDs)."""

    __tablename__ = "events"
    __table_args__ = (
        CheckConstraint("expected_attendees >= 0", name="ck_event_attendees_non_neg"),
        CheckConstraint("original_budget >= 0", name="ck_event_budget_non_neg"),
        CheckConstraint("target_volunteers >= 0", name="ck_event_target_vols_non_neg"),
        CheckConstraint("setup_minutes >= 0", name="ck_event_setup_non_neg"),
        CheckConstraint("cleanup_minutes >= 0", name="ck_event_cleanup_non_neg"),
        CheckConstraint(
            "duration_minutes IS NULL OR duration_minutes > 0",
            name="ck_event_duration_pos",
        ),
        CheckConstraint(
            "min_volunteers IS NULL OR min_volunteers >= 0",
            name="ck_event_min_vols_non_neg",
        ),
        CheckConstraint(
            "priority IS NULL OR (priority >= 1 AND priority <= 5)",
            name="ck_event_priority_range",
        ),
    )

    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    festival_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("festivals.id", ondelete="RESTRICT"), nullable=False, index=True
    )

    # Original master fields from seed data
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    category: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    speaker: Mapped[str] = mapped_column(String(200), nullable=False)
    expected_attendees: Mapped[int] = mapped_column(Integer, nullable=False)
    original_budget: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    target_volunteers: Mapped[int] = mapped_column(Integer, nullable=False)

    # Assumed / scheduler-enrichment fields (nullable until confirmed)
    duration_minutes: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    setup_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    cleanup_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    priority: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    min_volunteers: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    required_facilities: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)

    # Relationships
    festival: Mapped[Festival] = relationship(back_populates="events")
    schedule_entries: Mapped[list[ScheduleEntry]] = relationship(
        back_populates="event", passive_deletes=True
    )
    financial_transactions: Mapped[list[FinancialTransaction]] = relationship(
        back_populates="event", passive_deletes=True
    )
    crises: Mapped[list[Crisis]] = relationship(
        back_populates="affected_event", passive_deletes=True
    )
    change_logs: Mapped[list[ChangeLog]] = relationship(
        back_populates="event", passive_deletes=True
    )
