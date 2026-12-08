"""Simulated Annealing with geometric cooling.

Better or equal neighbours are always accepted; worse ones with probability
``exp(-delta / T)``. The temperature after ``k`` iterations is
``max(minimum_temperature, initial_temperature * cooling_rate ** k)``. Reaching
the minimum does not stop the search, so Simulated Annealing uses the same
iteration budget as Hill Climbing.
"""

from math import exp
from random import Random
from typing import Collection, Mapping

from core import ExamAssignment, PenaltyWeights, University

from .local_search import LocalSearchOutcome, run_local_search


def temperature_at(
    iteration: int, initial_temperature: float, cooling_rate: float, minimum_temperature: float
) -> float:
    return max(minimum_temperature, initial_temperature * cooling_rate ** (iteration - 1))


def simulated_annealing(
    university: University,
    initial: Mapping[int, ExamAssignment],
    allowed_timeslot_ids: Collection[int],
    weights: PenaltyWeights,
    iterations: int,
    rng: Random,
    *,
    initial_temperature: float,
    cooling_rate: float,
    minimum_temperature: float,
    snapshot_interval: int = 0,
) -> LocalSearchOutcome:
    def metropolis(delta: float, iteration: int, rng: Random) -> bool:
        if delta <= 0:
            return True
        temperature = temperature_at(iteration, initial_temperature, cooling_rate, minimum_temperature)
        return rng.random() < exp(-delta / temperature)

    return run_local_search(
        university, initial, allowed_timeslot_ids, weights, iterations, rng, metropolis,
        snapshot_interval=snapshot_interval,
    )
