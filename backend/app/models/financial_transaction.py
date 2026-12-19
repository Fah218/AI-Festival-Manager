"""FinancialTransaction ledger model."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Optional, TYPE_CHECKING

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base

if TYPE_CHECKING:
    from .budget import BudgetCategory
    from .event import Event
    from .festival import Festival
    from .sponsor import Sponsor


class FinancialTransaction(Base):
    """Append-only financial ledger distinguishing planned, committed, actual, and sponsor flows."""

    __tablename__ = "financial_transactions"
    __table_args__ = (
        CheckConstraint("amount >= 0", name="ck_fin_tx_amount_non_neg"),
        CheckConstraint(
            "transaction_type IN ('Expense', 'SponsorFunding', 'Refund', 'Withdrawal', 'Adjustment')",
            name="ck_fin_tx_type_valid",
        ),
        CheckConstraint(
            "transaction_status IN ('Planned', 'Committed', 'Actual', 'Cancelled')",
            name="ck_fin_tx_status_valid",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    festival_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("festivals.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    event_id: Mapped[Optional[str]] = mapped_column(
        String(20), ForeignKey("events.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    sponsor_id: Mapped[Optional[str]] = mapped_column(
        String(20), ForeignKey("sponsors.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    budget_category_id: Mapped[Optional[str]] = mapped_column(
        String(20),
        ForeignKey("budget_categories.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    transaction_type: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    transaction_status: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationships
    festival: Mapped[Festival] = relationship(back_populates="financial_transactions")
    event: Mapped[Optional[Event]] = relationship(back_populates="financial_transactions")
    sponsor: Mapped[Optional[Sponsor]] = relationship(back_populates="financial_transactions")
    budget_category: Mapped[Optional[BudgetCategory]] = relationship(
        back_populates="financial_transactions"
    )
