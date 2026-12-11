"""Sidebar: a scenario picker, then one form with the university, the algorithm
and the penalty weights. Nothing runs until « Lancer » is pressed.

The scenario picker sits outside the form so that choosing a scenario fills
the form at once; every form widget reads its value from ``st.session_state``.
"""

from dataclasses import dataclass

import streamlit as st

from core import PenaltyWeights, SolverConfig, UniversityConfig

from .labels import ALGORITHM_LABELS, PENALTY_LABELS
from .state import RunRequest


@dataclass(frozen=True)
class Scenario:
    label: str
    description: str
    source: str
    university: UniversityConfig


SCENARIOS = {
    "standard": Scenario(
        "Université standard",
        "3 facultés, 6 départements, 144 examens. Le cas de référence.",
        "synthetic", UniversityConfig(),
    ),
    "petite": Scenario(
        "Petite université",
        "2 facultés, 80 examens. Rapide, pratique pour suivre l'algorithme pas à pas.",
        "synthetic", UniversityConfig(
            faculty_count=2, departments_per_faculty=2, courses_per_year=5, students_per_year=(20, 60),
            room_capacities=(30, 45, 60, 80, 100, 120),
        ),
    ),
    "grande": Scenario(
        "Grande université",
        "4 facultés, 12 départements, 288 examens.",
        "synthetic", UniversityConfig(
            faculty_count=4, departments_per_faculty=3, students_per_year=(30, 130),
            room_capacities=(30, 30, 45, 45, 60, 60, 80, 80, 100, 120, 150, 200),
            invigilators_per_faculty=(5, 8),
        ),
    ),
    "limitees": Scenario(
        "Ressources limitées",
        "4 salles et 3 surveillants par faculté : le samedi devient nécessaire.",
        "synthetic", UniversityConfig(room_capacities=(45, 60, 80, 120), invigilators_per_faculty=(3, 3)),
    ),
    "exemple": Scenario(
        "Exemple minimal",
        "4 examens et 2 étudiants, l'exemple fourni avec le code. Les paramètres de "
        "l'université sont ignorés.",
        "example", UniversityConfig(),
    ),
    "gsu": Scenario(
        "Université Galatasaray — automne 2026–2027",
        "12 programmes, 211 examens et 63 salles. Inscriptions simulées à partir du catalogue GSÜ.",
        "gsu", UniversityConfig(students_per_year=(30, 47)),
    ),
}

_DEFAULT_WEIGHTS = PenaltyWeights()
PREPARATION_LABELS = ("2 crédits", "3 crédits", "4 crédits", "5 crédits", "6 crédits et plus")
_DEFAULT_SOLVER = SolverConfig()


def _apply_scenario() -> None:
    """Copy the chosen scenario into the form widgets (runs before the rerun draws them)."""
    config = SCENARIOS[st.session_state.scenario].university
    st.session_state.update({
        "u_faculties": config.faculty_count,
        "u_departments": config.departments_per_faculty,
        "u_courses": config.courses_per_year,
        "u_students": config.students_per_year,
        "u_carryover": config.carryover_probability,
        "u_invigilators": config.invigilators_per_faculty,
        "u_rooms": ", ".join(str(capacity) for capacity in config.room_capacities),
    })


def _init_state() -> None:
    for index, days in enumerate(_DEFAULT_WEIGHTS.preparation_days_by_credit):
        st.session_state.setdefault(f"w_prep_{index}", days)
    if "scenario" in st.session_state:
        return
    st.session_state.scenario = "standard"
    _apply_scenario()
    st.session_state.update({
        "u_seed": 61,
        "a_algorithm": "simulated_annealing",
        "a_iterations": 2_000,
        "a_seed": 0,
        "a_attempts": _DEFAULT_SOLVER.greedy_attempts,
        "a_t0": _DEFAULT_SOLVER.initial_temperature,
        "a_cooling": _DEFAULT_SOLVER.cooling_rate,
        "a_tmin": _DEFAULT_SOLVER.minimum_temperature,
        "a_snapshots": 50,
        **{f"w_{name}": float(getattr(_DEFAULT_WEIGHTS, name)) for name in PENALTY_LABELS},
    })


def parse_capacities(text: str) -> tuple[int, ...]:
    """``"30, 45 60"`` → ``(30, 45, 60)``. Raises ``ValueError`` with a French message."""
    parts = text.replace(";", ",").replace(",", " ").split()
    if not parts:
        raise ValueError("indiquez au moins une capacité de salle")
    try:
        capacities = tuple(int(part) for part in parts)
    except ValueError:
        raise ValueError("les capacités des salles doivent être des nombres entiers") from None
    if any(capacity <= 0 for capacity in capacities):
        raise ValueError("chaque capacité de salle doit être positive")
    return capacities


