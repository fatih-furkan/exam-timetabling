"""Solver contract and stress tests through the public ``solve`` API.

Every successful result is re-checked with the independent reference validator
and objective. Snapshots taken during local search are re-scored to catch drift
in the incrementally tracked penalty. Instances go from hand-built to large.
"""

import random
from functools import lru_cache

import pytest

from algorithms import solve
from core import (
    Course, Department, ExamAssignment, Faculty, PenaltyWeights, Room, SolverConfig, Student,
    University, evaluate_schedule, generate_university, make_example,
)
from instances import HARD, STRESS, UNSOLVABLE
from reference import (
    LEGAL_SLOTS, SATURDAY_SLOTS, WEEKDAY_SLOTS, as_tuple, reference_penalty, reference_violations,
)

ALL = frozenset(LEGAL_SLOTS)
EPS = 1e-6
LOCAL = ("hill_climbing", "simulated_annealing")
CATALOG = {**STRESS, **HARD, **UNSOLVABLE}


@lru_cache(maxsize=None)
def university(name, seed=0):
    return generate_university(CATALOG[name], seed=seed)


@lru_cache(maxsize=None)
def greedy(name, seed=0):
    # The large instance needs Saturday; fewer weekday attempts keep the test fast.
    attempts = 2 if name == "large" else SolverConfig().greedy_attempts
    return solve(university(name, seed), SolverConfig(algorithm="greedy", seed=seed, greedy_attempts=attempts))


def one_cohort(course_count, *, students=1, rooms=(10,), invigilators=1):
    """Every student takes every course, so all exams conflict pairwise."""
    return University(
        (Faculty(0, "F", invigilators),), (Department(0, "D", 0),),
        tuple(Course(i, f"C{i}", 0, 1, 2 + i % 5) for i in range(course_count)),
        tuple(Student(i, 0, 1, tuple(range(course_count))) for i in range(students)),
        tuple(Room(i, f"R{i}", c) for i, c in enumerate(rooms)),
    )


# --------------------------------------------------------------------------- contract checks


def assert_valid_schedule(uni, schedule):
    schedule = dict(schedule)
    assert set(schedule) == set(uni.courses_by_id)
    assert not reference_violations(uni, schedule, require_complete=True, allowed=ALL)


def assert_success(uni, config, result):
    assert result.success, result.message
    assert result.elapsed_seconds >= 0 and result.evaluated_solutions >= 0
    assert_valid_schedule(uni, result.schedule)
    with pytest.raises(TypeError):
        result.schedule[next(iter(result.schedule))] = ExamAssignment(0, (0,))

    raw, _, total = reference_penalty(uni, dict(result.schedule), config.weights)
    assert as_tuple(result.final_penalty.raw) == raw
    assert result.final_penalty.total == pytest.approx(total)
    assert result.initial_penalty is not None

    if config.algorithm == "greedy":
        assert result.initial_penalty == result.final_penalty
        return
    if config.initial_schedule is not None:
        start = dict(config.initial_schedule)
        assert result.initial_penalty == evaluate_schedule(uni, start, config.weights)
        assert result.evaluated_solutions <= config.iterations
        if not any(a.timeslot_id in SATURDAY_SLOTS for a in start.values()):
            assert all(a.timeslot_id in WEEKDAY_SLOTS for a in result.schedule.values())
    assert result.final_penalty.total <= result.initial_penalty.total + EPS
    assert_history(uni, config, result)


def assert_history(uni, config, result):
    history = result.history
    assert [step.iteration for step in history] == list(range(config.iterations + 1))
    assert history[0].current_penalty == pytest.approx(result.initial_penalty.total)
    assert history[0].best_penalty == pytest.approx(result.initial_penalty.total)
    assert history[-1].best_penalty == pytest.approx(result.final_penalty.total)
    for previous, step in zip(history, history[1:]):
        assert step.best_penalty <= previous.best_penalty + EPS
        assert step.best_penalty <= step.current_penalty + EPS
        if config.algorithm == "hill_climbing":
            assert step.current_penalty <= previous.current_penalty + EPS
    for step in history:
        expected_snapshot = bool(config.snapshot_interval) and step.iteration % config.snapshot_interval == 0
        assert (step.schedule is not None) == expected_snapshot
        if step.schedule is not None:
            assert_valid_schedule(uni, step.schedule)
            rescored = reference_penalty(uni, dict(step.schedule), config.weights)[2]
            assert rescored == pytest.approx(step.current_penalty)


