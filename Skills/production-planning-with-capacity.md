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
2. At the top is the capacity table per machine group: backlog +
   current week + 6 weeks, with hours and below that the load
   percentage.
3. Above the table, lines show which machines are down right now
   ("Nu in storing" / "Nu in onderhoud"), each machine as a pill.
4. Below the capacity table are the filters:
   - machine group (or all groups)
   - work center (or all machines)
   Coming from Order starten/stoppen on the Dashboard, both filters are
   already set to the chosen machine, with a hint to tap the order's
   row (see skill Start screen).
5. Below that is the planning in blocks per machine group, with per
   operation: article number, status, a narrow column ⚠ (skipped step),
   Prio, production number, description, work center, next start date
   and week columns with hours. Status, skipped step and prio are shown
   as colored pills; the status column is narrow and a status of two
   words (In productie, Order Gereed) is shown smaller on two lines.
   A stopped operation shows the number made, e.g. "Gestopt" with
   "120/500" below it (see skill Start and stop orders).
   An operation with backlog hours has a red article number cell. Gepland is not shown in the planning (the status
   cell stays empty); it is shown on the Stock page.
5a. ⚠ column: a red pill with the skipped group E step (e.g. BR001;
   "+1" if there are more) on every operation of an order that has a
   skipped step (see skill Skipped steps). Hover shows all steps.
5b. Prio column: Prio 1/2/3 pill per machine (see skill Order
   priority).
6. The user clicks (or taps) a row once; the window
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
- Capacity table with load in % per machine group per week
- Planning table per machine group with status per operation

RULES:         see Rules/production-planning-with-capacity.md

TECHNICAL:
- Table: AgGrid (streamlit-aggrid), one click on a row opens the window
- Font and table style centrally: utils/tabel_stijl.py (Segoe UI)
- Status and moved operations: utils/status.py
- Pills: pil_renderer in utils/tabel_stijl.py (AgGrid cellRenderer,
  text via textContent)
- Skipped steps per order: overgeslagen_in_planning (utils/status.py),
  using overgeslagen_per_order (utils/overgeslagen.py)
- Prio: utils/prio.py
  (status_per_bewerking, verplaatste_plaats)
- Row style: RIJ_STIJL and ARTIKEL_STIJL (AgGrid getRowStyle/cellStyle,
  hidden column _gereed)
- Groups, capacity, order: data/bewerkingsplaatsen.py

FILES:
- paginas/planning.py          (capacity table, filters, planning)
- data/bewerkingsplaatsen.py   (groups, WeekCapa, display order)
- utils/status.py              (status per operation)
- utils/tabel_stijl.py         (font and style of the tables)
- components/order_actie.py    (window Order starten/stoppen)
- utils/prio.py                (prio per production order)

TESTED:
- Capacity table and percentages are correct
- Filters on group and work center work
- Click/tap on a row opens the window, also on phone and tablet
- Status colors work
- Pills for status, skipped step and prio; Gepland hidden
  (tests/test_prio.py, screenshot with example data)
- Grey row and strike-through for ✅ Order Gereed (screenshot with
  example data; tests/test_hervatten.py for status after move/removal)

TO VERIFY:
- Removing a completion report with the real database (Row Level
  Security: only the administrator may delete)
- Completed maintenance (Opgelost) no longer shows Onderhoud for planned
  orders (fixed in the code, not yet checked in the app)
