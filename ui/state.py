"""Turn a sidebar request into a solver run and keep the last run in session state.

The UI never scores or validates a schedule itself: it calls ``solve`` and the
core functions, so the numbers on screen match the experiments and the report.
"""

from dataclasses import dataclass

import streamlit as st

from algorithms import solve
from core import (
    OptimizationResult, SolverConfig, University, UniversityConfig, generate_university, make_example,
)
from core.gsu import make_gsu

OUTCOME_KEY = "outcome"


@dataclass(frozen=True)
class RunRequest:
    source: str
    university_config: UniversityConfig
    university_seed: int
    solver_config: SolverConfig


@dataclass(frozen=True)
class RunOutcome:
    request: RunRequest
    university: University
    result: OptimizationResult


@st.cache_resource(show_spinner=False, max_entries=16)
def load_university(source: str, config: UniversityConfig, seed: int) -> University:
    """Build (or reuse) the problem instance.

    ``cache_resource`` keeps the object itself instead of pickling it:
    ``University`` holds read-only mappings that cannot be pickled, and it is
    immutable, so sharing one instance between reruns is safe.
    """
    if source == "example":
        return make_example()[0]
    if source == "gsu":
        return make_gsu(
            seed, students_per_year=config.students_per_year,
            carryover_probability=config.carryover_probability,
        )
    return generate_university(config, seed)


def run(request: RunRequest) -> RunOutcome:
    university = load_university(request.source, request.university_config, request.university_seed)
    result = solve(university, request.solver_config)
    outcome = RunOutcome(request, university, result)
    st.session_state[OUTCOME_KEY] = outcome
    return outcome


def current() -> RunOutcome | None:
    return st.session_state.get(OUTCOME_KEY)
