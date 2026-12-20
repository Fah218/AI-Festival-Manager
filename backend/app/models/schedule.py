"""Schedule versioning, event schedule entries, and volunteer assignments."""

from __future__ import annotations

from datetime import datetime, time
from decimal import Decimal
from typing import Optional, TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    Time,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base

if TYPE_CHECKING:
    from .change_log import ChangeLog
    from .event import Event
    from .festival import Festival
    from .venue import Venue
    from .volunteer import Volunteer


class ScheduleVersion(Base):
    """Immutable snapshot header for an initial or crisis-reoptimized schedule."""

    __tablename__ = "schedule_versions"
    __table_args__ = (
        CheckConstraint("version_number >= 1", name="ck_sched_ver_num_pos"),
        CheckConstraint(
            "status IN ('Draft', 'Active', 'Superseded', 'Archived')",
            name="ck_sched_ver_status_valid",
        ),
        UniqueConstraint("festival_id", "version_number", name="uq_festival_schedule_version"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    festival_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("festivals.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="Draft", index=True)
    parent_version_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("schedule_versions.id", ondelete="RESTRICT"), nullable=True
    )
    change_summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationships
    festival: Mapped[Festival] = relationship(back_populates="schedule_versions")
    parent_version: Mapped[Optional[ScheduleVersion]] = relationship(
        remote_side=[id],
        back_populates="child_versions",
    )
    child_versions: Mapped[list[ScheduleVersion]] = relationship(
        back_populates="parent_version",
        passive_deletes=True,
    )
    entries: Mapped[list[ScheduleEntry]] = relationship(
        back_populates="schedule_version",
        passive_deletes=True,
    )
    change_logs: Mapped[list[ChangeLog]] = relationship(
        back_populates="schedule_version",
        passive_deletes=True,
    )


class ScheduleEntry(Base):
    """Per-version assignment of an Event to a Venue and time window."""

    __tablename__ = "schedule_entries"
    __table_args__ = (
        UniqueConstraint("schedule_version_id", "event_id", name="uq_version_event"),
        CheckConstraint("planned_cost >= 0", name="ck_sched_entry_cost_non_neg"),
        CheckConstraint(
            "day_number IS NULL OR (day_number >= 1 AND day_number <= 3)",
            name="ck_sched_entry_day_range",
        ),
        CheckConstraint(
            "start_time IS NULL OR end_time IS NULL OR end_time > start_time",
            name="ck_sched_entry_time_order",
        ),
        CheckConstraint(
            "status IN ('Scheduled', 'Ongoing', 'Completed', 'Cancelled')",
            name="ck_sched_entry_status_valid",
        ),
        CheckConstraint(
            "status = 'Cancelled' OR venue_id IS NOT NULL",
            name="ck_sched_entry_non_cancelled_has_venue",
        ),
        Index(
            "ix_sched_entry_version_venue_day",
            "schedule_version_id",
            "venue_id",
            "day_number",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    schedule_version_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("schedule_versions.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    event_id: Mapped[str] = mapped_column(
        String(20), ForeignKey("events.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    venue_id: Mapped[Optional[str]] = mapped_column(
        String(20), ForeignKey("venues.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    day_number: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    start_time: Mapped[Optional[time]] = mapped_column(Time, nullable=True)
    end_time: Mapped[Optional[time]] = mapped_column(Time, nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="Scheduled", index=True)
    planned_cost: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    cancellation_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationships
    schedule_version: Mapped[ScheduleVersion] = relationship(back_populates="entries")
    event: Mapped[Event] = relationship(back_populates="schedule_entries")
    venue: Mapped[Optional[Venue]] = relationship(back_populates="schedule_entries")
    volunteer_assignments: Mapped[list[VolunteerAssignment]] = relationship(
        back_populates="schedule_entry",
        passive_deletes=True,
    )


class VolunteerAssignment(Base):
    """Links a Volunteer to a specific ScheduleEntry (preserves per-version history)."""

    __tablename__ = "volunteer_assignments"
    __table_args__ = (
        UniqueConstraint("schedule_entry_id", "volunteer_id", name="uq_entry_volunteer"),
        CheckConstraint(
            "assignment_status IN ('Assigned', 'Reassigned', 'Completed', 'Cancelled')",
            name="ck_vol_assign_status_valid",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    schedule_entry_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("schedule_entries.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    volunteer_id: Mapped[str] = mapped_column(
        String(20), ForeignKey("volunteers.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    assigned_role: Mapped[str] = mapped_column(String(50), nullable=False)
    assignment_status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="Assigned"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationships
    schedule_entry: Mapped[ScheduleEntry] = relationship(back_populates="volunteer_assignments")
    volunteer: Mapped[Volunteer] = relationship(back_populates="assignments")
