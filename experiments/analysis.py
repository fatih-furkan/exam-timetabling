"""Tables and SVG figures from the stored experiment results.

    python3 -m experiments.analysis                 # writes experiments/report/

Only the standard library is used. Figures are static SVG files for the report;
every value they show is also in ``tables.md``.
"""

from __future__ import annotations

import argparse
from collections import defaultdict
from dataclasses import asdict
from functools import lru_cache
from math import comb, floor, log10
from pathlib import Path
from statistics import mean, median, stdev
from xml.sax.saxutils import escape

from core import PenaltyWeights, evaluate_schedule, generate_university, validate_schedule
from experiments.metrics import exam_flexibility, paired_differences, run_metrics, schedule_metrics, win_rate
from experiments.run import RESULTS_DIR, decode_schedule, load_rows, run_key
from experiments.scenarios import LOCAL_VARIANTS, SCENARIOS, WEIGHT_VARIANTS

REPORT_DIR = Path(__file__).resolve().parent / "report"
ALGORITHMS = ("greedy",) + LOCAL_VARIANTS
DEFAULT_WEIGHTS = PenaltyWeights()

LABELS = {
    "greedy": "Greedy",
    "hill_climbing": "Hill Climbing",
    "sa_default": "SA (varsayılan)",
    "sa_spread": "SA (yayılmış)",
}
SCENARIO_LABELS = {
    "default": "Varsayılan",
    "size_small": "Küçük üniversite",
    "size_large": "Büyük üniversite",
    "fewer_rooms": "Az derslik",
    "scarce_invigilators": "Az gözetmen",
    "saturday_needed": "Cumartesi gerekli",
    "crowded_cohorts": "Kalabalık sınıflar",
    "carryover_0": "Alttan ders %0",
    "carryover_40": "Alttan ders %40",
    "carryover_100": "Alttan ders %100",
}
COMPONENT_LABELS = {
    "same_day_credit_load": "Aynı gün kredi yükü",
    "missing_preparation_days": "Eksik hazırlık günü",
    "squared_room_split": "Bölünme²",
    "saturday_exams": "Cumartesi sınavı",
}
# Which raw component each weight variant family is meant to move.
WEIGHT_TARGETS = {
    "same_day_load": "same_day_credit_load",
    "preparation": "missing_preparation_days",
    "room_split": "squared_room_split",
    "saturday": "saturday_exams",
}
COMPARISONS = (("sa_default", "hill_climbing"), ("sa_spread", "hill_climbing"), ("sa_spread", "sa_default"))

# Chart tokens: validated categorical slots 1-3 (light surface) and neutral inks.
COLORS = {"hill_climbing": "#257de0", "sa_default": "#f47230", "sa_spread": "#00b894"}
SINGLE_SERIES = "#257de0"
INK, INK_2, GRID, AXIS, SURFACE = "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#ffffff"
FONT = "system-ui, -apple-system, 'Segoe UI', 'DejaVu Sans', Arial, sans-serif"


# ----------------------------------------------------------------------------- formatting


def fmt(value: float, digits: int = 1) -> str:
    """Turkish number format: ``.`` groups thousands, ``,`` marks decimals."""
    text = f"{value:,.{digits}f}"
    return text.replace(",", "_").replace(".", ",").replace("_", ".").replace("-", "\u2212")


def fmt_p(p: float) -> str:
    return "p<0,001" if p < 0.001 else f"p={fmt(p, 3)}"


def mean_sd(values, digits: int = 1, scale: float = 1.0) -> str:
    """``"mean ± sd"`` over runs; the sample standard deviation is 0 for a single value."""
    values = [value * scale for value in values]
    if not values:
        return "—"
    spread = stdev(values) if len(values) > 1 else 0.0
    return f"{fmt(mean(values), digits)} ± {fmt(spread, digits)}"


def sign_test(differences: list[float]) -> float:
    """Two-sided exact sign test; ties are dropped. Returns 1.0 without non-zero pairs."""
    better = sum(d < 0 for d in differences)
    worse = sum(d > 0 for d in differences)
    n = better + worse
    if not n:
        return 1.0
    tail = sum(comb(n, i) for i in range(min(better, worse) + 1)) / 2**n
    return min(1.0, 2 * tail)


def nice_ticks(low: float, high: float, count: int = 5) -> list[float]:
    """Round tick values covering ``[low, high]`` with steps of 1, 2 or 5 × 10^k."""
    if high <= low:
        high = low + 1
    raw = (high - low) / count
    magnitude = 10 ** floor(log10(raw))
    step = next(m * magnitude for m in (1, 2, 5, 10) if m * magnitude >= raw)
    start = floor(low / step) * step
    ticks = []
    value = start
    while value < high + step * 1e-9:
        ticks.append(round(value, 10))
        value += step
    if ticks[-1] < high - 1e-9:
        ticks.append(round(value, 10))
    return ticks


# ----------------------------------------------------------------------------- data access


@lru_cache(maxsize=None)
def university(scenario: str, instance_seed: int):
    return generate_university(SCENARIOS[scenario], seed=instance_seed)


