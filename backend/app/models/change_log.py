"""ChangeLog audit model."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base

if TYPE_CHECKING:
    from .crisis import Crisis
    from .event import Event
    from .festival import Festival
    from .schedule import ScheduleVersion


class ChangeLog(Base):
    """Explainable decision and audit log entry for schedule/crisis actions."""

    __tablename__ = "change_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    festival_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("festivals.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    schedule_version_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("schedule_versions.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    crisis_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("crises.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    event_id: Mapped[str | None] = mapped_column(
        String(20), ForeignKey("events.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    change_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    previous_state: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    new_state: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationships
    festival: Mapped[Festival] = relationship(back_populates="change_logs")
    schedule_version: Mapped[ScheduleVersion | None] = relationship(back_populates="change_logs")
    crisis: Mapped[Crisis | None] = relationship(back_populates="change_logs")
    event: Mapped[Event | None] = relationship(back_populates="change_logs")
