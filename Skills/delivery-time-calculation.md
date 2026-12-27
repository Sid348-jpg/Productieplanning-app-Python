NAME:          Delivery time calculation (Levertijd berekenen)
CATEGORY:      Planning
APP VERSION:   Python / Streamlit (only in the Python version)
STATUS:        Page and calculation built; reading the Bemet file is waiting
               for an example export, and some rules are open (see Rules)

GOAL:
Propose an achievable delivery date per new production order, with the
date to order material and the date to start the first machine, using
only free machine hours and keeping little work waiting on the floor.

USERS:
- First only the administrator; others after the administrator assigns
  the page (page Gebruikers)

HOW IT WORKS:
1. The user opens "Levertijd berekenen" (menu heading Verspaning).
2. Without a file the page shows the current machine load and WIP.
3. The user uploads the Bemet export with orders to produce and presses
   "Bereken levertijden". (Now: a message that the example file is
   still needed.)
4. Four figures: on time, bottleneck, waiting time on the floor, WIP.
5. "Voorstel per order": timeline per week, date to order material,
   first machine start, proposed delivery date, and folded away
   "Gebruikte tijden" (each time, number of observations, source). An
   order with missing data shows what is missing and gets no date.
6. "Machinebezetting met deze orders erbij" and "WIP op de vloer".
7. "Download voorstel (Excel)". Nothing changes in Bemet.
8. The administrator sets the maximum WIP at the bottom: whole hall and
   Vertanden (empty = no limit).
9. A warning shows when a source that decides the free hours cannot be
   loaded, or when the planning changed after the calculation.

INPUT:
- Orders to produce (Bemet export, format not known yet)
- Weekly load, routes, breakdowns and maintenance, days off
- Purchasing dates, starts/stops, outsourcing (for the times)

OUTPUT:
- Proposal per order on the page and as Excel
- Only stored values: the two maximum WIP numbers (table gegevens, name
  "levertijd_instellingen")

RULES:         see Rules/delivery-time-calculation.md

FILES:
- paginas/levertijd.py            (page)
- utils/levertijd_inlezen.py      (reading the export; separate part, to do)
- utils/levertijd_gegevens.py     (collects capacity, load, WIP and times)
- utils/levertijd.py              (calculation, no database)
- utils/levertijd_kaarten.py      (HTML of the cards)
- utils/levertijd_excel.py        (Excel download)
- tools/ontwerp_levertijd/        (approved design and agreements)

TESTED:
- tests/test_levertijd.py, test_levertijd_gegevens.py,
  test_levertijd_pagina.py (made-up data, no real database)

TO DO / OPEN:
- Read the Bemet export (example file from the user)
- Open rules, see Rules/delivery-time-calculation.md
- Check with the real database and on a real phone