def schedule_of(row):
    return decode_schedule(row["schedule"])


def group_rows(rows, key=lambda row: (row["scenario"], row["algorithm"])):
    groups = defaultdict(list)
    for row in rows:
        groups[key(row)].append(row)
    return groups


def improvement_percent(row) -> float:
    return run_metrics(row)["improvement_ratio"] * 100


def default_raw(row) -> dict:
    """Raw components of the row's schedule measured with the default weights."""
    breakdown = evaluate_schedule(university(row["scenario"], row["instance_seed"]), schedule_of(row), DEFAULT_WEIGHTS)
    return asdict(breakdown.raw)


def scenario_order(rows) -> list[str]:
    present = {row["scenario"] for row in rows}
    return [name for name in SCENARIOS if name in present]


# ----------------------------------------------------------------------------- tables


def markdown_table(header: list[str], body: list[list[str]]) -> str:
    lines = ["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    lines += ["| " + " | ".join(cells) + " |" for cells in body]
    return "\n".join(lines)


def improvement_summary(rows) -> dict:
    """``{scenario: {algorithm: mean improvement %}}`` for successful local runs."""
    groups = group_rows(row for row in rows if row["success"] and row["algorithm"] != "greedy")
    summary = defaultdict(dict)
    for (scenario, algorithm), members in groups.items():
        summary[scenario][algorithm] = mean(improvement_percent(row) for row in members)
    return summary


def scenario_table(rows) -> str:
    groups = group_rows(rows)
    improvements = improvement_summary(rows)
    header = ["Senaryo", "Ders", "Öğrenci", "Greedy başarı", "Greedy ceza"]
    header += [f"{LABELS[a]} iyileşme %" for a in LOCAL_VARIANTS] + ["En iyi"]
    body = []
    for scenario in scenario_order(rows):
        greedy = groups[scenario, "greedy"]
        solved = [row for row in greedy if row["success"]]
        cells = [
            SCENARIO_LABELS.get(scenario, scenario),
            fmt(mean(row["courses"] for row in greedy), 0),
            fmt(mean(row["students"] for row in greedy), 0),
            f"{len(solved)}/{len(greedy)}",
            mean_sd([row["final_penalty"]["total"] for row in solved], 0) if solved else "—",
        ]
        values = improvements.get(scenario, {})
        best = max(values, key=values.get) if values else None
        for algorithm in LOCAL_VARIANTS:
            if algorithm not in values:
                cells.append("—")
            else:
                runs = [improvement_percent(r) for r in groups[scenario, algorithm] if r["success"]]
                text = mean_sd(runs)
                cells.append(f"**{text}**" if algorithm == best else text)
        cells.append(LABELS[best] if best else "arama başarısız")
        body.append(cells)
    return markdown_table(header, body)


def per_algorithm_table(rows, value, digits: int = 1, algorithms=ALGORITHMS) -> str:
    """Scenarios × algorithms, each cell ``mean ± sd`` of ``value(row)`` over successful runs."""
    groups = group_rows(row for row in rows if row["success"])
    header = ["Senaryo"] + [LABELS[a] for a in algorithms]
    body = []
    for scenario in scenario_order(rows):
        cells = [SCENARIO_LABELS.get(scenario, scenario)]
        for algorithm in algorithms:
            members = groups.get((scenario, algorithm))
            cells.append(mean_sd([value(row) for row in members], digits) if members else "—")
        body.append(cells)
    return markdown_table(header, body)


def label_of(group) -> str:
    if isinstance(group, tuple):
        return " · ".join(label_of(part) for part in group)
    return LABELS.get(group) or SCENARIO_LABELS.get(group, str(group))


def component_table(rows, key, label) -> str:
    """Raw penalty components (``mean ± sd``) per group, with the weighted total."""
    groups = group_rows((row for row in rows if row["success"]), key=key)
    components = tuple(COMPONENT_LABELS)
    header = [label] + [COMPONENT_LABELS[c] for c in components] + ["Toplam (ağırlıklı)"]
    body = [
        [label_of(group)]
        + [mean_sd([row["final_penalty"]["raw"][c] for row in members], 0) for c in components]
        + [mean_sd([row["final_penalty"]["total"] for row in members], 0)]
        for group, members in groups.items()
    ]
    return markdown_table(header, body)


def validation_summary(*suites) -> str:
    """Every successful final schedule re-validated with the core rules."""
    rows = [row for suite in suites for row in suite]
    solved = [row for row in rows if row["success"]]
    violations = 0
    for row in solved:
        uni = university(row["scenario"], row["instance_seed"])
        violations += len(validate_schedule(
            uni, schedule_of(row), require_complete=True, allowed_timeslot_ids=uni.all_timeslot_ids,
        ).violations)
    failed = sorted({(row["scenario"], row["instance_seed"]) for row in rows if not row["success"]})
    lines = [
        f"- Koşu: {fmt(len(rows), 0)}, geçerli tam takvim: {fmt(len(solved), 0)} "
        f"(başarı %{fmt(len(solved) / len(rows) * 100)}).",
        f"- Son takvimler core doğrulayıcısıyla yeniden kontrol edildi; hard constraint ihlali: {violations}.",
    ]
    if failed:
        lines.append("- Başarısız örnekler (Greedy başlangıç bulamadı, yerel arama başlatılamadı): "
                     + ", ".join(f"{SCENARIO_LABELS.get(s, s)} / seed {i}" for s, i in failed) + ".")
    return "\n".join(lines)


def problem_size_table(rows) -> str:
    """Instance size, conflict graph and search space per scenario, plus measured cost per iteration."""
    header = ["Senaryo", "Sınav E", "Öğrenci", "Kayıt", "Çakışma kenarı", "Graf yoğunluğu %", "Maks. derece",
              "log10(S^E)", "Move komşu", "Swap komşu", "HC µs/iter.", "Greedy (s)"]
    groups = group_rows(row for row in rows if row["success"])
    body = []
    for scenario in scenario_order(rows):
        seeds = sorted({row["instance_seed"] for row in rows if row["scenario"] == scenario})
        unis = [university(scenario, seed) for seed in seeds]
        slots = len(unis[0].weekday_timeslot_ids)
        exams = mean(len(u.courses) for u in unis)
        edges = mean(sum(len(c) for c in u.conflicts_by_course.values()) / 2 for u in unis)
        hc = groups.get((scenario, "hill_climbing"), [])
        greedy = groups.get((scenario, "greedy"), [])
        body.append([
            SCENARIO_LABELS.get(scenario, scenario),
            fmt(exams, 0),
            fmt(mean(len(u.students) for u in unis), 0),
            fmt(mean(sum(u.student_count_by_course.values()) for u in unis), 0),
            fmt(edges, 0),
            fmt(edges / (exams * (exams - 1) / 2) * 100),
            fmt(mean(max(len(c) for c in u.conflicts_by_course.values()) for u in unis), 0),
            fmt(exams * log10(slots), 0),
            fmt(exams * (slots - 1), 0),
            fmt(exams * (exams - 1) / 2, 0),
            fmt(mean(r["elapsed_seconds"] / r["solver_options"]["iterations"] * 1e6 for r in hc), 0) if hc else "—",
            mean_sd([r["elapsed_seconds"] for r in greedy], 2) if greedy else "—",
        ])
    return markdown_table(header, body)


COMPLEXITY_NOTES = """\
- **Problem sınıfı:** Derslik ve kapasite kaldırılınca problem, çakışma grafının en fazla S renkle boyanmasına \
indirgenir (graf boyama, NP-tam). Derslik seçimi her oturumda kutulama (bin packing) benzeri bir alt problem ekler.
- **Çözüm uzayı:** Yalnızca oturum seçimi S^E aday verir (S = 38 hafta içi oturum). Derslik kombinasyonları bu \
sayıyı daha da büyütür; tablodaki log10(S^E) bir alt sınırdır.
- **Greedy:** En kötü durumda O(A · E · S · c_d); A deneme sayısı (en fazla 20 hafta içi, sonra cumartesi), \
c_d bir oturumda derslik seçeneği üretme maliyetidir.
- **HC ve SA:** Toplam O(N · c_i). Her iterasyon tek komşu üretir, yalnızca değişen oturumları doğrular ve cezayı \
yalnızca değişen derslerin kayıt gruplarında yeniden hesaplar; c_i bu yüzden E ile değil, etkilenen öğrenci \
gruplarıyla büyür. Komşuluk büyüklüğü Move için E·(S−1), Swap için E·(E−1)/2.
- **Bellek:** Üniversite indeksleri O(kayıt + çakışma kenarı), takvim O(E), geçmiş O(N / h) (h kayıt aralığı).
- **Sınırlılıklar:** Yerel arama yalnızca Greedy'nin bulduğu geçerli takvimden başlar; Greedy başarısızsa arama \
yapılamaz. Geçersiz komşular reddedildiği için dar kaynaklarda daha az aday incelenir. SA'nın T0 değeri varsayılan \
problemde ayarlandı ve küçük problemlerde fazla sıcaktır."""


def paired_cell(differences: list[dict]) -> str:
    if not differences:
        return "—"
    rates = win_rate(differences)
    p = sign_test([d["difference"] for d in differences])
    tie = f" / {fmt(rates['equal'] * 100, 0)}" if rates["equal"] else ""
    return f"{fmt(rates['better'] * 100, 0)}{tie} / {fmt(rates['worse'] * 100, 0)} ({fmt_p(p)})"


def paired_table(rows) -> str:
    header = ["Senaryo"] + [f"{LABELS[a]} vs {LABELS[b]}" for a, b in COMPARISONS]
    all_pairs = {pair: paired_differences(rows, *pair) for pair in COMPARISONS}
    body = []
    for scenario in scenario_order(rows):
        body.append([SCENARIO_LABELS.get(scenario, scenario)] + [
            paired_cell([d for d in all_pairs[pair] if d["scenario"] == scenario]) for pair in COMPARISONS
        ])
    body.append(["**Tümü**"] + [paired_cell(all_pairs[pair]) for pair in COMPARISONS])
    return markdown_table(header, body)


_measured: dict = {}


def measure(row) -> dict:
    """Schedule metrics and exam flexibility of a successful row, computed once per run."""
    key = (row["suite"], *run_key(row))
    if key not in _measured:
        uni, schedule = university(row["scenario"], row["instance_seed"]), schedule_of(row)
        _measured[key] = schedule_metrics(uni, schedule) | exam_flexibility(uni, schedule)
    return _measured[key]


def with_schedule_metrics(rows) -> list[tuple[dict, dict]]:
    return [(row, measure(row)) for row in rows if row["success"]]


PERCENT_METRICS = {"capacity_utilization", "invigilator_peak_utilization", "large_exams_in_first_week",
                   "exams_with_alternative"}
SCHEDULE_COLUMNS = (
    ("students_with_same_day_exams", "Aynı gün sınavlı öğrenci", 0),
    ("students_with_back_to_back", "Arka arkaya sınavlı öğrenci", 0),
    ("students_with_three_in_24h", "24 saatte 3 sınavlı öğrenci", 0),
    ("students_missing_preparation", "Hazırlığı eksik öğrenci", 0),
    ("mean_exam_gap_days", "Ort. sınav aralığı (gün)", 2),
    ("split_exams", "Bölünmüş sınav", 1),
    ("extra_rooms", "İlave derslik", 1),
    ("capacity_utilization", "Koltuk doluluğu %", 1),
    ("invigilator_peak_utilization", "Gözetmen tepe kullanımı %", 0),
    ("saturday_exams", "Cumartesi sınavı", 1),
)
PRACTICE_COLUMNS = (
    ("carter_proximity_cost", "Carter yakınlık maliyeti", 2),
    ("students_with_long_streak", "4+ gün art arda sınavlı öğrenci", 0),
    ("mean_longest_exam_day_streak", "Ort. en uzun seri (gün)", 2),
    ("carryover_penalty_mean", "Alttan dersli öğrenci cezası ort.", 1),
    ("regular_penalty_mean", "Diğer öğrenci cezası ort.", 2),
    ("large_exams_in_first_week", "Büyük sınavlar 1. haftada %", 0),
    ("exams_with_alternative", "Alternatif slotu olan sınav %", 0),
    ("mean_alternative_slots", "Ort. alternatif slot", 1),
)


def metric_mean(pairs, key: str) -> float:
    return mean(m[key] for _, m in pairs) * (100 if key in PERCENT_METRICS else 1)


def schedule_table(rows, columns=SCHEDULE_COLUMNS) -> str:
    """Greedy → SA (varsayılan) schedule metrics per scenario."""
    measured = group_rows(
        with_schedule_metrics(r for r in rows if r["algorithm"] in ("greedy", "sa_default")),
        key=lambda pair: (pair[0]["scenario"], pair[0]["algorithm"]),
    )
    header = ["Senaryo"] + [label for _, label, _ in columns]
    body = []
    for scenario in scenario_order(rows):
        greedy, sa = measured.get((scenario, "greedy")), measured.get((scenario, "sa_default"))
        if not greedy or not sa:
            body.append([SCENARIO_LABELS.get(scenario, scenario)] + ["—"] * len(columns))
            continue
        body.append([SCENARIO_LABELS.get(scenario, scenario)] + [
            f"{fmt(metric_mean(greedy, key), digits)} → {fmt(metric_mean(sa, key), digits)}"
            for key, _, digits in columns
        ])
    return markdown_table(header, body)


def algorithm_table(rows, columns) -> str:
    """One row per algorithm with the mean of each schedule metric."""
    measured = group_rows(with_schedule_metrics(rows), key=lambda pair: pair[0]["algorithm"])
    header = ["Algoritma"] + [label for _, label, _ in columns]
    body = [
        [LABELS[algorithm]] + [fmt(metric_mean(measured[algorithm], key), digits) for key, _, digits in columns]
        for algorithm in ALGORITHMS if measured.get(algorithm)
    ]
    return markdown_table(header, body)


def headline_table(rows) -> str:
    """Search outcome per algorithm: penalty, normalised penalty, cost of the search (``mean ± sd``)."""
    groups = group_rows((row for row in rows if row["success"]), key=lambda row: row["algorithm"])
    header = ["Algoritma", "Ceza", "Ceza / öğrenci", "Ceza / sınav", "İyileşme %", "Süre (s)",
              "İncelenen aday", "Reddedilen komşu %", "Yakınsama iter. (medyan)"]
    body = []
    for algorithm in ALGORITHMS:
        members = groups.get(algorithm)
        if not members:
            continue
        runs = [run_metrics(row) for row in members]
        local = algorithm != "greedy"
        body.append([
            LABELS[algorithm],
            mean_sd([row["final_penalty"]["total"] for row in members], 0),
            mean_sd([m["penalty_per_student"] for m in runs], 2),
            mean_sd([m["penalty_per_exam"] for m in runs], 1),
            mean_sd([m["improvement_ratio"] for m in runs], 1, 100) if local else "—",
            mean_sd([row["elapsed_seconds"] for row in members], 1),
            mean_sd([row["evaluated_solutions"] for row in members], 0),
            mean_sd([m["rejected_neighbor_ratio"] for m in runs], 0, 100) if local else "—",
            fmt(median(m["convergence_iteration"] for m in runs), 0) if local else "—",
        ])
    return markdown_table(header, body)


STUDENT_COLUMNS = (
    ("students_with_same_day_exams", "Aynı gün sınavlı öğrenci", 0),
    ("students_with_back_to_back", "Arka arkaya sınavlı öğrenci", 0),
    ("students_with_three_in_24h", "24 saatte 3 sınavlı öğrenci", 0),
    ("students_missing_preparation", "Hazırlığı eksik öğrenci", 0),
    ("mean_exam_gap_days", "Ort. sınav aralığı (gün)", 2),
    ("split_exams", "Bölünmüş sınav", 1),
    ("extra_rooms", "İlave derslik", 1),
    ("capacity_utilization", "Koltuk doluluğu %", 1),
    ("student_penalty_mean", "Öğrenci cezası ort.", 2),
    ("student_penalty_p95", "p95", 1),
    ("student_penalty_max", "maks.", 1),
)


def weight_cases(weight_rows, main_rows) -> list[dict]:
    """Rows of the weight study plus the default/default baseline from the main suite."""
    baseline = [row for row in main_rows if (row["scenario"], row["weights"]) == ("default", "default")]
    return [row for row in weight_rows + baseline if row["success"]]


def weight_effects(rows) -> tuple[dict, dict]:
    """``{(weights, algorithm): change %}`` of the targeted raw component against default weights.

    Every schedule is re-measured with the default weights, so variants that
    change a definition (such as the preparation gaps) are compared on one scale.
    """
    raw = defaultdict(list)
    for row in rows:
        if row["algorithm"] != "greedy":
            raw[row["scenario"], row["weights"], row["algorithm"]].append(default_raw(row))
    effects = {}
    for (scenario, weights, algorithm), values in raw.items():
        if weights == "default":
            continue
        target = WEIGHT_TARGETS[weights.rsplit("_", 1)[0]]
        base_values = raw.get((scenario, "default", algorithm))
        if not base_values:
            continue
        base = mean(v[target] for v in base_values)
        variant = mean(v[target] for v in values)
        effects[weights, algorithm] = {
            "scenario": scenario, "target": target, "base": base, "variant": variant,
            "change": (variant - base) / base * 100 if base else 0.0,
        }
    return effects, raw


def weights_table(rows) -> str:
    effects, raw = weight_effects(rows)
    components = list(COMPONENT_LABELS)
    header = ["Senaryo", "Ağırlık"] + [COMPONENT_LABELS[c] for c in components]
    header += [f"Hedef değişim % ({LABELS[a]})" for a in LOCAL_VARIANTS]
    body = []
    cases = sorted({(s, w) for s, w, _ in raw}, key=lambda c: (c[0] != "default", list(WEIGHT_VARIANTS).index(c[1])))
    for scenario, weights in cases:
        values = raw.get((scenario, weights, "sa_default"), [])
        cells = [SCENARIO_LABELS.get(scenario, scenario), weights]
        cells += [fmt(mean(v[c] for v in values), 0) if values else "—" for c in components]
        for algorithm in LOCAL_VARIANTS:
            effect = effects.get((weights, algorithm))
            cells.append(("+" if effect["change"] >= 0 else "") + fmt(effect["change"]) if effect else "—")
        body.append(cells)
    return markdown_table(header, body)


# ----------------------------------------------------------------------------- SVG


def svg_document(width: int, height: int, title: str, body: list[str]) -> str:
    return "\n".join([
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" font-family="{FONT}">',
        f"<title>{escape(title)}</title>",
        f'<rect width="{width}" height="{height}" fill="{SURFACE}"/>',
        *body,
        "</svg>",
        "",
    ])


def text(x, y, content, *, size=11, fill=INK_2, anchor="start", weight="normal", baseline="auto") -> str:
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" '
        f'font-weight="{weight}" dominant-baseline="{baseline}" style="font-variant-numeric: tabular-nums">'
        f"{escape(str(content))}</text>"
    )


