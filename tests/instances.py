"""Named synthetic instances ordered from easy to hard.

Solver tests can reuse these configurations. Unsolvable cases are unsolvable by
a simple necessary condition, so a solver must report a search failure on them.
"""

from core import UniversityConfig

# Ordered by size and resource pressure. Passing the necessary checks does not prove solvability.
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
    "crowded_cohorts": UniversityConfig(students_per_year=(100, 200)),
    "scarce_invigilators": UniversityConfig(invigilators_per_faculty=(1, 2)),
    "few_small_rooms": UniversityConfig(room_capacities=(40, 40, 60), students_per_year=(25, 60)),
    "large": UniversityConfig(
        faculty_count=4, departments_per_faculty=3, courses_per_year=8, students_per_year=(50, 200),
        carryover_probability=0.4,
    ),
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
}
