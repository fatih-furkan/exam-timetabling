"""Public API for the exam timetabling core."""

from .config import Algorithm, PenaltyWeights, SolverConfig, UniversityConfig
from .constraints import validate_schedule
from .examples import make_example
from .generator import generate_university
from .models import (
    Course, Department, ExamAssignment, Faculty, Room, Schedule, Student, TimeSlot, University,
    build_timeslots,
)
from .objective import evaluate_schedule
from .results import (
    OptimizationResult, OptimizationStep, PenaltyBreakdown, PenaltyComponents, ValidationResult,
    Violation,
)

__all__ = [
    "Algorithm", "Course", "Department", "ExamAssignment", "Faculty", "OptimizationResult",
    "OptimizationStep", "PenaltyBreakdown", "PenaltyComponents", "PenaltyWeights", "Room",
    "Schedule", "SolverConfig", "Student", "TimeSlot", "University", "UniversityConfig",
    "ValidationResult", "Violation", "build_timeslots", "evaluate_schedule", "generate_university",
    "make_example", "validate_schedule",
]