def header_block(title: str, subtitle: str, width: int) -> list[str]:
    return [
        text(24, 30, title, size=15, fill=INK, weight="600"),
        text(24, 50, subtitle, size=12),
    ]


def legend(items: list[tuple[str, str]], x: float, y: float, *, line: bool) -> list[str]:
    parts = []
    for label, color in items:
        if line:
            parts.append(f'<line x1="{x:.1f}" y1="{y:.1f}" x2="{x + 16:.1f}" y2="{y:.1f}" '
                         f'stroke="{color}" stroke-width="2" stroke-linecap="round"/>')
        else:
            parts.append(f'<rect x="{x:.1f}" y="{y - 5:.1f}" width="10" height="10" rx="2" fill="{color}"/>')
        parts.append(text(x + 22, y, label, size=12, fill=INK, baseline="central"))
        x += 30 + 7.2 * len(label)
    return parts


def bar_path(zero: float, end: float, y: float, height: float) -> str:
    """Horizontal bar, square at the baseline and rounded (4px) at the data end."""
    length = abs(end - zero)
    r = min(4.0, height / 2, length)
    if length == 0:
        return ""
    if end > zero:
        return (f"M{zero:.1f},{y:.1f} H{end - r:.1f} A{r},{r} 0 0 1 {end:.1f},{y + r:.1f} "
                f"V{y + height - r:.1f} A{r},{r} 0 0 1 {end - r:.1f},{y + height:.1f} H{zero:.1f} Z")
    return (f"M{zero:.1f},{y:.1f} H{end + r:.1f} A{r},{r} 0 0 0 {end:.1f},{y + r:.1f} "
            f"V{y + height - r:.1f} A{r},{r} 0 0 0 {end + r:.1f},{y + height:.1f} H{zero:.1f} Z")


