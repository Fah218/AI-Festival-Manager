"""Crisis management and adaptive rescheduling service (Step 7)."""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timedelta, timezone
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
    Volunteer,
    VolunteerAssignment,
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


def _fmt_date(festival: Festival, day_number: int | None) -> str | None:
    if day_number is None:
        return None
    return (festival.start_date + timedelta(days=day_number - 1)).isoformat()


def _fmt_time_obj(t) -> str | None:
    if t is None:
        return None
    return f"{t.hour:02d}:{t.minute:02d}"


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
    prev_total_planned_cost = sum(
        (e.planned_cost for e in prev_entries.values() if e.status != "Cancelled"),
        Decimal("0.00"),
    )
    prev_assign_rows = session.execute(
        select(
            ScheduleEntry.event_id,
            Volunteer.id,
            Volunteer.name,
            VolunteerAssignment.assigned_role,
            VolunteerAssignment.assignment_status,
        )
        .join(VolunteerAssignment, VolunteerAssignment.schedule_entry_id == ScheduleEntry.id)
        .join(Volunteer, Volunteer.id == VolunteerAssignment.volunteer_id)
        .where(ScheduleEntry.schedule_version_id == active_version.id)
        .order_by(Volunteer.id)
    ).all()
    prev_vols_by_event: dict[str, dict[str, dict]] = {}
    prev_events_by_vol: dict[str, dict[str, dict]] = {}
    for ev_id, vol_id, vol_name, role, assign_status in prev_assign_rows:
        info = {
            "volunteer_id": vol_id,
            "volunteer_name": vol_name,
            "assigned_role": role,
            "assignment_status": assign_status,
        }
        prev_vols_by_event.setdefault(ev_id, {})[vol_id] = info
        if assign_status != "Cancelled":
            prev_events_by_vol.setdefault(vol_id, {})[ev_id] = info

    venues_by_id = {
        v.id: v
        for v in session.scalars(
            select(Venue).where(Venue.festival_id == festival.id)
        ).all()
    }
    vols_by_id = {
        v.id: v
        for v in session.scalars(
            select(Volunteer).where(Volunteer.festival_id == festival.id)
        ).all()
    }

    current_budget = compute_current_budget(session, festival)
    budget_impact = Decimal("0.00")
    effective_policy = request.budget_policy
    previous_budget_limit: Decimal | None = None
    revised_budget_limit: Decimal | None = None
    budget_override: Decimal | None = current_budget
    closed_venue_prev_status: dict[str, str] = {}
    withdrawn_sponsor_info: dict | None = None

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
            closed_venue_prev_status[vid] = venue_obj.status
            venue_obj.status = "Closed"

    elif request.crisis_type == "SponsorWithdrawal":
        if not request.affected_sponsor_id:
            raise CrisisValidationError("SponsorWithdrawal requires 'affected_sponsor_id'.")
        sponsor_obj = session.get(Sponsor, request.affected_sponsor_id)
        if sponsor_obj is None:
            raise CrisisValidationError(f"Unknown sponsor '{request.affected_sponsor_id}'.")
        if sponsor_obj.status == "Withdrawn":
            raise CrisisValidationError(f"Sponsor '{sponsor_obj.id}' is already withdrawn.")
        withdrawn_sponsor_info = {
            "sponsor_id": sponsor_obj.id,
            "sponsor_name": sponsor_obj.name,
            "previous_status": sponsor_obj.status,
            "new_status": "Withdrawn",
            "contribution": str(sponsor_obj.contribution),
        }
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

    # Build impact report & detailed ChangeLog entries
    events_by_id = {e.id: e for e in problem.events}
    events_moved: list[MovedEventImpact] = []
    events_cancelled: list[CancelledEventImpact] = []
    events_unchanged: list[str] = []
    assigned_vols: set[str] = set()

    new_vols_by_event: dict[str, dict[str, dict]] = {}
    new_events_by_vol: dict[str, dict[str, dict]] = {}
    for se in result.scheduled_events:
        assign_status = "Completed" if se.status == "Completed" else "Assigned"
        for vid in se.volunteer_ids:
            vol_obj = vols_by_id.get(vid)
            info = {
                "volunteer_id": vid,
                "volunteer_name": vol_obj.name if vol_obj else vid,
                "assigned_role": vol_obj.role if vol_obj else "General",
                "assignment_status": assign_status,
            }
            new_vols_by_event.setdefault(se.event_id, {})[vid] = info
            new_events_by_vol.setdefault(vid, {})[se.event_id] = info

    def _compute_event_volunteer_changes(event_id: str, event_name: str, *, cancelled: bool = False) -> list[dict]:
        old_map = prev_vols_by_event.get(event_id, {})
        new_map = {} if cancelled else new_vols_by_event.get(event_id, {})
        changes: list[dict] = []
        all_vids = sorted(set(old_map) | set(new_map))
        for vid in all_vids:
            old_info = old_map.get(vid)
            new_info = new_map.get(vid)
            vol_obj = vols_by_id.get(vid)
            vol_name = (
                (new_info or old_info or {}).get("volunteer_name")
                or (vol_obj.name if vol_obj else vid)
            )
            old_ev_set = set(prev_events_by_vol.get(vid, {}).keys())
            new_ev_set = set(new_events_by_vol.get(vid, {}).keys())
            if old_info and new_info:
                changes.append({
                    "volunteer_id": vid,
                    "volunteer_name": vol_name,
                    "event_id": event_id,
                    "event_name": event_name,
                    "action": "retained",
                    "previous_assignment_status": old_info["assignment_status"],
                    "new_assignment_status": new_info["assignment_status"],
                    "previous_event_id": event_id,
                    "new_event_id": event_id,
                    "reason": f"Retained on {event_id} ({event_name}) after {request.crisis_type}.",
                })
            elif old_info and not new_info:
                gained = sorted(new_ev_set - old_ev_set)
                if gained:
                    target_eid = gained[0]
                    target_name = events_by_id[target_eid].name if target_eid in events_by_id else target_eid
                    changes.append({
                        "volunteer_id": vid,
                        "volunteer_name": vol_name,
                        "event_id": event_id,
                        "event_name": event_name,
                        "action": "reassigned",
                        "previous_assignment_status": old_info["assignment_status"],
                        "new_assignment_status": new_events_by_vol[vid][target_eid]["assignment_status"],
                        "previous_event_id": event_id,
                        "previous_event_name": event_name,
                        "new_event_id": target_eid,
                        "new_event_name": target_name,
                        "reason": f"Reassigned from {event_id} to {target_eid} ({target_name}) during {request.crisis_type} re-optimization.",
                    })
                else:
                    changes.append({
                        "volunteer_id": vid,
                        "volunteer_name": vol_name,
                        "event_id": event_id,
                        "event_name": event_name,
                        "action": "released",
                        "previous_assignment_status": old_info["assignment_status"],
                        "new_assignment_status": "Cancelled" if cancelled else "Released",
                        "previous_event_id": event_id,
                        "previous_event_name": event_name,
                        "new_event_id": None,
                        "reason": (
                            f"{event_id} was cancelled; volunteer released."
                            if cancelled
                            else f"{event_id} was rescheduled after {request.crisis_type} and no longer requires this volunteer."
                        ),
                    })
            elif new_info and not old_info:
                lost = sorted(old_ev_set - new_ev_set)
                if lost:
                    src_eid = lost[0]
                    src_name = events_by_id[src_eid].name if src_eid in events_by_id else src_eid
                    changes.append({
                        "volunteer_id": vid,
                        "volunteer_name": vol_name,
                        "event_id": event_id,
                        "event_name": event_name,
                        "action": "reassigned",
                        "previous_assignment_status": prev_events_by_vol[vid][src_eid]["assignment_status"],
                        "new_assignment_status": new_info["assignment_status"],
                        "previous_event_id": src_eid,
                        "previous_event_name": src_name,
                        "new_event_id": event_id,
                        "new_event_name": event_name,
                        "reason": f"Reassigned from {src_eid} ({src_name}) to {event_id} during {request.crisis_type} re-optimization.",
                    })
                else:
                    changes.append({
                        "volunteer_id": vid,
                        "volunteer_name": vol_name,
                        "event_id": event_id,
                        "event_name": event_name,
                        "action": "newly_assigned",
                        "previous_assignment_status": None,
                        "new_assignment_status": new_info["assignment_status"],
                        "previous_event_id": None,
                        "new_event_id": event_id,
                        "new_event_name": event_name,
                        "reason": f"Newly assigned to {event_id} ({event_name}) during {request.crisis_type} re-optimization.",
                    })
        return changes

    detailed_event_changes: list[dict] = []
    detailed_volunteer_changes: list[dict] = []
    moved_event_map: dict[str, dict] = {}
    cancelled_event_map: dict[str, dict] = {}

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
        prev_end_m = (
            prev.end_time.hour * 60 + prev.end_time.minute
            if prev and prev.end_time
            else None
        )
        if prev is not None and (
            prev.venue_id != se.venue_id
            or prev.day_number != se.day_number
            or prev_start_m != se.start_minute
            or prev.status != se.status
            or prev.planned_cost != se.planned_cost
        ):
            reason = f"Re-optimized due to {request.crisis_type}."
            prev_venue_name = venues_by_id[prev.venue_id].name if prev.venue_id in venues_by_id else prev.venue_id
            new_venue_name = venues_by_id[se.venue_id].name if se.venue_id in venues_by_id else se.venue_id
            ev_vol_changes = _compute_event_volunteer_changes(se.event_id, ev.name, cancelled=False)
            detailed_volunteer_changes.extend(
                vc for vc in ev_vol_changes if vc["action"] in {"reassigned", "released", "newly_assigned", "retained"}
            )
            ev_change_summary = {
                "event_id": se.event_id,
                "event_name": ev.name,
                "change_type": "EventRescheduled",
                "from_venue_id": prev.venue_id,
                "from_venue_name": prev_venue_name,
                "to_venue_id": se.venue_id,
                "to_venue_name": new_venue_name,
                "from_day": prev.day_number,
                "from_date": _fmt_date(festival, prev.day_number),
                "to_day": se.day_number,
                "to_date": _fmt_date(festival, se.day_number),
                "from_start": _fmt_min(prev_start_m),
                "from_end": _fmt_min(prev_end_m),
                "to_start": _fmt_min(se.start_minute) or "",
                "to_end": _fmt_min(se.end_minute) or "",
                "from_status": prev.status,
                "to_status": se.status,
                "from_planned_cost": str(prev.planned_cost),
                "to_planned_cost": str(se.planned_cost),
            }
            detailed_event_changes.append(ev_change_summary)
            moved_event_map[se.event_id] = ev_change_summary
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
                        "venue_name": prev_venue_name,
                        "day_number": prev.day_number,
                        "date": _fmt_date(festival, prev.day_number),
                        "start_time": _fmt_min(prev_start_m),
                        "end_time": _fmt_min(prev_end_m),
                        "status": prev.status,
                        "planned_cost": str(prev.planned_cost),
                    },
                    new_state={
                        "title": f"EventRescheduled — {se.event_id}: {ev.name}",
                        "event_id": se.event_id,
                        "event_name": ev.name,
                        "venue_id": se.venue_id,
                        "venue_name": new_venue_name,
                        "day_number": se.day_number,
                        "date": _fmt_date(festival, se.day_number),
                        "start_time": _fmt_min(se.start_minute),
                        "end_time": _fmt_min(se.end_minute),
                        "status": se.status,
                        "planned_cost": str(se.planned_cost),
                        "volunteer_changes": ev_vol_changes,
                    },
                    reason=reason,
                )
            )
        else:
            events_unchanged.append(se.event_id)
            # Capture non-retained volunteer changes if an unchanged event's staffing changed
            ev_vol_changes = [
                vc for vc in _compute_event_volunteer_changes(se.event_id, ev.name, cancelled=False)
                if vc["action"] != "retained"
            ]
            detailed_volunteer_changes.extend(ev_vol_changes)

    for un in result.unassigned_events:
        ev = events_by_id[un.event_id]
        prev = prev_entries.get(un.event_id)
        if prev is not None and prev.status == "Cancelled":
            continue
        prev_status = prev.status if prev is not None else ev.status
        prev_venue_id = prev.venue_id if prev is not None else None
        prev_venue_name = venues_by_id[prev_venue_id].name if prev_venue_id in venues_by_id else prev_venue_id
        prev_day = prev.day_number if prev is not None else None
        prev_start = _fmt_time_obj(prev.start_time) if prev is not None else None
        prev_end = _fmt_time_obj(prev.end_time) if prev is not None else None
        prev_cost = str(prev.planned_cost) if prev is not None else str(ev.original_budget)
        reason = (
            f"Speaker cancelled ({request.description})"
            if request.crisis_type == "SpeakerCancellation" and un.event_id == request.affected_event_id
            else un.reason
        )
        ev_vol_changes = _compute_event_volunteer_changes(un.event_id, ev.name, cancelled=True)
        detailed_volunteer_changes.extend(ev_vol_changes)
        ev_cancel_summary = {
            "event_id": un.event_id,
            "event_name": ev.name,
            "change_type": "EventCancelled",
            "from_venue_id": prev_venue_id,
            "from_venue_name": prev_venue_name,
            "to_venue_id": None,
            "to_venue_name": None,
            "from_day": prev_day,
            "from_date": _fmt_date(festival, prev_day),
            "from_start": prev_start,
            "from_end": prev_end,
            "from_status": prev_status,
            "to_status": "Cancelled",
            "from_planned_cost": prev_cost,
            "to_planned_cost": "0.00",
        }
        detailed_event_changes.append(ev_cancel_summary)
        cancelled_event_map[un.event_id] = ev_cancel_summary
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
                previous_state={
                    "status": prev_status,
                    "venue_id": prev_venue_id,
                    "venue_name": prev_venue_name,
                    "day_number": prev_day,
                    "date": _fmt_date(festival, prev_day),
                    "start_time": prev_start,
                    "end_time": prev_end,
                    "planned_cost": prev_cost,
                },
                new_state={
                    "title": f"EventCancelled — {un.event_id}: {ev.name}",
                    "event_id": un.event_id,
                    "event_name": ev.name,
                    "status": "Cancelled",
                    "venue_id": None,
                    "planned_cost": "0.00",
                    "volunteer_changes": ev_vol_changes,
                },
                reason=reason,
            )
        )

    # Deduplicate volunteer_changes across events while preserving order
    seen_vc_keys: set[tuple] = set()
    unique_volunteer_changes: list[dict] = []
    for vc in detailed_volunteer_changes:
        key = (
            vc.get("volunteer_id"),
            vc.get("action"),
            vc.get("previous_event_id"),
            vc.get("new_event_id"),
            vc.get("event_id"),
        )
        if key not in seen_vc_keys:
            seen_vc_keys.add(key)
            unique_volunteer_changes.append(vc)

    venue_changes: list[dict] = []
    if request.crisis_type == "VenueClosure":
        for vid in request.affected_venue_ids:
            v_obj = venues_by_id.get(vid)
            affected_ev_list = []
            for eid, prev_e in prev_entries.items():
                if prev_e.venue_id == vid:
                    ev_name = events_by_id[eid].name if eid in events_by_id else eid
                    if eid in moved_event_map:
                        m = moved_event_map[eid]
                        affected_ev_list.append({
                            "event_id": eid,
                            "event_name": ev_name,
                            "outcome": "Moved",
                            "to_venue_id": m["to_venue_id"],
                            "to_venue_name": m["to_venue_name"],
                        })
                    elif eid in cancelled_event_map:
                        affected_ev_list.append({
                            "event_id": eid,
                            "event_name": ev_name,
                            "outcome": "Cancelled",
                            "to_venue_id": None,
                            "to_venue_name": None,
                        })
            venue_changes.append({
                "venue_id": vid,
                "venue_name": v_obj.name if v_obj else vid,
                "previous_status": closed_venue_prev_status.get(vid, "Open"),
                "new_status": "Closed",
                "affected_events": affected_ev_list,
            })

    new_available_budget = (
        revised_budget_limit if revised_budget_limit is not None else current_budget
    )
    prev_remaining_funds = max(Decimal("0.00"), current_budget - prev_total_planned_cost)
    new_remaining_funds = max(Decimal("0.00"), new_available_budget - result.total_planned_cost)
    budget_changes: dict | None = None
    if request.crisis_type in {"SponsorWithdrawal", "BudgetReduction"} or prev_total_planned_cost != result.total_planned_cost:
        budget_changes = {
            "previous_budget": str(previous_budget_limit if previous_budget_limit is not None else current_budget),
            "new_budget": str(new_available_budget),
            "change_amount": str(budget_impact),
            "previous_planned_cost": str(prev_total_planned_cost),
            "new_planned_cost": str(result.total_planned_cost),
            "previous_remaining_funds": str(prev_remaining_funds),
            "new_remaining_funds": str(new_remaining_funds),
            "reason": request.description,
        }
        if withdrawn_sponsor_info is not None:
            budget_changes.update({
                "sponsor_id": withdrawn_sponsor_info["sponsor_id"],
                "sponsor_name": withdrawn_sponsor_info["sponsor_name"],
                "withdrawal_amount": withdrawn_sponsor_info["contribution"],
            })

    crisis_title = request.crisis_type
    if request.crisis_type == "VenueClosure" and venue_changes:
        v_labels = ", ".join(f"{vc['venue_id']} ({vc['venue_name']})" for vc in venue_changes)
        crisis_title = f"VenueClosure — {v_labels}"
    elif request.crisis_type == "SponsorWithdrawal" and withdrawn_sponsor_info:
        crisis_title = f"SponsorWithdrawal — {withdrawn_sponsor_info['sponsor_id']}: {withdrawn_sponsor_info['sponsor_name']}"
    elif request.crisis_type == "BudgetReduction":
        crisis_title = f"BudgetReduction — Cap revised to ₹{new_available_budget:,.0f}"
    elif request.crisis_type == "SpeakerCancellation" and request.affected_event_id:
        ev_name = events_by_id[request.affected_event_id].name if request.affected_event_id in events_by_id else ""
        crisis_title = f"SpeakerCancellation — {request.affected_event_id}: {ev_name}"

    crisis_prev_state: dict = {
        "schedule_version": active_version.version_number,
        "available_budget": str(current_budget),
        "total_planned_cost": str(prev_total_planned_cost),
        "remaining_funds": str(prev_remaining_funds),
    }
    if venue_changes:
        crisis_prev_state["venues"] = [
            {"venue_id": vc["venue_id"], "venue_name": vc["venue_name"], "status": vc["previous_status"]}
            for vc in venue_changes
        ]
    if withdrawn_sponsor_info:
        crisis_prev_state["sponsor"] = {
            "sponsor_id": withdrawn_sponsor_info["sponsor_id"],
            "sponsor_name": withdrawn_sponsor_info["sponsor_name"],
            "status": withdrawn_sponsor_info["previous_status"],
            "contribution": withdrawn_sponsor_info["contribution"],
        }

    crisis_new_state: dict = {
        "title": crisis_title,
        "schedule_version": new_version.version_number,
        "available_budget": str(new_available_budget),
        "total_planned_cost": str(result.total_planned_cost),
        "remaining_funds": str(new_remaining_funds),
        "event_changes": detailed_event_changes,
        "volunteer_changes": unique_volunteer_changes,
        "venue_changes": venue_changes,
        "budget_changes": budget_changes,
    }

    session.add(
        ChangeLog(
            festival_id=festival.id,
            schedule_version_id=new_version.id,
            crisis_id=crisis_row.id,
            event_id=request.affected_event_id,
            change_type=request.crisis_type,
            previous_state=crisis_prev_state,
            new_state=crisis_new_state,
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
