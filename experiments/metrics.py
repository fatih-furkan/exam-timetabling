"""Experiment metrics computed from stored schedules and result rows.

Schedule metrics need only the university and a complete schedule, so they can
be computed after the runs without solving again. Run and comparison metrics
work on the JSON rows written by ``experiments.run``.
"""

from collections import Counter, defaultdict
from math import ceil
from statistics import mean
from typing import Iterable, Mapping

from core import ExamAssignment, PenaltyWeights, University, validate_schedule

# ----------------------------------------------------------------------------- per schedule


def student_exams(university: University, schedule: Mapping[int, ExamAssignment]):
    """Yield (student, [(day, start_hour, course_id, credits), ...]) in chronological order."""
    for student in university.students:
        exams = []
        for course_id in student.course_ids:
            assignment = schedule.get(course_id)
            if assignment is None:
                continue
            slot = university.timeslots_by_id[assignment.timeslot_id]
            exams.append((slot.day, slot.start_hour, course_id, university.courses_by_id[course_id].credits))
        exams.sort()
        yield student, exams


def student_penalty(exams, weights: PenaltyWeights) -> dict:
    """Weighted same-day load and preparation penalty of one student's sorted exams.

    A day with ``n >= 2`` exams of ``K`` total credits adds ``n * K`` load. Credits
    below 2 or above 6 use the first or last preparation gap.
    """
    by_day: dict[int, list[int]] = defaultdict(list)
    for day, _, _, credits in exams:
        by_day[day].append(credits)
    load = sum(len(c) * sum(c) for c in by_day.values() if len(c) >= 2)
    missing = 0
    gaps = []
    for (previous_day, *_), (day, _, _, credits) in zip(exams, exams[1:]):
        gap = max(0, day - previous_day - 1)
        gaps.append(gap)
        missing += max(0, weights.preparation_days_by_credit[min(6, max(2, credits)) - 2] - gap)
    total = load * weights.same_day_credit_load + missing * weights.missing_preparation_days
    return {"load": load, "missing": missing, "gaps": gaps,
            "max_per_day": max((len(c) for c in by_day.values()), default=0), "total": total}


def student_workload(schedule: Mapping[int, ExamAssignment], exams) -> tuple[int, bool]:
    """Back-to-back pairs and the "3 exams in 24 hours" rule for one student's sorted exams.

    A back-to-back pair is two exams in consecutive periods of one day: their slot
    ids differ by one and they share the day, so a closed period (Friday 11:00)
    breaks the pair. Three exams count as within 24 hours when the third starts at
    most 24 hours after the first one started.
    """
    slots = [schedule[course_id].timeslot_id for _, _, course_id, _ in exams]
    back_to_back = sum(
        1 for (day, *_), (next_day, *_), slot, next_slot in zip(exams, exams[1:], slots, slots[1:])
        if day == next_day and next_slot - slot == 1
    )
    hours = [day * 24 + start_hour for day, start_hour, _, _ in exams]
    three_in_24h = any(later - first <= 24 for first, later in zip(hours, hours[2:]))
    return back_to_back, three_in_24h


def percentile(values, fraction: float) -> float:
    """Nearest-rank percentile; 0 for an empty list."""
    if not values:
        return 0.0
    ordered = sorted(values)
    rank = min(len(ordered), max(1, ceil(fraction * len(ordered) - 1e-9)))
    return float(ordered[rank - 1])