def bar_chart(
    title: str, subtitle: str, groups: list[tuple[str, str]], series: list[tuple[str, str, str]],
    values: dict, *, axis_label: str, notes: dict | None = None, width: int = 760,
) -> str:
    """Grouped horizontal bars. ``values[(group, series)]`` may be missing; ``notes[group]`` explains why."""
    notes = notes or {}
    bar, gap, group_gap = (10, 2, 14) if len(series) > 1 else (12, 0, 10)
    group_height = len(series) * bar + (len(series) - 1) * gap
    top = 84 if len(series) > 1 else 68
    label_width = max(120, int(6.8 * max(len(label) for _, label in groups)) + 28)
    right = 64
    plot_left, plot_right = label_width, width - right
    plot_height = len(groups) * (group_height + group_gap) - group_gap
    height = top + plot_height + 56

    present = list(values.values()) or [0.0]
    ticks = nice_ticks(min(0.0, min(present)), max(0.0, max(present)))
    low, high = ticks[0], ticks[-1]

    def sx(value):
        return plot_left + (value - low) / (high - low) * (plot_right - plot_left)

    body = header_block(title, subtitle, width)
    if len(series) > 1:
        body += legend([(label, color) for _, label, color in series], 24, 70, line=False)
    for tick in ticks:
        x = sx(tick)
        body.append(f'<line x1="{x:.1f}" y1="{top - 6}" x2="{x:.1f}" y2="{top + plot_height + 6}" '
                    f'stroke="{AXIS if tick == 0 else GRID}" stroke-width="1"/>')
        body.append(text(x, top + plot_height + 22, fmt(tick, 0), anchor="middle"))
    body.append(text((plot_left + plot_right) / 2, top + plot_height + 44, axis_label, size=12, anchor="middle"))

    zero = sx(0.0)
    for index, (group, group_label) in enumerate(groups):
        y0 = top + index * (group_height + group_gap)
        body.append(text(plot_left - 12, y0 + group_height / 2, group_label, size=12, fill=INK,
                         anchor="end", baseline="central"))
        if group in notes:
            body.append(text(zero + 6, y0 + group_height / 2, notes[group], baseline="central"))
            continue
        for offset, (key, label, color) in enumerate(series):
            value = values.get((group, key))
            if value is None:
                continue
            y = y0 + offset * (bar + gap)
            end = sx(value)
            body.append(f'<path d="{bar_path(zero, end, y, bar)}" fill="{color}">'
                        f"<title>{escape(f'{group_label} · {label}: {fmt(value)}')}</title></path>")
            label_x, anchor = (end + 5, "start") if value >= 0 else (end - 5, "end")
            body.append(text(label_x, y + bar / 2, fmt(value), size=10, fill=INK_2, anchor=anchor, baseline="central"))
    return svg_document(width, height, title, body)


