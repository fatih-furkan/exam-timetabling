"""Room allocation, neighbourhood and solver behaviour through the shared core API."""

from random import Random

import pytest

from algorithms import solve
from algorithms.common import is_valid_change, penalty_delta
from algorithms.greedy import construct_schedule
from algorithms.neighbors import move, random_neighbor, reallocate, swap
from algorithms.room_allocator import min_room_count, room_options, unplaceable_courses
from core import (
    Course, Department, ExamAssignment, Faculty, PenaltyWeights, Room, SolverConfig, Student,
    University, UniversityConfig, evaluate_schedule, generate_university, make_example,
    validate_schedule,
)


@pytest.fixture(scope="module")
def university():
    return generate_university(UniversityConfig(), seed=42)


@pytest.fixture(scope="module")
def greedy_result(university):
    return solve(university, SolverConfig(algorithm="greedy", seed=3))


def is_complete_and_valid(university, schedule, allowed=None):
    return validate_schedule(
        university, schedule, require_complete=True,
        allowed_timeslot_ids=university.weekday_timeslot_ids if allowed is None else allowed,
    ).is_valid


def one_cohort(course_count, *, students=1, rooms=(10,), invigilators=1):
    """One department, one year, every student takes every course."""
    courses = tuple(Course(index, f"C{index}", 0, 1, 2) for index in range(course_count))
    return University(
        faculties=(Faculty(0, "F", invigilators),),
        departments=(Department(0, "D", 0),),
        courses=courses,
        students=tuple(
            Student(index, 0, 1, tuple(range(course_count))) for index in range(students)
        ),
        rooms=tuple(Room(index, f"R{index}", capacity) for index, capacity in enumerate(rooms)),
    )


# Room allocation

def test_room_options_split_an_exam_larger_than_any_room():
    university, _ = make_example()
    assert room_options(university, 0, [0, 1], max_rooms=2) == [(0, 1)]
    assert room_options(university, 0, [0, 1], max_rooms=1) == []
    assert room_options(university, 0, [0], max_rooms=2) == []


def test_room_options_prefer_fewer_rooms_then_fewer_empty_seats():
    university = one_cohort(1, students=50, rooms=(30, 30, 45, 60, 120), invigilators=3)
    options = room_options(university, 0, [0, 1, 2, 3, 4], max_rooms=3)
    assert options[:2] == [(3,), (4,)]
    sizes = [len(option) for option in options]
    assert sizes == sorted(sizes) and 2 in sizes
    assert (0, 1) in options


def test_room_options_never_contain_a_redundant_room(university):
    free_rooms = [room.id for room in university.rooms]
    capacity = {room.id: room.capacity for room in university.rooms}
    for course_id in university.courses_by_id:
        need = university.student_count_by_course[course_id]
        for option in room_options(university, course_id, free_rooms, max_rooms=4):
            total = sum(capacity[room_id] for room_id in option)
            assert total >= need
            assert all(total - capacity[room_id] < need for room_id in option)


def test_unplaceable_courses_respect_capacity_and_invigilators():
    assert min_room_count(one_cohort(1, students=25, rooms=(10, 10)), 0) is None
    assert unplaceable_courses(one_cohort(1, students=25, rooms=(10, 10))) == [0]
    assert unplaceable_courses(one_cohort(1, students=15, rooms=(10, 10), invigilators=1)) == [0]
    assert unplaceable_courses(one_cohort(1, students=15, rooms=(10, 10), invigilators=2)) == []


# Shared helpers and neighbourhood

def test_penalty_delta_matches_full_evaluation(university, greedy_result):
    schedule = dict(greedy_result.schedule)
    weights = PenaltyWeights()
    rng = Random(0)
    slots = sorted(university.weekday_timeslot_ids)
    checked = 0
    while checked < 40:
        neighbor = random_neighbor(university, schedule, slots, rng)
        if neighbor is None:
            continue
        expected = (
            evaluate_schedule(university, neighbor.schedule, weights).total
            - evaluate_schedule(university, schedule, weights).total
        )
        assert penalty_delta(university, schedule, neighbor.schedule, neighbor.changed, weights) == (
            pytest.approx(expected)
        )
        schedule = neighbor.schedule
        checked += 1


