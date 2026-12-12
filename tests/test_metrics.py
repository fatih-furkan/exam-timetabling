"""Experiment metrics: hand-computed cases, then consistency with the core penalty."""

from functools import lru_cache
from random import Random

import pytest

from algorithms import solve
from core import (
    Course, Department, ExamAssignment, Faculty, PenaltyWeights, Room, SolverConfig, Student,
    University, evaluate_schedule, generate_university, make_example,
)
from experiments.metrics import (
    carter_cost, convergence_iteration, exam_flexibility, longest_day_streak, paired_differences,
    percentile, run_metrics, schedule_metrics, student_exams, student_penalty, success_rate, win_rate,
)
from instances import STRESS
from reference import min_rooms_needed, reference_penalty


def hand_university():
    # Student 0 takes 0, 1, 2; student 1 takes 0 and 3 (other department, other faculty).
    return University(
        (Faculty(0, "F0", 2), Faculty(1, "F1", 4)),
        (Department(0, "D0", 0), Department(1, "D1", 1)),
        (Course(0, "A", 0, 1, 4), Course(1, "B", 0, 1, 4), Course(2, "C", 0, 1, 6),
         Course(3, "D", 1, 1, 2)),
        (Student(0, 0, 1, (0, 1, 2)), Student(1, 1, 1, (3,)), Student(2, 1, 1, (3,))),
        (Room(0, "R0", 1), Room(1, "R1", 1), Room(2, "R2", 3)),
    )


def test_hand_computed_schedule_metrics():
    university = hand_university()
    schedule = {
        0: ExamAssignment(0, (0,)),       # Monday 09:00
        1: ExamAssignment(2, (2,)),       # Monday 14:00, same day as 0 -> load 2 * 8
        2: ExamAssignment(16, (0, 2)),    # Friday 09:00, split (needs 1 seat, 4 assigned)
        3: ExamAssignment(20, (0, 1)),    # Saturday, split, two students in two rooms
    }
    metrics = schedule_metrics(university, schedule)
    assert metrics["violations"] == 0
    assert metrics["students_with_same_day_exams"] == 1
    assert metrics["max_exams_per_student_day"] == 2
    # Slots 0 and 2 skip the 11:00 period; Monday 09:00 to Friday is far beyond 24 hours.
    assert (metrics["back_to_back_pairs"], metrics["students_with_back_to_back"]) == (0, 0)
    assert metrics["students_with_three_in_24h"] == 0
    # Student 0 gaps: Mon->Mon 0, Mon->Fri 3. Single-exam students have no gaps.
    assert metrics["mean_exam_gap_days"] == 1.5
    # Exam 1 (4 credits) needs 1 day, gets 0; exam 2 (6 credits) needs 2, gets 3.
    assert metrics["students_missing_preparation"] == 1
    assert (metrics["split_exams"], metrics["extra_rooms"]) == (2, 2)
    assert (metrics["seats_needed"], metrics["seats_assigned"], metrics["empty_seats"]) == (5, 10, 5)
    assert metrics["capacity_utilization"] == 0.5
    assert metrics["saturday_exams"] == 1
    assert (metrics["days_used"], metrics["slots_used"], metrics["last_exam_day"]) == (3, 4, 5)
    # Faculty 0 uses 2 of 2 invigilators on Friday; faculty 1 uses 2 of 4 on Saturday.
    assert metrics["invigilator_peak_utilization"] == 1.0
    assert metrics["invigilator_mean_utilization"] == pytest.approx((0.5 + 0.5 + 1.0 + 0.5) / 4)
    # Carter periods 0, 2, 16: only the first pair is within 5 periods (2 apart -> 8).
    assert metrics["carter_proximity_cost"] == pytest.approx(8 / 3)
    assert (metrics["longest_exam_day_streak"], metrics["students_with_long_streak"]) == (1, 0)
    # Every course and student is first year: nobody carries a lower-year course.
    assert (metrics["carryover_students"], metrics["carryover_penalty_mean"]) == (0, 0.0)
    assert metrics["regular_penalty_mean"] == pytest.approx(19 / 3)
    # Top 10 % of four exams is one exam: course 3 (two students), on Saturday of week one.
    assert metrics["large_exams_in_first_week"] == 1.0
    # Student 0: same-day load 2 * 8 (16) + 1 missing day (3) = 19.
    assert metrics["student_penalty_max"] == 19
    assert metrics["student_penalty_mean"] == pytest.approx(19 / 3)


