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
3. Per production order there is a card with:
   - the PCE in %
   - a timeline bar with preparation (Invoer order and Wachten op
     materiaal), waiting time and processing time
   - when the order has a purchasing line: the purchasing dates
     (ordered, expected, received, material ready) and the supplier
   - per operation: work center, period (first start to last stop),
     waiting time and processing time
4. All operations with the same production order number belong to the
   same order and are calculated together.
5. Nacalculatie (hours): under the steps table of the order card, planned
   hours (weekbezetting) against actual hours (AO_TIJDR) per work center
   and for the whole order, with the difference. Hours only, no costs.
6. Processing time (bewerkingstijd) = actual AO_TIJDR hours when the order
   has them; otherwise calculated from setup time and cycle time. The card
   says which one is used.

INPUT:
- InProductieDatum (DO_ORDER import), otherwise entry date (OI_INPRO
  import)
- Purchasing dates per production order (purchasing file TOTINKOOP.txt,
  imported by auto_import.py into table "inkoop_levertijden")
- Starts and stops per operation, with unattended hours
  (Start and stop orders)
- Actual setup time, cycle time, quantity good and scrap
  (Scrap registration)
- Work schedule and days off
- Actual hours per order and work center: AO_TIJDR (table "gegevens", row
  "geproduceerd"); the Calculatienummer is the production order number
- Planned hours per order and work center: weekbezetting (column Uren)

OUTPUT:
- PCE in % per production order
- Preparation, waiting time and processing time per order and per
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
- data/werktijden.py      (work schedule)

TESTED:
- PCE per order is correct with the current data
- Days off are skipped
- Splitting machine time by cycle time works
- Automatic tests (tests/test_pce_inkoop.py, tests/test_pce_pagina.py):
  preparation from purchasing dates, standard preparation without a
  purchasing line, dates outside the period are cut off, and the PCE page
  shows the purchasing dates on the order card

TO VERIFY:
- Calculatienummer really equals the production order number in real
  AO_TIJDR data; weekbezetting "Uren" is the planned hours per operation
  (not split per week).
- PCE above 100% is possible when actual hours exceed the lead time.
- PCE with purchasing dates against real orders in the live app.

IDEAS FOR LATER:
- Planned versus actual costs per order (hours x integral cost price from
  Machine-uurtarieven; Finance only, see Rules/machine-hourly-rate.md).