def line_chart(
    title: str, subtitle: str, series: list[tuple[str, str, list[tuple[float, float]]]],
    *, x_label: str, y_label: str, width: int = 760, height: int = 420,
) -> str:
    """Lines with a legend that also carries each final value (end labels would collide)."""
    top, bottom, left, right = 92, 56, 64, 32
    xs = [x for _, _, points in series for x, _ in points]
    ys = [y for _, _, points in series for _, y in points]
    x_ticks = nice_ticks(0, max(xs), 5)
    y_ticks = nice_ticks(min(ys), max(ys), 5)

    def sx(x):
        return left + (x - x_ticks[0]) / (x_ticks[-1] - x_ticks[0]) * (width - left - right)

    def sy(y):
        return height - bottom - (y - y_ticks[0]) / (y_ticks[-1] - y_ticks[0]) * (height - top - bottom)

    body = header_block(title, subtitle, width)
    body += legend([(f"{label} — {fmt(points[-1][1])}", color) for label, color, points in series], 24, 74, line=True)
    for tick in y_ticks:
        y = sy(tick)
        body.append(f'<line x1="{left}" y1="{y:.1f}" x2="{width - right}" y2="{y:.1f}" '
                    f'stroke="{AXIS if tick == y_ticks[0] else GRID}" stroke-width="1"/>')
        body.append(text(left - 8, y, fmt(tick, 0), anchor="end", baseline="central"))
    for tick in x_ticks:
        body.append(text(sx(tick), height - bottom + 18, fmt(tick, 0), anchor="middle"))
    body.append(text((left + width - right) / 2, height - 14, x_label, size=12, anchor="middle"))
    body.append(f'<text transform="translate(16,{(top + height - bottom) / 2:.1f}) rotate(-90)" font-size="12" '
                f'fill="{INK_2}" text-anchor="middle">{escape(y_label)}</text>')
    for label, color, points in series:
        path = " ".join(f"{'M' if i == 0 else 'L'}{sx(x):.1f},{sy(y):.1f}" for i, (x, y) in enumerate(points))
        body.append(f'<path d="{path}" fill="none" stroke="{color}" stroke-width="2" '
                    'stroke-linejoin="round" stroke-linecap="round"/>')
        x, y = points[-1]
        body.append(f'<circle cx="{sx(x):.1f}" cy="{sy(y):.1f}" r="4" fill="{color}" stroke="{SURFACE}" '
                    f'stroke-width="2"><title>{escape(f"{label}: {fmt(y)}")}</title></circle>')
    return svg_document(width, height, title, body)


