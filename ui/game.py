"""Game tab « À vous de jouer »: the player is the local search.

Starting from the Greedy calendar, the player picks an exam and sees every
session it could move to, the way Hill Climbing sees its neighbours: whether
the move is legal (and why not), and how much it changes the penalty. Rooms,
validity and penalties come from the team's own functions, so the player is
held to exactly the rules the algorithms follow.
"""

from dataclasses import dataclass, field, replace

import altair as alt
import pandas as pd
import streamlit as st

from algorithms import solve
from algorithms.common import (
    courses_by_slot, is_valid_change, penalty_delta, penalty_scope, scoped_penalty, uses_saturday,
)
from algorithms.room_allocator import room_options, slot_resources
from core import ExamAssignment, Schedule, University, evaluate_schedule

from .calendar import grid_html
from .data import cohort_label
from .labels import ALGORITHM_LABELS, fr_number, slot_label
from .state import RunOutcome, RunRequest

GAME_KEY = "game"


@dataclass
class Game:
    request: RunRequest
    schedule: Schedule
    start: float
    target: float | None
    allowed: frozenset[int]
    moves: list[dict] = field(default_factory=list)
    previous: list[Schedule] = field(default_factory=list)
    _gains: dict[int, float | None] | None = field(default=None, repr=False)
    _gains_at: int = -1

    def best_gains(self, university: University, weights) -> dict[int, float | None]:
        """Best penalty change of a single move, per exam (None: the exam cannot move).

        This is Hill Climbing's whole neighbourhood; it is recomputed once per move.
        """
        if self._gains_at != len(self.moves):
            gains = {}
            for course_id in self.schedule:
                deltas = [o.delta for o in options_for(university, self.schedule, course_id, weights, self.allowed)
                          if o.delta is not None and o.reason != "Créneau actuel"]
                gains[course_id] = min(deltas) if deltas else None
            self._gains, self._gains_at = gains, len(self.moves)
        return self._gains

    @property
    def penalty(self) -> float:
        return self.moves[-1]["Pénalité"] if self.moves else self.start


@dataclass(frozen=True)
class Option:
    slot_id: int
    rooms: tuple[int, ...] | None
    delta: float | None
    reason: str


def new_game(outcome: RunOutcome) -> Game:
    """The Greedy calendar is the start; the run's result, if it improved on it, is the target."""
    config = outcome.request.solver_config
    result = outcome.result
    if config.algorithm == "greedy":
        schedule = result.schedule
        start_penalty = result.final_penalty.total
        target = None
    else:
        schedule = result.history[0].schedule
        start_penalty = result.initial_penalty.total
        if schedule is None:
            start = solve(outcome.university, replace(config, algorithm="greedy", snapshot_interval=0,
                                                      initial_schedule=None))
            schedule = start.schedule
            start_penalty = start.final_penalty.total
        target = result.final_penalty.total
    # Same rule as the solver: Saturday stays closed unless the Greedy start already uses it.
    university = outcome.university
    allowed = (university.all_timeslot_ids if uses_saturday(university, schedule)
               else university.weekday_timeslot_ids)
    return Game(outcome.request, dict(schedule), start_penalty, target, allowed)


def options_for(university: University, schedule: Schedule, course_id: int, weights,
                allowed: frozenset[int] | None = None) -> list[Option]:
    """Every legal session for one exam, with the reason it is closed or the penalty change."""
    allowed = university.all_timeslot_ids if allowed is None else allowed
    by_slot = courses_by_slot(schedule)
    faculty_id = university.faculty_by_course[course_id]
    current = schedule[course_id].timeslot_id
    conflicts = university.conflicts_by_course[course_id]
    options = []
    for slot in university.timeslots:
        if slot.id == current:
            options.append(Option(slot.id, schedule[course_id].room_ids, 0.0, "Créneau actuel"))
            continue
        if slot.id not in allowed:
            options.append(Option(slot.id, None, None,
                                  "Samedi fermé : les algorithmes ne l'ouvrent que si le glouton en a besoin"))
            continue
        others = by_slot.get(slot.id, set()) - {course_id}
        clash = sorted(conflicts & others)
        if clash:
            names = ", ".join(university.courses_by_id[c].name for c in clash[:3])
            more = f" et {len(clash) - 3} autre(s)" if len(clash) > 3 else ""
            options.append(Option(slot.id, None, None, f"Étudiants en commun avec {names}{more}"))
            continue
        free, invigilators = slot_resources(university, schedule, others, faculty_id)
        rooms = room_options(university, course_id, free, invigilators, per_size=1, smallest_only=True)
        if not rooms:
            reason = ("Plus de surveillant libre dans la faculté" if invigilators == 0
                      else "Pas assez de places libres avec les surveillants restants")
            options.append(Option(slot.id, None, None, reason))
            continue
        candidate = dict(schedule)
        candidate[course_id] = ExamAssignment(slot.id, rooms[0])
        if not is_valid_change(university, candidate, (course_id,), allowed):
            options.append(Option(slot.id, None, None, "Refusé par le validateur"))
            continue
        delta = penalty_delta(university, schedule, candidate, (course_id,), weights)
        options.append(Option(slot.id, rooms[0], delta, "Possible"))
    return options


