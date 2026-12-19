"""Crisis event model."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Optional, TYPE_CHECKING

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base

if TYPE_CHECKING:
    from .change_log import ChangeLog
    from .event import Event
    from .festival import Festival
    from .sponsor import Sponsor
    from .venue import Venue


class Crisis(Base):
    """Reported festival disruption triggering schedule/budget re-optimization."""

    __tablename__ = "crises"
    __table_args__ = (
        CheckConstraint(
            "crisis_type IN ('VenueClosure', 'SpeakerCancellation', 'SponsorWithdrawal', 'BudgetReduction', 'VolunteerShortage', 'Other')",
            name="ck_crisis_type_valid",
        ),
        CheckConstraint(
            "status IN ('Reported', 'Analyzing', 'Resolved', 'Escalated')",
            name="ck_crisis_status_valid",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    festival_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("festivals.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    crisis_type: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    affected_event_id: Mapped[Optional[str]] = mapped_column(
        String(20), ForeignKey("events.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    affected_venue_id: Mapped[Optional[str]] = mapped_column(
        String(20), ForeignKey("venues.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    affected_sponsor_id: Mapped[Optional[str]] = mapped_column(
        String(20), ForeignKey("sponsors.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    budget_impact: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=Decimal("0.00")
    )
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="Reported", index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relationships
    festival: Mapped[Festival] = relationship(back_populates="crises")
    affected_event: Mapped[Optional[Event]] = relationship(back_populates="crises")
    affected_venue: Mapped[Optional[Venue]] = relationship(back_populates="crises")
    affected_sponsor: Mapped[Optional[Sponsor]] = relationship(back_populates="crises")
    change_logs: Mapped[list[ChangeLog]] = relationship(
        back_populates="crisis", passive_deletes=True
    )