def schedule_metrics(
    university: University, schedule: Mapping[int, ExamAssignment], weights: PenaltyWeights | None = None,
) -> dict:
    """Metrics of a complete schedule. Penalty-based values use ``weights``."""
    weights = weights or PenaltyWeights()
    violations = validate_schedule(
        university, schedule, require_complete=True, allowed_timeslot_ids=university.all_timeslot_ids,
    ).violations

    same_day_students = missing_prep_students = 0
    back_to_back_pairs = back_to_back_students = three_in_24h_students = 0
    max_exams_per_day = 0
    gaps: list[int] = []
    penalties: list[float] = []
    for _, exams in student_exams(university, schedule):
        result = student_penalty(exams, weights)
        same_day_students += result["load"] > 0
        pairs, three_in_24h = student_workload(schedule, exams)
        back_to_back_pairs += pairs
        back_to_back_students += pairs > 0
        three_in_24h_students += three_in_24h
        missing_prep_students += result["missing"] > 0
        max_exams_per_day = max(max_exams_per_day, result["max_per_day"])
        gaps.extend(result["gaps"])
        penalties.append(result["total"])

    seats_needed = seats_assigned = 0
    faculty_rooms: Counter = Counter()
    for course_id, assignment in schedule.items():
        seats_needed += university.student_count_by_course[course_id]
        seats_assigned += sum(university.rooms_by_id[r].capacity for r in assignment.room_ids)
        faculty_rooms[assignment.timeslot_id, university.faculty_by_course[course_id]] += len(assignment.room_ids)
    invigilator_load = [
        rooms / university.faculties_by_id[faculty].invigilator_count
        for (_, faculty), rooms in faculty_rooms.items()
        if university.faculties_by_id[faculty].invigilator_count
    ]
    days = {university.timeslots_by_id[a.timeslot_id].day for a in schedule.values()}
    room_counts = [len(a.room_ids) for a in schedule.values()]

    return {
        "violations": len(violations),
        "students_with_same_day_exams": same_day_students,
        "max_exams_per_student_day": max_exams_per_day,
        "back_to_back_pairs": back_to_back_pairs,
        "students_with_back_to_back": back_to_back_students,
        "students_with_three_in_24h": three_in_24h_students,
        "mean_exam_gap_days": mean(gaps) if gaps else 0.0,
        "students_missing_preparation": missing_prep_students,
        "split_exams": sum(count > 1 for count in room_counts),
        "extra_rooms": sum(count - 1 for count in room_counts),
        "seats_needed": seats_needed,
        "seats_assigned": seats_assigned,
        "empty_seats": seats_assigned - seats_needed,
        "capacity_utilization": seats_needed / seats_assigned if seats_assigned else 0.0,
        "saturday_exams": sum(university.timeslots_by_id[a.timeslot_id].is_saturday for a in schedule.values()),
        "days_used": len(days),
        "slots_used": len({a.timeslot_id for a in schedule.values()}),
        "last_exam_day": max(days, default=0),
        "invigilator_peak_utilization": max(invigilator_load, default=0.0),
        "invigilator_mean_utilization": mean(invigilator_load) if invigilator_load else 0.0,
        "student_penalty_mean": mean(penalties) if penalties else 0.0,
        "student_penalty_p95": percentile(penalties, 0.95),
        "student_penalty_max": max(penalties, default=0.0),
    }


# ----------------------------------------------------------------------------- per run


def run_metrics(row: Mapping) -> dict:
    """Metrics that need the result row: normalised penalties and rejected neighbours."""
    metrics = {"success": row["success"]}
    if not row["success"]:
        return metrics
    total = row["final_penalty"]["total"]
    metrics["penalty_per_student"] = total / row["students"] if row["students"] else 0.0
    metrics["penalty_per_exam"] = total / row["courses"] if row["courses"] else 0.0
    initial = row["initial_penalty"]["total"]
    metrics["improvement"] = initial - total
    metrics["improvement_ratio"] = (initial - total) / initial if initial else 0.0
    if row["algorithm"] != "greedy":
        iterations = row["solver_options"]["iterations"]
        metrics["rejected_neighbor_ratio"] = (
            1 - row["evaluated_solutions"] / iterations if iterations else 0.0
        )
        metrics["convergence_iteration"] = convergence_iteration(row["history"])
    return metrics


def convergence_iteration(history, fraction: float = 0.95) -> int:
    """First recorded iteration whose best penalty reached ``fraction`` of the final improvement.

    ``history`` holds ``[iteration, current, best]`` steps; the resolution is the
    recording interval. Returns 0 when the search never improved.
    """
    if not history:
        return 0
    start, final = history[0][2], history[-1][2]
    improvement = start - final
    if improvement <= 0:
        return 0
    target = start - fraction * improvement
    return next(iteration for iteration, _, best in history if best <= target + 1e-9)


# ----------------------------------------------------------------------------- comparisons


def success_rate(rows: Iterable[Mapping], key=lambda row: (row["scenario"], row["algorithm"])) -> dict:
    """Share of successful runs per group."""
    counts: dict = defaultdict(lambda: [0, 0])
    for row in rows:
        group = counts[key(row)]
        group[0] += bool(row["success"])
        group[1] += 1
    return {group: successes / total for group, (successes, total) in counts.items()}


def paired_differences(rows: Iterable[Mapping], first: str, second: str) -> list[dict]:
    """``first - second`` final penalties of runs sharing scenario, weights, instance and seed.

    Negative differences mean ``first`` found the better schedule.
    """
    totals = {}
    for row in rows:
        if row["success"] and row["algorithm"] in (first, second):
            key = (row["scenario"], row["weights"], row["instance_seed"], row["seed"])
            totals[key, row["algorithm"]] = row["final_penalty"]["total"]
    pairs = []
    for (key, algorithm), value in totals.items():
        if algorithm == first and (key, second) in totals:
            scenario, weights, instance_seed, seed = key
            pairs.append({"scenario": scenario, "weights": weights, "instance_seed": instance_seed,
                          "seed": seed, "difference": value - totals[key, second]})
    return sorted(pairs, key=lambda p: (p["scenario"], p["weights"], p["instance_seed"], p["seed"]))


def win_rate(differences: list[dict]) -> dict:
    """Share of pairs where the first algorithm was better, equal or worse."""
    n = len(differences)
    if not n:
        return {"better": 0.0, "equal": 0.0, "worse": 0.0, "pairs": 0}
    better = sum(d["difference"] < 0 for d in differences)
    equal = sum(d["difference"] == 0 for d in differences)
    return {"better": better / n, "equal": equal / n, "worse": (n - better - equal) / n, "pairs": n}