def contributions(university: University, schedule: Schedule, weights) -> dict[int, float]:
    """Penalty that disappears if an exam is removed: where moving it can help most."""
    result = {}
    for course_id in schedule:
        scope = penalty_scope(university, (course_id,))
        with_exam = scoped_penalty(university, schedule, scope, weights)
        without = scoped_penalty(university, schedule, scope - {course_id}, weights)
        result[course_id] = with_exam - without
    return result


def _current(outcome: RunOutcome) -> Game:
    game = st.session_state.get(GAME_KEY)
    if game is None or game.request != outcome.request:
        game = new_game(outcome)
        st.session_state[GAME_KEY] = game
    return game


def _move(game: Game, university: University, course_id: int, option: Option, weights) -> None:
    before = game.schedule
    after = dict(before)
    after[course_id] = ExamAssignment(option.slot_id, option.rooms)
    game.previous.append(before)
    game.schedule = after
    game.moves.append({
        "Coup": len(game.moves) + 1,
        "Examen": university.courses_by_id[course_id].name,
        "De": slot_label(university.timeslots_by_id[before[course_id].timeslot_id]),
        "Vers": slot_label(university.timeslots_by_id[option.slot_id]),
        "Variation": option.delta,
        "Pénalité": game.penalty + option.delta,
    })


def _undo(game: Game) -> None:
    if game.moves:
        game.moves.pop()
        game.schedule = game.previous.pop()


