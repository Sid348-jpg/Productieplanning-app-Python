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
1. The user opens the page "PCE", tab "PCE".
2. At the top are the filters: machine group and work center.
3. Per production order there is a card with:
   - the PCE in %
   - a timeline bar with preparation, waiting time and processing time
   - per operation: work center, period (first start to last stop),
     waiting time and processing time
4. All operations with the same production order number belong to the
   same order and are calculated together.

INPUT:
- Production-start date (DO_ORDER import), with entry date (OI_INPRO
  import or saved dates) as a fallback in the current source
- Starts and stops per operation, with unattended hours
  (Start and stop orders)
- Actual setup time, cycle time, quantity good and scrap
  (Scrap registration)
- Work schedule and days off

OUTPUT:
- PCE in % per production order
- Preparation, waiting time and processing time per order and per
  operation

RULES:         see Rules/pce-calculation.md

TECHNICAL:
- Calculation: utils/pce.py
- Working time within the schedule: utils/werktijd.py
- Work schedule: data/werktijden.py
- Days off: Supabase table "vrije_dagen"
- Starts/stops: Supabase table "order_starts"
- Setup time, cycle time, quantities: Supabase table
  "afkeur_registraties"

FILES:
- paginas/pce.py          (PCE page with tabs PCE and Controle)
- utils/pce.py            (PCE calculation)
- utils/werktijd.py       (calculating with working time and days off)
- data/werktijden.py      (work schedule)

TESTED:
- PCE per order is correct with the current data
- Days off are skipped
- Splitting machine time by cycle time works

TO VERIFY:
- The current source prefers the production-start date and falls back to
  the entry date. Confirm the intended rule with the app owner; the paired
  rules document specifies entry date and has not yet been reconciled.
- Verify the calculation and missing-date behavior using authorized,
  representative examples.

IDEAS FOR LATER:
- Base preparation on actual purchasing data (material delivery date).
- Use actual hours per order from AO_TIJDR (costing number).
