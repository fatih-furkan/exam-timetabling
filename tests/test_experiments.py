"""Smoke tests for the experiment runner on a tiny suite."""

from collections import Counter
from dataclasses import replace

import pytest

from algorithms import solve
from core import SolverConfig, generate_university, validate_schedule
from experiments.run import decode_schedule, load_rows, run_suite
from experiments.scenarios import SCENARIOS, SUITES, WEIGHT_VARIANTS, Suite, local_solver_options

from instances import STRESS, UNSOLVABLE

TINY = Suite(
    "tiny", (("tiny", "default"), ("tiny", "room_split_10"), ("unsolvable", "default")),
    instance_seeds=(1, 2), algorithm_seeds=(0, 1), iterations=200, history_every=50,
    scenarios={"tiny": STRESS["small"], "unsolvable": UNSOLVABLE["no_invigilators"]},
)


def test_suite_definitions_are_consistent():
    for suite in SUITES.values():
        for scenario, weights in suite.cases:
            assert scenario in SCENARIOS and weights in WEIGHT_VARIANTS
    options = local_solver_options("sa_spread", 50_000)
    config = SolverConfig(**options, iterations=50_000)
    assert config.initial_temperature * config.cooling_rate ** 49_999 == __import__("pytest").approx(0.2)


def test_tiny_suite_runs_resumes_and_matches_direct_solve(tmp_path):
    path = run_suite(TINY, tmp_path, workers=2, log=lambda _: None)
    rows = load_rows(path)
    # 3 cases x 2 instances greedy; local search only where greedy succeeded.
    greedy = [r for r in rows if r["algorithm"] == "greedy"]
    assert len(greedy) == 6
    solved = [r for r in greedy if r["success"]]
    assert {r["scenario"] for r in solved} == {"tiny"}
    assert len(rows) == 6 + len(solved) * 3 * 2
    assert all(count == 1 for count in Counter(
        (r["scenario"], r["weights"], r["instance_seed"], r["algorithm"], r["seed"]) for r in rows
    ).values())

    for row in rows:
        if not row["success"]:
            assert row["schedule"] is None and row["final_penalty"] is None
            continue
        university = generate_university(TINY.scenarios[row["scenario"]], seed=row["instance_seed"])
        schedule = decode_schedule(row["schedule"])
        assert validate_schedule(university, schedule, require_complete=True,
                                 allowed_timeslot_ids=university.all_timeslot_ids).is_valid
        assert row["weight_values"]["squared_room_split"] == (10 if row["weights"] == "room_split_10" else 1)
        if row["algorithm"] != "greedy":
            start = next(r for r in solved if (r["scenario"], r["weights"], r["instance_seed"]) ==
                         (row["scenario"], row["weights"], row["instance_seed"]))
            assert row["initial_penalty"] == start["final_penalty"]
            iterations = [step[0] for step in row["history"]]
            assert iterations == list(range(0, 201, 50))
            assert row["final_penalty"]["total"] <= row["initial_penalty"]["total"]

    row = next(r for r in rows if r["algorithm"] == "sa_spread" and r["success"])
    start = next(r for r in solved if (r["scenario"], r["weights"], r["instance_seed"]) ==
                 (row["scenario"], row["weights"], row["instance_seed"]))
    direct = solve(
        generate_university(TINY.scenarios[row["scenario"]], seed=row["instance_seed"]),
        SolverConfig(seed=row["seed"], iterations=200, weights=WEIGHT_VARIANTS[row["weights"]],
                     initial_schedule=decode_schedule(start["schedule"]),
                     **local_solver_options("sa_spread", 200)),
    )
    assert direct.final_penalty.total == row["final_penalty"]["total"]

    size = path.stat().st_size
    run_suite(TINY, tmp_path, workers=1, log=lambda _: None)
    assert path.stat().st_size == size


def test_cut_off_last_line_is_rerun(tmp_path):
    path = run_suite(TINY, tmp_path, workers=1, log=lambda _: None)
    lines = path.read_text().splitlines()
    path.write_text("\n".join(lines[:-1]) + "\n" + lines[-1][:20])
    run_suite(TINY, tmp_path, workers=1, log=lambda _: None)
    assert len(load_rows(path)) == len(lines)


def test_resume_rejects_results_from_another_preparation_setting(tmp_path):
    path = run_suite(TINY, tmp_path, workers=1, log=lambda _: None)
    old_bytes = path.read_bytes()
    old_defaults = replace(TINY.weights["default"], preparation_days_by_credit=(1, 1, 2, 2, 3))
    changed = replace(TINY, weights={**TINY.weights, "default": old_defaults})
    with pytest.raises(ValueError, match="different penalty settings"):
        run_suite(changed, tmp_path, workers=1, log=lambda _: None)
    assert path.read_bytes() == old_bytes
