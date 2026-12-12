NAME:          Utilization
CATEGORY:      Performance
APP VERSION:   Python / Streamlit (previously also in React)
STATUS:        Done and working (local and online)

GOAL:
See what percentage of the capacity per machine was actually used
(produced). This shows which machines run well and which need more
attention.

USERS:
- Administrator and colleagues: view the utilization per machine

HOW IT WORKS:
1. The user opens the page "Machinebenutting" (menu heading Verspaning).
2. At the top are the filters:
   - machine group (or all groups)
   - work center (or all machines)
3. Below the filters a card "Totaal selectie" with a half meter
   (speedometer) showing the total utilization, and the hours.
4. Per machine group a heading with a card per work center (machine),
   new style (see skill Layout), compact: name with the work center
   behind it at the top; below that, left the machine drawing with the signal lamp in
   the color of the utilization, right the utilization in %, 5 blocks
   of 20% and under the blocks "x / y uur" (produced / capacity). Same
   layout on phone, tablet and desktop; at least 2 cards side by side
   on a phone. A reserve machine has a dashed border.

INPUT:
- Produced hours per work center per week (AO_TIJDR import)
- Capacity per work center in hours per week (WeekCapa from the fixed
  list of work centers)

OUTPUT:
- Utilization in % per work center per week

RULES:         see Rules/utilization.md

TECHNICAL:
- Data: Supabase table "gegevens", row "geproduceerd"
- Capacity and groups: data/bewerkingsplaatsen.py
- New style: utils/kaart_stijl.py (cards, blocks); machine drawing per
  work center: soort_van in utils/startscherm.py; meter: meter_img in
  paginas/benutting.py (SVG as image)

FILES:
- paginas/benutting.py         (the Utilization page)
- data/bewerkingsplaatsen.py   (WeekCapa and groups)
- utils/opslag.py              (loading from Supabase)

TESTED:
- Percentages are correct
- Filters on group and machine work

- Cards and meter checked in the browser with example data