def assert_failure(result):
    assert not result.success
    assert result.schedule is None
    assert result.initial_penalty is None and result.final_penalty is None
    assert result.message


# --------------------------------------------------------------------------- level 1: hand-built


def test_example_greedy_and_local_search():
    uni, start = make_example()
    config = SolverConfig(algorithm="greedy")
    assert_success(uni, config, solve(uni, config))
    for algorithm in LOCAL:
        config = SolverConfig(algorithm=algorithm, iterations=200, snapshot_interval=10, initial_schedule=start)
        assert_success(uni, config, solve(uni, config))


@pytest.mark.parametrize(("exam_count", "saturday_exams"), [(1, 0), (10, 0), (38, 0), (39, 1), (46, 8)])
def test_clique_uses_saturday_only_when_weekdays_run_out(exam_count, saturday_exams):
    uni = one_cohort(exam_count)
    config = SolverConfig(algorithm="greedy", greedy_attempts=2)
    result = solve(uni, config)
    assert_success(uni, config, result)
    assert result.final_penalty.raw.saturday_exams == saturday_exams
    assert len({a.timeslot_id for a in result.schedule.values()}) == exam_count


def test_clique_larger_than_calendar_fails():
    uni = one_cohort(47)
    assert_failure(solve(uni, SolverConfig(algorithm="greedy", greedy_attempts=2)))


def test_two_rooms_two_invigilators_split_every_exam():
    uni = one_cohort(5, students=15, rooms=(10, 10), invigilators=2)
    config = SolverConfig(algorithm="greedy")
    result = solve(uni, config)
    assert_success(uni, config, result)
    assert all(len(a.room_ids) == 2 for a in result.schedule.values())
    assert result.final_penalty.raw.squared_room_split == 5


def test_split_blocked_by_invigilators_fails_without_search():
    uni = one_cohort(3, students=15, rooms=(10, 10), invigilators=1)
    result = solve(uni, SolverConfig(algorithm="greedy"))
    assert_failure(result)
    assert result.evaluated_solutions == 0


def test_shared_rooms_force_parallel_exams_apart():
    # Two departments of one faculty, one room, one invigilator: one exam per slot.
    uni = University(
        (Faculty(0, "F", 1),), (Department(0, "A", 0), Department(1, "B", 0)),
        tuple(Course(i, f"C{i}", i % 2, 1, 2) for i in range(40)),
        (Student(0, 0, 1, tuple(range(0, 40, 2))), Student(1, 1, 1, tuple(range(1, 40, 2)))),
        (Room(0, "R", 5),),
    )
    config = SolverConfig(algorithm="greedy", greedy_attempts=2)
    result = solve(uni, config)
    assert_success(uni, config, result)
    assert len({a.timeslot_id for a in result.schedule.values()}) == 40
    assert result.final_penalty.raw.saturday_exams == 2


# --------------------------------------------------------------------------- level 2: greedy on the catalog


@pytest.mark.parametrize("seed", range(3))
@pytest.mark.parametrize("name", [n for n in STRESS if n != "large"])
def test_greedy_solves_stress_instances(name, seed):
    assert_success(university(name, seed), SolverConfig(algorithm="greedy", seed=seed), greedy(name, seed))


@pytest.mark.parametrize("name", ["tiny", "small", "default", "heavy_carryover", "scarce_invigilators",
                                  "fewer_rooms", "crowded"])
def test_greedy_stays_on_weekdays_when_it_can(name):
    assert greedy(name).final_penalty.raw.saturday_exams == 0


def test_greedy_opens_saturday_on_tight_rooms():
    result = greedy("few_small_rooms", 0)
    assert result.final_penalty.raw.saturday_exams > 0
    assert "Saturday" in result.message


# --------------------------------------------------------------------------- level 3: local search


