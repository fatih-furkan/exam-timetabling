"""Calendar tab: a day × session grid, filters, the class view and exam details."""

from html import escape
from typing import Mapping

import pandas as pd
import streamlit as st

from core import ExamAssignment, University

from .data import (
    SESSIONS, cohort_courses, cohort_label, exam_days, exams_by_slot, same_day_counts, slot_at,
    year_label,
)
from .labels import slot_label
from .state import RunOutcome

DAY_NAMES_FULL = ("Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche")
ALL = "__all__"


def _chip(university: University, course_id: int, assignment: ExamAssignment,
          emphasized: bool, moved: bool) -> str:
    course = university.courses_by_id[course_id]
    students = university.student_count_by_course[course_id]
    rooms = [university.rooms_by_id[room_id] for room_id in assignment.room_ids]
    meta = f"{students} étud."
    if len(rooms) > 1:
        meta += f", {len(rooms)} salles"
    tooltip = "\n".join((
        course.name, cohort_label(university, course_id), f"{students} étudiants, {course.credits} crédits",
        "Salles : " + ", ".join(f"{room.name} ({room.capacity})" for room in rooms),
    ))
    classes = "examen" + (" accent" if emphasized else "") + (" deplace" if moved else "")
    marker = '<span aria-hidden="true">↻ </span><span class="sr">déplacé : </span>' if moved else ""
    return (
        f'<li class="{classes}" title="{escape(tooltip)}">{marker}{escape(course.name)}'
        f'<span class="examen-meta">{meta}</span></li>'
    )


def grid_html(
    university: University,
    schedule: Mapping[int, ExamAssignment],
    *,
    caption: str,
    visible: set[int] | None = None,
    emphasized: frozenset[int] | set[int] = frozenset(),
    moved: frozenset[int] | set[int] = frozenset(),
    day_notes: dict[int, str] | None = None,
) -> str:
    """An HTML table: one row per exam day, one column per session."""
    slots = slot_at(university)
    by_slot = exams_by_slot(schedule)
    day_notes = day_notes or {}
    head = "".join(f'<th scope="col">{start:02d}h–{end:02d}h</th>' for start, end in SESSIONS)
    rows = []
    for day in exam_days(university):
        if day % 7 == 0:
            rows.append(f'<tr class="semaine"><th scope="rowgroup" colspan="{len(SESSIONS) + 1}">'
                        f"Semaine {day // 7 + 1}</th></tr>")
        saturday = day % 7 == 5
        note = day_notes.get(day)
        header = f"{DAY_NAMES_FULL[day % 7]}"
        if saturday:
            header += '<span class="jour-note">à éviter</span>'
        if note:
            header += f'<span class="alerte">⚠ {escape(note)}</span>'
        cells = []
        for start, _ in SESSIONS:
            slot = slots.get((day, start))
            if slot is None:
                cells.append('<td class="ferme" title="Aucun examen le vendredi entre 12h et 14h.">'
                             "Fermé</td>")
                continue
            exams = sorted(
                (course_id for course_id in by_slot.get(slot.id, ())
                 if visible is None or course_id in visible),
                key=lambda course_id: university.courses_by_id[course_id].name,
            )
            if not exams:
                cells.append('<td class="vide"><span class="sr">Aucun examen</span></td>')
                continue
            chips = "".join(
                _chip(university, course_id, schedule[course_id],
                      course_id in emphasized, course_id in moved)
                for course_id in exams
            )
            cells.append(f'<td><ul class="examens">{chips}</ul></td>')
        rows.append(f'<tr class="{"samedi" if saturday else ""}"><th scope="row">{header}</th>'
                    f'{"".join(cells)}</tr>')
    return (
        f'<table class="grille"><caption>{escape(caption)}</caption>'
        f'<thead><tr><th scope="col">Jour</th>{head}</tr></thead>'
        f'<tbody>{"".join(rows)}</tbody></table>'
    )


def schedule_table(university: University, schedule: Mapping[int, ExamAssignment]) -> pd.DataFrame:
    """One row per exam, in chronological order."""
    rows = []
    for course_id, assignment in schedule.items():
        course = university.courses_by_id[course_id]
        slot = university.timeslots_by_id[assignment.timeslot_id]
        rows.append({
            "Créneau": slot_label(slot),
            "Examen": course.name,
            "Promotion": cohort_label(university, course_id),
            "Crédits": course.credits,
            "Étudiants": university.student_count_by_course[course_id],
            "Salles": ", ".join(university.rooms_by_id[room].name for room in assignment.room_ids),
            "_order": (assignment.timeslot_id, course_id),
        })
    table = pd.DataFrame(rows)
    return table.sort_values("_order").drop(columns="_order").reset_index(drop=True)


def _keep_valid(key: str, options: list) -> None:
    """Reset a selectbox whose stored value disappeared from its options."""
    if st.session_state.get(key) not in options:
        st.session_state[key] = options[0]


