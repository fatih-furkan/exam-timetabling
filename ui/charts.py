"""Optimisation tab: penalty and temperature curves, where the penalty comes from,
and a replay of the calendars recorded during the search."""

from dataclasses import fields

import altair as alt
import pandas as pd
import streamlit as st

from algorithms.simulated_annealing import temperature_at
from core import PenaltyBreakdown

from .calendar import grid_html
from .data import moved_exams
from .labels import PENALTY_LABELS, fr_number, fr_percent
from .state import RunOutcome

INK, MARGIN = "#1F3F99", "#CF6F8C"


def history_table(outcome: RunOutcome) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Itération": step.iteration,
            "Pénalité courante": step.current_penalty,
            "Meilleure pénalité": step.best_penalty,
        }
        for step in outcome.result.history
    )


def penalty_chart(history: pd.DataFrame) -> alt.LayerChart:
    """Draw the best-so-far line above the current line in the layer order."""
    series = ["Meilleure pénalité", "Pénalité courante"]
    long = history.melt("Itération", value_vars=series, var_name="Série", value_name="Pénalité")
    lines = alt.Chart(long).mark_line(strokeWidth=2).encode(
        x=alt.X("Itération:Q", axis=alt.Axis(format="d")),
        y=alt.Y("Pénalité:Q", scale=alt.Scale(zero=False), axis=alt.Axis(format="d")),
        color=alt.Color("Série:N", sort=series, scale=alt.Scale(domain=series, range=[INK, MARGIN]),
                        legend=alt.Legend(orient="bottom", title=None)),
        tooltip=[alt.Tooltip("Itération:Q"), alt.Tooltip("Série:N"), alt.Tooltip("Pénalité:Q", format=",.0f")],
    )
    current = lines.transform_filter(alt.datum.Série == series[1])
    best = lines.transform_filter(alt.datum.Série == series[0])
    return (current + best).properties(height=300)


