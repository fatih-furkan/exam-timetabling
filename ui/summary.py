"""Headline of the last run: status, penalty and search effort."""

import streamlit as st

from .labels import ALGORITHM_LABELS, SOURCE_LABELS, fr_number, fr_percent, solver_message
from .state import RunOutcome
from .validation import render as render_hard_constraints


def render(outcome: RunOutcome) -> None:
    request, result = outcome.request, outcome.result
    university = outcome.university
    st.caption(
        f"{SOURCE_LABELS[request.source]} : {fr_number(len(university.courses))} examens, "
        f"{fr_number(len(university.students))} étudiants et {len(university.rooms)} salles. "
        f"Algorithme : {ALGORITHM_LABELS[request.solver_config.algorithm].lower()}."
    )
    if not result.success:
        st.error(f"Aucun calendrier valide. {solver_message(result.message)}")
        return

    initial = result.initial_penalty.total
    final = result.final_penalty.total
    # Greedy returns its own start, so there is no change to show.
    change = fr_percent((final - initial) / initial) if initial and final != initial else None
    columns = st.columns(4)
    columns[0].metric("Pénalité finale", fr_number(final), change, delta_color="inverse",
                      help="Variation par rapport au calendrier initial.")
    columns[1].metric("Pénalité initiale", fr_number(initial))
    columns[2].metric("Temps de calcul", f"{fr_number(result.elapsed_seconds, 2)} s")
    columns[3].metric("Solutions évaluées", fr_number(result.evaluated_solutions))
    st.caption(solver_message(result.message))
    render_hard_constraints(outcome)