@pytest.mark.parametrize("seed", range(3))
@pytest.mark.parametrize("algorithm", LOCAL)
@pytest.mark.parametrize("name", ["tiny", "small", "default", "heavy_carryover", "scarce_invigilators",
                                  "crowded", "few_small_rooms"])
def test_local_search_from_shared_start(name, algorithm, seed):
    uni, start = university(name), greedy(name).schedule
    config = SolverConfig(algorithm=algorithm, seed=seed, iterations=300, snapshot_interval=50,
                          initial_schedule=start)
    result = solve(uni, config)
    assert_success(uni, config, result)
    assert result.initial_penalty == greedy(name).final_penalty


@pytest.mark.parametrize("algorithm", LOCAL)
def test_long_run_keeps_the_tracked_penalty_exact(algorithm):
    uni, start = university("default"), greedy("default").schedule
    config = SolverConfig(algorithm=algorithm, seed=1, iterations=4000, snapshot_interval=400,
                          initial_schedule=start)
    result = solve(uni, config)
    assert_success(uni, config, result)
    assert result.final_penalty.total < result.initial_penalty.total


@pytest.mark.parametrize("algorithm", LOCAL)
def test_custom_float_weights_are_used_everywhere(algorithm):
    weights = PenaltyWeights(3.7, 11.1, 2.5, 42.0,
                             preparation_days_by_credit=(0, 1, 1, 3, 4))
    uni = university("small")
    start = solve(uni, SolverConfig(weights=weights)).schedule
    config = SolverConfig(algorithm=algorithm, iterations=500, snapshot_interval=100, weights=weights,
                          initial_schedule=start)
    assert_success(uni, config, solve(uni, config))


def test_hot_annealing_wanders_but_returns_the_best():
    uni, start = university("default"), greedy("default").schedule
    config = SolverConfig(algorithm="simulated_annealing", iterations=500, initial_temperature=1e6,
                          cooling_rate=0.999999, minimum_temperature=1e5, snapshot_interval=100,
                          initial_schedule=start)
    result = solve(uni, config)
    assert_success(uni, config, result)
    assert max(step.current_penalty for step in result.history) > result.initial_penalty.total


@pytest.mark.parametrize("algorithm", LOCAL)
def test_zero_weights_keep_the_start(algorithm):
    uni, start = university("small"), greedy("small").schedule
    config = SolverConfig(algorithm=algorithm, iterations=300, weights=PenaltyWeights(0, 0, 0, 0),
                          initial_schedule=start)
    result = solve(uni, config)
    assert_success(uni, config, result)
    assert dict(result.schedule) == dict(start)
    assert result.final_penalty.total == 0


@pytest.mark.parametrize("algorithm", LOCAL)
def test_zero_iterations_return_the_start(algorithm):
    uni, start = university("default"), greedy("default").schedule
    config = SolverConfig(algorithm=algorithm, iterations=0, initial_schedule=start)
    result = solve(uni, config)
    assert_success(uni, config, result)
    assert dict(result.schedule) == dict(start) and len(result.history) == 1


@pytest.mark.parametrize("algorithm", LOCAL)
def test_local_search_moves_a_saturday_exam_back(algorithm):
    uni = university("tiny")
    start = dict(greedy("tiny").schedule)
    course_id = next(iter(start))
    start[course_id] = ExamAssignment(min(SATURDAY_SLOTS), start[course_id].room_ids)
    config = SolverConfig(algorithm=algorithm, iterations=3000, initial_schedule=start)
    result = solve(uni, config)
    assert_success(uni, config, result)
    assert result.initial_penalty.raw.saturday_exams == 1
    assert result.final_penalty.raw.saturday_exams == 0


@pytest.mark.parametrize("algorithm", LOCAL)
def test_local_search_without_a_start_runs_greedy_first(algorithm):
    uni = university("small")
    config = SolverConfig(algorithm=algorithm, iterations=200)
    result = solve(uni, config)
    assert_success(uni, config, result)
    assert result.initial_penalty == greedy("small").final_penalty


# --------------------------------------------------------------------------- level 4: determinism