def temperature_chart(outcome: RunOutcome) -> alt.Chart:
    config = outcome.request.solver_config
    steps = max(config.iterations, 1)
    stride = max(1, steps // 400)
    data = pd.DataFrame({
        "Itération": iteration,
        "Température": temperature_at(iteration, config.initial_temperature, config.cooling_rate,
                                      config.minimum_temperature),
    } for iteration in range(1, steps + 1, stride))
    return alt.Chart(data, height=150).mark_line(color=INK, strokeWidth=2).encode(
        x=alt.X("Itération:Q", axis=alt.Axis(format="d")),
        y=alt.Y("Température:Q", scale=alt.Scale(type="log")),
        tooltip=[alt.Tooltip("Itération:Q"), alt.Tooltip("Température:Q", format=".3g")],
    )


def breakdown_long(initial: PenaltyBreakdown, final: PenaltyBreakdown) -> pd.DataFrame:
    rows = []
    for field in fields(initial.raw):
        for moment, breakdown in (("Initial", initial), ("Final", final)):
            rows.append({"Pénalité": PENALTY_LABELS[field.name], "Calendrier": moment,
                         "Valeur pondérée": getattr(breakdown.weighted, field.name),
                         "Occurrences": getattr(breakdown.raw, field.name)})
    return pd.DataFrame(rows)


def breakdown_chart(table: pd.DataFrame) -> alt.Chart:
    return alt.Chart(table, height=300).mark_bar().encode(
        y=alt.Y("Pénalité:N", sort="-x", title=None, axis=alt.Axis(labelLimit=320)),
        yOffset=alt.YOffset("Calendrier:N", sort=["Initial", "Final"]),
        x=alt.X("Valeur pondérée:Q", axis=alt.Axis(format="d")),
        color=alt.Color("Calendrier:N", sort=["Initial", "Final"],
                        scale=alt.Scale(domain=["Initial", "Final"], range=["#B9C6E4", INK]),
                        legend=alt.Legend(orient="bottom", title=None)),
        tooltip=["Pénalité", "Calendrier", alt.Tooltip("Occurrences:Q", format=","),
                 alt.Tooltip("Valeur pondérée:Q", format=",.0f")],
    )


def _replay(outcome: RunOutcome) -> None:
    st.subheader("Rejouer la recherche", anchor=False)
    result = outcome.result
    frames = [(step.iteration, step.current_penalty, step.schedule)
              for step in result.history if step.schedule is not None]
    if not frames:
        st.info("Aucun instantané enregistré. Réglez « Instantané toutes les N itérations » sur une "
                "valeur positive dans la barre latérale, puis relancez.")
        return
    last = result.history[-1]
    if outcome.request.solver_config.algorithm == "greedy":
        final = (last.iteration, last.current_penalty, result.schedule)
    else:
        final = (last.iteration, last.current_penalty, last.schedule or None)
    if frames[-1][0] != last.iteration and final[2] is not None:
        frames.append(final)

    greedy = outcome.request.solver_config.algorithm == "greedy"
    if st.session_state.get("replay_index", 0) not in range(len(frames)):
        st.session_state.pop("replay_index", None)
    index = st.select_slider(
        "Instantané", options=list(range(len(frames))), key="replay_index",
        format_func=lambda i: f"{'Examens placés' if greedy else 'Itération'} {frames[i][0]}",
    ) if len(frames) > 1 else 0
    iteration, penalty, schedule = frames[index]
    previous = frames[index - 1][2] if index > 0 else None
    moved = moved_exams(previous, schedule)

    columns = st.columns(3)
    columns[0].metric("Itération" if not greedy else "Examens placés", fr_number(iteration))
    columns[1].metric("Pénalité courante", fr_number(penalty))
    columns[2].metric("Examens placés depuis l'instantané précédent" if greedy
                      else "Examens déplacés depuis l'instantané précédent", fr_number(len(moved)))
    only_moved = st.checkbox("N'afficher que ces examens", key="replay_only_moved", disabled=not moved)
    st.html(grid_html(
        outcome.university, schedule, visible=moved if only_moved and moved else None, moved=moved,
        caption=f"Calendrier à {'l’étape' if greedy else 'l’itération'} {iteration}. "
                "Les examens marqués ↻ ont changé depuis l'instantané précédent.",
    ))


def render(outcome: RunOutcome) -> None:
    result = outcome.result
    if not result.success:
        st.info("Pas de résultat d'optimisation : la recherche n'a pas trouvé de calendrier valide.")
        return
    algorithm = outcome.request.solver_config.algorithm
    initial, final = result.initial_penalty.total, result.final_penalty.total

    st.subheader("Évolution de la pénalité", anchor=False)
    if algorithm == "greedy":
        st.markdown("L'algorithme glouton place les examens un par un, du plus contraint au moins "
                    "contraint. La courbe montre la pénalité du calendrier partiel après chaque examen "
                    f"placé ; elle finit à {fr_number(final)}.")
    else:
        change = fr_percent((final - initial) / initial) if initial else "0 %"
        st.markdown(f"Partie du calendrier glouton à {fr_number(initial)}, la recherche finit à "
                    f"**{fr_number(final)}** ({change}) après "
                    f"{fr_number(outcome.request.solver_config.iterations)} itérations. La courbe rose "
                    "est le calendrier courant ; la bleue, le meilleur calendrier trouvé jusque-là.")
    history = history_table(outcome)
    if len(history) > 1:
        st.altair_chart(penalty_chart(history))

    if algorithm == "simulated_annealing":
        st.markdown("**Température du recuit simulé.** Tant qu'elle est haute, l'algorithme accepte "
                    "souvent un voisin moins bon, ce qui lui permet de sortir d'un optimum local ; en "
                    "refroidissant, il n'accepte presque plus que des améliorations.")
        st.altair_chart(temperature_chart(outcome))

    st.subheader("D'où vient la pénalité", anchor=False)
    table = breakdown_long(result.initial_penalty, result.final_penalty)
    finals = table[table["Calendrier"] == "Final"].set_index("Pénalité")["Valeur pondérée"]
    top = finals.idxmax() if finals.max() > 0 else None
    if top is not None:
        st.markdown(f"Dans le calendrier final, la plus grosse part vient de « {top} » "
                    f"({fr_number(finals.max())} sur {fr_number(final)}).")
    st.altair_chart(breakdown_chart(table))
    with st.expander("Valeurs détaillées"):
        st.dataframe(table, hide_index=True)

    _replay(outcome)
