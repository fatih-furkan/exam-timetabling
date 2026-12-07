"""Validation, scoring and optimization result contracts."""

from dataclasses import dataclass
from types import MappingProxyType
from typing import Generic, Mapping, TypeVar

from .models import ExamAssignment

Number = TypeVar("Number", int, float)


@dataclass(frozen=True)
class PenaltyComponents(Generic[Number]):
    same_day_pairs: Number
    excess_daily_credits: Number
    missing_preparation_days: Number
    squared_room_split: Number
    saturday_exams: Number


@dataclass(frozen=True)
class PenaltyBreakdown:
    raw: PenaltyComponents[int]
    weighted: PenaltyComponents[float]

    @property
    def total(self) -> float:
        return sum((
            self.weighted.same_day_pairs,
            self.weighted.excess_daily_credits,
            self.weighted.missing_preparation_days,
            self.weighted.squared_room_split,
            self.weighted.saturday_exams,
        ))


@dataclass(frozen=True)
class Violation:
    code: str
    message: str
    course_ids: tuple[int, ...] = ()
    timeslot_id: int | None = None
    room_id: int | None = None
    faculty_id: int | None = None


@dataclass(frozen=True)
class ValidationResult:
    violations: tuple[Violation, ...] = ()

    @property
    def is_valid(self) -> bool:
        return not self.violations


@dataclass(frozen=True)
class OptimizationStep:
    iteration: int
    current_penalty: float
    best_penalty: float
    schedule: Mapping[int, ExamAssignment] | None = None

    def __post_init__(self) -> None:
        if self.schedule is not None:
            object.__setattr__(self, "schedule", MappingProxyType(dict(self.schedule)))


@dataclass(frozen=True)
class OptimizationResult:
    success: bool
    elapsed_seconds: float
    evaluated_solutions: int
    schedule: Mapping[int, ExamAssignment] | None = None
    initial_penalty: PenaltyBreakdown | None = None
    final_penalty: PenaltyBreakdown | None = None
    history: tuple[OptimizationStep, ...] = ()
    message: str = ""

    def __post_init__(self) -> None:
        if self.schedule is not None:
            object.__setattr__(self, "schedule", MappingProxyType(dict(self.schedule)))
        object.__setattr__(self, "history", tuple(self.history))
