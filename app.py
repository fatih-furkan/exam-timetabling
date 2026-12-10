"""Streamlit entry point. Run from the project root: ``streamlit run app.py``."""

import streamlit as st

from core import PenaltyWeights
from ui import (
    calendar, charts, comparison, configuration, game, graph, resources, rules, state, summary, theme,
)

st.set_page_config(page_title="Planification des examens", page_icon="📘", layout="wide")
theme.apply()
theme.header()

request = configuration.render_sidebar()
if request is not None:
    with st.spinner("Recherche d'un calendrier…"):
        state.run(request)

outcome = state.current()
if outcome is None:
    st.info("Choisissez un scénario dans la barre latérale, puis cliquez sur « Lancer ».")
    rules.render(PenaltyWeights())
    st.stop()

summary.render(outcome)


@st.fragment
def render_results(outcome: state.RunOutcome) -> None:
    panels = (
        ("Calendrier", lambda: calendar.render(outcome), ("cal_",)),
        ("Graphe de conflits", lambda: graph.render(outcome), ("graph_",)),
        ("Optimisation", lambda: charts.render(outcome), ("replay_",)),
        ("À vous de jouer", lambda: game.render(outcome), ("game_exam", "game_slot_")),
        ("Ressources", lambda: resources.render(outcome), ()),
        ("Comparaison", lambda: comparison.render(outcome), ("compare_seeds",)),
        ("Règles du problème", lambda: rules.render(outcome.request.solver_config.weights), ()),
    )
    tabs = st.tabs([label for label, _, _ in panels], key="result_tab", on_change="rerun")

    # Streamlit normally discards widget values when their widgets are not rendered.
    inactive_prefixes = tuple(prefix for tab, (_, _, prefixes) in zip(tabs, panels)
                              if not tab.open for prefix in prefixes)
    for key in list(st.session_state):
        if key.startswith(inactive_prefixes):
            st.session_state[key] = st.session_state[key]

    for tab, (_, render, _) in zip(tabs, panels):
        if tab.open:
            with tab:
                render()
            break


render_results(outcome)
