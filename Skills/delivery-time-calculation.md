NAME:          Delivery time calculation (Levertijd berekenen)
CATEGORY:      Planning
APP VERSION:   Python / Streamlit (only in the Python version)
STATUS:        Page, calculation and reading the order list built; machines
               and hours per article are still missing, so no order gets a
               date yet; some rules are open (see Rules)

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
   "Bereken levertijden". A wrong file gives a clear message.
4. Four figures: on time, bottleneck, waiting time on the floor, WIP.
5. "Voorstel per order": timeline per week, date to order material,
   first machine start, proposed delivery date, and folded away
   "Gebruikte tijden" (each time, number of observations, source). An
   order with missing data shows what is missing and gets no date.
   Articles that do not go through machining are in the tab "Niet via
   verspaning".
6. "Machinebezetting met deze orders erbij" and "WIP op de vloer".
7. "Download voorstel (Excel)". Nothing changes in Bemet.
8. The administrator sets the maximum WIP at the bottom: whole hall and
   Vertanden (empty = no limit).
9. A warning shows when a source that decides the free hours cannot be
   loaded, or when the planning changed after the calculation.

INPUT:
- Orders to produce (OI_INPRO_TEPRO.txt, UTF-16, fixed columns): what
  Bemet proposes because reservations bring the stock under the minimum.
  No production number yet; column ID is the key
- Stock and minimum (LM_MAT), for the urgency
- Weekly load, routes, breakdowns and maintenance, days off
- Purchasing dates, starts/stops, outsourcing (for the times)

OUTPUT:
- Proposal per order on the page and as Excel
- Only stored values: the two maximum WIP numbers (table gegevens, name
  "levertijd_instellingen")

RULES:         see Rules/delivery-time-calculation.md

FILES:
- paginas/levertijd.py            (page)
- utils/levertijd_inlezen.py      (reading the export)
- utils/levertijd_gegevens.py     (collects capacity, load, WIP and times)
- utils/levertijd.py              (calculation, no database)
- utils/levertijd_kaarten.py      (HTML of the cards)
- utils/levertijd_excel.py        (Excel download)
- tools/ontwerp_levertijd/        (approved design and agreements)

TESTED:
- tests/test_levertijd.py, test_levertijd_gegevens.py,
  test_levertijd_pagina.py (made-up data, no real database)

TO DO / OPEN:
- Machines, hours and outsourcing per article: not in the export and
  known for only a few articles; a Bemet export of the operations per
  article is needed
- Open rules, see Rules/delivery-time-calculation.md
- Check with the real database and on a real phone
