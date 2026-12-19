"""Crisis management and adaptive rescheduling service (Step 7)."""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    ChangeLog,
    Crisis,
    Event,
    Festival,
    FinancialTransaction,
    ScheduleEntry,
    ScheduleVersion,
    Sponsor,
    Venue,
)
from app.schemas.crisis import (
    CancelledEventImpact,
    CrisisCreateRequest,
    CrisisImpactReport,
    MovedEventImpact,
)
from app.services.scheduler import (
    BudgetPolicy,
    SolverStatus,
    load_problem_from_db,
    persist_schedule_result,
    solve_schedule,
)


class CrisisValidationError(ValueError):
    """Raised when a crisis request references invalid or disallowed entities."""


def _fmt_min(m: int | None) -> str | None:
    if m is None:
        return None
    return f"{m // 60:02d}:{m % 60:02d}"


def compute_current_budget(session: Session, festival: Festival) -> Decimal:
    """Compute current available budget from initial_budget and resolved financial crises."""
    current = festival.initial_budget
    resolved_financial = session.scalars(
        select(Crisis)
        .where(
            Crisis.festival_id == festival.id,
            Crisis.status == "Resolved",
            Crisis.crisis_type.in_(("SponsorWithdrawal", "BudgetReduction")),
        )
        .order_by(Crisis.id.asc())
    ).all()
    for c in resolved_financial:
        current = max(Decimal("0.00"), current + c.budget_impact)
    return current