def _filters(university: University) -> tuple[set[int], int | None, int | None]:
    faculties = [ALL] + [faculty.id for faculty in university.faculties]
    _keep_valid("cal_faculty", faculties)
    left, middle, right = st.columns(3)
    faculty = left.selectbox(
        "Faculté", faculties, key="cal_faculty",
        format_func=lambda f: "Toutes" if f == ALL else university.faculties_by_id[f].name,
    )
    departments = [ALL] + [
        department.id for department in university.departments
        if faculty == ALL or department.faculty_id == faculty
    ]
    _keep_valid("cal_department", departments)
    department = middle.selectbox(
        "Département", departments, key="cal_department",
        format_func=lambda d: "Tous" if d == ALL else university.departments_by_id[d].name,
    )
    years = [ALL, 1, 2, 3, 4]
    _keep_valid("cal_year", years)
    year = right.selectbox("Année", years, key="cal_year",
                           format_func=lambda y: "Toutes" if y == ALL else year_label(y))

    visible = set()
    for course in university.courses:
        course_faculty = university.departments_by_id[course.department_id].faculty_id
        if faculty != ALL and course_faculty != faculty:
            continue
        if department != ALL and course.department_id != department:
            continue
        if year != ALL and course.year != year:
            continue
        visible.add(course.id)
    return visible, (None if department == ALL else department), (None if year == ALL else year)


def _exam_detail(university: University, schedule: Mapping[int, ExamAssignment], options: list[int]) -> None:
    st.subheader("Détail d'un examen", anchor=False)
    if not options:
        st.caption("Aucun examen ne correspond aux filtres.")
        return
    _keep_valid("cal_exam", options)
    course_id = st.selectbox(
        "Examen", options, key="cal_exam",
        format_func=lambda c: f"{university.courses_by_id[c].name} ({cohort_label(university, c)})",
    )
    course = university.courses_by_id[course_id]
    assignment = schedule[course_id]
    slot = university.timeslots_by_id[assignment.timeslot_id]
    rooms = [university.rooms_by_id[room_id] for room_id in assignment.room_ids]
    seats = sum(room.capacity for room in rooms)
    students = university.student_count_by_course[course_id]
    facts = (
        ("Créneau", slot_label(slot)),
        ("Promotion", cohort_label(university, course_id)),
        ("Étudiants et crédits", f"{students} étudiants, {course.credits} crédits"),
        ("Salles", ", ".join(f"{room.name} ({room.capacity})" for room in rooms)
         + f", {seats} places"),
    )
    for column, (label, value) in zip(st.columns(4), facts):
        column.markdown(f"**{label}**  \n{value}")

    neighbours = sorted(university.conflicts_by_course[course_id])
    if not neighbours:
        st.caption("Cet examen ne partage aucun étudiant avec un autre examen.")
        return
    rows = []
    for other in neighbours:
        other_slot = university.timeslots_by_id[schedule[other].timeslot_id]
        rows.append({
            "Examen en conflit": university.courses_by_id[other].name,
            "Promotion": cohort_label(university, other),
            "Étudiants en commun": university.conflict_weights[min(course_id, other), max(course_id, other)],
            "Créneau": slot_label(other_slot),
            "Écart (jours)": abs(other_slot.day - slot.day),
            "_order": (abs(other_slot.day - slot.day), other_slot.id),
        })
    table = pd.DataFrame(rows).sort_values("_order").drop(columns="_order")
    clashes = sum(1 for other in neighbours if schedule[other].timeslot_id == slot.id)
    same_day = int((table["Écart (jours)"] == 0).sum())
    if clashes:
        st.error(f"{clashes} examen(s) en conflit ont lieu au même créneau : contrainte violée.")
    else:
        st.caption(
            f"{len(neighbours)} examens partagent des étudiants avec {course.name}. Aucun n'a lieu au "
            f"même créneau ; {same_day} {'tombe' if same_day < 2 else 'tombent'} le même jour."
        )
    st.dataframe(table, hide_index=True)


def render(outcome: RunOutcome) -> None:
    university, schedule = outcome.university, outcome.result.schedule
    if schedule is None:
        st.info("Pas de calendrier : la recherche a échoué. Essayez plus de salles ou de surveillants.")
        return

    visible, department, year = _filters(university)
    notes = {}
    caption = f"Calendrier des examens : {len(visible)} examens affichés sur {len(schedule)}."
    if department is not None and year is not None:
        cohort = cohort_courses(university, department, year)
        crowded = {day: count for day, count in same_day_counts(university, schedule, cohort).items()
                   if count > 1}
        notes = {day: f"{count} examens ce jour" for day, count in crowded.items()}
        name = university.departments_by_id[department].name
        caption = f"Calendrier de la promotion {name}, {year_label(year)}."
        if crowded:
            st.warning(f"Cette promotion a plusieurs examens le même jour à {len(crowded)} reprise(s), "
                       "signalées par ⚠ dans la colonne des jours.")
        else:
            st.success("Cette promotion n'a jamais deux examens le même jour.")

    st.html(grid_html(university, schedule, caption=caption, visible=visible, day_notes=notes))
    st.caption("Survolez un examen pour voir sa promotion et ses salles. Choisissez un département et "
               "une année pour voir le calendrier d'une promotion.")

    _exam_detail(university, schedule, sorted(
        visible, key=lambda c: (schedule[c].timeslot_id, university.courses_by_id[c].name)))

    with st.expander("Tableau complet et export"):
        table = schedule_table(university, schedule)
        st.dataframe(table, hide_index=True)
        st.download_button("Télécharger le calendrier (CSV)", table.to_csv(index=False).encode("utf-8-sig"),
                           file_name="calendrier_examens.csv", mime="text/csv")
