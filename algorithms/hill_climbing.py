"""Stochastic Hill Climbing: accept a valid neighbour only if it lowers the penalty."""

from random import Random
from typing import Collection, Mapping

from core import ExamAssignment, PenaltyWeights, University

from .local_search import EPSILON, LocalSearchOutcome, run_local_search


def improves(delta: float, iteration: int, rng: Random) -> bool:
    return delta < -EPSILON


def hill_climbing(
    university: University,
    initial: Mapping[int, ExamAssignment],
    allowed_timeslot_ids: Collection[int],
    weights: PenaltyWeights,
    iterations: int,
    rng: Random,
    *,
    snapshot_interval: int = 0,
) -> LocalSearchOutcome:
    return run_local_search(
        university, initial, allowed_timeslot_ids, weights, iterations, rng, improves,
        snapshot_interval=snapshot_interval,
    )
