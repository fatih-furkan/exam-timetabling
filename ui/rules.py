"""Rules tab: the constraints in plain words, with the weights of the last run."""

import pandas as pd
import streamlit as st

from core import PenaltyWeights

from .labels import PENALTY_LABELS, fr_number

HARD_RULES = (
    "Chaque cours a exactement un examen, placé sur un créneau de deux heures.",
    "Les créneaux sont 9h, 11h, 14h et 16h, du lundi au samedi, sur deux semaines. "
    "Le vendredi, le créneau de 11h est fermé ; le dimanche aussi.",
    "Un étudiant ne passe jamais deux examens au même créneau.",
    "Une salle n'accueille qu'un examen à la fois.",
    "Les salles d'un examen ont assez de places pour tous ses étudiants. Un examen peut "
    "être divisé entre plusieurs salles au même créneau.",
    "Chaque salle utilisée demande un surveillant de la faculté de l'examen ; une faculté ne "
    "peut pas utiliser plus de salles qu'elle n'a de surveillants au même créneau.",
)

SOFT_RULES = {
    "same_day_pairs": "Chaque paire d'examens le même jour, pour chaque étudiant concerné.",
    "excess_daily_credits": "Chaque crédit au-delà de la limite quotidienne, par étudiant et par jour.",
    "missing_preparation_days": "Chaque jour de révision manquant avant un examen, par étudiant "
                                "(le premier examen n'en demande pas).",
    "squared_room_split": "Pour chaque examen : (nombre de salles − 1)².",
    "saturday_exams": "Chaque examen placé un samedi.",
}


def render(weights: PenaltyWeights) -> None:
    st.subheader("Contraintes dures", anchor=False)
    st.markdown("Un calendrier qui en viole une seule est refusé.")
    st.markdown("\n".join(f"{index}. {rule}" for index, rule in enumerate(HARD_RULES, 1)))

    st.subheader("Pénalités", anchor=False)
    st.markdown(
        "Elles ne rendent pas le calendrier invalide mais le rendent moins confortable. "
        "Chaque occurrence est comptée, multipliée par son poids, et la somme forme la pénalité "
        "que les algorithmes minimisent. Les poids se règlent dans la barre latérale."
    )
    st.table(pd.DataFrame({
        "Pénalité": PENALTY_LABELS[name],
        "Ce qui est compté": description,
        "Poids": fr_number(getattr(weights, name), 1),
    } for name, description in SOFT_RULES.items()).set_index("Pénalité"))
    st.caption(
        f"Limite quotidienne : {weights.daily_credit_limit} crédits. Jours de révision attendus "
        "pour un cours de 2, 3, 4, 5 et 6 crédits : "
        + ", ".join(str(days) for days in weights.preparation_days_by_credit) + "."
    )
