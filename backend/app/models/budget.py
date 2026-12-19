"""BudgetCategory model."""

from __future__ import annotations

from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, Numeric, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, TimestampMixin

if TYPE_CHECKING:
    from .festival import Festival
    from .financial_transaction import FinancialTransaction


class BudgetCategory(TimestampMixin, Base):
    """Festival budget category (preserves B1-B6 IDs)."""

    __tablename__ = "budget_categories"
    __table_args__ = (
        CheckConstraint("allocated >= 0", name="ck_budget_allocated_non_neg"),
        CheckConstraint("actual_spent >= 0", name="ck_budget_spent_non_neg"),
        CheckConstraint(
            "status IN ('On Track', 'Near Limit', 'Protected', 'Over Budget')",
            name="ck_budget_status_valid",
        ),
        UniqueConstraint("festival_id", "category", name="uq_festival_budget_category"),
    )

    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    festival_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("festivals.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    category: Mapped[str] = mapped_column(String(150), nullable=False)
    allocated: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    actual_spent: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=Decimal("0.00")
    )
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="On Track")

    # Relationships
    festival: Mapped[Festival] = relationship(back_populates="budget_categories")
    financial_transactions: Mapped[list[FinancialTransaction]] = relationship(
        back_populates="budget_category", passive_deletes=True
    )
