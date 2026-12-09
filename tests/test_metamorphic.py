"""Metamorphic tests: transform the input and check how validation and penalty must change."""

from dataclasses import replace
from random import Random

import pytest

from core import (
    ExamAssignment, Faculty, PenaltyWeights, Room, Student, evaluate_schedule, generate_university,
    validate_schedule,
)
from instances import STRESS
from reference import LEGAL_SLOTS, WEEKDAY_SLOTS, as_tuple, core_violations, random_schedule

ALL = frozenset(LEGAL_SLOTS)
WEEK_ONE = sorted(slot for slot in LEGAL_SLOTS if slot < 28)
SEEDS = range(12)
NAMES = ["tiny", "small", "default"]


def violations(university, schedule, *, complete=False, allowed=ALL):
    return core_violations(validate_schedule(
        university, schedule, require_complete=complete, allowed_timeslot_ids=allowed,
    ))


def penalty(university, schedule, weights=PenaltyWeights()):
    return evaluate_schedule(university, schedule, weights)


def instance(name, seed, **schedule_options):
    rng = Random(seed)
    university = generate_university(STRESS[name], seed=seed)
    options = {"slot_pool": rng.sample(sorted(LEGAL_SLOTS), 6), "coverage": 0.9, **schedule_options}
    return rng, university, random_schedule(university, rng, **options)


def leq(smaller, larger):
    return all(count <= larger[key] for key, count in smaller.items())


@pytest.mark.parametrize("seed", SEEDS)
@pytest.mark.parametrize("name", NAMES)
def test_shifting_everything_by_one_week_changes_nothing(name, seed):
    _, university, schedule = instance(name, seed, slot_pool=WEEK_ONE)
    shifted = {c: ExamAssignment(a.timeslot_id + 28, a.room_ids) for c, a in schedule.items()}
    assert penalty(university, shifted) == penalty(university, schedule)
    original = {key: count for key, count in violations(university, schedule).items()}
    shift_back = {}
    for key, count in violations(university, shifted).items():
        code = key[0]
        if code in ("room_conflict", "invigilator_limit"):
            key = (code, key[1] - 28, key[2])
        elif code in ("student_conflict", "disallowed_timeslot"):
            key = (*key[:2], key[2] - 28)
        shift_back[key] = count
    assert shift_back == original


@pytest.mark.parametrize("seed", SEEDS)
@pytest.mark.parametrize("name", NAMES)
def test_insertion_order_is_irrelevant(name, seed):
    rng, university, schedule = instance(name, seed, noise=0.2)
    items = list(schedule.items())
    rng.shuffle(items)
    shuffled = dict(items)
    assert violations(university, shuffled, complete=True) == violations(university, schedule, complete=True)
    clean = {c: a for c, a in schedule.items() if c in university.courses_by_id}
    clean = {c: a for c, a in clean.items() if a.room_ids and a.timeslot_id in LEGAL_SLOTS}
    shuffled_clean = dict(sorted(clean.items(), reverse=True))
    assert penalty(university, shuffled_clean) == penalty(university, clean)


@pytest.mark.parametrize("seed", SEEDS)
def test_penalty_is_linear_in_the_weights(seed):
    rng, university, schedule = instance("small", seed)
    base = penalty(university, schedule)
    factor = rng.uniform(0.1, 10)
    scaled_weights = PenaltyWeights(*(w * factor for w in (10, 2, 3, 1, 100)))
    scaled = penalty(university, schedule, scaled_weights)
    assert scaled.raw == base.raw
    assert scaled.total == pytest.approx(base.total * factor)
    for index in range(5):
        unit = [0] * 5
        unit[index] = 1
        assert penalty(university, schedule, PenaltyWeights(*unit)).total == as_tuple(base.raw)[index]


@pytest.mark.parametrize("seed", SEEDS)
@pytest.mark.parametrize("name", NAMES)
def test_duplicating_every_student_doubles_student_terms(name, seed):
    _, university, schedule = instance(name, seed)
    offset = len(university.students)
    doubled = replace(university, students=university.students + tuple(
        replace(student, id=student.id + offset) for student in university.students
    ))
    before, after = as_tuple(penalty(university, schedule).raw), as_tuple(penalty(doubled, schedule).raw)
    assert after[:3] == tuple(2 * value for value in before[:3])
    assert after[3:] == before[3:]
    assert all(doubled.student_count_by_course[c] == 2 * university.student_count_by_course[c]
               for c in university.courses_by_id)


