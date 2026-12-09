"""Generator invariants over many seeds and configurations, from tiny to large."""

import random
from collections import Counter
from itertools import combinations

import pytest

from core import UniversityConfig, generate_university
from instances import HARD, STRESS, UNSOLVABLE

CONFIGS = {**STRESS, **HARD, **UNSOLVABLE}
SEEDS = range(4)


def cohort_courses(university, department_id, year):
    return {c.id for c in university.courses if c.department_id == department_id and c.year == year}


@pytest.mark.parametrize("seed", SEEDS)
@pytest.mark.parametrize("name", sorted(CONFIGS))
def test_structure_matches_config(name, seed):
    config = CONFIGS[name]
    university = generate_university(config, seed=seed)
    for items in (university.faculties, university.departments, university.courses,
                  university.students, university.rooms):
        assert [item.id for item in items] == list(range(len(items)))
    assert len(university.faculties) == config.faculty_count
    assert Counter(d.faculty_id for d in university.departments) == {
        f: config.departments_per_faculty for f in range(config.faculty_count)
    }
    assert tuple(room.capacity for room in university.rooms) == config.room_capacities
    low, high = config.invigilators_per_faculty
    assert all(low <= f.invigilator_count <= high for f in university.faculties)
    low, high = config.course_credits
    assert all(low <= c.credits <= high for c in university.courses)
    low, high = config.students_per_year
    for department in university.departments:
        for year in range(1, 5):
            assert len(cohort_courses(university, department.id, year)) == config.courses_per_year
            size = sum(s.department_id == department.id and s.year == year for s in university.students)
            assert low <= size <= high


@pytest.mark.parametrize("seed", SEEDS)
@pytest.mark.parametrize("name", sorted(CONFIGS))
def test_registrations_follow_the_enrollment_rules(name, seed):
    config = CONFIGS[name]
    university = generate_university(config, seed=seed)
    for student in university.students:
        own = cohort_courses(university, student.department_id, student.year)
        previous = cohort_courses(university, student.department_id, student.year - 1)
        carryovers = set(student.course_ids) - own
        assert own <= set(student.course_ids)
        assert carryovers <= previous
        assert len(carryovers) <= config.carryover_course_count[1]
        if carryovers:
            assert len(carryovers) >= min(config.carryover_course_count[0], len(previous))
        assert len(set(student.course_ids)) == len(student.course_ids)


@pytest.mark.parametrize("seed", SEEDS)
@pytest.mark.parametrize("name", ["small", "default", "heavy_carryover", "large"])
def test_derived_indexes_match_registrations(name, seed):
    university = generate_university(CONFIGS[name], seed=seed)
    pair_counts = Counter()
    for student in university.students:
        pair_counts.update(combinations(sorted(student.course_ids), 2))
    assert dict(university.conflict_weights) == dict(pair_counts)
    for course_id, neighbours in university.conflicts_by_course.items():
        assert course_id not in neighbours
        for other in neighbours:
            assert course_id in university.conflicts_by_course[other]
            left, right = university.courses_by_id[course_id], university.courses_by_id[other]
            assert left.department_id == right.department_id
            assert abs(left.year - right.year) <= 1
    total = sum(len(s.course_ids) for s in university.students)
    assert sum(university.student_count_by_course.values()) == total


def test_carryover_rate_matches_probability():
    config = UniversityConfig()
    eligible = carrying = 0
    counts = Counter()
    for seed in range(8):
        university = generate_university(config, seed=seed)
        for student in university.students:
            if student.year == 1:
                continue
            eligible += 1
            extra = len(student.course_ids) - config.courses_per_year
            carrying += extra > 0
            counts[extra] += 1
    rate = carrying / eligible
    standard_error = (0.15 * 0.85 / eligible) ** 0.5
    assert abs(rate - 0.15) < 5 * standard_error
    assert set(counts) == {0, 1, 2}
    assert counts[1] > 0.3 * carrying and counts[2] > 0.3 * carrying


def test_first_year_students_never_carry_over():
    university = generate_university(STRESS["heavy_carryover"], seed=0)
    for student in university.students:
        assert len(student.course_ids) == 6 + (2 if student.year > 1 else 0)


def test_credit_range_is_covered():
    university = generate_university(UniversityConfig(), seed=0)
    assert {c.credits for c in university.courses} == {2, 3, 4, 5, 6}


@pytest.mark.parametrize("name", sorted(CONFIGS))
def test_determinism_ignores_global_random_state(name):
    config = CONFIGS[name]
    random.seed(1)
    first = generate_university(config, seed=5)
    state = random.getstate()
    random.seed(2)
    random.random()
    second = generate_university(config, seed=5)
    assert first == second
    random.setstate(state)
    generate_university(config, seed=5)
    assert random.getstate() == state


def test_different_seeds_give_different_instances():
    universities = {generate_university(UniversityConfig(), seed=s) for s in range(10)}
    assert len(universities) == 10
