NAME:          PCE calculation
CATEGORY:      Performance
APP VERSION:   Python / Streamlit (previously also in React)
STATUS:        Working (local and online); see TO VERIFY

GOAL:
Calculate the process cycle efficiency (PCE) per production order: how
much of the total lead time was actually spent working on the product,
and how much time was spent waiting. This shows how long an order is
in the factory compared to the work (e.g. Mon-Wed underway for 20 hours
of work).

USERS:
- Administrator and colleagues: view the PCE per order

HOW IT WORKS:
1. The user opens the page "Procesefficiëntie (PCE)" (menu heading Kwaliteit), tab "PCE".
2. At the top are the filters (white card, new style, see Skills/layout-mobile-and-hosting.md): period, machine
   group and work center; below them counters, the machine groups and
   the week chart as white cards, and the orders in one white card.
   The week chart shows the % above each bar (drawn as an image, because
   st.html removes loose SVG).
3. Per production order there is a card with:
   - the PCE in %
   - the route the order fits in, as in "PCE per route" on the
     Dashboard (e.g. "Route 1 · Draaien + vertanden"), or "Geen route"
   - a timeline bar with preparation (Invoer order), Wachten op
     materiaal (counts as waiting time, light orange), waiting time
     and processing time
   - when the order has a purchasing line: the purchasing dates
     (ordered, expected, received, material ready) and the supplier
   - per operation: work center, period (first start to last stop),
     waiting time and processing time
4. All operations with the same production order number before the
   "/" belong to the same order and are calculated together (e.g.
   12345/010 turning and 12345/020 washing are steps of order 12345).
5. Washing (WAS001, WAS002) is an operation like the others, but only
   needs to be started and stopped in the app (no completion report);
   the machine group filter and the group tiles include group F
   (Overige) for it. Orders washed at the same time share the
   processing time; the lead time counts the full time for each.
6. Toggle "Tijd op parkeerplaatsen" (below the week chart; only loaded
   when switched on, in a fragment): per place status of the floor plan
   (Materiaal binnen, Parkeerplaats wassen, Parkeerplaats vertanden,
   Gietwerk onbewerkt, Parkeerplaats gereed controle, Ruw gietwerk
   voorraad): number of placements, how many are there now, average and
   longest time in working days. Monitoring only: it is not yet part of
   the PCE.

INPUT:
- InProductieDatum (DO_ORDER import), otherwise entry date (OI_INPRO
  import)
- Purchasing dates per production order (purchasing file TOTINKOOP.txt,
  imported by auto_import.py into table "inkoop_levertijden")
- Starts and stops per operation, with unattended hours
  (Start and stop orders)
- Actual setup time, cycle time, quantity good and scrap
  (Scrap registration); not needed for washing
- Placements on the floor plan places with history
  (Skills/floor-plan-machining.md, utils/stelling_opslag.historie)
- Work schedule and days off

OUTPUT:
- PCE in % per production order
- Preparation (Invoer order), waiting time (including Wachten op
  materiaal) and processing time per order and per
  operation (per operation also "wacht_voor": only the waiting time
  before that operation, used by PCE per route on the Dashboard)

RULES:         see Rules/pce-calculation.md

TECHNICAL:
- Calculation: utils/pce.py
- Working time within the schedule: utils/werktijd.py
- Work schedule: data/werktijden.py
- Days off: Supabase table "vrije_dagen"
- Purchasing dates: Supabase table "inkoop_levertijden"
  (summarized per production order in utils/importeren.py,
  vat_inkoop_samen)
- Starts/stops: Supabase table "order_starts"
- Setup time, cycle time, quantities: Supabase table
  "afkeur_registraties"

FILES:
- paginas/pce.py          (PCE page with tabs PCE and Overgeslagen stappen)
- utils/pce.py            (PCE calculation)
- utils/werktijd.py       (calculating with working time and days off)
- utils/plek_orders.py    (parkeertijd_per_plek: time on the parking places)
- data/werktijden.py      (work schedule)

TESTED:
- PCE per order is correct with the current data
- Days off are skipped
- Splitting machine time by cycle time works
- Automatic tests (tests/test_pce_inkoop.py, tests/test_pce_pagina.py):
  preparation from purchasing dates, standard preparation without a
  purchasing line, dates outside the period are cut off, and the PCE page
  shows the purchasing dates on the order card, and Wachten op
  materiaal counts in the order's waiting time
- Automatic tests (tests/test_pce_wassen.py, tests/test_pce_pagina.py):
  washing counts with only start/stop, time on the parking places per
  place status, block "Tijd op parkeerplaatsen" on the page

TO VERIFY:
- PCE with purchasing dates against real orders in the live app.
- PCE of washing and the time on the parking places against real orders.

IDEAS FOR LATER:
- Time on a parking place as a separate step in the PCE (split the
  waiting time before a step into "on the parking place" and the rest)
  and as its own arrow in "PCE per route" on the Kengetallen page.
- Use actual hours per order from AO_TIJDR (costing number).