def render(outcome: RunOutcome) -> None:
    if not outcome.result.success:
        st.info("La recherche n'a pas trouvé de calendrier : il n'y a pas de partie possible.")
        return
    university = outcome.university
    weights = outcome.request.solver_config.weights
    game = _current(outcome)

    algorithm = ALGORITHM_LABELS[outcome.request.solver_config.algorithm].lower()
    goal = (f"Objectif : descendre sous la pénalité trouvée par l'algorithme {algorithm}, "
            f"**{fr_number(game.target)}**." if game.target is not None and game.target < game.start
            else "Objectif : faire baisser la pénalité du calendrier glouton.")
    st.markdown(
        "Ici, c'est vous l'algorithme. Vous partez du calendrier glouton et déplacez un examen à la fois. "
        "Pour chaque créneau, le tableau indique si le déplacement est permis et de combien il change la "
        "pénalité, exactement comme les voisins qu'examine Hill Climbing. " + goal
    )

    columns = st.columns(4)
    columns[0].metric("Votre pénalité", fr_number(game.penalty),
                      fr_number(game.penalty - game.start) if game.moves else None, delta_color="inverse",
                      help="Variation depuis le calendrier glouton.")
    columns[1].metric("Départ (glouton)", fr_number(game.start))
    columns[2].metric("Objectif", fr_number(game.target) if game.target is not None else "–")
    columns[3].metric("Coups joués", len(game.moves))
    if game.target is not None and game.moves and game.penalty < game.target:
        st.success(f"Vous faites mieux que l'algorithme {algorithm} : {fr_number(game.penalty)} contre "
                   f"{fr_number(game.target)}.")

    actions = st.columns([1.5, 1.2, 3])
    if actions[0].button("Annuler le dernier coup", key="game_undo", disabled=not game.moves):
        _undo(game)
        st.rerun()
    if actions[1].button("Recommencer", key="game_reset", disabled=not game.moves):
        st.session_state[GAME_KEY] = new_game(outcome)
        st.rerun()

    st.subheader("1. Choisir un examen", anchor=False)
    gains = game.best_gains(university, weights)
    improvable = sorted((c for c, g in gains.items() if g is not None and g < 0), key=lambda c: (gains[c], c))
    if improvable:
        st.markdown(f"**{len(improvable)}** examens peuvent encore faire baisser la pénalité en un seul coup ; "
                    "ils sont en tête de liste, du plus grand gain au plus petit.")
    else:
        st.info("Plus aucun déplacement d'un seul examen ne fait baisser la pénalité : le calendrier est un "
                "**optimum local**. C'est là que Hill Climbing s'arrête ; le recuit simulé accepterait un "
                "coup qui dégrade un peu pour en sortir. Vous pouvez faire de même.")
    weight_of = contributions(university, game.schedule, weights)
    rest = sorted((c for c in game.schedule if c not in set(improvable)),
                  key=lambda c: (-weight_of[c], university.courses_by_id[c].name))
    ranked = improvable + rest
    if st.session_state.get("game_exam") not in ranked:
        st.session_state["game_exam"] = ranked[0]

    def describe(c: int) -> str:
        name = f"{university.courses_by_id[c].name} ({cohort_label(university, c)})"
        gain = gains[c]
        if gain is None:
            return f"{name}, aucun autre créneau possible"
        if gain < 0:
            return f"{name}, meilleur gain {fr_number(gain)}"
        return f"{name}, aucun gain possible"

    course_id = st.selectbox(
        "Examen", ranked, key="game_exam", format_func=describe,
        help="Le gain est la plus forte baisse de pénalité qu'un seul déplacement de cet examen peut "
             "obtenir. Les examens sans gain sont classés par la part de pénalité qui les concerne.",
    )
    slot = university.timeslots_by_id[game.schedule[course_id].timeslot_id]
    st.caption(f"{university.courses_by_id[course_id].name} a lieu {slot_label(slot)}. Le calendrier "
               "ci-dessous montre cet examen et ceux qui partagent ses étudiants.")
    neighbourhood = {course_id} | set(university.conflicts_by_course[course_id])
    st.html(grid_html(university, game.schedule, visible=neighbourhood, emphasized={course_id},
                      caption=f"{university.courses_by_id[course_id].name} (en gras) et les examens "
                              "qui partagent ses étudiants."))

    st.subheader("2. Choisir un nouveau créneau", anchor=False)
    options = options_for(university, game.schedule, course_id, weights, game.allowed)
    legal = sorted((o for o in options if o.delta is not None and o.reason != "Créneau actuel"),
                   key=lambda o: (o.delta, o.slot_id))
    blocked = len(options) - len(legal) - 1
    if legal:
        best = legal[0]
        verdict = ("améliore" if best.delta < 0 else "n'améliore pas")
        st.markdown(f"{len(legal)} créneaux sont possibles, {blocked} sont interdits. Le meilleur, "
                    f"{slot_label(university.timeslots_by_id[best.slot_id])}, {verdict} la pénalité "
                    f"({'+' if best.delta > 0 else ''}{fr_number(best.delta)}).")
    else:
        st.markdown("Aucun autre créneau n'est possible pour cet examen : il est bloqué par ses voisins "
                    "ou par les ressources.")

    table = pd.DataFrame({
        "Créneau": slot_label(university.timeslots_by_id[o.slot_id]),
        "Possible": "Oui" if o.delta is not None else "Non",
        "Variation de pénalité": o.delta,
        "Salles ou raison": (", ".join(university.rooms_by_id[r].name for r in o.rooms)
                             if o.rooms else o.reason) if o.reason != "Créneau actuel" else "Créneau actuel",
        "_order": (o.delta is None, o.delta if o.delta is not None else 0, o.slot_id),
    } for o in options).sort_values("_order").drop(columns="_order")
    st.dataframe(table, hide_index=True, height=300, column_config={
        "Variation de pénalité": st.column_config.NumberColumn(format="%+.0f"),
    })

    if legal:
        by_id = {o.slot_id: o for o in legal}
        choice = st.selectbox(
            "Nouveau créneau", [o.slot_id for o in legal], key=f"game_slot_{course_id}",
            format_func=lambda s: f"{slot_label(university.timeslots_by_id[s])} "
                                  f"({'+' if by_id[s].delta > 0 else ''}{fr_number(by_id[s].delta)})",
        )
        if st.button("Déplacer l'examen", type="primary", key="game_move"):
            _move(game, university, course_id, by_id[choice], weights)
            st.session_state.pop("game_exam", None)  # next run selects the best remaining exam
            st.rerun()

    if game.moves:
        st.subheader("Vos coups", anchor=False)
        check = evaluate_schedule(university, game.schedule, weights).total
        history = pd.DataFrame([{"Coup": 0, "Pénalité": game.start}]
                               + [{"Coup": m["Coup"], "Pénalité": m["Pénalité"]} for m in game.moves])
        line = alt.Chart(history, height=200).mark_line(point=True, color="#1F3F99").encode(
            x=alt.X("Coup:Q", axis=alt.Axis(format="d", tickMinStep=1)),
            y=alt.Y("Pénalité:Q", scale=alt.Scale(zero=False), axis=alt.Axis(format="d")),
        )
        layers = line
        if game.target is not None:
            layers = line + alt.Chart(pd.DataFrame({"Pénalité": [game.target]})).mark_rule(
                color="#CF6F8C", strokeDash=[6, 4]).encode(y="Pénalité:Q")
        st.altair_chart(layers)
        st.caption("La ligne pointillée rose est l'objectif. Pénalité recalculée depuis zéro : "
                   f"{fr_number(check)}.")
        st.dataframe(pd.DataFrame(game.moves[::-1]), hide_index=True, column_config={
            "Variation": st.column_config.NumberColumn(format="%+.0f"),
            "Pénalité": st.column_config.NumberColumn(format="%.0f"),
        })
