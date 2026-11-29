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
- Start date: InProductieDatum (DO_ORDER import), otherwise entry date
  (OI_INPRO import)
- Purchase dates per production order: purchase ordered and material
  ready (purchase import, see skill Import purchase data and automatic
  import)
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
- Start dates: Supabase tables "orderhistorie" and "invoerdatums"
- Purchase dates: Supabase table "inkoop_levertijden"
- Start dates and purchase dates are remembered for 5 minutes
  (button "Gegevens verversen" fetches them at once)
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
- Preparation from actual purchase dates (built, not yet checked in the
  app with real data): the caption on the PCE tab shows for how many
  orders the purchase dates were used.

IDEAS FOR LATER:
- Use actual hours per order from AO_TIJDR (costing number).