# ----------------------------------------------------------------------------- figures


def convergence_points(rows, algorithm: str) -> list[tuple[float, float]]:
    """Mean best penalty as % of the Greedy start, per recorded iteration."""
    by_iteration = defaultdict(list)
    for row in rows:
        if row["algorithm"] == algorithm and row["success"] and row["history"]:
            start = row["history"][0][2]
            for iteration, _, best in row["history"]:
                by_iteration[iteration].append(best / start * 100)
    return [(iteration, mean(values)) for iteration, values in sorted(by_iteration.items())]


def convergence_figure(rows) -> str:
    iterations = max(row["solver_options"]["iterations"] for row in rows)
    series = [(LABELS[a], COLORS[a], convergence_points(rows, a)) for a in LOCAL_VARIANTS]
    runs = sum(1 for row in rows if row["algorithm"] == LOCAL_VARIANTS[0])
    return line_chart(
        "Yakınsama: en iyi ceza / Greedy başlangıcı",
        f"Varsayılan senaryo, {fmt(iterations, 0)} iterasyon, algoritma başına {runs} koşunun ortalaması",
        [s for s in series if s[2]],
        x_label="İterasyon", y_label="Greedy cezasına oran (%)",
    )


def improvement_figure(rows) -> str:
    summary = improvement_summary(rows)
    scenarios = scenario_order(rows)
    values = {(s, a): v for s, by_algorithm in summary.items() for a, v in by_algorithm.items()}
    notes = {s: "Greedy başarısız — yerel arama başlatılamadı" for s in scenarios if s not in summary}
    iterations = max(row["solver_options"]["iterations"] for row in rows)
    return bar_chart(
        "Senaryoya göre Greedy üzerine iyileşme",
        f"{fmt(iterations, 0)} iterasyon, senaryo × algoritma başına 30 koşunun ortalaması",
        [(s, SCENARIO_LABELS.get(s, s)) for s in scenarios],
        [(a, LABELS[a], COLORS[a]) for a in LOCAL_VARIANTS],
        values, axis_label="Ceza azalması (%)", notes=notes,
    )


