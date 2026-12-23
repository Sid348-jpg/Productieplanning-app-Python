NAME:          Production planning with capacity
CATEGORY:      Planning
APP VERSION:   Python / Streamlit (previously also in React)
STATUS:        Done and working (local and online, also phone/tablet)

GOAL:
See in one overview which operations are planned per machine, in which
week, how full the machines are and what the status of each operation
is. Orders can be started and stopped from the planning.

USERS:
- Administrator: views the planning and the capacity
- Colleague/operator: views the planning and starts/stops orders

HOW IT WORKS:
1. The user opens the page "Productieplanning" (menu heading Verspaning).
2. At the top is the capacity per machine group (or per machine when a
   group is chosen) as cards (new style, see skill Layout): each card
   has the machine drawing, the capacity per week, a badge with the
   backlog hours and a bar per week (current week + 6 weeks) that fills
   to the load %, with hours and %. Signal lamp and border of the card
   show the worst color (backlog = red).
3. Above the cards, lines show which machines are down right now
   ("Nu in storing" / "Nu in onderhoud"), each machine as a pill.
4. Below the capacity table are the filters:
   - machine group (or all groups)
   - work center (or all machines)
   Coming from Order starten/stoppen on the Dashboard, both filters are
   already set to the chosen machine, with a hint to tap the order's
   row (see skill Dashboard - floor plan machining).
5. Below that is the planning in blocks per machine group; per machine
   a card with the machine drawing (lamp = machine status) and per
   operation a tile: article number, description and production number,
   at the right the pills (⚠ skipped step, Prio, status), at the bottom
   small blocks with backlog (red), hours per week (current week
   yellow) and next start date. A colored stripe on the left shows the
   status. A stopped operation shows the number made in its pill, e.g.
   "Gestopt 120/500" (see skill Start and stop orders). Gepland is not
   shown in the planning (no status pill); it is shown on the Stock page.
5a. ⚠ pill: a red pill with the skipped group G/H/I step (e.g. BR001;
   "+1" if there are more) on every operation of an order that has a
   skipped step (see skill Skipped steps). Hover shows all steps.
5b. Prio: Prio 1/2/3 pill per machine (see skill Order
   priority).
5c. Vertanden: block "Klaar om te vertanden" at the top of the group and
   pill "Materiaal ligt klaar" (see skill Pull to vertanden).
6. The user taps (or clicks) a tile once; the window
   "Order starten/stoppen" opens (see skill Start and stop orders).
7. After starting, stopping or reporting complete, the status in the
   planning refreshes.
8. A completed operation (✅ Order Gereed) is shown grey with the
   article number struck through. The administrator can remove the
   completion report in the window that opens on a click, and chooses
   whether the operation goes back to Gepland or continues In productie.
   Supabase column needed once:
   alter table order_starts add column buiten_status boolean not null default false;
9. An operation that was resumed on another machine after a breakdown
   hangs under that machine.

INPUT:
- Weekly load (WB_WEEKBEZ import)
- Fixed list of work centers with group and WeekCapa
- Starts/stops and completion reports from the database
- Breakdowns and maintenance (page Storingen)
- Moved operations (table order_verplaatsingen)

OUTPUT:
- Capacity cards with load in % per machine group (or machine) per week
- Planning per machine group and machine, a tile per operation

RULES:         see Rules/production-planning-with-capacity.md

TECHNICAL:
- New style: utils/kaart_stijl.py (CSS, cards, pills, bars; tile with an
  invisible button over it = klik_tegel). Cards and tiles of this page:
  utils/planning_kaarten.py (capaciteit_kaart, order_tegel, machine_lamp)
- Week limit (hours moved to an earlier week): utils/week_schuiven.py
- Pill colors: utils/tabel_stijl.py (PIL_STATUS, PIL_PRIO, PIL_ROOD)
- Status and moved operations: utils/status.py
- Place status from the floor plan (Materiaal binnen, Parkeerplaats
  wassen/vertanden, Gietwerk onbewerkt, Parkeerplaats gereed controle, Ruw gietwerk
  voorraad): utils/plek_orders.py (plek_status, volgende_bewerking), used in
  status_per_bewerking; pill colors in utils/tabel_stijl.py
- Skipped steps per order: overgeslagen_in_planning (utils/status.py),
  using overgeslagen_per_order (utils/overgeslagen.py)
- Prio: utils/prio.py
  (status_per_bewerking, verplaatste_plaats)
- Groups, capacity, order: data/bewerkingsplaatsen.py

FILES:
- paginas/planning.py          (capacity cards, filters, planning)
- utils/planning_kaarten.py    (cards and tiles of this page)
- utils/kaart_stijl.py         (new style, shared)
- data/bewerkingsplaatsen.py   (groups, WeekCapa, display order)
- utils/status.py              (status per operation)
- utils/week_schuiven.py       (week limit per machine)
- utils/tabel_stijl.py         (font and style of the tables)
- components/order_actie.py    (window Order starten/stoppen)
- utils/prio.py                (prio per production order)

TESTED:
- Capacity table and percentages are correct
- Filters on group and work center work
- Tap on a tile opens the window (tests/test_prio.py; checked in the
  browser with example data, also on an emulated iPhone)
- Status colors work
- Pills for status, skipped step and prio; Gepland hidden
  (tests/test_prio.py, screenshot with example data)
- Grey tile and strike-through for ✅ Order Gereed (screenshot with
  example data; tests/test_hervatten.py for status after move/removal)

TO VERIFY:
- Removing a completion report with the real database (Row Level
  Security: only the administrator may delete)
- Completed maintenance (Opgelost) no longer shows Onderhoud for planned
  orders (fixed in the code, not yet checked in the app)
