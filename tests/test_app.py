"""Smoke tests for the Streamlit app, run headless through Streamlit's AppTest."""

import pytest

pytest.importorskip("streamlit")

from streamlit.testing.v1 import AppTest  # noqa: E402

from ui.charts import history_table, penalty_chart  # noqa: E402
from ui.configuration import SCENARIOS, parse_capacities  # noqa: E402
from ui.labels import day_label, fr_number, fr_percent, solver_message  # noqa: E402
from ui.state import OUTCOME_KEY  # noqa: E402
from ui.validation import RULES, check  # noqa: E402

APP = "../app.py"  # relative to this file, as AppTest.from_file expects
TABS = ["Calendrier", "Graphe de conflits", "Optimisation", "À vous de jouer", "Ressources",
        "Comparaison", "Règles du problème"]


def launch(scenario: str = "petite", algorithm: str = "simulated_annealing", iterations: int = 300) -> AppTest:
    app = AppTest.from_file(APP, default_timeout=120).run()
    app.radio(key="scenario").set_value(scenario).run()
    app.selectbox(key="a_algorithm").set_value(algorithm)
    app.number_input(key="a_iterations").set_value(iterations)
    app.number_input(key="a_snapshots").set_value(25)
    app.button(key="run").click()
    return app.run()


def open_tab(app: AppTest, label: str) -> AppTest:
    app.session_state["result_tab"] = label
    return app.run()


def test_first_load_explains_the_rules():
    app = AppTest.from_file(APP, default_timeout=60).run()
    assert not app.exception
    assert OUTCOME_KEY not in app.session_state
    assert "Lancer" in app.info[0].value
    assert not app.tabs
    assert app.number_input(key="u_seed").value == 61
    assert [header.value for header in app.subheader] == ["Contraintes dures", "Pénalités"]


@pytest.mark.parametrize("scenario", list(SCENARIOS))
def test_every_scenario_opens_on_the_calendar(scenario):
    app = launch(scenario)
    assert not app.exception
    outcome = app.session_state[OUTCOME_KEY]
    assert outcome.result.success, outcome.result.message
    assert [tab.label for tab in app.tabs] == TABS
    assert len(outcome.result.schedule) == len(outcome.university.courses)
    assert app.tabs[0].children
    assert all(not tab.children for tab in app.tabs[1:])


def test_only_the_selected_results_tab_renders():
    app = launch("exemple")
    outcome = app.session_state[OUTCOME_KEY]
    for index, label in enumerate(TABS[1:], start=1):
        open_tab(app, label)
        assert not app.exception
        assert [bool(tab.children) for tab in app.tabs] == [i == index for i in range(len(TABS))]
    assert [header.value for header in app.subheader] == ["Contraintes dures", "Pénalités"]
    assert app.session_state[OUTCOME_KEY] is outcome


@pytest.mark.parametrize("algorithm", ["greedy", "hill_climbing"])
def test_other_algorithms_render(algorithm):
    app = launch("petite", algorithm)
    assert not app.exception
    assert app.session_state[OUTCOME_KEY].result.success


def test_choosing_a_scenario_fills_the_form():
    app = AppTest.from_file(APP, default_timeout=60).run()
    app.radio(key="scenario").set_value("limitees").run()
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
    app.run()
    app.selectbox(key="cal_year").set_value(2)
    app.run()
    assert any("promotion" in (m.value or "") for m in [*app.warning, *app.success])

    open_tab(app, "Graphe de conflits")
    app.selectbox(key="graph_focus").set_value(outcome.university.courses[0].id).run()
    open_tab(app, "Optimisation")
    app.select_slider(key="replay_index").set_value(3).run()
    app.checkbox(key="replay_only_moved").check().run()
    assert not app.exception
    open_tab(app, "Calendrier")
    assert app.selectbox(key="cal_department").value == department
    assert app.selectbox(key="cal_year").value == 2

    chart = penalty_chart(history_table(outcome)).to_dict()
    assert all(not layer["encoding"]["y"]["scale"].get("reverse", False) for layer in chart["layer"])
    assert "Pénalité courante" in chart["layer"][0]["transform"][0]["filter"]
    assert "Meilleure pénalité" in chart["layer"][1]["transform"][0]["filter"]


