"""Google OR-Tools CP-SAT initial festival scheduling engine."""

from __future__ import annotations

import time as py_time
from decimal import Decimal

from ortools.sat.python import cp_model

from .types import (
    BudgetPolicy,
    EventSpec,
    ScheduledEventResult,
    ScheduleResult,
    SchedulingProblem,
    SolverStatus,
    UnassignedEventInfo,
)
from .validator import validate_schedule

_STATUS_MAP: dict[int, SolverStatus] = {
    cp_model.OPTIMAL: SolverStatus.OPTIMAL,
    cp_model.FEASIBLE: SolverStatus.FEASIBLE,
    cp_model.INFEASIBLE: SolverStatus.INFEASIBLE,
    cp_model.UNKNOWN: SolverStatus.UNKNOWN,
    cp_model.MODEL_INVALID: SolverStatus.MODEL_INVALID,
}


def _build_candidate_slots(
    event: EventSpec,
    problem: SchedulingProblem,
    *,
    locked: bool,
) -> dict[int, list[int]]:
    """Return feasible {day_number: [start_minute, ...]} for an event."""
    if locked:
        if event.original_day is None or event.original_start_minute is None:
            return {}
        return {event.original_day: [event.original_start_minute]}

    max_start = min(problem.operating_end_minute, 1440) - event.duration_minutes
    min_start = max(problem.operating_start_minute, event.setup_minutes)
    grid_starts = list(range(min_start, max_start + 1, problem.slot_step_minutes))

    slots_by_day: dict[int, list[int]] = {}
    for day in (1, 2, 3):
        candidates = list(grid_starts)
        if (
            event.original_day == day
            and event.original_start_minute is not None
            and event.setup_minutes <= event.original_start_minute <= 1440 - event.duration_minutes
            and event.original_start_minute not in candidates
        ):
            candidates.append(event.original_start_minute)

        # Keep only slots where >= min_volunteers are available
        feasible: list[int] = []
        for start_m in sorted(candidates):
            end_m = start_m + event.duration_minutes
            avail_count = sum(
                1
                for vol in problem.volunteers
                if vol.status != "Unavailable"
                and any(
                    aw.day_number == day and aw.start_minute <= start_m and aw.end_minute >= end_m
                    for aw in vol.availabilities
                )
            )
            if avail_count >= event.min_volunteers:
                feasible.append(start_m)
        if feasible:
            slots_by_day[day] = feasible
    return slots_by_day


