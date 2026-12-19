"""Volunteer and VolunteerAvailability models."""

from __future__ import annotations

from datetime import time
from typing import TYPE_CHECKING

from sqlalchemy import (
    JSON,
    CheckConstraint,
    ForeignKey,
    Integer,
    String,
    Time,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, TimestampMixin

if TYPE_CHECKING:
    from .festival import Festival
    from .schedule import VolunteerAssignment


class Volunteer(TimestampMixin, Base):
    """Festival volunteer (preserves VOL-01..VOL-50 IDs)."""

    __tablename__ = "volunteers"
    __table_args__ = (
        CheckConstraint(
            "status IN ('Active', 'Standby', 'Break', 'Unavailable')",
            name="ck_volunteer_status_valid",
        ),
    )

    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    festival_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("festivals.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    role: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    skills: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    phone: Mapped[str] = mapped_column(String(30), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="Active")

    # Relationships
    festival: Mapped[Festival] = relationship(back_populates="volunteers")
    availabilities: Mapped[list[VolunteerAvailability]] = relationship(
        back_populates="volunteer",
        cascade="all, delete-orphan",
    )
    assignments: Mapped[list[VolunteerAssignment]] = relationship(
        back_populates="volunteer",
        passive_deletes=True,
    )


class VolunteerAvailability(Base):
    """Time-window availability per volunteer across festival days 1..3."""

    __tablename__ = "volunteer_availabilities"
    __table_args__ = (
        CheckConstraint("day_number >= 1 AND day_number <= 3", name="ck_vol_avail_day_range"),
        CheckConstraint("end_time > start_time", name="ck_vol_avail_time_order"),
        CheckConstraint(
            "availability_status IN ('Available', 'Unavailable', 'Preferred')",
            name="ck_vol_avail_status_valid",
        ),
        UniqueConstraint(
            "volunteer_id",
            "day_number",
            "start_time",
            "end_time",
            name="uq_vol_avail_window",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    volunteer_id: Mapped[str] = mapped_column(
        String(20), ForeignKey("volunteers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    day_number: Mapped[int] = mapped_column(Integer, nullable=False)
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    end_time: Mapped[time] = mapped_column(Time, nullable=False)
    availability_status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="Available"
    )

    # Relationships
    volunteer: Mapped[Volunteer] = relationship(back_populates="availabilities")