def test_comparison_runs_three_algorithms_from_one_start():
    app = launch("petite", iterations=200)
    open_tab(app, "Comparaison")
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
    assert any("réduisent strictement la pénalité" in item.value for item in app.markdown)
    table = next(frame.value for frame in app.dataframe if "Mouvements acceptés" in frame.value)
    accepted = table["Mouvements acceptés"]
    assert accepted.dtype.name == "Int64"
    assert accepted.isna().tolist() == [True, False, False]
    assert table["Examens le samedi"].dtype.name == "Int64"


def test_comparison_over_several_seeds():
    app = launch("petite", iterations=150)
    open_tab(app, "Comparaison")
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


def test_game_moves_follow_the_rules_and_can_be_undone():
    from core import evaluate_schedule, validate_schedule

    app = launch("petite", iterations=300)
    open_tab(app, "À vous de jouer")
    outcome = app.session_state[OUTCOME_KEY]
    game = app.session_state["game"]
    weights = outcome.request.solver_config.weights
    start = game.start
    assert game.target == outcome.result.final_penalty.total
    for _ in range(3):
        app.button(key="game_move").click()
        app.run()
        assert not app.exception
    game = app.session_state["game"]
    assert len(game.moves) == 3
    assert validate_schedule(outcome.university, game.schedule, require_complete=True,
                             allowed_timeslot_ids=game.allowed).is_valid
    assert game.allowed == outcome.university.weekday_timeslot_ids
    assert game.penalty == pytest.approx(evaluate_schedule(outcome.university, game.schedule, weights).total)
    app.button(key="game_undo").click()
    app.run()
    assert len(app.session_state["game"].moves) == 2
    app.button(key="game_reset").click()
    app.run()
    assert not app.session_state["game"].moves
    assert app.session_state["game"].penalty == start


def test_game_options_explain_closed_sessions():
    from core import generate_university
    from ui.configuration import SCENARIOS
    from ui.game import options_for

    from algorithms import solve
    from core import SolverConfig

    university = generate_university(SCENARIOS["petite"].university, 42)
    schedule = dict(solve(university, SolverConfig()).schedule)
    course_id = next(iter(schedule))
    options = options_for(university, schedule, course_id, SolverConfig().weights)
    assert len(options) == len(university.timeslots)
    assert sum(o.reason == "Créneau actuel" for o in options) == 1
    assert any(o.reason.startswith("Étudiants en commun") for o in options)
    assert all((o.delta is None) == (o.rooms is None) for o in options)
    weekday = options_for(university, schedule, course_id, SolverConfig().weights,
                          university.weekday_timeslot_ids)
    saturday = [o for o in weekday if university.timeslots_by_id[o.slot_id].is_saturday]
    assert saturday and all(o.delta is None and o.reason.startswith("Samedi") for o in saturday)


def test_hard_constraints_are_checked_on_screen():
    app = launch("gsu")
    assert not app.exception
    assert "les 6 règles sont respectées" in app.success[0].value
    outcome = app.session_state[OUTCOME_KEY]
    table, violations = check(outcome.university, outcome.result.schedule)
    assert not violations
    assert list(table["Statut"]) == ["Respectée"] * len(RULES)


def test_hard_constraint_check_reports_each_broken_rule():
    app = launch("exemple")
    outcome = app.session_state[OUTCOME_KEY]
    schedule = dict(outcome.result.schedule)
    first, second = sorted(schedule)[:2]
    schedule[second] = schedule[first]  # same slot and same rooms
    del schedule[sorted(schedule)[-1]]
    table, violations = check(outcome.university, schedule)
    broken = dict(zip(table["Contrainte dure"], table["Violations"]))
    assert broken[RULES[0][0]] >= 1  # missing exam
    assert broken[RULES[3][0]] >= 1  # room used twice
    assert violations


def test_preparation_days_can_be_changed():
    app = AppTest.from_file(APP, default_timeout=120).run()
    app.radio(key="scenario").set_value("exemple").run()
    app.number_input(key="a_iterations").set_value(200)
    for index, days in enumerate((1, 1, 2, 2, 3)):
        app.number_input(key=f"w_prep_{index}").set_value(days)
    app.button(key="run").click()
    app.run()
    assert not app.exception
    weights = app.session_state[OUTCOME_KEY].request.solver_config.weights
    assert weights.preparation_days_by_credit == (1, 1, 2, 2, 3)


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
