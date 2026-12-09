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

tabs = st.tabs(["Calendrier", "Graphe de conflits", "Optimisation", "À vous de jouer", "Ressources",
                "Comparaison", "Règles du problème"])
with tabs[0]:
    calendar.render(outcome)
with tabs[1]:
    graph.render(outcome)
with tabs[2]:
    charts.render(outcome)
with tabs[3]:
    game.render(outcome)
with tabs[4]:
    resources.render(outcome)
with tabs[5]:
    comparison.render(outcome)
with tabs[6]:
    rules.render(outcome.request.solver_config.weights)