@pytest.mark.parametrize(("slots", "pairs", "three_in_24h"), [
    ((3, 4, 5), 1, True),     # Mon 16:00 -> Tue 09:00 crosses a day; Tue 09:00 -> 11:00 is a pair; 19 h
    ((0, 1, 2), 2, True),     # three consecutive periods on Monday
    ((0, 2, 4), 0, True),     # Mon 09:00, Mon 14:00, Tue 09:00: exactly 24 hours counts
    ((0, 2, 5), 0, False),    # Tue 11:00 is 26 hours after Mon 09:00
    ((16, 18, 28), 0, False),  # Friday 09:00 and 14:00 sit around the closed 11:00 period
])
def test_back_to_back_and_three_in_24_hours(slots, pairs, three_in_24h):
    university = hand_university()
    schedule = {course: ExamAssignment(slot, (2,)) for course, slot in zip((0, 1, 2), slots)}
    schedule[3] = ExamAssignment(20, (2,))
    metrics = schedule_metrics(university, schedule)
    assert metrics["violations"] == 0
    assert metrics["back_to_back_pairs"] == pairs
    assert metrics["students_with_back_to_back"] == (pairs > 0)
    assert metrics["students_with_three_in_24h"] == three_in_24h


@pytest.mark.parametrize(("periods", "expected"), [
    ((), 0), ((3,), 0), ((0, 1), 16), ((0, 5), 1), ((0, 6), 0), ((2, 1, 0), 16 + 16 + 8), ((0, 3, 6), 4 + 4 + 0),
])
def test_carter_cost_counts_every_pair_within_five_periods(periods, expected):
    assert carter_cost(periods) == expected


@pytest.mark.parametrize(("days", "expected"), [
    ((), 0), ((3,), 1), ((0, 1, 2, 4), 3), ((5, 7), 1), ((0, 0, 1), 2), ((9, 7, 8, 1), 3),
])
def test_longest_day_streak(days, expected):
    assert longest_day_streak(days) == expected


def test_carryover_students_are_split_from_regular_students():
    base = hand_university()
    # Student 3 is second year and carries first-year course 0.
    university = University(base.faculties, base.departments, base.courses,
                            base.students + (Student(3, 0, 2, (0,)),), base.rooms)
    schedule = {0: ExamAssignment(0, (2,)), 1: ExamAssignment(2, (0,)), 2: ExamAssignment(16, (0, 1)),
                3: ExamAssignment(20, (0, 1))}
    metrics = schedule_metrics(university, schedule)
    assert metrics["violations"] == 0
    assert metrics["carryover_students"] == 1
    assert metrics["carryover_penalty_mean"] == 0.0
    assert metrics["regular_penalty_mean"] == pytest.approx(19 / 3)


def flexibility_oracle(university, schedule, allowed):
    """Alternative slots per exam: no conflict, and the largest free rooms fit within free invigilators."""
    counts = []
    for course_id, assignment in schedule.items():
        faculty = university.faculty_by_course[course_id]
        count = 0
        for slot in allowed:
            others = [c for c, a in schedule.items() if a.timeslot_id == slot and c != course_id]
            if slot == assignment.timeslot_id or set(others) & university.conflicts_by_course[course_id]:
                continue
            used = {r for c in others for r in schedule[c].room_ids}
            free = [room.capacity for room in university.rooms if room.id not in used]
            invigilators = university.faculties_by_id[faculty].invigilator_count - sum(
                len(schedule[c].room_ids) for c in others if university.faculty_by_course[c] == faculty)
            needed = min_rooms_needed(free, university.student_count_by_course[course_id])
            count += needed is not None and needed <= invigilators
        counts.append(count)
    return counts