def test_local_validation_agrees_with_full_validation(university, greedy_result):
    schedule = dict(greedy_result.schedule)
    allowed = university.weekday_timeslot_ids
    first, second = 0, 1
    for slot_id in sorted(allowed):
        candidate = dict(schedule)
        candidate[first] = ExamAssignment(slot_id, schedule[first].room_ids)
        local = is_valid_change(university, candidate, (first,), allowed)
        assert local == is_complete_and_valid(university, candidate)
    candidate = dict(schedule)
    candidate[first], candidate[second] = schedule[second], schedule[first]
    assert is_valid_change(university, candidate, (first, second), allowed) == (
        is_complete_and_valid(university, candidate)
    )


def test_operations_do_not_mutate_their_input(university, greedy_result):
    schedule = dict(greedy_result.schedule)
    before = dict(schedule)
    rng = Random(1)
    other_slot = next(
        slot for slot in sorted(university.weekday_timeslot_ids) if slot != schedule[0].timeslot_id
    )
    other_course = next(
        course for course, assignment in schedule.items()
        if assignment.timeslot_id != schedule[0].timeslot_id
    )
    move(university, schedule, 0, other_slot)
    swap(university, schedule, 0, other_course)
    reallocate(university, schedule, 0, rng)
    for _ in range(50):
        random_neighbor(university, schedule, sorted(university.weekday_timeslot_ids), rng)
    assert schedule == before


def test_move_and_swap_change_only_the_named_exams(university, greedy_result):
    schedule = dict(greedy_result.schedule)
    original_slot = schedule[0].timeslot_id
    target = next(slot for slot in sorted(university.weekday_timeslot_ids) if slot != original_slot)
    moved = move(university, schedule, 0, target)
    if moved is not None:
        assert moved[0].timeslot_id == target
        assert {course for course in schedule if moved[course] != schedule[course]} <= {0}
    assert move(university, schedule, 0, original_slot) is None

    other = next(course for course, a in schedule.items() if a.timeslot_id != original_slot)
    swapped = swap(university, schedule, 0, other)
    if swapped is not None:
        assert swapped[0].timeslot_id == schedule[other].timeslot_id
        assert swapped[other].timeslot_id == original_slot
        assert {course for course in schedule if swapped[course] != schedule[course]} <= {0, other}


def test_random_neighbors_are_always_valid(university, greedy_result):
    schedule = dict(greedy_result.schedule)
    rng = Random(5)
    slots = sorted(university.weekday_timeslot_ids)
    seen = set()
    for _ in range(300):
        neighbor = random_neighbor(university, schedule, slots, rng)
        if neighbor is None:
            continue
        seen.add(neighbor.operation)
        assert is_complete_and_valid(university, neighbor.schedule)
        schedule = neighbor.schedule
    assert seen == {"move", "swap", "reallocate"}


# Greedy

def test_greedy_returns_a_complete_valid_weekday_schedule(university, greedy_result):
    assert greedy_result.success
    assert is_complete_and_valid(university, greedy_result.schedule)
    assert greedy_result.final_penalty == evaluate_schedule(
        university, greedy_result.schedule, PenaltyWeights()
    )
    assert greedy_result.initial_penalty == greedy_result.final_penalty
    assert greedy_result.evaluated_solutions > 0
    assert greedy_result.history[-1].iteration == len(university.courses)
    assert greedy_result.history[-1].current_penalty == pytest.approx(greedy_result.final_penalty.total)


def test_greedy_on_the_example_splits_the_large_exam():
    university, _ = make_example()
    result = solve(university, SolverConfig(algorithm="greedy"))
    assert result.success
    assert is_complete_and_valid(university, result.schedule)
    assert len(result.schedule[0].room_ids) == 2


def test_same_seed_gives_the_same_schedule(university):
    first = solve(university, SolverConfig(algorithm="simulated_annealing", seed=9, iterations=200))
    second = solve(university, SolverConfig(algorithm="simulated_annealing", seed=9, iterations=200))
    assert first.schedule == second.schedule
    assert [step.current_penalty for step in first.history] == [
        step.current_penalty for step in second.history
    ]


def test_randomized_greedy_restarts_differ(university):
    allowed = university.weekday_timeslot_ids
    weights = PenaltyWeights()
    first = construct_schedule(university, allowed, weights, Random(1))
    second = construct_schedule(university, allowed, weights, Random(2))
    assert first.schedule is not None and second.schedule is not None
    assert first.schedule != second.schedule


def test_saturday_opens_only_after_weekday_attempts_fail():
    university = one_cohort(39)
    result = solve(university, SolverConfig(algorithm="greedy", greedy_attempts=2))
    assert result.success
    assert "Saturday" in result.message
    assert result.final_penalty.raw.saturday_exams == 1
    assert is_complete_and_valid(university, result.schedule, university.all_timeslot_ids)

    weekday_only = solve(one_cohort(38), SolverConfig(algorithm="greedy", greedy_attempts=2))
    assert weekday_only.success
    assert weekday_only.final_penalty.raw.saturday_exams == 0


