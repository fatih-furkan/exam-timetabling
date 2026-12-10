"""Resources tab: how full the rooms are and how many invigilators each faculty uses."""

from collections import defaultdict

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core import University

from .data import exams_by_slot, saturday_exam_count
from .labels import DAY_NAMES, fr_number, slot_label
from .state import RunOutcome

INK_SCALE = [[0.0, "#FFFFFF"], [0.0001, "#E3EAF7"], [0.5, "#8FA6DA"], [1.0, "#1F3F99"]]


def _short_slot(university: University, slot_id: int) -> str:
    slot = university.timeslots_by_id[slot_id]
    return f"{DAY_NAMES[slot.day % 7]} S{slot.day // 7 + 1} {slot.start_hour}h"


def _shown_slots(university: University, schedule) -> list[int]:
    """Weekday slots, plus Saturdays only when the calendar uses them."""
    use_saturday = saturday_exam_count(university, schedule) > 0
    return [slot.id for slot in university.timeslots if use_saturday or not slot.is_saturday]


def room_usage(university: University, schedule) -> pd.DataFrame:
    """One row per (exam, room). Students of a split exam are spread in proportion to capacity."""
    rows = []
    for course_id, assignment in schedule.items():
        rooms = [university.rooms_by_id[room_id] for room_id in assignment.room_ids]
        seats = sum(room.capacity for room in rooms)
        students = university.student_count_by_course[course_id]
        for room in rooms:
            rows.append({
                "slot": assignment.timeslot_id, "room": room.id, "course": course_id,
                "capacity": room.capacity, "students": students * room.capacity / seats,
            })
    return pd.DataFrame(rows)


def _heatmap(z, x, y, text, hover, height, colorbar_title) -> go.Figure:
    fig = go.Figure(go.Heatmap(
        z=z, x=x, y=y, text=text, texttemplate="%{text}", hovertext=hover, hoverinfo="text",
        colorscale=INK_SCALE, zmin=0, zmax=1, xgap=2, ygap=2,
        colorbar=dict(title=colorbar_title, tickformat=".0%", thickness=12),
    ))
    fig.update_layout(
        height=height, margin=dict(l=10, r=10, t=10, b=10), plot_bgcolor="#FFFFFF", paper_bgcolor="#FFFFFF",
        xaxis=dict(tickangle=-60, tickfont=dict(size=10)), yaxis=dict(autorange="reversed"),
        font=dict(family="Andika, sans-serif", color="#1E2633"),
    )
    return fig


def render(outcome: RunOutcome) -> None:
    university, schedule = outcome.university, outcome.result.schedule
    if schedule is None:
        st.info("Pas de calendrier : la recherche a échoué.")
        return

    usage = room_usage(university, schedule)
    split = {course_id: len(a.room_ids) for course_id, a in schedule.items() if len(a.room_ids) > 1}
    seats = usage["capacity"].sum()
    students = usage["students"].sum()
    columns = st.columns(4)
    columns[0].metric("Taux d'occupation moyen", f"{fr_number(100 * students / seats, 1)} %",
                      help="Étudiants assis divisés par places des salles utilisées.")
    columns[1].metric("Places vides", fr_number(seats - students))
    columns[2].metric("Examens divisés", fr_number(len(split)),
                      help="Examens répartis dans plusieurs salles au même créneau.")
    columns[3].metric("Examens le samedi", fr_number(saturday_exam_count(university, schedule)))

    slots = _shown_slots(university, schedule)
    labels = [_short_slot(university, slot_id) for slot_id in slots]

    st.subheader("Occupation des salles", anchor=False)
    rooms = sorted(university.rooms, key=lambda room: (room.capacity, room.id))
    by_cell = {(row.slot, row.room): row for row in usage.itertuples()}
    z, text, hover = [], [], []
    for room in rooms:
        z_row, t_row, h_row = [], [], []
        for slot_id in slots:
            cell = by_cell.get((slot_id, room.id))
            if cell is None:
                z_row.append(0); t_row.append(""); h_row.append(f"{room.name} libre, {slot_label(university.timeslots_by_id[slot_id])}")
                continue
            fill = cell.students / cell.capacity
            z_row.append(fill); t_row.append("")
            h_row.append(f"{room.name} ({room.capacity} places), {slot_label(university.timeslots_by_id[slot_id])}"
                         f"<br>{university.courses_by_id[cell.course].name} : {fr_number(fill * 100)} % rempli")
        z.append(z_row); text.append(t_row); hover.append(h_row)
    room_names = [f"{room.name} ({room.capacity})" for room in rooms]
    st.plotly_chart(_heatmap(z, labels, room_names, text, hover, 140 + 26 * len(rooms), "Remplissage"),
                    config={"displaylogo": False})
    used_per_slot = usage.groupby("slot")["room"].nunique()
    busiest = used_per_slot.idxmax()
    st.caption(
        f"Chaque ligne est une salle, chaque colonne un créneau ; plus la case est foncée, plus la salle "
        f"est pleine. En moyenne {fr_number(used_per_slot.reindex(slots, fill_value=0).mean(), 1)} salles sur "
        f"{len(rooms)} sont occupées par créneau ; le plus chargé est "
        f"{slot_label(university.timeslots_by_id[busiest])} avec {used_per_slot.max()} salles."
    )

    st.subheader("Surveillants par faculté", anchor=False)
    used = defaultdict(int)
    for row in usage.itertuples():
        used[(university.faculty_by_course[row.course], row.slot)] += 1
    z, text, hover, names = [], [], [], []
    full_cells = 0
    for faculty in university.faculties:
        limit = faculty.invigilator_count
        names.append(f"{faculty.name} ({limit} surv.)")
        z_row, t_row, h_row = [], [], []
        for slot_id in slots:
            count = used.get((faculty.id, slot_id), 0)
            full_cells += bool(limit) and count == limit
            z_row.append(count / limit if limit else 0)
            t_row.append(f"{count}/{limit}" if count else "")
            h_row.append(f"{faculty.name}, {slot_label(university.timeslots_by_id[slot_id])}"
                         f"<br>{count} salle(s) surveillée(s) sur {limit} surveillants")
        z.append(z_row); text.append(t_row); hover.append(h_row)
    st.plotly_chart(_heatmap(z, labels, names, text, hover, 140 + 40 * len(names), "Utilisation"),
                    config={"displaylogo": False})
    st.caption(
        "Chaque salle utilisée par un examen demande un surveillant de la faculté de cet examen. "
        f"La case indique « salles utilisées / surveillants ». {full_cells} case(s) sont à la limite : "
        "la faculté ne pourrait pas y placer une salle de plus."
    )

    st.subheader("Examens divisés", anchor=False)
    if not split:
        st.caption("Aucun examen n'est réparti dans plusieurs salles.")
        return
    st.dataframe(pd.DataFrame({
        "Examen": university.courses_by_id[course_id].name,
        "Étudiants": university.student_count_by_course[course_id],
        "Salles": ", ".join(f"{university.rooms_by_id[r].name} ({university.rooms_by_id[r].capacity})"
                            for r in schedule[course_id].room_ids),
        "Créneau": slot_label(university.timeslots_by_id[schedule[course_id].timeslot_id]),
    } for course_id in sorted(split, key=lambda c: -split[c])), hide_index=True)
