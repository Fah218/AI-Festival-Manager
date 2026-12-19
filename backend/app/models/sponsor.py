"""Sponsor master model."""

from __future__ import annotations

from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, TimestampMixin

if TYPE_CHECKING:
    from .crisis import Crisis
    from .festival import Festival
    from .financial_transaction import FinancialTransaction


class Sponsor(TimestampMixin, Base):
    """Festival sponsor (preserves S1-S3 IDs)."""

    __tablename__ = "sponsors"
    __table_args__ = (
        CheckConstraint("contribution >= 0", name="ck_sponsor_contribution_non_neg"),
        CheckConstraint(
            "status IN ('Confirmed', 'Pending', 'Withdrawn')",
            name="ck_sponsor_status_valid",
        ),
    )

    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    festival_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("festivals.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    tier: Mapped[str] = mapped_column(String(50), nullable=False)
    contribution: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="Confirmed")

    # Relationships
    festival: Mapped[Festival] = relationship(back_populates="sponsors")
    financial_transactions: Mapped[list[FinancialTransaction]] = relationship(
        back_populates="sponsor", passive_deletes=True
    )
    crises: Mapped[list[Crisis]] = relationship(
        back_populates="affected_sponsor", passive_deletes=True
    )
