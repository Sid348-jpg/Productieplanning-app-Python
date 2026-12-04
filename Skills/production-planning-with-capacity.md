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
   ("Nu in storing" / "Nu in onderhoud").
4. Below the capacity table are the filters:
   - machine group (or all groups)
   - work center (or all machines)
5. Below that is the planning in blocks per machine group, with per
   operation: article number, production number, description, work
   center, next start date, status and week columns with hours.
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

TESTED:
- Capacity table and percentages are correct
- Filters on group and work center work
- Click/tap on a row opens the window, also on phone and tablet
- Status colors work
- Grey row and strike-through for ✅ Order Gereed (screenshot with
  example data; tests/test_hervatten.py for status after move/removal)

TO VERIFY:
- Removing a completion report with the real database (Row Level
  Security: only the administrator may delete)
- Completed maintenance (Opgelost) no longer shows 🔧 for planned
  orders (fixed in the code, not yet checked in the app)
