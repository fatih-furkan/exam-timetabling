"""Comparison tab: Greedy once, then Hill Climbing and Simulated Annealing from
that same schedule, with the same weights and iteration budget (the protocol in
AGENTS.md). With several seeds the protocol is repeated once per seed, so the
tab reports a mean and a spread instead of a single run.
"""

import re
from dataclasses import dataclass, fields, replace
from statistics import mean, stdev

import altair as alt
import pandas as pd
import streamlit as st

from algorithms import solve
from core import OptimizationResult

from .data import saturday_exam_count
from .labels import ALGORITHM_LABELS, PENALTY_LABELS, fr_number, fr_percent
from .state import RunOutcome

COMPARISON_KEY = "comparison"
ALGORITHMS = ("greedy", "hill_climbing", "simulated_annealing")
COLOURS = {"greedy": "#8A94A8", "hill_climbing": "#CF6F8C", "simulated_annealing": "#1F3F99"}


@dataclass(frozen=True)
class SeedRun:
    seed: int
    results: dict[str, OptimizationResult]


def run_comparison(outcome: RunOutcome, seed: int) -> dict[str, OptimizationResult]:
    base = replace(outcome.request.solver_config, seed=seed, initial_schedule=None, snapshot_interval=0)
    greedy = solve(outcome.university, replace(base, algorithm="greedy"))
    results = {"greedy": greedy}
    if greedy.success:
        for algorithm in ALGORITHMS[1:]:
            results[algorithm] = solve(outcome.university, replace(
                base, algorithm=algorithm, initial_schedule=greedy.schedule))
    return results


def _accepted(message: str) -> int | None:
    match = re.search(r"Accepted (\d+) of \d+ moves", message)
    return int(match.group(1)) if match else None


def _single(outcome: RunOutcome, results: dict[str, OptimizationResult]) -> None:
    greedy = results["greedy"]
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
            "Mouvements acceptés": _accepted(result.message) if algorithm != "greedy" else pd.NA,
            "Examens le samedi": saturday_exam_count(outcome.university, result.schedule)
            if result.success else pd.NA,
        })
    best = min((r for r in results.items() if r[1].success), key=lambda r: r[1].final_penalty.total)
    st.markdown(
        f"**{ALGORITHM_LABELS[best[0]]}** obtient la plus faible pénalité : "
        f"{fr_number(best[1].final_penalty.total)}"
        + (f", soit {fr_percent((best[1].final_penalty.total - reference) / reference)} par rapport "
           "au glouton." if best[0] != "greedy" and reference else ".")
        + " Avec une seule graine, cet écart peut être dû au hasard : augmentez le nombre de graines "
          "pour le confirmer."
    )
    table = pd.DataFrame(rows).astype({"Mouvements acceptés": "Int64", "Examens le samedi": "Int64"})
    st.dataframe(table, hide_index=True, column_config={
        "Pénalité finale": st.column_config.NumberColumn(format="%.0f"),
    })

    curves = []
    for algorithm in ALGORITHMS[1:]:
        result = results.get(algorithm)
        if result is not None and result.success:
            curves += [{"Itération": step.iteration, "Meilleure pénalité": step.best_penalty,
                        "Algorithme": ALGORITHM_LABELS[algorithm]} for step in result.history]
    if curves:
        names = [ALGORITHM_LABELS[a] for a in ALGORITHMS[1:]]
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


def seed_table(runs: list[SeedRun]) -> pd.DataFrame:
    """One row per (seed, algorithm) that found a calendar."""
    rows = []
    for run in runs:
        greedy = run.results["greedy"]
        if not greedy.success:
            continue
        start = greedy.final_penalty.total
        for algorithm, result in run.results.items():
            if not result.success:
                continue
            final = result.final_penalty.total
            rows.append({
                "Graine": run.seed, "Algorithme": ALGORITHM_LABELS[algorithm], "key": algorithm,
                "Pénalité finale": final, "Amélioration (%)": 100 * (start - final) / start if start else 0.0,
                "Temps (s)": result.elapsed_seconds,
            })
    return pd.DataFrame(rows)


def _spread(values: list[float], decimals: int = 0) -> str:
    if len(values) < 2:
        return fr_number(values[0], decimals) if values else ""
    return f"{fr_number(mean(values), decimals)} ± {fr_number(stdev(values), decimals)}"


