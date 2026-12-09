"""Scenarios, penalty weight variants and experiment suites.

Each scenario changes one parameter of the default university, so every axis of
the specification (size, resource density, carryover rate) is scanned on its own.
"""

from dataclasses import dataclass, field, replace

from core import PenaltyWeights, UniversityConfig

DEFAULT_ROOMS = (30, 30, 45, 45, 60, 80, 100, 120)

SCENARIOS: dict[str, UniversityConfig] = {
    "default": UniversityConfig(),
    # Size
    "size_small": UniversityConfig(faculty_count=2, departments_per_faculty=2, courses_per_year=4),
    "size_large": UniversityConfig(
        faculty_count=4, departments_per_faculty=3, courses_per_year=6,
        room_capacities=DEFAULT_ROOMS * 2, invigilators_per_faculty=(6, 8),
    ),
    # Resource density
    "fewer_rooms": UniversityConfig(room_capacities=(45, 60, 80, 100, 120)),
    "scarce_invigilators": UniversityConfig(invigilators_per_faculty=(2, 2)),
    "saturday_needed": UniversityConfig(room_capacities=(40, 40, 60, 80), students_per_year=(25, 60)),
    "crowded_cohorts": UniversityConfig(students_per_year=(100, 200)),
    # Carryover rate
    "carryover_0": UniversityConfig(carryover_probability=0.0),
    "carryover_40": UniversityConfig(carryover_probability=0.4),
    "carryover_100": UniversityConfig(carryover_probability=1.0),
}

DEFAULT_WEIGHTS = PenaltyWeights()

WEIGHT_VARIANTS: dict[str, PenaltyWeights] = {
    "default": DEFAULT_WEIGHTS,
    "same_day_5": replace(DEFAULT_WEIGHTS, same_day_pairs=5),
    "same_day_20": replace(DEFAULT_WEIGHTS, same_day_pairs=20),
    "preparation_1": replace(DEFAULT_WEIGHTS, missing_preparation_days=1),
    "preparation_9": replace(DEFAULT_WEIGHTS, missing_preparation_days=9),
    "room_split_0": replace(DEFAULT_WEIGHTS, squared_room_split=0),
    "room_split_10": replace(DEFAULT_WEIGHTS, squared_room_split=10),
    "saturday_10": replace(DEFAULT_WEIGHTS, saturday_exams=10),
    "saturday_1000": replace(DEFAULT_WEIGHTS, saturday_exams=1000),
    "credit_limit_4": replace(DEFAULT_WEIGHTS, daily_credit_limit=4),
    "credit_limit_8": replace(DEFAULT_WEIGHTS, daily_credit_limit=8),
}

# Local search variants run from the same Greedy start. SA "spread" cools from
# 468 to 0.2 over the whole budget (see docs/algorithms.md).
LOCAL_VARIANTS = ("hill_climbing", "sa_default", "sa_spread")


def local_solver_options(variant: str, iterations: int) -> dict:
    if variant == "hill_climbing":
        return {"algorithm": "hill_climbing"}
    if variant == "sa_default":
        return {"algorithm": "simulated_annealing"}
    if variant == "sa_spread":
        return {
            "algorithm": "simulated_annealing", "initial_temperature": 468.0,
            "minimum_temperature": 0.2, "cooling_rate": (0.2 / 468.0) ** (1 / max(1, iterations - 1)),
        }
    raise ValueError(f"unknown local search variant {variant}")


@dataclass(frozen=True)
class Suite:
    name: str
    # (scenario name, weight variant name) pairs.
    cases: tuple[tuple[str, str], ...]
    instance_seeds: tuple[int, ...]
    algorithm_seeds: tuple[int, ...]
    iterations: int
    local_variants: tuple[str, ...] = LOCAL_VARIANTS
    history_every: int = 1_000
    greedy_seed: int = 0
    scenarios: dict = field(default_factory=lambda: SCENARIOS, repr=False, compare=False)
    weights: dict = field(default_factory=lambda: WEIGHT_VARIANTS, repr=False, compare=False)


INSTANCE_SEEDS = (42, 43, 44)
ALGORITHM_SEEDS = tuple(range(10))

_WEIGHT_CASES = tuple(
    ("saturday_needed" if name.startswith("saturday_") else "default", name)
    for name in WEIGHT_VARIANTS if name != "default"
) + (("saturday_needed", "default"),)

SUITES: dict[str, Suite] = {
    "quick": Suite(
        "quick", (("default", "default"), ("saturday_needed", "default")),
        INSTANCE_SEEDS[:1], (0, 1), iterations=5_000, history_every=100,
    ),
    "main": Suite(
        "main", tuple((name, "default") for name in SCENARIOS),
        INSTANCE_SEEDS, ALGORITHM_SEEDS, iterations=50_000,
    ),
    "weights": Suite(
        "weights", _WEIGHT_CASES, INSTANCE_SEEDS, ALGORITHM_SEEDS, iterations=50_000,
    ),
    "headline": Suite(
        "headline", (("default", "default"),), INSTANCE_SEEDS, ALGORITHM_SEEDS, iterations=500_000,
    ),
}