WEIGHT_FIELD_LABELS = {
    "same_day_credit_load": "Aynı gün yükü ağırlığı",
    "missing_preparation_days": "Hazırlık ağırlığı",
    "squared_room_split": "Bölünme ağırlığı",
    "saturday_exams": "Cumartesi ağırlığı",
}


def weight_label(name: str) -> str:
    """``"Hazırlık ağırlığı 3 → 1"``: the field a variant changes, with old and new value."""
    variant = asdict(WEIGHT_VARIANTS[name])
    for field, value in asdict(DEFAULT_WEIGHTS).items():
        if variant[field] != value:
            def show(number):
                return fmt(number, 0) if float(number).is_integer() else fmt(number, 1)
            return f"{WEIGHT_FIELD_LABELS.get(field, field)} {show(value)} → {show(variant[field])}"
    return name


def weights_figure(rows) -> str | None:
    effects, _ = weight_effects(rows)
    if not effects:
        return None
    algorithm = "sa_default"
    order = [name for name in WEIGHT_VARIANTS if (name, algorithm) in effects]
    groups = [(name, weight_label(name)) for name in order]
    values = {(name, "change"): effects[name, algorithm]["change"] for name in order}
    return bar_chart(
        "Ağırlık değişiminin hedeflenen bileşene etkisi",
        f"{LABELS[algorithm]}; değişen ağırlığın ham bileşeni, varsayılan ağırlıklı sonuca göre",
        groups, [("change", "Değişim", SINGLE_SERIES)], values,
        axis_label="Hedef ham bileşende değişim (%)", width=820,
    )