@pytest.mark.parametrize("seed", range(2))
@pytest.mark.parametrize("name", ["small", "fewer_rooms", "scarce_invigilators", "few_small_rooms"])
def test_exam_flexibility_matches_an_independent_oracle(name, seed):
    university, schedule = solved(name, seed)
    saturday = any(university.timeslots_by_id[a.timeslot_id].is_saturday for a in schedule.values())
    allowed = sorted(university.all_timeslot_ids if saturday else university.weekday_timeslot_ids)
    counts = flexibility_oracle(university, schedule, allowed)
    result = exam_flexibility(university, schedule)
    assert result["mean_alternative_slots"] == pytest.approx(sum(counts) / len(counts))
    assert result["exams_with_alternative"] == pytest.approx(sum(c > 0 for c in counts) / len(counts))


def test_violations_are_counted_not_hidden():
    university, schedule = make_example()
    schedule[1] = ExamAssignment(schedule[0].timeslot_id, (0,))
    assert schedule_metrics(university, schedule)["violations"] > 0


@pytest.mark.parametrize(("values", "fraction", "expected"), [
    ([], 0.95, 0.0), ([7], 0.95, 7.0), (list(range(1, 21)), 0.95, 19.0),
    (list(range(1, 21)), 1.0, 20.0), (list(range(1, 101)), 0.95, 95.0), ([5, 1, 3], 0.5, 3.0),
])
def test_percentile_nearest_rank(values, fraction, expected):
    assert percentile(values, fraction) == expected


# --------------------------------------------------------------------------- consistency


@lru_cache(maxsize=None)
def solved(name, seed):
    university = generate_university(STRESS[name], seed=seed)
    return university, dict(solve(university, SolverConfig()).schedule)


def random_weights(rng):
    return PenaltyWeights(rng.uniform(0, 5), rng.uniform(0, 5), rng.uniform(0, 5), 100,
                          preparation_days_by_credit=tuple(rng.randint(0, 4) for _ in range(5)))


@pytest.mark.parametrize("seed", range(3))
@pytest.mark.parametrize("name", ["small", "default", "heavy_carryover", "few_small_rooms"])
def test_metrics_agree_with_the_core_penalty(name, seed):
    university, schedule = solved(name, seed)
    for weights in (PenaltyWeights(), random_weights(Random(seed))):
        metrics = schedule_metrics(university, schedule, weights)
        penalty = evaluate_schedule(university, schedule, weights)
        raw, weighted = penalty.raw, penalty.weighted
        student_terms = weighted.same_day_credit_load + weighted.missing_preparation_days
        assert metrics["student_penalty_mean"] * len(university.students) == pytest.approx(student_terms)
        assert reference_penalty(university, schedule, weights)[2] == pytest.approx(penalty.total)
        assert metrics["violations"] == 0
        assert (metrics["students_with_same_day_exams"] == 0) == (raw.same_day_credit_load == 0)
        # Every affected student carries a load of at least 2 exams * 2 credits (one credit each).
        assert 4 * metrics["students_with_same_day_exams"] <= raw.same_day_credit_load
        assert (metrics["students_missing_preparation"] == 0) == (raw.missing_preparation_days == 0)
        assert metrics["saturday_exams"] == raw.saturday_exams
        students = len(university.students)
        regular = students - metrics["carryover_students"]
        assert (metrics["carryover_penalty_mean"] * metrics["carryover_students"]
                + metrics["regular_penalty_mean"] * regular) == pytest.approx(metrics["student_penalty_mean"] * students)
        assert metrics["carter_proximity_cost"] >= 0
        assert 1 <= metrics["longest_exam_day_streak"] <= 13
        assert 0 <= metrics["large_exams_in_first_week"] <= 1
        # Back-to-back exams share a day; three exams in 24 hours need at least three exams.
        assert metrics["students_with_back_to_back"] <= metrics["students_with_same_day_exams"]
        assert metrics["students_with_back_to_back"] <= metrics["back_to_back_pairs"]
        assert metrics["students_with_three_in_24h"] <= sum(len(s.course_ids) >= 3 for s in university.students)
        assert metrics["split_exams"] <= metrics["extra_rooms"] <= raw.squared_room_split
        assert (metrics["split_exams"] == 0) == (raw.squared_room_split == 0)
        assert 0 < metrics["capacity_utilization"] <= 1
        assert metrics["seats_needed"] == sum(university.student_count_by_course.values())
        assert 0 < metrics["invigilator_mean_utilization"] <= metrics["invigilator_peak_utilization"] <= 1
        assert metrics["student_penalty_p95"] <= metrics["student_penalty_max"]
        assert metrics["student_penalty_mean"] <= metrics["student_penalty_max"]
        assert metrics["slots_used"] <= len(university.all_timeslot_ids)
        assert metrics["days_used"] <= 12 and metrics["last_exam_day"] <= 12


