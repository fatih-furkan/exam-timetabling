"""Conflict graph tab: exams are nodes, an edge joins two exams that share students.

Two linked exams can never share a session, so a valid calendar is a colouring
of this graph with the sessions as colours.
"""

from html import escape
from math import cos, pi, sin, sqrt
from textwrap import wrap

import networkx as nx
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core import University, UniversityConfig

from .data import cohort_label, year_label
from .labels import DAY_NAMES, fr_number, slot_label
from .state import RunOutcome, load_university

PALETTE = (
    "#1F3F99", "#CF6F8C", "#2F7A4F", "#C4962C", "#7D95CC", "#8A6BB0",
    "#2C8C99", "#B5543A", "#5B6B8C", "#9C7A2E", "#4F9D69", "#A0558F",
)
EDGE = "#B8C2D6"
NONE = "__none__"
COLOURINGS = {"department": "Département", "year": "Année", "day": "Jour de l'examen"}


def conflict_graph(university: University) -> nx.Graph:
    graph = nx.Graph()
    graph.add_nodes_from(university.courses_by_id)
    for (first, second), shared in university.conflict_weights.items():
        graph.add_edge(first, second, shared=shared)
    return graph


COLUMNS_PER_ROW = 3
RADIUS = 0.5
COLUMN_GAP = 2.6
YEAR_GAP = 1.45
ROW_GAP = 4 * YEAR_GAP + 1.65
FIGURE_WIDTH = 650


