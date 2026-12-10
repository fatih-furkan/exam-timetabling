"""French labels shared by every view, so the same word is used everywhere."""

import re

from core import TimeSlot

ALGORITHM_LABELS = {
    "greedy": "Glouton (Greedy)",
    "hill_climbing": "Hill Climbing",
    "simulated_annealing": "Recuit simulé",
}

SOURCE_LABELS = {
    "example": "Exemple (4 examens)",
    "synthetic": "Université synthétique",
    "gsu": "Université Galatasaray (automne 2026–2027)",
}

PENALTY_LABELS = {
    "same_day_pairs": "Examens le même jour",
    "excess_daily_credits": "Crédits journaliers excédentaires",
    "missing_preparation_days": "Jours de préparation manquants",
    "squared_room_split": "Division en plusieurs salles",
    "saturday_exams": "Examens le samedi",
}

DAY_NAMES = ("Lun", "Mar", "Mer", "Jeu", "Ven", "Sam", "Dim")


def day_label(day: int) -> str:
    """Day 0 is the first Monday: ``day_label(7)`` is ``"Lun S2"``."""
    return f"{DAY_NAMES[day % 7]} S{day // 7 + 1}"


def slot_label(slot: TimeSlot) -> str:
    return f"{day_label(slot.day)} {slot.start_hour:02d}h–{slot.end_hour:02d}h"


def fr_number(value: float, decimals: int = 0) -> str:
    """French notation: ``fr_number(26112.5, 1)`` is ``"26 112,5"`` (narrow no-break space)."""
    return f"{value:,.{decimals}f}".replace(",", " ").replace(".", ",")


def fr_percent(ratio: float) -> str:
    """``fr_percent(-0.026)`` is ``"-2,6 %"``; the sign is kept for ``st.metric`` arrows."""
    return f"{ratio * 100:+.1f}".replace(".", ",") + " %"


_SOLVER_MESSAGES = (
    (r"Greedy found a schedule on attempt (\d+) using weekday slots\.",
     r"Calendrier construit par l’algorithme glouton (tentative \1, jours de semaine)."),
    (r"Greedy found a schedule on attempt (\d+) using weekday and Saturday slots\.",
     r"Calendrier construit par l’algorithme glouton (tentative \1, samedi inclus)."),
    (r"Started from the given initial schedule\.",
     r"Recherche lancée depuis le calendrier initial fourni."),
    (r"Accepted (\d+) of (\d+) moves\.",
     r"\1 mouvements acceptés sur \2."),
    (r"Greedy found no schedule in (\d+) attempts, Saturday included\. "
     r"Courses that could not be placed: (.*?)\. This does not prove the instance is unsolvable\.",
     r"Aucun calendrier trouvé en \1 tentatives, samedi inclus. Examens impossibles à placer : \2. "
     r"Cela ne prouve pas que le problème soit insoluble."),
    (r"No room combination can seat courses (.*?) within their faculty's invigilators\.",
     r"Aucune combinaison de salles ne peut accueillir les examens \1 avec les surveillants "
     r"de leur faculté."),
)


def solver_message(message: str) -> str:
    """Translate the solver's known messages; unknown text is returned unchanged."""
    for pattern, replacement in _SOLVER_MESSAGES:
        message = re.sub(pattern, replacement, message)
    return message
