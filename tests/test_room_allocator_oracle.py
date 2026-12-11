"""Room allocation against brute force over every room subset."""

from itertools import combinations
from random import Random

import pytest

from algorithms.room_allocator import min_room_count, room_options, unplaceable_courses
from core import Course, Department, Faculty, Room, Student, University, generate_university
from instances import STRESS, UNSOLVABLE
from reference import min_rooms_needed, necessary_condition_failures


def university_with(capacities, students):
    return University(
        (Faculty(0, "F", 9),), (Department(0, "D", 0),), (Course(0, "C", 0, 1, 2),),
        tuple(Student(i, 0, 1, (0,)) for i in range(students)),
        tuple(Room(i, f"R{i}", c) for i, c in enumerate(capacities)),
    )


def minimal_covers(uni, free, need, max_rooms):
    """Every subset that seats everyone and has no redundant room."""
    capacity = {room_id: uni.rooms_by_id[room_id].capacity for room_id in free}
    covers = []
    for size in range(1, min(max_rooms, len(free)) + 1):
        for subset in combinations(sorted(free), size):
            total = sum(capacity[r] for r in subset)
            if total >= need and all(total - capacity[r] < need for r in subset):
                covers.append(subset)
    return covers, capacity


@pytest.mark.parametrize("seed", range(150))
def test_room_options_match_brute_force(seed):
    rng = Random(seed)
    capacities = [rng.choice((10, 15, 20, 30, 45, 60)) for _ in range(rng.randint(1, 9))]
    need = rng.randint(1, sum(capacities) + 10)
    uni = university_with(capacities, need)
    free = rng.sample(range(len(capacities)), rng.randint(0, len(capacities)))
    max_rooms = rng.randint(0, 5)
    per_size = rng.randint(1, 5)
    options = room_options(uni, 0, free, max_rooms, per_size=per_size)
    best_only = room_options(uni, 0, free, max_rooms, per_size=1, smallest_only=True)
    covers, capacity = minimal_covers(uni, free, need, max_rooms)
    seats = lambda subset: sum(capacity[r] for r in subset) - need

    assert len(set(options)) == len(options)
    assert all(tuple(sorted(o)) == o for o in options)
    assert set(options) <= set(covers)
    keys = [(len(o), seats(o)) for o in options]
    assert keys == sorted(keys)
    assert best_only == options[:1]
    for size in {len(c) for c in covers}:
        best = sorted(seats(c) for c in covers if len(c) == size)[:per_size]
        assert sorted(seats(o) for o in options if len(o) == size) == best


def test_best_room_option_in_a_large_repeated_capacity_pool():
    uni = university_with([20, 23, 24, 25] * 10 + [50] * 3, students=68)
    free = list(range(40))  # the three 50-seat rooms are occupied
    covers, capacity = minimal_covers(uni, free, 68, 3)
    best = min(covers, key=lambda ids: (
        len(ids), sum(capacity[room_id] for room_id in ids),
        sorted(ids, key=lambda room_id: (-capacity[room_id], room_id)),
    ))
    assert room_options(uni, 0, free, 3, per_size=1, smallest_only=True) == [best]


@pytest.mark.parametrize("seed", range(3))
@pytest.mark.parametrize("name", ["default", "crowded", "few_small_rooms", "seats_exhausted",
                                  "split_needs_more_invigilators", "cohort_exceeds_all_rooms"])
def test_min_room_count_and_unplaceable_match_reference(name, seed):
    uni = generate_university({**STRESS, **UNSOLVABLE}[name], seed=seed)
    capacities = [room.capacity for room in uni.rooms]
    for course in uni.courses:
        assert min_room_count(uni, course.id) == min_rooms_needed(
            capacities, uni.student_count_by_course[course.id])
    blocked = set(unplaceable_courses(uni))
    expected = {int(f.split()[1]) for f in necessary_condition_failures(uni, uni.all_timeslot_ids)
                if f.startswith("course ")}
    assert blocked == expected