def _department_origin(index: int) -> tuple[float, float]:
    return (index % COLUMNS_PER_ROW) * COLUMN_GAP, -(index // COLUMNS_PER_ROW) * ROW_GAP


def structured_layout(university: University) -> dict[int, tuple[float, float]]:
    """One column per department, one small circle per year (year 1 at the top).

    A year's mandatory courses all conflict, so each circle is a clique; the
    lines between circles come from students retaking a previous-year course.
    """
    positions = {}
    for index, department in enumerate(university.departments):
        x0, y0 = _department_origin(index)
        for year in range(1, 5):
            members = sorted(course.id for course in university.courses
                             if course.department_id == department.id and course.year == year)
            centre_y = y0 - (year - 1) * YEAR_GAP
            for rank, course_id in enumerate(members):
                angle = pi / 2 + 2 * pi * rank / max(len(members), 1)
                positions[course_id] = (x0 + RADIUS * cos(angle), centre_y + RADIUS * sin(angle))
    return positions


@st.cache_data(show_spinner=False, max_entries=16)
def largest_clique(source: str, config: UniversityConfig, seed: int) -> int:
    graph = conflict_graph(load_university(source, config, seed))
    return max((len(clique) for clique in nx.find_cliques(graph)), default=0)


def _category(outcome: RunOutcome, course_id: int, colouring: str) -> tuple[object, str]:
    university = outcome.university
    course = university.courses_by_id[course_id]
    if colouring == "department":
        return course.department_id, university.departments_by_id[course.department_id].name
    if colouring == "year":
        return course.year, year_label(course.year)
    day = university.timeslots_by_id[outcome.result.schedule[course_id].timeslot_id].day
    return day, f"{DAY_NAMES[day % 7]} S{day // 7 + 1}"


def figure(outcome: RunOutcome, positions, colouring: str, focus: int | None) -> go.Figure:
    university, schedule = outcome.university, outcome.result.schedule
    neighbours = set(university.conflicts_by_course[focus]) if focus is not None else set()
    lit = neighbours | ({focus} if focus is not None else set())

    rows = (len(university.departments) - 1) // COLUMNS_PER_ROW + 1
    rightmost_column = min(len(university.departments), COLUMNS_PER_ROW) - 1

    def edge_trace(pairs, colour, width, name):
        xs, ys = [], []
        for first, second in pairs:
            xs += [positions[first][0], positions[second][0], None]
            ys += [positions[first][1], positions[second][1], None]
        return go.Scatter(x=xs, y=ys, mode="lines", line=dict(color=colour, width=width),
                          hoverinfo="skip", showlegend=False, name=name)

    traces = [edge_trace(university.conflict_weights, EDGE, 0.6, "conflits")]
    if focus is not None:
        traces.append(edge_trace(((focus, other) for other in neighbours), "#1F3F99", 2.2, "voisins"))

    largest = max(university.student_count_by_course.values(), default=1) or 1
    groups: dict[object, list[int]] = {}
    names: dict[object, str] = {}
    for course_id in university.courses_by_id:
        key, name = _category(outcome, course_id, colouring)
        groups.setdefault(key, []).append(course_id)
        names[key] = name
    for index, key in enumerate(sorted(groups)):
        members = groups[key]
        colour = PALETTE[index % len(PALETTE)]
        hover, sizes, opacities = [], [], []
        for course_id in members:
            students = university.student_count_by_course[course_id]
            slot = university.timeslots_by_id[schedule[course_id].timeslot_id]
            hover.append(
                f"<b>{university.courses_by_id[course_id].name}</b><br>{cohort_label(university, course_id)}"
                f"<br>{students} étudiants<br>{slot_label(slot)}"
                f"<br>{len(university.conflicts_by_course[course_id])} examens en conflit"
            )
            sizes.append(6 + 10 * sqrt(students / largest))
            opacities.append(1.0 if focus is None or course_id in lit else 0.15)
        traces.append(go.Scatter(
            x=[positions[c][0] for c in members], y=[positions[c][1] for c in members],
            mode="markers", name=names[key], hovertext=hover, hoverinfo="text",
            marker=dict(size=sizes, color=colour, opacity=opacities, line=dict(color="#FFFFFF", width=1)),
        ))

    if focus is not None:
        slot = university.timeslots_by_id[schedule[focus].timeslot_id]
        traces.append(go.Scatter(
            x=[positions[focus][0]], y=[positions[focus][1]], mode="markers+text", showlegend=False,
            hoverinfo="skip", text=[f"<b>{university.courses_by_id[focus].name}</b>, {slot_label(slot)}"],
            textposition="top center", textfont=dict(size=12, color="#1E2633"),
            marker=dict(size=28, color="rgba(0,0,0,0)", line=dict(color="#CF6F8C", width=3)),
        ))

    fig = go.Figure(traces)
    for index, department in enumerate(university.departments):
        x, y = _department_origin(index)
        fig.add_annotation(
            x=x, y=y + RADIUS + 0.16, yanchor="bottom", align="center",
            text="<br>".join(escape(line) for line in wrap(department.name, width=17)),
            hovertext=department.name, showarrow=False, font=dict(size=12, color="#1E2633"),
        )
    for year in range(1, 5):
        fig.add_annotation(x=-RADIUS - 0.25, y=-(year - 1) * YEAR_GAP, text=year_label(year), showarrow=False,
                           xanchor="right", font=dict(size=11, color="#4C566A"))
    fig.update_layout(
        width=FIGURE_WIDTH, height=max(555, 440 * rows + 75),
        margin=dict(l=10, r=10, t=10, b=120, autoexpand=False), plot_bgcolor="#FFFFFF",
        paper_bgcolor="#FFFFFF", hovermode="closest",
        legend=dict(orientation="h", yanchor="top", y=-0.02, x=0, title=COLOURINGS[colouring] + " :"),
        xaxis=dict(visible=False, range=[-1.6, rightmost_column * COLUMN_GAP + 1.25]),
        yaxis=dict(visible=False, scaleanchor="x", range=[-(rows - 1) * ROW_GAP - 3 * YEAR_GAP - 0.85, 1.8]),
        font=dict(family="Andika, sans-serif", color="#1E2633"),
    )
    return fig


def render(outcome: RunOutcome) -> None:
    university, schedule = outcome.university, outcome.result.schedule
    request = outcome.request
    positions = structured_layout(university)
    clique = largest_clique(request.source, request.university_config, request.university_seed)
    edges = len(university.conflict_weights)
    count = len(university.courses)
    density = 2 * edges / (count * (count - 1)) if count > 1 else 0.0

    st.markdown(
        "Chaque point est un examen ; un trait relie deux examens qui ont au moins un étudiant en "
        "commun. Deux examens reliés ne peuvent pas avoir lieu au même créneau : construire le "
        "calendrier revient à **colorier ce graphe** avec les créneaux comme couleurs. Chaque colonne "
        "est un département, chaque cercle une année."
    )
    columns = st.columns(4)
    columns[0].metric("Examens", fr_number(count))
    columns[1].metric("Paires en conflit", fr_number(edges))
    columns[2].metric("Densité", f"{fr_number(density * 100, 1)} %",
                      help="Part des paires d'examens qui partagent au moins un étudiant.")
    columns[3].metric("Plus grande clique", clique, help=(
        f"{clique} examens sont tous en conflit deux à deux : il faut au moins {clique} créneaux "
        f"différents. Le calendrier dispose de {len(university.weekday_timeslot_ids)} créneaux en "
        f"semaine et {len(university.all_timeslot_ids)} avec les samedis."))

    if schedule is None:
        st.info("La recherche a échoué : le graphe est affiché sans calendrier.")
        return

    left, right = st.columns([1, 2])
    colouring = left.radio("Couleur des examens", list(COLOURINGS), format_func=COLOURINGS.get,
                           key="graph_colouring", horizontal=True)
    options = [NONE] + sorted(university.courses_by_id, key=lambda c: university.courses_by_id[c].name)
    focus = right.selectbox(
        "Mettre en évidence un examen et ses conflits", options, key="graph_focus",
        format_func=lambda c: "Aucun" if c == NONE else
        f"{university.courses_by_id[c].name} ({cohort_label(university, c)})",
    )
    focus = None if focus == NONE else focus
    with st.container(key="conflict_graph_chart"):
        st.plotly_chart(
            figure(outcome, positions, colouring, focus), use_container_width=False,
            config={"displaylogo": False},
        )

    if focus is not None:
        slot = university.timeslots_by_id[schedule[focus].timeslot_id]
        neighbours = sorted(university.conflicts_by_course[focus],
                            key=lambda c: schedule[c].timeslot_id)
        st.caption(f"{university.courses_by_id[focus].name} ({slot_label(slot)}) est relié à "
                   f"{len(neighbours)} examens.")
        st.dataframe(pd.DataFrame({
            "Examen relié": university.courses_by_id[c].name,
            "Promotion": cohort_label(university, c),
            "Étudiants en commun": university.conflict_weights[min(c, focus), max(c, focus)],
            "Créneau": slot_label(university.timeslots_by_id[schedule[c].timeslot_id]),
            "Écart (jours)": abs(university.timeslots_by_id[schedule[c].timeslot_id].day - slot.day),
        } for c in neighbours), hide_index=True)
    else:
        st.caption("Dans un cercle, tous les cours obligatoires d'une promotion sont en conflit deux à "
                   "deux. Les traits entre deux cercles viennent des étudiants qui repassent un cours de "
                   "l'année précédente. Aucun trait ne relie deux départements : ils ne partagent "
                   "aucun étudiant et ne se gênent que par les salles et les surveillants.")

    with st.expander("Examens les plus contraints"):
        rows = sorted(university.courses_by_id,
                      key=lambda c: (-len(university.conflicts_by_course[c]), c))[:15]
        st.dataframe(pd.DataFrame({
            "Examen": university.courses_by_id[c].name,
            "Promotion": cohort_label(university, c),
            "Examens en conflit": len(university.conflicts_by_course[c]),
            "Étudiants": university.student_count_by_course[c],
            "Créneau": slot_label(university.timeslots_by_id[schedule[c].timeslot_id]),
        } for c in rows), hide_index=True)
