NAME:          Utilization
CATEGORY:      Performance
APP VERSION:   Python / Streamlit (previously also in React)
STATUS:        Done and working (local and online)

GOAL:
See per machine how loaded it is (planned), how much it was used
(produced) and how reliable the planning was (produced versus planned).
This shows which machines run well and which need more attention.

USERS:
- Administrator and colleagues: view the three figures per machine

HOW IT WORKS:
1. The user opens the page "Machinebenutting" (menu heading Verspaning).
2. At the top are the filters: week (default: current week, also the
   next 8 weeks and all weeks with produced hours), machine group (or
   all groups) and work center (or all machines).
3. Three lines explain the figures, each with its own color:
   - Belading (blue): planned hours / capacity
   - Benutting (green): produced hours / capacity
   - Planbetrouwbaarheid (orange): produced hours / planned hours
4. For the current week the backlog (everything planned before this
   week and still open) is shown in the total and per machine, with the
   belading including backlog.
5. A card "Totaal selectie" with three half meters (speedometers), one
   per figure in its color, with the hours under each meter.
6. Per machine group a heading with a card per work center (machine),
   compact: name with the work center behind it; left the machine
   drawing, right the three figures: % and "x / y u" on one line, 5
   blocks of 20% below, in the color of the figure. The lamp on the
   drawing shows the status of the Dashboard (see Skill Dashboard), not
   a utilization color. At least 2 cards side by side on a phone. A
   reserve machine has a dashed border.

INPUT:
- Produced hours per work center per week (AO_TIJDR import)
- Capacity per work center in hours per week (WeekCapa from the fixed
  list of work centers)
- Planned hours per work center per week (WB_WEEKBEZ import, see skill
  Import weekly load), and the planning as it was kept per week
  (utils/planning_historie.py)
- Machine status for the lamp (utils/status.py, same as the Dashboard)

OUTPUT:
- Belading, benutting and planbetrouwbaarheid in % per work center per
  week, and as totals of the selection

RULES:         see Rules/utilization.md

TECHNICAL:
- Data: Supabase table "gegevens", rows "geproduceerd", "weekbezetting"
  (planning of now) and "planning_historie" (planned hours per week and
  machine as kept at each import; filled by Beheer and auto_import.py)
- Calculation: utils/benutting_kpi.py; planning per week:
  utils/planning_historie.py
- Capacity and groups: data/bewerkingsplaatsen.py
- New style: utils/kaart_stijl.py (cards, blocks); machine drawing per
  work center: soort_van in utils/startscherm.py; meter: meter_img in
  paginas/benutting.py (SVG as image); lamp: machine_toestand + machine_lamp

FILES:
- paginas/benutting.py         (the Utilization page)
- utils/benutting_kpi.py       (the three figures)
- utils/planning_historie.py   (planned hours per week)
- data/bewerkingsplaatsen.py   (WeekCapa and groups)
- utils/opslag.py              (loading from Supabase)

TESTED:
- Figures, weeks and planning per week: tests/test_planning_historie.py
- Page with example data: tests/test_benutting_pagina.py
- Filters on week, group and machine work

- Cards and meter checked in the browser with example data