def test_greedy_reports_a_failed_search():
    too_many_exams = solve(one_cohort(47), SolverConfig(algorithm="greedy", greedy_attempts=2))
    assert not too_many_exams.success
    assert too_many_exams.schedule is None and too_many_exams.final_penalty is None
    assert "does not prove" in too_many_exams.message

    too_large = solve(one_cohort(1, students=25, rooms=(10, 10)), SolverConfig(algorithm="greedy"))
    assert not too_large.success
    assert too_large.evaluated_solutions == 0


# Local search

@pytest.mark.parametrize("algorithm", ["hill_climbing", "simulated_annealing"])
def test_local_search_returns_a_valid_schedule_no_worse_than_the_start(
    university, greedy_result, algorithm
):
    result = solve(university, SolverConfig(
        algorithm=algorithm, seed=4, iterations=600, initial_schedule=greedy_result.schedule
    ))
    assert result.success
    assert is_complete_and_valid(university, result.schedule)
    assert result.initial_penalty == greedy_result.final_penalty
    assert result.final_penalty.total <= result.initial_penalty.total
    assert result.final_penalty.total == pytest.approx(result.history[-1].best_penalty)
    assert len(result.history) == 601
    best = [step.best_penalty for step in result.history]
    assert best == sorted(best, reverse=True)


def test_hill_climbing_never_accepts_a_worse_schedule(university, greedy_result):
    result = solve(university, SolverConfig(
        algorithm="hill_climbing", seed=2, iterations=400, initial_schedule=greedy_result.schedule
    ))
    current = [step.current_penalty for step in result.history]
    assert current == sorted(current, reverse=True)
    assert result.final_penalty.total < result.initial_penalty.total


def test_simulated_annealing_can_accept_worse_schedules(university, greedy_result):
    result = solve(university, SolverConfig(
        algorithm="simulated_annealing", seed=2, iterations=400, initial_temperature=1_000,
        cooling_rate=0.999, minimum_temperature=1, initial_schedule=greedy_result.schedule,
    ))
    current = [step.current_penalty for step in result.history]
    assert any(later > earlier for earlier, later in zip(current, current[1:]))
    assert result.final_penalty.total <= min(current) + 1e-6


def test_initial_schedule_is_not_modified(university, greedy_result):
    initial = dict(greedy_result.schedule)
    config = SolverConfig(algorithm="hill_climbing", iterations=100, initial_schedule=initial)
    solve(university, config)
    assert dict(config.initial_schedule) == initial == dict(greedy_result.schedule)


def test_invalid_initial_schedule_is_reported(university, greedy_result):
    partial = dict(greedy_result.schedule)
    del partial[0]
    result = solve(university, SolverConfig(algorithm="hill_climbing", initial_schedule=partial))
    assert not result.success
    assert result.schedule is None
    assert "missing_course" in result.message


def test_snapshots_follow_the_interval(university, greedy_result):
    result = solve(university, SolverConfig(
        algorithm="simulated_annealing", iterations=100, snapshot_interval=25,
        initial_schedule=greedy_result.schedule,
    ))
    with_snapshot = [step.iteration for step in result.history if step.schedule is not None]
    assert with_snapshot == [0, 25, 50, 75, 100]
    for step in result.history:
        if step.schedule is not None:
            assert is_complete_and_valid(university, step.schedule)


def test_local_search_may_use_saturday_only_if_the_start_does():
    university = one_cohort(39)
    start = solve(university, SolverConfig(algorithm="greedy", greedy_attempts=1)).schedule
    result = solve(university, SolverConfig(
        algorithm="simulated_annealing", seed=1, iterations=300, initial_schedule=start
    ))
    assert result.success
    assert is_complete_and_valid(university, result.schedule, university.all_timeslot_ids)

    weekday_university = one_cohort(10)
    weekday_start = solve(weekday_university, SolverConfig(algorithm="greedy")).schedule
    weekday_result = solve(weekday_university, SolverConfig(
        algorithm="simulated_annealing", seed=1, iterations=300, initial_temperature=10_000,
        cooling_rate=0.999, minimum_temperature=1_000, initial_schedule=weekday_start,
        snapshot_interval=1,
    ))
    assert weekday_result.final_penalty.raw.saturday_exams == 0
    for step in weekday_result.history:
        assert is_complete_and_valid(weekday_university, step.schedule)
