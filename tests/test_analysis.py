"""Analysis helpers: number formatting, statistics, SVG output and the report build."""

import json
import xml.etree.ElementTree as ET
from math import comb

import pytest

from experiments import analysis
from experiments.analysis import (
    bar_chart, bar_path, build_report, fmt, line_chart, mean_sd, nice_ticks, sign_test, weight_label,
)
from experiments.run import load_rows, run_suite
from experiments.scenarios import Suite

SVG = "{http://www.w3.org/2000/svg}"


@pytest.mark.parametrize("value, digits, expected", [
    (1234.5, 1, "1.234,5"),
    (0.25, 2, "0,25"),
    (1234567, 0, "1.234.567"),
    (-3.2, 1, "−3,2"),
])
def test_turkish_number_format(value, digits, expected):
    assert fmt(value, digits) == expected


def test_mean_and_sample_standard_deviation():
    assert mean_sd([]) == "—"
    assert mean_sd([5.0]) == "5,0 ± 0,0"
    assert mean_sd([2, 4, 4, 4, 5, 5, 7, 9], 2) == "5,00 ± 2,14"   # sample sd = sqrt(32 / 7)
    assert mean_sd([0.1, 0.3], 0, scale=100) == "20 ± 14"


def test_sign_test_exact_values():
    assert sign_test([]) == 1.0
    assert sign_test([0, 0, 0]) == 1.0
    assert sign_test([-1] * 10) == pytest.approx(2 / 2**10)
    # 7 better, 3 worse: two-sided tail of Binomial(10, 1/2) at 3.
    expected = 2 * sum(comb(10, i) for i in range(4)) / 2**10
    assert sign_test([-1] * 7 + [1] * 3) == pytest.approx(expected)
    # Ties are dropped; a balanced split is never significant.
    assert sign_test([-1, 1, 0, 0]) == 1.0


@pytest.mark.parametrize("low, high", [(0, 1), (0, 47.3), (-76.4, 176.3), (75.7, 100), (0, 500_000), (5, 5)])
def test_nice_ticks_cover_range_with_round_steps(low, high):
    ticks = nice_ticks(low, high)
    assert ticks[0] <= low and ticks[-1] >= high
    steps = {round(b - a, 9) for a, b in zip(ticks, ticks[1:])}
    assert len(steps) == 1
    step = steps.pop()
    mantissa = step / 10 ** int(f"{step:e}".split("e")[1])
    assert round(mantissa, 6) in (1, 2, 5)
    assert 2 <= len(ticks) <= 12


def test_bar_path_is_square_at_baseline_and_rounded_at_data_end():
    right = bar_path(100, 200, 10, 10)
    assert right.startswith("M100.0,10.0 H196.0") and right.endswith("H100.0 Z")
    left = bar_path(100, 20, 10, 10)
    assert left.startswith("M100.0,10.0 H24.0") and " 0 0 0 " in left
    assert bar_path(100, 100, 10, 10) == ""


def parse(svg: str) -> ET.Element:
    root = ET.fromstring(svg.encode("utf-8"))
    assert root.tag == f"{SVG}svg"
    return root


def test_bar_chart_draws_one_bar_per_value_and_notes_missing_groups():
    groups = [("a", "Grup A"), ("b", "Grup B"), ("c", "Grup C")]
    series = [("x", "X", "#257de0"), ("y", "Y", "#f47230")]
    values = {("a", "x"): 10.0, ("a", "y"): -5.0, ("b", "x"): 3.0, ("b", "y"): 4.0}
    root = parse(bar_chart("T", "S", groups, series, values, axis_label="%", notes={"c": "yok"}))
    bars = [p for p in root.iter(f"{SVG}path") if p.find(f"{SVG}title") is not None]
    assert len(bars) == len(values)
    texts = [t.text for t in root.iter(f"{SVG}text")]
    assert "yok" in texts and "Grup C" in texts
    assert "X" in texts and "Y" in texts  # legend for two series


def test_single_series_bar_chart_has_no_legend():
    root = parse(bar_chart("T", "S", [("a", "A")], [("x", "Seri", "#257de0")], {("a", "x"): 1.0}, axis_label="%"))
    assert "Seri" not in [t.text for t in root.iter(f"{SVG}text")]


def test_line_chart_legend_carries_final_values():
    series = [("Bir", "#257de0", [(0, 100.0), (10, 80.0)]), ("İki", "#f47230", [(0, 100.0), (10, 75.5)])]
    root = parse(line_chart("T", "S", series, x_label="x", y_label="y"))
    texts = [t.text for t in root.iter(f"{SVG}text")]
    assert "Bir — 80,0" in texts and "İki — 75,5" in texts
    assert len(list(root.iter(f"{SVG}circle"))) == 2


def test_weight_labels_name_the_changed_field():
    assert weight_label("same_day_load_double") == "Aynı gün yükü ağırlığı 1 → 2"
    assert weight_label("preparation_9") == "Hazırlık ağırlığı 3 → 9"
    assert weight_label("same_day_load_half") == "Aynı gün yükü ağırlığı 1 → 0,5"
    assert weight_label("default") == "default"


def test_convergence_points_average_relative_best_penalty():
    rows = [
        {"algorithm": "hill_climbing", "success": True, "history": [[0, 200, 200], [10, 150, 150]]},
        {"algorithm": "hill_climbing", "success": True, "history": [[0, 100, 100], [10, 90, 90]]},
        {"algorithm": "sa_default", "success": True, "history": [[0, 100, 100], [10, 10, 10]]},
    ]
    assert analysis.convergence_points(rows, "hill_climbing") == [(0, 100.0), (10, 82.5)]


SMALL = Suite(
    "small", (("size_small", "default"), ("size_small", "preparation_9")),
    instance_seeds=(42,), algorithm_seeds=(0, 1), iterations=300, history_every=100,
)


def test_report_builds_from_a_small_suite(tmp_path):
    rows = load_rows(run_suite(SMALL, tmp_path / "runs", workers=1, log=lambda _: None))
    results = tmp_path / "results"
    results.mkdir()
    by_weights = {name: [r for r in rows if r["weights"] == name] for name in ("default", "preparation_9")}
    for name, members in (("main", by_weights["default"]), ("headline", by_weights["default"]),
                          ("weights", by_weights["preparation_9"])):
        (results / f"{name}.jsonl").write_text("".join(json.dumps(row) + "\n" for row in members))
    written = {path.name for path in build_report(results, tmp_path / "report")}
    assert written == {"tables.md", "convergence.svg", "improvement_by_scenario.svg"}
    for name in written - {"tables.md"}:
        parse((tmp_path / "report" / name).read_text(encoding="utf-8"))
    tables = (tmp_path / "report" / "tables.md").read_text(encoding="utf-8")
    assert "## Senaryolar (main)" in tables and "## Uzun koşu (headline)" in tables
    # The weight study needs the default/default baseline, which this suite does not run.
    assert "| Küçük üniversite | preparation_9 |" in tables
    assert "hard constraint ihlali: 0" in tables and " ± " in tables
    for section in ("## Doğrulama ve başarı", "### Bileşen bazlı ceza (ham değerler)",
                    "### Öğrenci başına normalize ceza", "### İncelenen aday çözüm sayısı",
                    "## Problem büyüklüğü, çözüm uzayı ve karmaşıklık", "### Öğrenci ve kaynak metrikleri"):
        assert section in tables
