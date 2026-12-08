"""Search loop shared by Hill Climbing and Simulated Annealing.

The two methods differ only in which candidates they accept, so the loop, the
neighbourhood, the validation and the objective stay identical for both.
"""

from dataclasses import dataclass
from random import Random
from typing import Callable, Collection, Mapping

from core import ExamAssignment, OptimizationStep, PenaltyWeights, Schedule, University, evaluate_schedule

from .common import penalty_delta
from .neighbors import random_neighbor

# accept(delta, iteration, rng) -> bool
AcceptRule = Callable[[float, int, Random], bool]

# Penalties are sums of weighted counts; ignore float noise below this.
EPSILON = 1e-9


@dataclass(frozen=True)
class LocalSearchOutcome:
    schedule: Schedule
    evaluated_solutions: int
    accepted_moves: int
    history: tuple[OptimizationStep, ...]


def run_local_search(
    university: University,
    initial: Mapping[int, ExamAssignment],
    allowed_timeslot_ids: Collection[int],
    weights: PenaltyWeights,
    iterations: int,
    rng: Random,
    accept: AcceptRule,
    *,
    snapshot_interval: int = 0,
) -> LocalSearchOutcome:
    """Try ``iterations`` random neighbours of a valid, complete schedule.

    Every iteration draws one Move, Swap or Reallocate. Candidates that break a
    hard constraint are rejected; valid ones are scored and passed to ``accept``.
    The best schedule seen is returned.
    """
    slots = sorted(allowed_timeslot_ids)
    current: Schedule = dict(initial)
    current_penalty = evaluate_schedule(university, current, weights).total
    best, best_penalty = current, current_penalty
    evaluated = accepted = 0
    history = [OptimizationStep(0, current_penalty, best_penalty, current if snapshot_interval else None)]

    for iteration in range(1, iterations + 1):
        neighbor = random_neighbor(university, current, slots, rng)
        if neighbor is not None:
            evaluated += 1
            delta = penalty_delta(university, current, neighbor.schedule, neighbor.changed, weights)
            if accept(delta, iteration, rng):
                current = neighbor.schedule
                current_penalty += delta
                accepted += 1
                if current_penalty < best_penalty - EPSILON:
                    best, best_penalty = current, current_penalty
        snapshot = current if snapshot_interval and iteration % snapshot_interval == 0 else None
        history.append(OptimizationStep(iteration, current_penalty, best_penalty, snapshot))

    return LocalSearchOutcome(best, evaluated, accepted, tuple(history))