def process_crisis(
    session: Session,
    request: CrisisCreateRequest,
    *,
    time_limit_seconds: float = 30.0,
) -> CrisisImpactReport:
    """
    Validate and process a crisis against the latest active schedule version.

    Rolls back all DB state changes if the resulting schedule is infeasible or invalid.
    """
    festival = session.scalar(select(Festival).order_by(Festival.id))
    if festival is None:
        raise CrisisValidationError("Festival record not found.")

    active_version = session.scalar(
        select(ScheduleVersion)
        .where(ScheduleVersion.festival_id == festival.id, ScheduleVersion.status == "Active")
        .order_by(ScheduleVersion.version_number.desc())
        .limit(1)
    )
    if active_version is None:
        raise CrisisValidationError("No active schedule version exists to adapt.")

    prev_entries = {
        e.event_id: e
        for e in session.scalars(
            select(ScheduleEntry).where(ScheduleEntry.schedule_version_id == active_version.id)
        ).all()
    }

    current_budget = compute_current_budget(session, festival)
    budget_impact = Decimal("0.00")
    effective_policy = request.budget_policy
    previous_budget_limit: Decimal | None = None
    revised_budget_limit: Decimal | None = None
    budget_override: Decimal | None = current_budget

    # Validate & apply crisis-specific state changes inside the transaction
    if request.crisis_type == "SpeakerCancellation":
        if not request.affected_event_id:
            raise CrisisValidationError("SpeakerCancellation requires 'affected_event_id'.")
        event_obj = session.get(Event, request.affected_event_id)
        if event_obj is None:
            raise CrisisValidationError(f"Unknown event '{request.affected_event_id}'.")
        prev_entry = prev_entries.get(event_obj.id)
        if prev_entry and prev_entry.status == "Completed":
            raise CrisisValidationError(
                f"Cannot cancel completed event '{event_obj.id}'."
            )
        if prev_entry and prev_entry.status == "Cancelled":
            raise CrisisValidationError(
                f"Event '{event_obj.id}' is already cancelled."
            )

    elif request.crisis_type == "VenueClosure":
        if not request.affected_venue_ids:
            raise CrisisValidationError("VenueClosure requires non-empty 'affected_venue_ids'.")
        for vid in request.affected_venue_ids:
            venue_obj = session.get(Venue, vid)
            if venue_obj is None:
                raise CrisisValidationError(f"Unknown venue '{vid}'.")
            venue_obj.status = "Closed"

    elif request.crisis_type == "SponsorWithdrawal":
        if not request.affected_sponsor_id:
            raise CrisisValidationError("SponsorWithdrawal requires 'affected_sponsor_id'.")
        sponsor_obj = session.get(Sponsor, request.affected_sponsor_id)
        if sponsor_obj is None:
            raise CrisisValidationError(f"Unknown sponsor '{request.affected_sponsor_id}'.")
        if sponsor_obj.status == "Withdrawn":
            raise CrisisValidationError(f"Sponsor '{sponsor_obj.id}' is already withdrawn.")
        sponsor_obj.status = "Withdrawn"
        session.add(
            FinancialTransaction(
                festival_id=festival.id,
                sponsor_id=sponsor_obj.id,
                transaction_type="Withdrawal",
                transaction_status="Actual",
                amount=sponsor_obj.contribution,
                description=f"Sponsor withdrawal: {sponsor_obj.name} ({request.description})",
            )
        )
        previous_budget_limit = current_budget
        if request.revised_budget is not None:
            revised_budget_limit = request.revised_budget
            if effective_policy == BudgetPolicy.UNCONSTRAINED:
                effective_policy = BudgetPolicy.INITIAL_BUDGET
        else:
            revised_budget_limit = max(Decimal("0.00"), current_budget - sponsor_obj.contribution)
        budget_impact = revised_budget_limit - previous_budget_limit
        budget_override = revised_budget_limit

    elif request.crisis_type == "BudgetReduction":
        if request.revised_budget is None:
            raise CrisisValidationError("BudgetReduction requires 'revised_budget'.")
        previous_budget_limit = current_budget
        revised_budget_limit = request.revised_budget
        budget_impact = revised_budget_limit - previous_budget_limit
        budget_override = revised_budget_limit
        if effective_policy == BudgetPolicy.UNCONSTRAINED:
            effective_policy = BudgetPolicy.INITIAL_BUDGET

    session.flush()

    problem = load_problem_from_db(
        session,
        festival_id=festival.id,
        budget_policy=effective_policy,
        budget_override=budget_override,
    )

    if request.crisis_type == "SpeakerCancellation" and request.affected_event_id:
        problem = replace(
            problem,
            events=tuple(
                replace(ev, status="Cancelled") if ev.id == request.affected_event_id else ev
                for ev in problem.events
            ),
        )

    result = solve_schedule(problem, time_limit_seconds=time_limit_seconds)
    valid = result.validation is not None and result.validation.is_valid
    if result.status not in {SolverStatus.OPTIMAL, SolverStatus.FEASIBLE} or not valid:
        session.rollback()
        return CrisisImpactReport(
            crisis_id=None,
            crisis_type=request.crisis_type,
            description=request.description,
            overall_status="FAILED_INFEASIBLE",
            affected_event_id=request.affected_event_id,
            affected_venue_ids=list(request.affected_venue_ids),
            affected_sponsor_id=request.affected_sponsor_id,
            previous_budget_limit=previous_budget_limit,
            revised_budget_limit=revised_budget_limit,
            total_planned_cost=Decimal("0.00"),
            unassigned_volunteer_count=len(problem.volunteers),
            previous_version_number=active_version.version_number,
            new_version_number=None,
            validation_passed=False,
            diagnostics=result.diagnostics,
        )

    # Persist Crisis, new ScheduleVersion, and ChangeLogs atomically
    crisis_row = Crisis(
        festival_id=festival.id,
        crisis_type=request.crisis_type,
        description=request.description,
        affected_event_id=request.affected_event_id,
        affected_venue_id=request.affected_venue_ids[0] if request.affected_venue_ids else None,
        affected_sponsor_id=request.affected_sponsor_id,
        budget_impact=budget_impact,
        status="Resolved",
        resolved_at=datetime.now(timezone.utc),
    )
    session.add(crisis_row)
    session.flush()

    new_version = persist_schedule_result(
        session,
        problem,
        result,
        change_summary=f"{request.crisis_type}: {request.description}",
        commit=False,
    )

    # Build impact report & ChangeLog entries
    events_by_id = {e.id: e for e in problem.events}
    events_moved: list[MovedEventImpact] = []
    events_cancelled: list[CancelledEventImpact] = []
    events_unchanged: list[str] = []
    assigned_vols: set[str] = set()

    for se in result.scheduled_events:
        if se.status != "Completed":
            assigned_vols.update(se.volunteer_ids)
        ev = events_by_id[se.event_id]
        prev = prev_entries.get(se.event_id)
        prev_start_m = (
            prev.start_time.hour * 60 + prev.start_time.minute
            if prev and prev.start_time
            else None
        )
        if prev is not None and (
            prev.venue_id != se.venue_id
            or prev.day_number != se.day_number
            or prev_start_m != se.start_minute
        ):
            reason = f"Re-optimized due to {request.crisis_type}."
            events_moved.append(
                MovedEventImpact(
                    event_id=se.event_id,
                    event_name=ev.name,
                    from_venue_id=prev.venue_id,
                    to_venue_id=se.venue_id,
                    from_day=prev.day_number,
                    to_day=se.day_number,
                    from_start=_fmt_min(prev_start_m),
                    to_start=_fmt_min(se.start_minute) or "",
                    reason=reason,
                )
            )
            session.add(
                ChangeLog(
                    festival_id=festival.id,
                    schedule_version_id=new_version.id,
                    crisis_id=crisis_row.id,
                    event_id=se.event_id,
                    change_type="EventRescheduled",
                    previous_state={
                        "venue_id": prev.venue_id,
                        "day_number": prev.day_number,
                        "start_time": _fmt_min(prev_start_m),
                    },
                    new_state={
                        "venue_id": se.venue_id,
                        "day_number": se.day_number,
                        "start_time": _fmt_min(se.start_minute),
                    },
                    reason=reason,
                )
            )
        else:
            events_unchanged.append(se.event_id)

    for un in result.unassigned_events:
        ev = events_by_id[un.event_id]
        prev = prev_entries.get(un.event_id)
        if prev is not None and prev.status == "Cancelled":
            continue
        prev_status = prev.status if prev is not None else ev.status
        reason = (
            f"Speaker cancelled ({request.description})"
            if request.crisis_type == "SpeakerCancellation" and un.event_id == request.affected_event_id
            else un.reason
        )
        events_cancelled.append(
            CancelledEventImpact(event_id=un.event_id, event_name=ev.name, reason=reason)
        )
        session.add(
            ChangeLog(
                festival_id=festival.id,
                schedule_version_id=new_version.id,
                crisis_id=crisis_row.id,
                event_id=un.event_id,
                change_type="EventCancelled",
                previous_state={"status": prev_status},
                new_state={"status": "Cancelled"},
                reason=reason,
            )
        )

    session.add(
        ChangeLog(
            festival_id=festival.id,
            schedule_version_id=new_version.id,
            crisis_id=crisis_row.id,
            event_id=request.affected_event_id,
            change_type=request.crisis_type,
            previous_state={"schedule_version": active_version.version_number},
            new_state={"schedule_version": new_version.version_number},
            reason=request.description,
        )
    )
    session.commit()

    return CrisisImpactReport(
        crisis_id=crisis_row.id,
        crisis_type=request.crisis_type,
        description=request.description,
        overall_status="RESOLVED",
        affected_event_id=request.affected_event_id,
        affected_venue_ids=list(request.affected_venue_ids),
        affected_sponsor_id=request.affected_sponsor_id,
        events_moved=events_moved,
        events_cancelled=events_cancelled,
        events_unchanged=events_unchanged,
        previous_budget_limit=previous_budget_limit,
        revised_budget_limit=revised_budget_limit,
        total_planned_cost=result.total_planned_cost,
        unassigned_volunteer_count=max(0, len(problem.volunteers) - len(assigned_vols)),
        previous_version_number=active_version.version_number,
        new_version_number=new_version.version_number,
        validation_passed=True,
        diagnostics=result.diagnostics,
    )


def list_crises(session: Session) -> list[Crisis]:
    return list(session.scalars(select(Crisis).order_by(Crisis.id.desc())).all())


def list_change_logs(session: Session) -> list[ChangeLog]:
    return list(session.scalars(select(ChangeLog).order_by(ChangeLog.id.desc())).all())
