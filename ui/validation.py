"""Hard-constraint check of the calendar on screen, rule by rule.

The check is ``core.validate_schedule`` run again on the final calendar, so it is
independent of the algorithm that built it. Each violation code of the core
validator belongs to exactly one of the six rules of the « Règles » tab.
"""

from collections import Counter
from typing import Mapping

import pandas as pd
import streamlit as st

from core import ExamAssignment, University, validate_schedule

from .labels import fr_number
from .state import RunOutcome

RULES = (
    ("Chaque cours a exactement un examen, avec au moins une salle",
     ("missing_course", "unknown_course", "no_rooms")),
    ("Examens uniquement sur des créneaux ouverts", ("disallowed_timeslot",)),
    ("Aucun étudiant n'a deux examens au même créneau", ("student_conflict",)),
    ("Une salle n'accueille qu'un examen à la fois", ("room_conflict", "duplicate_room", "unknown_room")),
    ("Assez de places pour tous les inscrits", ("insufficient_capacity",)),
    ("Un surveillant de la faculté par salle, dans la limite de la faculté", ("invigilator_limit",)),
)
OTHER = "Autre"


def check(university: University, schedule: Mapping[int, ExamAssignment]) -> tuple[pd.DataFrame, list]:
    """One row per rule: what was checked, how many violations, and the verdict."""
    result = validate_schedule(university, schedule, require_complete=True,
                               allowed_timeslot_ids=university.all_timeslot_ids)
    rule_of = {code: label for label, codes in RULES for code in codes}
    counts = Counter(rule_of.get(v.code, OTHER) for v in result.violations)

    room_uses = sum(len(a.room_ids) for a in schedule.values())
    faculty_slots = {(university.faculty_by_course[c], a.timeslot_id) for c, a in schedule.items()}
    scope = {
        RULES[0][0]: f"{fr_number(len(university.courses))} cours",
        RULES[1][0]: f"{fr_number(len(schedule))} examens",
        RULES[2][0]: f"{fr_number(len(university.conflict_weights))} paires d'examens à étudiants communs",
        RULES[3][0]: f"{fr_number(room_uses)} salles occupées",
        RULES[4][0]: f"{fr_number(len(schedule))} examens",
        RULES[5][0]: f"{fr_number(len(faculty_slots))} couples faculté × créneau",
    }
    labels = [label for label, _ in RULES] + ([OTHER] if counts[OTHER] else [])
    table = pd.DataFrame({
        "Contrainte dure": label,
        "Vérifiée sur": scope.get(label, ""),
        "Violations": counts[label],
        "Statut": "Respectée" if counts[label] == 0 else "Violée",
    } for label in labels)
    return table, list(result.violations)


def render(outcome: RunOutcome) -> None:
    schedule = outcome.result.schedule
    if schedule is None:
        return
    table, violations = check(outcome.university, schedule)
    if not violations:
        st.success(f"Contraintes dures : les {len(RULES)} règles sont respectées. Le calendrier affiché "
                   "a été vérifié à nouveau, indépendamment de l'algorithme.")
    else:
        st.error(f"Contraintes dures : {len(violations)} violation(s) dans le calendrier affiché.")
    with st.expander("Détail de la vérification des contraintes dures", expanded=bool(violations)):
        st.dataframe(table, hide_index=True)
        if violations:
            st.dataframe(pd.DataFrame({"Code": v.code, "Détail": v.message} for v in violations[:50]),
                         hide_index=True)
