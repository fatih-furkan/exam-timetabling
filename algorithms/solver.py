"""Entry point: ``solve(university, config) -> OptimizationResult``.

* ``greedy`` builds a schedule. It tries weekday slots ``greedy_attempts``
  times; if every attempt fails, Saturday opens for as many further attempts.
* ``hill_climbing`` and ``simulated_annealing`` improve
  ``config.initial_schedule`` when one is given, otherwise a new Greedy schedule.
  They may use Saturday slots only if the starting schedule already does, so
  they can move Saturday exams back to weekdays but never open Saturday.
"""

from dataclasses import dataclass
from random import Random
from time import perf_counter

from core import (
    OptimizationResult, OptimizationStep, Schedule, SolverConfig, University, evaluate_schedule,
    validate_schedule,
)

from .common import uses_saturday
from .greedy import construct_schedule
from .hill_climbing import hill_climbing
from .room_allocator import unplaceable_courses
from .simulated_annealing import simulated_annealing


@dataclass(frozen=True)
class _Construction:
    schedule: Schedule | None
    evaluated_solutions: int
    history: tuple[OptimizationStep, ...]
    message: str


def solve(university: University, config: SolverConfig) -> OptimizationResult:
    started = perf_counter()
    rng = Random(config.seed)

    if config.algorithm != "greedy" and config.initial_schedule is not None:
        initial = dict(config.initial_schedule)
        validation = validate_schedule(
            university, initial, require_complete=True,
            allowed_timeslot_ids=university.all_timeslot_ids,
        )
        if not validation.is_valid:
            codes = sorted({violation.code for violation in validation.violations})
            return _failure(started, 0, (
                f"Initial schedule is invalid: {len(validation.violations)} violation(s) "
                f"({', '.join(codes)})."
            ))
        evaluated = 0
        start_message = "Started from the given initial schedule."
    else:
        construction = _construct(university, config, rng)
        if construction.schedule is None:
            return _failure(started, construction.evaluated_solutions, construction.message)
        initial = construction.schedule
        evaluated = construction.evaluated_solutions
        start_message = construction.message
        if config.algorithm == "greedy":
            penalty = evaluate_schedule(university, initial, config.weights)
            return OptimizationResult(
                success=True, elapsed_seconds=perf_counter() - started, evaluated_solutions=evaluated,
                schedule=initial, initial_penalty=penalty, final_penalty=penalty,
                history=construction.history, message=start_message,
            )

    allowed = (
        university.all_timeslot_ids if uses_saturday(university, initial)
        else university.weekday_timeslot_ids
    )
    if config.algorithm == "hill_climbing":
        outcome = hill_climbing(
            university, initial, allowed, config.weights, config.iterations, rng,
            snapshot_interval=config.snapshot_interval,
        )
    else:
        outcome = simulated_annealing(
            university, initial, allowed, config.weights, config.iterations, rng,
            initial_temperature=config.initial_temperature,
            cooling_rate=config.cooling_rate,
            minimum_temperature=config.minimum_temperature,
            snapshot_interval=config.snapshot_interval,
        )

    final_check = validate_schedule(
        university, outcome.schedule, require_complete=True, allowed_timeslot_ids=allowed
    )
    if not final_check.is_valid:
        return _failure(
            started, evaluated + outcome.evaluated_solutions,
            f"Search produced an invalid schedule ({len(final_check.violations)} violation(s)).",
        )
    return OptimizationResult(
        success=True,
        elapsed_seconds=perf_counter() - started,
        evaluated_solutions=evaluated + outcome.evaluated_solutions,
        schedule=outcome.schedule,
        initial_penalty=evaluate_schedule(university, initial, config.weights),
        final_penalty=evaluate_schedule(university, outcome.schedule, config.weights),
        history=outcome.history,
        message=f"{start_message} Accepted {outcome.accepted_moves} of {config.iterations} moves.",
    )


def _construct(university: University, config: SolverConfig, rng: Random) -> _Construction:
    blocked = unplaceable_courses(university)
    if blocked:
        return _Construction(None, 0, (), (
            f"No room combination can seat courses {blocked} within their faculty's invigilators."
        ))

    evaluated = 0
    phases = (
        (university.weekday_timeslot_ids, "weekday slots"),
        (university.all_timeslot_ids, "weekday and Saturday slots"),
    )
    failed: list[int] = []
    for allowed, label in phases:
        for attempt in range(config.greedy_attempts):
            result = construct_schedule(
                university, allowed, config.weights, rng if attempt else None,
                snapshot_interval=config.snapshot_interval,
            )
            evaluated += result.evaluated_solutions
            if result.schedule is not None:
                check = validate_schedule(
                    university, result.schedule, require_complete=True, allowed_timeslot_ids=allowed
                )
                if check.is_valid:
                    return _Construction(result.schedule, evaluated, result.history, (
                        f"Greedy found a schedule on attempt {attempt + 1} using {label}."
                    ))
            elif result.failed_course_id is not None:
                failed.append(result.failed_course_id)
    stuck = sorted(set(failed))
    return _Construction(None, evaluated, (), (
        f"Greedy found no schedule in {2 * config.greedy_attempts} attempts, Saturday included. "
        f"Courses that could not be placed: {stuck}. This does not prove the instance is unsolvable."
    ))


def _failure(started: float, evaluated: int, message: str) -> OptimizationResult:
    return OptimizationResult(
        success=False, elapsed_seconds=perf_counter() - started,
        evaluated_solutions=evaluated, message=message,
    )
