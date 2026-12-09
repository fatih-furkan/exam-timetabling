"""Comparison tab: Greedy once, then Hill Climbing and Simulated Annealing from
that same schedule, with the same weights, seed and iteration budget
(the protocol in AGENTS.md)."""

import re
from dataclasses import fields, replace

import altair as alt
import pandas as pd
import streamlit as st

from algorithms import solve
from core import OptimizationResult

from .data import saturday_exam_count
from .labels import ALGORITHM_LABELS, PENALTY_LABELS, fr_number, fr_percent
from .state import RunOutcome

COMPARISON_KEY = "comparison"
COLOURS = {"greedy": "#8A94A8", "hill_climbing": "#CF6F8C", "simulated_annealing": "#1F3F99"}


def run_comparison(outcome: RunOutcome) -> dict[str, OptimizationResult]:
    base = replace(outcome.request.solver_config, initial_schedule=None, snapshot_interval=0)
    greedy = solve(outcome.university, replace(base, algorithm="greedy"))
    results = {"greedy": greedy}
    if greedy.success:
        for algorithm in ("hill_climbing", "simulated_annealing"):
            results[algorithm] = solve(outcome.university, replace(
                base, algorithm=algorithm, initial_schedule=greedy.schedule))
    return results


def _accepted(message: str) -> int | None:
    match = re.search(r"Accepted (\d+) of \d+ moves", message)
    return int(match.group(1)) if match else None


def render(outcome: RunOutcome) -> None:
    config = outcome.request.solver_config
    st.markdown(
        "Les trois méthodes partent du **même calendrier glouton** et reçoivent le même budget de "
        f"{fr_number(config.iterations)} itérations, les mêmes poids et la même graine. Seule la règle "
        "d'acceptation change : Hill Climbing n'accepte que les voisins au moins aussi bons, le recuit "
        "simulé accepte parfois un voisin moins bon."
    )
    if st.button("Comparer les trois algorithmes", key="compare"):
        with st.spinner("Exécution des trois algorithmes…"):
            st.session_state[COMPARISON_KEY] = (outcome.request, run_comparison(outcome))

    stored = st.session_state.get(COMPARISON_KEY)
    if stored is None or stored[0] != outcome.request:
        st.caption("Les résultats s'affichent ici après la comparaison. Ils sont effacés si vous "
                   "relancez avec d'autres paramètres.")
        return
    results = stored[1]
    greedy = results["greedy"]
    if not greedy.success:
        st.error("Le glouton n'a pas trouvé de calendrier : il n'y a rien à améliorer.")
        return

    reference = greedy.final_penalty.total
    rows = []
    for algorithm, result in results.items():
        penalty = result.final_penalty.total if result.success else None
        rows.append({
            "Algorithme": ALGORITHM_LABELS[algorithm],
            "Pénalité finale": penalty,
            "Écart au glouton": fr_percent((penalty - reference) / reference)
            if penalty is not None and reference and algorithm != "greedy" else "",
            "Temps (s)": round(result.elapsed_seconds, 2),
            "Solutions évaluées": result.evaluated_solutions,
            "Mouvements acceptés": _accepted(result.message) if algorithm != "greedy" else "",
            "Examens le samedi": saturday_exam_count(outcome.university, result.schedule)
            if result.success else "",
        })
    table = pd.DataFrame(rows)
    best = min((r for r in results.items() if r[1].success), key=lambda r: r[1].final_penalty.total)
    st.markdown(
        f"**{ALGORITHM_LABELS[best[0]]}** obtient la plus faible pénalité : "
        f"{fr_number(best[1].final_penalty.total)}"
        + (f", soit {fr_percent((best[1].final_penalty.total - reference) / reference)} par rapport "
           "au glouton." if best[0] != "greedy" and reference else ".")
    )
    st.dataframe(table, hide_index=True, column_config={
        "Pénalité finale": st.column_config.NumberColumn(format="%.0f"),
    })

    curves = []
    for algorithm in ("hill_climbing", "simulated_annealing"):
        result = results.get(algorithm)
        if result is not None and result.success:
            curves += [{"Itération": step.iteration, "Meilleure pénalité": step.best_penalty,
                        "Algorithme": ALGORITHM_LABELS[algorithm]} for step in result.history]
    if curves:
        names = [ALGORITHM_LABELS[a] for a in ("hill_climbing", "simulated_annealing")]
        lines = alt.Chart(pd.DataFrame(curves), height=280).mark_line(strokeWidth=2).encode(
            x=alt.X("Itération:Q", axis=alt.Axis(format="d")),
            y=alt.Y("Meilleure pénalité:Q", scale=alt.Scale(zero=False), axis=alt.Axis(format="d")),
            color=alt.Color("Algorithme:N", scale=alt.Scale(
                domain=names, range=[COLOURS["hill_climbing"], COLOURS["simulated_annealing"]]),
                legend=alt.Legend(orient="bottom", title=None)),
        )
        rule = alt.Chart(pd.DataFrame({"Meilleure pénalité": [reference]})).mark_rule(
            color=COLOURS["greedy"], strokeDash=[6, 4]).encode(y="Meilleure pénalité:Q")
        st.markdown("**Meilleure pénalité au fil des itérations.** La ligne pointillée grise est le "
                    "calendrier glouton de départ.")
        st.altair_chart(lines + rule)

    parts = []
    for algorithm, result in results.items():
        if result.success:
            parts += [{"Pénalité": PENALTY_LABELS[f.name], "Algorithme": ALGORITHM_LABELS[algorithm],
                       "Valeur pondérée": getattr(result.final_penalty.weighted, f.name)}
                      for f in fields(result.final_penalty.weighted)]
    order = [ALGORITHM_LABELS[a] for a in results]
    st.markdown("**Composition de la pénalité finale.**")
    st.altair_chart(alt.Chart(pd.DataFrame(parts), height=340).mark_bar().encode(
        y=alt.Y("Pénalité:N", sort="-x", title=None, axis=alt.Axis(labelLimit=320)),
        yOffset=alt.YOffset("Algorithme:N", sort=order),
        x=alt.X("Valeur pondérée:Q", axis=alt.Axis(format="d")),
        color=alt.Color("Algorithme:N", sort=order, scale=alt.Scale(
            domain=order, range=[COLOURS[a] for a in results]), legend=alt.Legend(orient="bottom", title=None)),
        tooltip=["Pénalité", "Algorithme", alt.Tooltip("Valeur pondérée:Q", format=",.0f")],
    ))
