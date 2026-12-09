"""Named synthetic instances ordered from easy to hard.

STRESS instances pass the simple necessary feasibility checks in reference.py
and the Greedy solver finds a schedule for seeds 0-2. HARD instances also pass
the checks, but Greedy fails; their solvability is unknown. UNSOLVABLE instances
fail a necessary condition for seeds 0-2, so every solver must report failure.
"""

from core import UniversityConfig

DEFAULT_ROOMS = (30, 30, 45, 45, 60, 80, 100, 120)

STRESS = {
    "tiny": UniversityConfig(
        faculty_count=1, departments_per_faculty=1, courses_per_year=2, students_per_year=(1, 3),
        carryover_probability=0.5,
    ),
    "small": UniversityConfig(
        faculty_count=2, departments_per_faculty=2, courses_per_year=3, students_per_year=(5, 15),
        carryover_probability=0.3,
    ),
    "default": UniversityConfig(),
    "heavy_carryover": UniversityConfig(carryover_probability=1.0, carryover_course_count=(2, 2)),
    "scarce_invigilators": UniversityConfig(invigilators_per_faculty=(2, 2)),
    "fewer_rooms": UniversityConfig(room_capacities=(45, 60, 80, 100, 120)),
    "crowded": UniversityConfig(students_per_year=(60, 150)),
    # Weekday slots run out: Greedy has to open Saturday.
    "few_small_rooms": UniversityConfig(room_capacities=(40, 40, 60, 80), students_per_year=(25, 60)),
    # 384 exams, about 85% of all seat-slots needed; also opens Saturday.
    "large": UniversityConfig(
        faculty_count=4, departments_per_faculty=3, courses_per_year=8, students_per_year=(50, 150),
        carryover_probability=0.3, room_capacities=DEFAULT_ROOMS * 2, invigilators_per_faculty=(6, 8),
    ),
}

HARD = {
    # About 92% of all seat-slots are needed. Greedy currently fails here.
    "crowded_cohorts": UniversityConfig(students_per_year=(100, 200)),
}

UNSOLVABLE = {
    # A cohort takes 47 mutually conflicting exams but only 46 slots exist.
    "exam_clique_exceeds_slots": UniversityConfig(
        faculty_count=1, departments_per_faculty=1, courses_per_year=47, students_per_year=(1, 1),
    ),
    # Every exam needs a room but no faculty has an invigilator.
    "no_invigilators": UniversityConfig(invigilators_per_faculty=(0, 0)),
    # No rooms at all.
    "no_rooms": UniversityConfig(room_capacities=()),
    # Cohorts are bigger than all rooms combined.
    "cohort_exceeds_all_rooms": UniversityConfig(
        students_per_year=(200, 250), room_capacities=(30, 30, 45, 45),
    ),
    # Exams need four rooms but each faculty has at most two invigilators.
    "split_needs_more_invigilators": UniversityConfig(
        students_per_year=(110, 120), room_capacities=(30,) * 8, invigilators_per_faculty=(1, 2),
    ),
    # Many exams, two rooms and one invigilator: invigilator-slots run out.
    "invigilator_slots_exhausted": UniversityConfig(
        faculty_count=1, departments_per_faculty=4, courses_per_year=6, students_per_year=(5, 10),
        room_capacities=(200, 200), invigilators_per_faculty=(1, 1),
    ),
    # One or two invigilators: some faculty runs out of invigilator-slots or seats.
    "very_scarce_invigilators": UniversityConfig(invigilators_per_faculty=(1, 2)),
    # Three rooms for 144 exams: room-slots run out.
    "three_rooms": UniversityConfig(room_capacities=(40, 40, 60), students_per_year=(25, 60)),
    # Big cohorts with the default rooms: seat-slots run out.
    "seats_exhausted": UniversityConfig(students_per_year=(150, 200)),
}