@pytest.mark.parametrize("seed", SEEDS)
@pytest.mark.parametrize("name", NAMES)
def test_renaming_rooms_changes_nothing(name, seed):
    rng, university, schedule = instance(name, seed, noise=0.2)
    new_ids = rng.sample(range(500, 600), len(university.rooms))
    mapping = {room.id: new for room, new in zip(university.rooms, new_ids)}
    renamed = replace(university, rooms=tuple(
        Room(mapping[room.id], room.name, room.capacity) for room in reversed(university.rooms)
    ))
    moved = {c: ExamAssignment(a.timeslot_id, tuple(mapping.get(r, r) for r in a.room_ids))
             for c, a in schedule.items()}
    back = {}
    inverse = {new: old for old, new in mapping.items()}
    for key, count in violations(renamed, moved, complete=True).items():
        code = key[0]
        if code == "room_conflict":
            key = (code, key[1], inverse[key[2]])
        elif code in ("duplicate_room", "unknown_room"):
            key = (code, key[1], inverse.get(key[2], key[2]))
        back[key] = count
    assert back == violations(university, schedule, complete=True)


@pytest.mark.parametrize("seed", SEEDS)
@pytest.mark.parametrize("name", NAMES)
def test_removing_exams_never_adds_violations_or_penalty(name, seed):
    rng, university, schedule = instance(name, seed, noise=0.2)
    subset = {c: a for c, a in schedule.items() if rng.random() < 0.6}
    assert leq(violations(university, subset), violations(university, schedule))
    clean = {c: a for c, a in schedule.items() if c in university.courses_by_id
             and a.timeslot_id in LEGAL_SLOTS}
    clean_subset = {c: a for c, a in clean.items() if c in subset}
    full, part = as_tuple(penalty(university, clean).raw), as_tuple(penalty(university, clean_subset).raw)
    assert all(p <= f for p, f in zip(part, full))


@pytest.mark.parametrize("seed", SEEDS)
@pytest.mark.parametrize("name", NAMES)
def test_complete_validation_only_adds_missing_courses(name, seed):
    _, university, schedule = instance(name, seed, coverage=0.5, noise=0.2)
    partial = violations(university, schedule, complete=False)
    complete = violations(university, schedule, complete=True)
    missing = {("missing_course", c) for c in university.courses_by_id if c not in schedule}
    assert complete - partial == {key: 1 for key in missing}
    assert leq(partial, complete)


@pytest.mark.parametrize("seed", SEEDS)
@pytest.mark.parametrize("name", NAMES)
def test_more_resources_or_slots_never_add_violations(name, seed):
    _, university, schedule = instance(name, seed, noise=0.1)
    base = violations(university, schedule, allowed=WEEKDAY_SLOTS)
    assert leq(violations(university, schedule, allowed=ALL), base)
    extra_rooms = replace(university, rooms=university.rooms + tuple(
        Room(900 + i, f"Extra {i}", 500) for i in range(3)
    ))
    assert violations(extra_rooms, schedule, allowed=WEEKDAY_SLOTS) == base
    more_staff = replace(university, faculties=tuple(
        Faculty(f.id, f.name, f.invigilator_count + 2) for f in university.faculties
    ))
    relaxed = violations(more_staff, schedule, allowed=WEEKDAY_SLOTS)
    assert leq(relaxed, base)
    assert {k for k in base - relaxed if k[0] != "invigilator_limit"} == set()


@pytest.mark.parametrize("seed", SEEDS)
@pytest.mark.parametrize("name", NAMES)
def test_adding_a_student_never_removes_violations_or_penalty(name, seed):
    rng, university, schedule = instance(name, seed, noise=0.1)
    template = rng.choice(university.students)
    newcomer = Student(len(university.students), template.department_id, template.year, template.course_ids)
    bigger = replace(university, students=university.students + (newcomer,))
    assert leq(violations(university, schedule), violations(bigger, schedule))
    clean = {c: a for c, a in schedule.items() if c in university.courses_by_id
             and a.timeslot_id in LEGAL_SLOTS}
    before, after = as_tuple(penalty(university, clean).raw), as_tuple(penalty(bigger, clean).raw)
    assert all(b <= a for b, a in zip(before, after))


@pytest.mark.parametrize("seed", range(5))
def test_validation_and_penalty_are_pure(seed):
    _, university, schedule = instance("default", seed, noise=0.2)
    frozen_schedule = dict(schedule)
    frozen_indexes = (dict(university.student_count_by_course), dict(university.conflict_weights),
                      dict(university.conflicts_by_course))
    first = validate_schedule(university, schedule, require_complete=True, allowed_timeslot_ids=ALL)
    clean = {c: a for c, a in schedule.items() if c in university.courses_by_id
             and a.timeslot_id in LEGAL_SLOTS}
    first_penalty = penalty(university, clean)
    assert validate_schedule(university, schedule, require_complete=True, allowed_timeslot_ids=ALL) == first
    assert penalty(university, clean) == first_penalty
    assert schedule == frozen_schedule and list(schedule) == list(frozen_schedule)
    assert (dict(university.student_count_by_course), dict(university.conflict_weights),
            dict(university.conflicts_by_course)) == frozen_indexes