def _several(runs: list[SeedRun]) -> None:
    table = seed_table(runs)
    failed = sum(1 for run in runs if not run.results["greedy"].success)
    if failed:
        st.warning(f"Le glouton a échoué pour {failed} graine(s) sur {len(runs)} ; elles sont ignorées.")
    if table.empty:
        st.error("Aucune graine n'a donné de calendrier : il n'y a rien à comparer.")
        return
    count = table["Graine"].nunique()

    pivot = table.pivot(index="Graine", columns="key", values="Pénalité finale")
    summary = []
    for algorithm in ALGORITHMS:
        subset = table[table["key"] == algorithm]
        if subset.empty:
            continue
        summary.append({
            "Algorithme": ALGORITHM_LABELS[algorithm],
            "Pénalité finale (moyenne ± écart-type)": _spread(subset["Pénalité finale"].tolist()),
            "Meilleure": fr_number(subset["Pénalité finale"].min()),
            "Pire": fr_number(subset["Pénalité finale"].max()),
            "Amélioration moyenne": f"{fr_number(subset['Amélioration (%)'].mean(), 2)} %",
            "Temps moyen (s)": fr_number(subset["Temps (s)"].mean(), 2),
        })

    sentence = f"Sur {count} graines, "
    if {"hill_climbing", "simulated_annealing"} <= set(pivot.columns):
        both = pivot[["hill_climbing", "simulated_annealing"]].dropna()
        sa_wins = int((both["simulated_annealing"] < both["hill_climbing"]).sum())
        hc_wins = int((both["hill_climbing"] < both["simulated_annealing"]).sum())
        ties = len(both) - sa_wins - hc_wins
        sentence += (f"le recuit simulé fait mieux que Hill Climbing {sa_wins} fois, moins bien {hc_wins} fois"
                     f"{f' et autant {ties} fois' if ties else ''}. ")
        gap = (both["hill_climbing"] - both["simulated_annealing"]).mean()
        sentence += (f"En moyenne, sa pénalité est {'inférieure' if gap > 0 else 'supérieure'} de "
                     f"{fr_number(abs(gap))} points.")
    st.markdown(sentence)
    st.dataframe(pd.DataFrame(summary), hide_index=True)

    names = [ALGORITHM_LABELS[a] for a in ALGORITHMS if a in set(table["key"])]
    st.markdown("**Répartition des pénalités finales.** Chaque point est une graine ; la boîte va du "
                "premier au troisième quartile, le trait est la médiane.")
    colour = alt.Color("Algorithme:N", scale=alt.Scale(domain=names, range=[
        COLOURS[a] for a in ALGORITHMS if a in set(table["key"])]), legend=None)
    base = alt.Chart(table, height=90 + 50 * len(names))
    boxes = base.mark_boxplot(extent="min-max", size=26, opacity=0.35).encode(
        y=alt.Y("Algorithme:N", sort=names, title=None, axis=alt.Axis(labelLimit=240)),
        x=alt.X("Pénalité finale:Q", scale=alt.Scale(zero=False), axis=alt.Axis(format="d")),
        color=colour,
    )
    points = base.mark_circle(size=60, opacity=0.9).encode(
        y=alt.Y("Algorithme:N", sort=names), x="Pénalité finale:Q", color=colour,
        tooltip=["Algorithme", "Graine", alt.Tooltip("Pénalité finale:Q", format=",.0f")],
    )
    st.altair_chart(boxes + points)

    with st.expander("Résultats par graine"):
        wide = pivot.rename(columns=ALGORITHM_LABELS).reset_index()
        st.dataframe(wide, hide_index=True)
        st.download_button("Télécharger (CSV)", table.drop(columns="key").to_csv(index=False).encode("utf-8-sig"),
                           file_name="comparaison_graines.csv", mime="text/csv")


def render(outcome: RunOutcome) -> None:
    config = outcome.request.solver_config
    st.markdown(
        "Les trois méthodes partent du **même calendrier glouton** et reçoivent le même budget de "
        f"{fr_number(config.iterations)} itérations et les mêmes poids. Seule la règle d'acceptation "
        "change : Hill Climbing n’accepte que les voisins qui réduisent strictement la pénalité. "
        "Le recuit simulé accepte parfois un voisin moins bon."
    )
    left, right = st.columns([1, 2], vertical_alignment="bottom")
    seeds = left.number_input("Nombre de graines", 1, 30, value=1, key="compare_seeds",
                              help="Chaque graine relance les trois méthodes. Plusieurs graines donnent une "
                                   "moyenne et un écart-type au lieu d'un seul essai.")
    if right.button("Comparer les trois algorithmes", key="compare"):
        runs = []
        progress = st.progress(0.0, text="Exécution des trois algorithmes…")
        for index in range(int(seeds)):
            seed = config.seed + index
            runs.append(SeedRun(seed, run_comparison(outcome, seed)))
            progress.progress((index + 1) / seeds, text=f"Graine {index + 1} sur {int(seeds)}")
        progress.empty()
        st.session_state[COMPARISON_KEY] = (outcome.request, runs)

    stored = st.session_state.get(COMPARISON_KEY)
    if stored is None or stored[0] != outcome.request:
        st.caption("Les résultats s'affichent ici après la comparaison. Ils sont effacés si vous "
                   "relancez avec d'autres paramètres.")
        return
    runs = stored[1]
    if len(runs) == 1:
        if not runs[0].results["greedy"].success:
            st.error("Le glouton n'a pas trouvé de calendrier : il n'y a rien à améliorer.")
            return
        _single(outcome, runs[0].results)
    else:
        _several(runs)
