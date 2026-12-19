"""Festival master model."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, Date, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, TimestampMixin

if TYPE_CHECKING:
    from .budget import BudgetCategory
    from .change_log import ChangeLog
    from .crisis import Crisis
    from .event import Event
    from .financial_transaction import FinancialTransaction
    from .schedule import ScheduleVersion
    from .sponsor import Sponsor
    from .venue import Venue
    from .volunteer import Volunteer


class Festival(TimestampMixin, Base):
    """Top-level festival configuration and metadata."""

    __tablename__ = "festivals"
    __table_args__ = (
        CheckConstraint("total_attendees >= 0", name="ck_festival_total_attendees_non_neg"),
        CheckConstraint("initial_budget >= 0", name="ck_festival_initial_budget_non_neg"),
        CheckConstraint("end_date >= start_date", name="ck_festival_valid_dates"),
    )

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    edition: Mapped[str] = mapped_column(String(100), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    total_attendees: Mapped[int] = mapped_column(Integer, nullable=False)
    initial_budget: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(10), nullable=False, default="INR")

    # Relationships (no delete-orphan to protect historical records)
    events: Mapped[list[Event]] = relationship(back_populates="festival", passive_deletes=True)
    venues: Mapped[list[Venue]] = relationship(back_populates="festival", passive_deletes=True)
    volunteers: Mapped[list[Volunteer]] = relationship(back_populates="festival", passive_deletes=True)
    sponsors: Mapped[list[Sponsor]] = relationship(back_populates="festival", passive_deletes=True)
    budget_categories: Mapped[list[BudgetCategory]] = relationship(
        back_populates="festival", passive_deletes=True
    )
    financial_transactions: Mapped[list[FinancialTransaction]] = relationship(
        back_populates="festival", passive_deletes=True
    )
    schedule_versions: Mapped[list[ScheduleVersion]] = relationship(
        back_populates="festival", passive_deletes=True
    )
    crises: Mapped[list[Crisis]] = relationship(back_populates="festival", passive_deletes=True)
    change_logs: Mapped[list[ChangeLog]] = relationship(
        back_populates="festival", passive_deletes=True
    )
