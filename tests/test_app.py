"""Smoke tests for the Streamlit app, run headless through Streamlit's AppTest."""

import pytest

pytest.importorskip("streamlit")

from streamlit.testing.v1 import AppTest  # noqa: E402

from ui.configuration import SCENARIOS, parse_capacities  # noqa: E402
from ui.labels import day_label, fr_number, fr_percent, solver_message  # noqa: E402
from ui.state import OUTCOME_KEY  # noqa: E402

APP = "../app.py"  # relative to this file, as AppTest.from_file expects
TABS = ["Calendrier", "Graphe de conflits", "Optimisation", "Ressources", "Comparaison",
        "Règles du problème"]


def launch(scenario: str = "petite", algorithm: str = "simulated_annealing", iterations: int = 300) -> AppTest:
    app = AppTest.from_file(APP, default_timeout=120).run()
    app.selectbox(key="scenario").set_value(scenario).run()
    app.selectbox(key="a_algorithm").set_value(algorithm)
    app.number_input(key="a_iterations").set_value(iterations)
    app.number_input(key="a_snapshots").set_value(25)
    app.button(key="run").click()
    return app.run()


def test_first_load_explains_the_rules():
    app = AppTest.from_file(APP, default_timeout=60).run()
    assert not app.exception
    assert OUTCOME_KEY not in app.session_state
    assert "Lancer" in app.info[0].value
    assert not app.tabs
    assert [header.value for header in app.subheader] == ["Contraintes dures", "Pénalités"]


@pytest.mark.parametrize("scenario", list(SCENARIOS))
def test_every_scenario_renders_every_tab(scenario):
    app = launch(scenario)
    assert not app.exception
    outcome = app.session_state[OUTCOME_KEY]
    assert outcome.result.success, outcome.result.message
    assert [tab.label for tab in app.tabs] == TABS
    assert len(outcome.result.schedule) == len(outcome.university.courses)


@pytest.mark.parametrize("algorithm", ["greedy", "hill_climbing"])
def test_other_algorithms_render(algorithm):
    app = launch("petite", algorithm)
    assert not app.exception
    assert app.session_state[OUTCOME_KEY].result.success


def test_choosing_a_scenario_fills_the_form():
    app = AppTest.from_file(APP, default_timeout=60).run()
    app.selectbox(key="scenario").set_value("limitees").run()
    assert app.text_input(key="u_rooms").value == "45, 60, 80, 120"
    assert app.slider(key="u_invigilators").value == (3, 3)


def test_invalid_rooms_show_an_error_and_keep_the_last_result():
    app = launch("petite", "greedy")
    first = app.session_state[OUTCOME_KEY]
    app.text_input(key="u_rooms").set_value("30, abc")
    app.button(key="run").click()
    app.run()
    assert not app.exception
    assert any("Paramètres invalides" in error.value for error in app.sidebar.error)
    assert app.session_state[OUTCOME_KEY] is first


def test_result_survives_reruns_without_resolving():
    app = launch("petite", "hill_climbing")
    first = app.session_state[OUTCOME_KEY]
    app.selectbox(key="a_algorithm").set_value("greedy")  # changed but not submitted
    app.run()
    assert app.session_state[OUTCOME_KEY] is first


def test_class_view_graph_focus_and_replay():
    app = launch("petite")
    outcome = app.session_state[OUTCOME_KEY]
    department = outcome.university.departments[0].id
    app.selectbox(key="cal_department").set_value(department)
    app.selectbox(key="cal_year").set_value(2)
    app.selectbox(key="graph_focus").set_value(outcome.university.courses[0].id)
    app.select_slider(key="replay_index").set_value(3)
    app.run()
    app.checkbox(key="replay_only_moved").check()
    app.run()
    assert not app.exception
    assert any("promotion" in (m.value or "") for m in [*app.warning, *app.success])


def test_comparison_runs_three_algorithms_from_one_start():
    app = launch("petite", iterations=200)
    app.button(key="compare").click()
    app.run()
    assert not app.exception
    _, runs = app.session_state["comparison"]
    assert len(runs) == 1
    results = runs[0].results
    assert set(results) == {"greedy", "hill_climbing", "simulated_annealing"}
    start = results["greedy"].final_penalty.total
    assert results["hill_climbing"].initial_penalty.total == start
    assert results["simulated_annealing"].initial_penalty.total == start


def test_comparison_over_several_seeds():
    app = launch("petite", iterations=150)
    app.number_input(key="compare_seeds").set_value(4)
    app.button(key="compare").click()
    app.run()
    assert not app.exception
    _, runs = app.session_state["comparison"]
    assert [run.seed for run in runs] == [0, 1, 2, 3]
    for run in runs:
        start = run.results["greedy"].final_penalty.total
        for algorithm in ("hill_climbing", "simulated_annealing"):
            assert run.results[algorithm].initial_penalty.total == start
            assert run.results[algorithm].final_penalty.total <= start
    assert any("Sur 4 graines" in (m.value or "") for m in app.markdown)


def test_day_label_matches_the_core_calendar():
    assert day_label(0) == "Lun S1"
    assert day_label(4) == "Ven S1"
    assert day_label(5) == "Sam S1"
    assert day_label(7) == "Lun S2"
    assert day_label(12) == "Sam S2"


def test_french_number_formats():
    assert fr_number(26112) == "26 112"
    assert fr_number(0.318, 2) == "0,32"
    assert fr_percent(-0.026) == "-2,6 %"


def test_room_capacities_are_parsed():
    assert parse_capacities("30, 45 60;80") == (30, 45, 60, 80)
    for text in ("", "30, abc", "30, -5"):
        with pytest.raises(ValueError):
            parse_capacities(text)


def test_solver_messages_are_translated():
    message = "Greedy found a schedule on attempt 1 using weekday slots. Accepted 109 of 1000 moves."
    assert solver_message(message) == (
        "Calendrier construit par l’algorithme glouton (tentative 1, jours de semaine). "
        "109 mouvements acceptés sur 1000."
    )
    assert solver_message("Something new.") == "Something new."