# ----------------------------------------------------------------------------- entry point


def build_report(results_dir: Path = RESULTS_DIR, output_dir: Path = REPORT_DIR) -> list[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    main = load_rows(results_dir / "main.jsonl")
    weights = load_rows(results_dir / "weights.jsonl")
    headline = load_rows(results_dir / "headline.jsonl")
    written: list[Path] = []
    sections = ["# Deney sonuçları", "", "`python3 -m experiments.analysis` ile üretildi. Değerler "
                "`ortalama ± standart sapma` biçimindedir; sapma, örnek (3) × algoritma tohumu (10) koşularını "
                "birlikte kapsar.", ""]
    if main or headline or weights:
        sections += ["## Doğrulama ve başarı", "", validation_summary(main, weights, headline), ""]

    def write(name: str, content: str):
        path = output_dir / name
        path.write_text(content, encoding="utf-8")
        written.append(path)

    if main:
        sections += [
            "## Senaryolar (main)", "",
            "İyileşme: aynı başlangıç takvimine (Greedy) göre ceza azalması, 30 koşu ortalaması. "
            "En iyi değer kalın.", "", scenario_table(main), "",
            "### Eşleştirilmiş karşılaştırma", "",
            "Hücre: ilk algoritmanın daha iyi / (eşit) / daha kötü olduğu koşu yüzdesi; p: iki yönlü "
            "işaret testi. Koşular aynı örnek ve tohumla eşleşir; aynı örneği paylaşan koşular tam "
            "bağımsız değildir.", "", paired_table(main), "",
            "### Takvim metrikleri (Greedy → SA varsayılan)", "", schedule_table(main), "",
            "### Gerçek hayat metrikleri (Greedy → SA varsayılan)", "",
            "Objective'de olmayan, gerçek sınav dönemlerinde kullanılan ölçüler. Carter: 1–5 oturum "
            "aralıklı her sınav çifti 16/8/4/2/1, öğrenci başına (Toronto kıyas ölçüsü). Büyük sınav: "
            "kayıtça en büyük %10. Alternatif slot: diğer sınavlar sabitken sınavın taşınabileceği oturum.",
            "", schedule_table(main, PRACTICE_COLUMNS), "",
            "### Bileşen bazlı ceza (ham değerler)", "",
            component_table(main, lambda row: (row["scenario"], row["algorithm"]), "Senaryo · algoritma"), "",
            "### Öğrenci başına normalize ceza", "",
            per_algorithm_table(main, lambda row: run_metrics(row)["penalty_per_student"], 2), "",
            "### İncelenen aday çözüm sayısı", "",
            "Greedy için denenen yerleştirmeler; yerel arama için hard constraint'leri geçip puanlanan komşular.",
            "", per_algorithm_table(main, lambda row: row["evaluated_solutions"], 0), "",
            "### Çalışma süresi (s)", "", per_algorithm_table(main, lambda row: row["elapsed_seconds"], 2), "",
            "## Problem büyüklüğü, çözüm uzayı ve karmaşıklık", "",
            "Değerler senaryonun 3 örneğinin ortalamasıdır. S = 38 hafta içi oturum. µs/iter.: 50.000 "
            "iterasyonluk HC koşularında ölçülen ortalama süre.", "", problem_size_table(main), "",
            COMPLEXITY_NOTES, "",
        ]
        write("improvement_by_scenario.svg", improvement_figure(main))
    if headline:
        sections += ["## Uzun koşu (headline)", "", headline_table(headline), "",
                     "### Bileşen bazlı ceza (ham değerler)", "",
                     component_table(headline, lambda row: row["algorithm"], "Algoritma"), "",
                     "### Öğrenci ve kaynak metrikleri", "", algorithm_table(headline, STUDENT_COLUMNS), "",
                     "### Gerçek hayat metrikleri", "", algorithm_table(headline, PRACTICE_COLUMNS), ""]
        write("convergence.svg", convergence_figure(headline))
    if weights and main:
        cases = weight_cases(weights, main)
        sections += [
            "## Ağırlık duyarlılığı", "",
            "Ham bileşenler SA (varsayılan) ortalamasıdır ve tüm takvimler varsayılan ağırlıklarla "
            "yeniden ölçülmüştür. Hedef değişim: varyantın "
            "hedeflediği bileşenin aynı senaryonun varsayılan ağırlıklı sonucuna göre değişimi.", "",
            weights_table(cases), "",
        ]
        figure = weights_figure(cases)
        if figure:
            write("weight_sensitivity.svg", figure)
    write("tables.md", "\n".join(sections))
    return written


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--results", type=Path, default=RESULTS_DIR)
    parser.add_argument("--output", type=Path, default=REPORT_DIR)
    args = parser.parse_args()
    for path in build_report(args.results, args.output):
        print(path)


if __name__ == "__main__":
    main()
