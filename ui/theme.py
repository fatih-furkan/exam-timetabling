"""Visual identity "cahier Seyès": the page is a sheet of French school paper.

Colours and fonts live in ``.streamlit/config.toml``. This module adds what the
theme cannot express: the Seyès ruling, the pink margin line and the
handwritten page title.
"""

import streamlit as st

INK = "#1F3F99"
MARGIN = "#CF6F8C"

_CSS = f"""
<style>
/* Seyès ruling: a vertical line every 32px, a strong horizontal line every
   32px and three faint ones in between (every 8px), plus the margin line.
   background-attachment: local makes the ruling scroll with the page. */
[data-testid="stMain"] {{
  background-color: #FCFCFA;
  background-image:
    linear-gradient(90deg, transparent 47px, {MARGIN} 47px, {MARGIN} 49px, transparent 49px),
    linear-gradient(90deg, rgba(150, 172, 222, 0.22) 1px, transparent 1px),
    linear-gradient(180deg, rgba(120, 146, 210, 0.30) 1px, transparent 1px),
    linear-gradient(180deg, rgba(160, 182, 228, 0.15) 1px, transparent 1px);
  background-size: 100% 100%, 32px 32px, 32px 32px, 100% 8px;
  background-repeat: no-repeat, repeat, repeat, repeat;
  background-attachment: local;
}}
[data-testid="stHeader"] {{ background: transparent; }}

.cahier-entete {{ margin: 0 0 0.5rem 0; }}
.cahier-titre {{
  font-family: "Playwrite FR Moderne", cursive;
  font-weight: 400;
  font-size: clamp(1.7rem, 3.2vw, 2.6rem);
  line-height: 1.6;
  color: {INK};
  margin: 0;
  padding: 0;
}}
.cahier-sous-titre {{
  margin: 0.9rem 0 0 0;
  color: #4A5568;
  font-size: 1rem;
}}

[data-testid="stMetricValue"] {{ font-variant-numeric: tabular-nums; }}

/* Preserve enough room for graph labels when the viewport is narrow. */
.st-key-conflict_graph_chart {{ overflow-x: auto; }}
.st-key-conflict_graph_chart [data-testid="stPlotlyChart"] {{ min-width: 650px; }}

/* Visually hidden text that screen readers still announce. */
.sr {{ position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }}

/* Calendar grid: a printed timetable pinned on the ruled page. */
table.grille {{
  width: 100%; border-collapse: collapse; background: #FFFFFF;
  border: 1px solid #C9D5EC; font-size: 0.92rem;
}}
table.grille caption {{
  caption-side: top; text-align: left; padding: 0 0 0.5rem 0; color: #1E2633; font-weight: 700;
}}
table.grille th, table.grille td {{
  border: 1px solid #DCE4F2; padding: 0.4rem 0.5rem; vertical-align: top; text-align: left;
}}
table.grille thead th {{ background: #EAF0F9; color: #1E2633; }}
table.grille tbody th {{ width: 9rem; font-weight: 700; color: #1E2633; }}
table.grille tr.semaine th {{
  background: #F4F6FB; color: {INK}; font-weight: 700; letter-spacing: 0.01em;
}}
table.grille tr.samedi th, table.grille tr.samedi td {{ background: #FBF4F6; }}
table.grille td.ferme {{
  background: repeating-linear-gradient(135deg, #F1F3F7 0 6px, #E6E9F0 6px 12px);
  color: #4C566A; font-style: italic;
}}
.jour-note {{ display: block; font-weight: 400; font-size: 0.8rem; color: #8A3A55; }}
.alerte {{ display: block; font-size: 0.8rem; color: #9B2C2C; }}
ul.examens {{ list-style: none; margin: 0; padding: 0; display: flex; flex-wrap: wrap; gap: 0.3rem; }}
li.examen {{
  display: flex; flex-direction: column; margin: 0; padding: 0.15rem 0.45rem;
  border: 1px solid #C9D5EC; border-left: 3px solid {INK}; border-radius: 3px;
  background: #FFFFFF; line-height: 1.25; color: #1E2633;
}}
.examen-meta {{ font-size: 0.76rem; color: #4C566A; }}
li.examen.accent {{ background: #E7EDF8; border-color: {INK}; font-weight: 700; }}
li.examen.deplace {{ border-left-color: {MARGIN}; background: #FBEFF3; }}
[data-testid="stCaptionContainer"] {{ opacity: 1; color: #4C566A; }}
</style>
"""


def apply() -> None:
    st.html(_CSS)


def header() -> None:
    st.html(
        '<div class="cahier-entete">'
        '<h1 class="cahier-titre">Planification des examens</h1>'
        '<p class="cahier-sous-titre">Projet d’intelligence artificielle INF444, '
        'Université Galatasaray</p>'
        "</div>"
    )
