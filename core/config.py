"""Parameters shared by the generator, objective and future solvers."""

from dataclasses import dataclass, field
from math import isfinite
from types import MappingProxyType
from typing import Literal, Mapping

from .models import ExamAssignment


@dataclass(frozen=True)
class UniversityConfig:
    faculty_count: int = 3
    departments_per_faculty: int = 2
    courses_per_year: int = 6
    students_per_year: tuple[int, int] = (25, 120)
    carryover_probability: float = 0.15
    carryover_course_count: tuple[int, int] = (1, 2)
    course_credits: tuple[int, int] = (2, 6)
    room_capacities: tuple[int, ...] = (30, 30, 45, 45, 60, 80, 100, 120)
    invigilators_per_faculty: tuple[int, int] = (3, 5)

    def __post_init__(self) -> None:
        if min(self.faculty_count, self.departments_per_faculty, self.courses_per_year) < 1:
            raise ValueError("faculty, department and course counts must be positive")
        if not 0 <= self.carryover_probability <= 1:
            raise ValueError("carryover_probability must be in [0, 1]")
        for name, minimum, maximum in (
            ("students_per_year", 1, None),
            ("carryover_course_count", 1, 2),
            ("course_credits", 2, 6),
            ("invigilators_per_faculty", 0, None),
        ):
            bounds = tuple(getattr(self, name))
            if len(bounds) != 2:
                raise ValueError(f"{name} must contain lower and upper bounds")
            lower, upper = bounds
            if not minimum <= lower <= upper or (maximum is not None and upper > maximum):
                raise ValueError(f"invalid bounds for {name}")
            object.__setattr__(self, name, bounds)
        capacities = tuple(self.room_capacities)
        if any(capacity <= 0 for capacity in capacities):
            raise ValueError("room capacities must be positive")
        object.__setattr__(self, "room_capacities", capacities)


@dataclass(frozen=True)
class PenaltyWeights:
    same_day_pairs: float = 10
    excess_daily_credits: float = 2
    missing_preparation_days: float = 3
    squared_room_split: float = 1
    saturday_exams: float = 100
    daily_credit_limit: int = 6
    preparation_days_by_credit: tuple[int, int, int, int, int] = (1, 1, 2, 2, 3)

    def __post_init__(self) -> None:
        weights = (
            self.same_day_pairs, self.excess_daily_credits, self.missing_preparation_days,
            self.squared_room_split, self.saturday_exams,
        )
        if any(not isfinite(weight) or weight < 0 for weight in weights):
            raise ValueError("penalty weights must be finite and non-negative")
        days = tuple(self.preparation_days_by_credit)
        if self.daily_credit_limit < 0 or len(days) != 5 or any(day < 0 for day in days):
            raise ValueError("provide a non-negative credit limit and five preparation gaps")
        object.__setattr__(self, "preparation_days_by_credit", days)


Algorithm = Literal["greedy", "hill_climbing", "simulated_annealing"]


@dataclass(frozen=True)
class SolverConfig:
    algorithm: Algorithm = "greedy"
    seed: int = 0
    iterations: int = 1_000
    greedy_attempts: int = 20
    initial_temperature: float = 100.0
    cooling_rate: float = 0.99
    minimum_temperature: float = 0.01
    snapshot_interval: int = 0
    weights: PenaltyWeights = field(default_factory=PenaltyWeights)
    initial_schedule: Mapping[int, ExamAssignment] | None = field(default=None, hash=False)

    def __post_init__(self) -> None:
        if self.algorithm not in ("greedy", "hill_climbing", "simulated_annealing"):
            raise ValueError("unknown algorithm")
        if self.greedy_attempts < 1 or min(self.iterations, self.snapshot_interval) < 0:
            raise ValueError("invalid search budget or snapshot interval")
        if (
            not isfinite(self.initial_temperature)
            or not 0 < self.minimum_temperature <= self.initial_temperature
            or not 0 < self.cooling_rate < 1
        ):
            raise ValueError("invalid simulated annealing parameters")
        if self.initial_schedule is not None:
            object.__setattr__(self, "initial_schedule", MappingProxyType(dict(self.initial_schedule)))