def render_sidebar() -> RunRequest | None:
    """Draw the sidebar; return a request only on the run in which « Lancer » was pressed."""
    _init_state()
    with st.sidebar:
        st.header("Paramètres")
        st.radio(
            "Scénario", options=list(SCENARIOS), format_func=lambda key: SCENARIOS[key].label,
            key="scenario", on_change=_apply_scenario,
            help="Charge un scénario et ses paramètres de départ.",
        )
        scenario = SCENARIOS[st.session_state.scenario]
        st.caption(scenario.description)

        with st.form("run_form", border=False):
            with st.expander("Université", expanded=False):
                if scenario.source == "gsu":
                    st.caption("Cours et surveillants issus des données GSÜ. Salles et capacités fixées par le scénario.")
                else:
                    st.number_input("Facultés", 1, 10, key="u_faculties")
                    st.number_input("Départements par faculté", 1, 6, key="u_departments")
                    st.number_input("Cours obligatoires par année", 1, 10, key="u_courses",
                                    help="Chaque cours a exactement un examen final.")
                st.slider("Étudiants par promotion", 1, 300, key="u_students")
                st.slider("Part d'étudiants avec un cours de l'année précédente", 0.0, 1.0,
                          step=0.05, key="u_carryover",
                          help="Ces étudiants relient deux promotions dans le graphe de conflits. "
                               "Plus la part est grande, plus le problème est difficile.")
                if scenario.source != "gsu":
                    st.slider("Surveillants par faculté", 0, 20, key="u_invigilators",
                              help="Chaque salle utilisée consomme un surveillant de la faculté de l'examen.")
                    st.text_input("Capacités des salles", key="u_rooms",
                                  help="Une capacité par salle, séparées par des virgules.")
                st.number_input("Graine de l'université", 0, 1_000_000, key="u_seed",
                                help="Même graine et mêmes paramètres : même université.")

            with st.expander("Algorithme", expanded=True):
                st.selectbox("Méthode", options=list(ALGORITHM_LABELS),
                             format_func=ALGORITHM_LABELS.get, key="a_algorithm")
                st.number_input("Itérations", 0, 200_000, step=500, key="a_iterations",
                                help="Nombre de voisins essayés. Ignoré par l'algorithme glouton.")
                st.number_input("Instantané toutes les N itérations", 0, 10_000, step=10,
                                key="a_snapshots",
                                help="Calendriers enregistrés pour le rejeu. 0 désactive le rejeu.")
                st.number_input("Graine de l'algorithme", 0, 1_000_000, key="a_seed")
                st.number_input("Tentatives du glouton", 1, 200, key="a_attempts",
                                help="Essais sur les jours de semaine avant d'ouvrir le samedi.")
                st.markdown("**Recuit simulé**")
                st.number_input("Température initiale", 0.01, 100_000.0, key="a_t0")
                st.number_input("Taux de refroidissement", 0.5, 0.9999, step=0.001,
                                format="%.4f", key="a_cooling",
                                help="La température est multipliée par ce taux à chaque itération.")
                st.number_input("Température minimale", 0.0001, 1_000.0, format="%.4f", key="a_tmin")

            with st.expander("Pondération des pénalités", expanded=False):
                for name, label in PENALTY_LABELS.items():
                    st.number_input(label, 0.0, 10_000.0, step=1.0, key=f"w_{name}")
                st.markdown("**Jours de révision attendus avant un examen**")
                st.caption("Jours entièrement libres souhaités avant l'examen, selon ses crédits. Chaque jour "
                           "manquant compte dans « Jours de préparation manquants ».")
                for index, label in enumerate(PREPARATION_LABELS):
                    st.number_input(label, 0, 14, step=1, key=f"w_prep_{index}")

            submitted = st.form_submit_button("Lancer", type="primary", key="run")

    if not submitted:
        return None
    return build_request(st.session_state)


def build_request(values) -> RunRequest | None:
    """Turn the form values into a request; show an error and return None if they are invalid."""
    scenario = SCENARIOS[values["scenario"]]
    try:
        enrollment = {
            "students_per_year": tuple(values["u_students"]),
            "carryover_probability": float(values["u_carryover"]),
        }
        if scenario.source == "gsu":
            university = UniversityConfig(**enrollment)
        else:
            university = UniversityConfig(
                faculty_count=int(values["u_faculties"]),
                departments_per_faculty=int(values["u_departments"]),
                courses_per_year=int(values["u_courses"]),
                invigilators_per_faculty=tuple(values["u_invigilators"]),
                room_capacities=parse_capacities(values["u_rooms"]),
                **enrollment,
            )
        weights = PenaltyWeights(
            **{name: float(values[f"w_{name}"]) for name in PENALTY_LABELS},
            preparation_days_by_credit=tuple(
                int(values.get(f"w_prep_{index}", days))
                for index, days in enumerate(_DEFAULT_WEIGHTS.preparation_days_by_credit)
            ),
        )
        solver = SolverConfig(
            algorithm=values["a_algorithm"],
            seed=int(values["a_seed"]),
            iterations=int(values["a_iterations"]),
            greedy_attempts=int(values["a_attempts"]),
            initial_temperature=float(values["a_t0"]),
            cooling_rate=float(values["a_cooling"]),
            minimum_temperature=float(values["a_tmin"]),
            snapshot_interval=int(values["a_snapshots"]),
            weights=weights,
        )
    except ValueError as error:
        st.sidebar.error(f"Paramètres invalides : {error}.")
        return None
    return RunRequest(
        source=scenario.source,
        university_config=university,
        university_seed=int(values["u_seed"]),
        solver_config=solver,
    )