def test_student_penalty_matches_core_for_each_student():
    university, schedule = solved("small", 0)
    weights = PenaltyWeights()
    for student, exams in student_exams(university, schedule):
        alone = University(university.faculties, university.departments, university.courses,
                           (student,), university.rooms)
        expected = evaluate_schedule(alone, {c: schedule[c] for c in student.course_ids}, weights)
        mine = student_penalty(exams, weights)
        assert (mine["load"], mine["missing"]) == (
            expected.raw.same_day_credit_load, expected.raw.missing_preparation_days)


# --------------------------------------------------------------------------- runs and comparisons


def row(algorithm, seed, total, *, success=True, scenario="s", instance=1, history=None,
        evaluated=60, iterations=100, initial=200):
    return {
        "scenario": scenario, "weights": "default", "instance_seed": instance, "algorithm": algorithm,
        "seed": seed, "success": success, "students": 10, "courses": 4, "evaluated_solutions": evaluated,
        "solver_options": {"iterations": iterations},
        "initial_penalty": {"total": initial} if success else None,
        "final_penalty": {"total": total} if success else None,
        "history": history or [],
    }


def test_run_metrics():
    history = [[0, 200, 200], [10, 150, 150], [20, 120, 110], [30, 130, 105], [40, 100, 100]]
    metrics = run_metrics(row("hill_climbing", 0, 100, history=history))
    assert metrics["penalty_per_student"] == 10 and metrics["penalty_per_exam"] == 25
    assert metrics["improvement"] == 100 and metrics["improvement_ratio"] == 0.5
    assert metrics["rejected_neighbor_ratio"] == pytest.approx(0.4)
    # 95% of the 100-point improvement means best <= 105, first reached at iteration 30.
    assert metrics["convergence_iteration"] == 30
    assert "rejected_neighbor_ratio" not in run_metrics(row("greedy", 0, 200))
    assert run_metrics(row("greedy", 0, None, success=False)) == {"success": False}


@pytest.mark.parametrize(("history", "expected"), [
    ([], 0), ([[0, 5, 5]], 0), ([[0, 5, 5], [10, 6, 5]], 0), ([[0, 10, 10], [5, 0, 0]], 5),
])
def test_convergence_edge_cases(history, expected):
    assert convergence_iteration(history) == expected


def test_success_rate_and_paired_comparison():
    rows = [
        row("greedy", 0, 50), row("greedy", 0, None, success=False, instance=2),
        row("hc", 0, 10), row("sa", 0, 8),
        row("hc", 1, 10), row("sa", 1, 10),
        row("hc", 2, 7), row("sa", 2, 9),
        row("hc", 3, 7),                          # no partner
        row("sa", 0, 1, instance=2),              # different instance, no partner
    ]
    assert success_rate(rows)[("s", "greedy")] == 0.5
    differences = paired_differences(rows, "sa", "hc")
    assert [d["difference"] for d in differences] == [-2, 0, 2]
    assert win_rate(differences) == {"better": 1 / 3, "equal": 1 / 3, "worse": 1 / 3, "pairs": 3}
    assert win_rate([]) == {"better": 0.0, "equal": 0.0, "worse": 0.0, "pairs": 0}