@pytest.mark.parametrize("algorithm", ["greedy", *LOCAL])
def test_same_seed_same_result_regardless_of_global_random(algorithm):
    uni = university("default")
    start = None if algorithm == "greedy" else greedy("default").schedule
    config = SolverConfig(algorithm=algorithm, seed=7, iterations=300, initial_schedule=start)
    random.seed(1)
    first = solve(uni, config)
    random.seed(2)
    second = solve(uni, config)
    assert dict(first.schedule) == dict(second.schedule)
    assert [(s.current_penalty, s.best_penalty) for s in first.history] == \
           [(s.current_penalty, s.best_penalty) for s in second.history]
    assert first.evaluated_solutions == second.evaluated_solutions


def test_annealing_seeds_explore_differently():
    uni, start = university("default"), greedy("default").schedule
    paths = set()
    for seed in range(4):
        config = SolverConfig(algorithm="simulated_annealing", seed=seed, iterations=300,
                              initial_schedule=start, snapshot_interval=25)
        result = solve(uni, config)
        assert_success(uni, config, result)
        paths.add(tuple(tuple(sorted(step.schedule.items()))
                        for step in result.history if step.schedule is not None))
    assert len(paths) > 1


# --------------------------------------------------------------------------- level 5: bad input


def invalid_starts():
    uni, start = university("default"), dict(greedy("default").schedule)
    missing = dict(start)
    missing.pop(next(iter(missing)))
    a, b = next((a, b) for a in start for b in uni.conflicts_by_course[a])
    conflict = dict(start)
    conflict[b] = ExamAssignment(start[a].timeslot_id, start[b].room_ids)
    closed = dict(start)
    closed[a] = ExamAssignment(17, start[a].room_ids)
    return {
        "empty": {}, "missing": missing, "student_conflict": conflict, "closed_slot": closed,
        "other_university": make_example()[1],
        "unknown_course": {**start, 10_000: ExamAssignment(0, (0,))},
    }


@pytest.mark.parametrize("algorithm", LOCAL)
@pytest.mark.parametrize("kind", ["empty", "missing", "student_conflict", "closed_slot",
                                  "other_university", "unknown_course"])
def test_invalid_start_is_reported_not_raised(kind, algorithm):
    start = invalid_starts()[kind]
    result = solve(university("default"), SolverConfig(algorithm=algorithm, initial_schedule=start))
    assert_failure(result)


@pytest.mark.parametrize("algorithm", LOCAL)
def test_start_is_not_modified(algorithm):
    uni, start = university("default"), greedy("default").schedule
    before = dict(start)
    solve(uni, SolverConfig(algorithm=algorithm, iterations=300, initial_schedule=start))
    assert dict(start) == before


# --------------------------------------------------------------------------- level 6: unsolvable and hard


@pytest.mark.parametrize(("algorithm", "seed"), [("greedy", 0), ("greedy", 1), ("greedy", 2),
                                                 ("hill_climbing", 0), ("simulated_annealing", 1)])
@pytest.mark.parametrize("name", sorted(UNSOLVABLE))
def test_unsolvable_instances_report_failure(name, algorithm, seed):
    config = SolverConfig(algorithm=algorithm, seed=seed, greedy_attempts=2, iterations=50)
    assert_failure(solve(university(name, seed), config))


@pytest.mark.parametrize("name", sorted(HARD))
def test_hard_instances_succeed_validly_or_fail_cleanly(name):
    uni = university(name)
    config = SolverConfig(algorithm="greedy", greedy_attempts=3)
    result = solve(uni, config)
    if result.success:
        assert_success(uni, config, result)
    else:
        assert_failure(result)
        assert "does not prove" in result.message


# --------------------------------------------------------------------------- level 7: large


def test_large_instance_end_to_end():
    uni = university("large")
    result = greedy("large")
    assert_success(uni, SolverConfig(algorithm="greedy", greedy_attempts=2), result)
    assert result.final_penalty.raw.saturday_exams > 0
    config = SolverConfig(algorithm="simulated_annealing", iterations=500, snapshot_interval=250,
                          initial_schedule=result.schedule)
    assert_success(uni, config, solve(uni, config))
