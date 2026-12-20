"""Venue master model."""

from __future__ import annotations

from decimal import Decimal
from typing import Optional, TYPE_CHECKING

from sqlalchemy import JSON, CheckConstraint, ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, TimestampMixin

if TYPE_CHECKING:
    from .crisis import Crisis
    from .festival import Festival
    from .schedule import ScheduleEntry


class Venue(TimestampMixin, Base):
    """Festival venue (preserves V1-V10 IDs)."""

    __tablename__ = "venues"
    __table_args__ = (
        CheckConstraint("capacity > 0", name="ck_venue_capacity_pos"),
        CheckConstraint(
            "operating_cost IS NULL OR operating_cost >= 0",
            name="ck_venue_operating_cost_non_neg",
        ),
        CheckConstraint(
            "venue_type IN ('Indoor', 'Outdoor')",
            name="ck_venue_type_valid",
        ),
        CheckConstraint(
            "status IN ('Open', 'Closed', 'Maintenance')",
            name="ck_venue_status_valid",
        ),
    )

    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    festival_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("festivals.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    venue_type: Mapped[str] = mapped_column(String(20), nullable=False)
    capacity: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="Open")
    floor: Mapped[str] = mapped_column(String(100), nullable=False)
    facilities: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    operating_cost: Mapped[Optional[Decimal]] = mapped_column(Numeric(12, 2), nullable=True)

    # Relationships
    festival: Mapped[Festival] = relationship(back_populates="venues")
    schedule_entries: Mapped[list[ScheduleEntry]] = relationship(
        back_populates="venue", passive_deletes=True
    )
    crises: Mapped[list[Crisis]] = relationship(
        back_populates="affected_venue", passive_deletes=True
    )