def solve_schedule(
    problem: SchedulingProblem,
    *,
    time_limit_seconds: float = 30.0,
) -> ScheduleResult:
    """Build and solve the CP-SAT scheduling model, then independently validate it."""
    t0 = py_time.perf_counter()
    model = cp_model.CpModel()
    venues_by_id = {v.id: v for v in problem.venues}

    is_scheduled: dict[str, cp_model.IntVar] = {}
    start_var: dict[str, cp_model.IntVar] = {}
    venue_choice: dict[tuple[str, str], cp_model.IntVar] = {}
    day_choice: dict[tuple[str, int], cp_model.IntVar] = {}
    slot_choice: dict[tuple[str, int, int], cp_model.IntVar] = {}
    assign_var: dict[tuple[str, str], cp_model.IntVar] = {}

    venue_day_intervals: dict[tuple[str, int], list[cp_model.IntervalVar]] = {
        (v.id, d): [] for v in problem.venues for d in (1, 2, 3)
    }
    vol_day_intervals: dict[tuple[str, int], list[cp_model.IntervalVar]] = {
        (vol.id, d): [] for vol in problem.volunteers for d in (1, 2, 3)
    }

    precheck_reasons: dict[str, str] = {}
    slots_cache: dict[str, dict[int, list[int]]] = {}
    eligible_venues_cache: dict[str, list[str]] = {}
    objective_terms: list[cp_model.LinearExpr] = []

    for event in problem.events:
        if event.status == "Cancelled":
            precheck_reasons[event.id] = "Event was cancelled."
            is_scheduled[event.id] = model.NewConstant(0)
            continue

        locked = event.is_locked_for_venues(venues_by_id)

        # Eligible venues
        if locked:
            ov = venues_by_id.get(event.original_venue_id or "")
            if ov is None:
                return ScheduleResult(
                    status=SolverStatus.INFEASIBLE,
                    solve_time_seconds=py_time.perf_counter() - t0,
                    diagnostics=f"Locked event {event.id} has a missing original venue.",
                )
            if event.status != "Completed" and (
                ov.status != "Open"
                or event.expected_attendees > ov.capacity
                or not set(event.required_facilities).issubset(set(ov.facilities))
            ):
                return ScheduleResult(
                    status=SolverStatus.INFEASIBLE,
                    solve_time_seconds=py_time.perf_counter() - t0,
                    diagnostics=f"Locked event {event.id} has an invalid or closed original venue.",
                )
            elig_venues = [ov.id]
        else:
            elig_venues = [
                v.id
                for v in problem.venues
                if v.status == "Open"
                and v.capacity >= event.expected_attendees
                and set(event.required_facilities).issubset(set(v.facilities))
            ]

        slots_by_day = _build_candidate_slots(event, problem, locked=locked)
        eligible_venues_cache[event.id] = elig_venues
        slots_cache[event.id] = slots_by_day

        if not elig_venues:
            if locked:
                return ScheduleResult(
                    status=SolverStatus.INFEASIBLE,
                    solve_time_seconds=py_time.perf_counter() - t0,
                    diagnostics=f"Locked event {event.id} has no eligible venue.",
                )
            precheck_reasons[event.id] = "No open venue meets capacity and required facilities."
            is_scheduled[event.id] = model.NewConstant(0)
            continue

        if not slots_by_day:
            if locked:
                return ScheduleResult(
                    status=SolverStatus.INFEASIBLE,
                    solve_time_seconds=py_time.perf_counter() - t0,
                    diagnostics=f"Locked event {event.id} has no valid time slot.",
                )
            precheck_reasons[event.id] = (
                f"No operating-hour slot has >= {event.min_volunteers} available volunteers."
            )
            is_scheduled[event.id] = model.NewConstant(0)
            continue

        sched_v = model.NewConstant(1) if locked else model.NewBoolVar(f"sched_{event.id}")
        is_scheduled[event.id] = sched_v

        all_starts = [s for starts in slots_by_day.values() for s in starts]
        s_var = model.NewIntVar(min(all_starts), max(all_starts), f"start_{event.id}")
        start_var[event.id] = s_var

        # Venue selection
        v_vars: list[cp_model.IntVar] = []
        for vid in elig_venues:
            vv = (
                model.NewConstant(1)
                if locked
                else model.NewBoolVar(f"ven_{event.id}_{vid}")
            )
            venue_choice[(event.id, vid)] = vv
            v_vars.append(vv)
            if not locked and vid == event.original_venue_id:
                objective_terms.append(500 * vv)
        model.Add(sum(v_vars) == sched_v)

        # Day and slot selection
        d_vars: list[cp_model.IntVar] = []
        for day, starts in slots_by_day.items():
            dv = (
                model.NewConstant(1)
                if locked
                else model.NewBoolVar(f"day_{event.id}_{day}")
            )
            day_choice[(event.id, day)] = dv
            d_vars.append(dv)

            t_vars: list[cp_model.IntVar] = []
            for start_m in starts:
                tv = (
                    model.NewConstant(1)
                    if locked
                    else model.NewBoolVar(f"slot_{event.id}_{day}_{start_m}")
                )
                slot_choice[(event.id, day, start_m)] = tv
                t_vars.append(tv)
                model.Add(s_var == start_m).OnlyEnforceIf(tv)
                if not locked and day == event.original_day:
                    if start_m == event.original_start_minute:
                        objective_terms.append(500 * tv)
                    else:
                        objective_terms.append(100 * tv)
            model.Add(sum(t_vars) == dv)
        model.Add(sum(d_vars) == sched_v)

        # Venue occupancy intervals (includes setup and cleanup buffers)
        occ_start = model.NewIntVar(
            min(all_starts) - event.setup_minutes,
            max(all_starts) - event.setup_minutes,
            f"occ_start_{event.id}",
        )
        model.Add(occ_start == s_var - event.setup_minutes)
        occ_dur = event.setup_minutes + event.duration_minutes + event.cleanup_minutes

        for vid in elig_venues:
            vv = venue_choice[(event.id, vid)]
            for day in slots_by_day:
                dv = day_choice[(event.id, day)]
                active_evd = model.NewBoolVar(f"occ_act_{event.id}_{vid}_{day}")
                model.AddBoolAnd([vv, dv]).OnlyEnforceIf(active_evd)
                model.AddBoolOr([vv.Not(), dv.Not()]).OnlyEnforceIf(active_evd.Not())
                iv = model.NewOptionalFixedSizeIntervalVar(
                    occ_start, occ_dur, active_evd, f"occ_iv_{event.id}_{vid}_{day}"
                )
                venue_day_intervals[(vid, day)].append(iv)

        # Primary objective: maximize scheduled events weighted by priority (1 highest .. 5 lowest)
        if not locked:
            priority_weight = 100_000 * max(1, 6 - event.priority)
            objective_terms.append(priority_weight * sched_v)

        # Volunteer assignments (skip Completed historical events)
        if event.status != "Completed":
            e_assign_vars: list[cp_model.IntVar] = []
            for vol in problem.volunteers:
                if vol.status == "Unavailable":
                    continue

                # Find which candidate slots this volunteer can cover
                uncovered_slots: list[tuple[int, int]] = []
                covered_any = False
                for day, starts in slots_by_day.items():
                    for start_m in starts:
                        end_m = start_m + event.duration_minutes
                        covers = any(
                            aw.day_number == day
                            and aw.start_minute <= start_m
                            and aw.end_minute >= end_m
                            for aw in vol.availabilities
                        )
                        if covers:
                            covered_any = True
                        else:
                            uncovered_slots.append((day, start_m))

                if not covered_any:
                    continue

                av = model.NewBoolVar(f"vol_{event.id}_{vol.id}")
                assign_var[(event.id, vol.id)] = av
                e_assign_vars.append(av)
                objective_terms.append(20 * av)

                for day, start_m in uncovered_slots:
                    model.Add(av == 0).OnlyEnforceIf(slot_choice[(event.id, day, start_m)])

                # Prevent volunteer double-booking per day
                for day in slots_by_day:
                    dv = day_choice[(event.id, day)]
                    v_act = model.NewBoolVar(f"v_act_{event.id}_{vol.id}_{day}")
                    model.AddBoolAnd([dv, av]).OnlyEnforceIf(v_act)
                    model.AddBoolOr([dv.Not(), av.Not()]).OnlyEnforceIf(v_act.Not())
                    v_iv = model.NewOptionalFixedSizeIntervalVar(
                        s_var,
                        event.duration_minutes,
                        v_act,
                        f"v_iv_{event.id}_{vol.id}_{day}",
                    )
                    vol_day_intervals[(vol.id, day)].append(v_iv)

            model.Add(sum(e_assign_vars) >= event.min_volunteers * sched_v)
            model.Add(sum(e_assign_vars) <= event.target_volunteers * sched_v)

    # Global NoOverlap constraints for venues and volunteers
    for ivs in venue_day_intervals.values():
        if len(ivs) > 1:
            model.AddNoOverlap(ivs)
    for ivs in vol_day_intervals.values():
        if len(ivs) > 1:
            model.AddNoOverlap(ivs)

    # Explicit budget policy enforcement
    if problem.budget_policy == BudgetPolicy.INITIAL_BUDGET:
        cap_paise = int(problem.initial_budget * 100)
        model.Add(
            sum(int(e.original_budget * 100) * is_scheduled[e.id] for e in problem.events)
            <= cap_paise
        )
    elif problem.budget_policy == BudgetPolicy.COMBINED_WITH_CONFIRMED_SPONSORS:
        cap_paise = int((problem.initial_budget + problem.confirmed_sponsor_total) * 100)
        model.Add(
            sum(int(e.original_budget * 100) * is_scheduled[e.id] for e in problem.events)
            <= cap_paise
        )

    if objective_terms:
        model.Maximize(sum(objective_terms))

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = max(time_limit_seconds, 10.0)
    solver.parameters.num_search_workers = 1

    raw_status = solver.Solve(model)
    status = _STATUS_MAP.get(raw_status, SolverStatus.UNKNOWN)
    elapsed = py_time.perf_counter() - t0

    if status not in {SolverStatus.OPTIMAL, SolverStatus.FEASIBLE}:
        return ScheduleResult(
            status=status,
            solve_time_seconds=elapsed,
            diagnostics=f"CP-SAT solver finished with status {status.value}.",
        )

    scheduled: list[ScheduledEventResult] = []
    unassigned: list[UnassignedEventInfo] = []
    total_cost = Decimal("0.00")

    for event in problem.events:
        if solver.Value(is_scheduled[event.id]) == 0:
            reason = precheck_reasons.get(
                event.id,
                "Could not be scheduled without violating venue, volunteer, or budget constraints.",
            )
            unassigned.append(UnassignedEventInfo(event_id=event.id, reason=reason))
            continue

        chosen_venue = next(
            vid
            for vid in eligible_venues_cache[event.id]
            if solver.Value(venue_choice[(event.id, vid)]) == 1
        )
        chosen_day = next(
            day
            for day in slots_cache[event.id]
            if solver.Value(day_choice[(event.id, day)]) == 1
        )
        start_m = int(solver.Value(start_var[event.id]))
        end_m = start_m + event.duration_minutes

        if event.status == "Completed":
            vol_ids = event.locked_volunteer_ids
        else:
            vol_ids = tuple(
                vol.id
                for vol in problem.volunteers
                if (event.id, vol.id) in assign_var
                and solver.Value(assign_var[(event.id, vol.id)]) == 1
            )

        total_cost += event.original_budget
        scheduled.append(
            ScheduledEventResult(
                event_id=event.id,
                venue_id=chosen_venue,
                day_number=chosen_day,
                start_minute=start_m,
                end_minute=end_m,
                occupancy_start_minute=start_m - event.setup_minutes,
                occupancy_end_minute=end_m + event.cleanup_minutes,
                status=event.status,
                planned_cost=event.original_budget,
                volunteer_ids=vol_ids,
            )
        )

    result = ScheduleResult(
        status=status,
        scheduled_events=tuple(scheduled),
        unassigned_events=tuple(unassigned),
        total_planned_cost=total_cost,
        objective_value=float(solver.ObjectiveValue()),
        solve_time_seconds=elapsed,
        diagnostics=(
            f"Scheduled {len(scheduled)}/{len(problem.events)} events "
            f"(status={status.value}, policy={problem.budget_policy.value})."
        ),
    )

    validation = validate_schedule(problem, result)
    return ScheduleResult(
        status=result.status,
        scheduled_events=result.scheduled_events,
        unassigned_events=result.unassigned_events,
        total_planned_cost=result.total_planned_cost,
        objective_value=result.objective_value,
        solve_time_seconds=result.solve_time_seconds,
        diagnostics=result.diagnostics,
        validation=validation,
    )

