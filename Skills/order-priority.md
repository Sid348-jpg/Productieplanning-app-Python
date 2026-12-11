NAME:          Order priority (Prio 1-3 per machine)
CATEGORY:      Planning
APP VERSION:   Python / Streamlit (only in the Python version)
STATUS:        Built on branch claude/festive-bell-qit9mn; in the test app

GOAL:
Per machine show which three operations must be made first, because
the operation is late (red) or the stock of the article is at or below
the minimum stock. When Prio 1
is done, the others move up automatically.

USERS:
- Everyone: sees the Prio pill in the planning
- Administrator (Siddiq): puts an operation on a place (Prio 1, 2, 3)

HOW IT WORKS:
1. Per machine (work center, as shown in the planning) the app makes a
   line of the operations that are not completed and are late (red,
   always first, earliest start first), or whose article has stock at
   or below the minimum stock (LM_MAT import), most urgent first (see
   rules).
2. The first three of the line get the pills Prio 1 (red), Prio 2
   (orange) and Prio 3 (yellow) in the column Prio of the planning.
3. When Prio 1 is reported complete, it leaves the line: Prio 2
   becomes 1, Prio 3 becomes 2 and the next one in the line becomes 3.
4. The administrator clicks a row; at the top of the window
   "Order starten/stoppen" is "Prio op deze machine" with the current
   prio and pills: Automatisch, Prio 1, Prio 2, Prio 3, Geen prio.
   After choosing, "Prio opslaan" saves it. Choosing a place moves the
   others down; "Geen prio" takes the operation out of the line;
   "Automatisch" removes the adjustment.

INPUT:
- Weekly load (planning, week, hours, status, Start volgend)
- Stock (LM_MAT: voorraad, minimum)
- Adjustments (table order_prio)

OUTPUT:
- Prio pill per operation in the planning

RULES:         see Rules/order-priority.md

TECHNICAL:
- Line, places and saving: utils/prio.py (rijen_per_machine,
  prio_per_bewerking, bewaar_prio)
- Pill: pil_renderer (utils/tabel_stijl.py)
- Choice in the window: components/order_actie.py (_prio_aanpassen)
- SQL: sql/2026-12-order-prio.sql, then
  sql/2026-12-order-prio-per-machine.sql (key: production order +
  work center)

HUB:
The local hub (Central Platform) shows the same Prio 1-3 per machine,
with the backlog hours, read-only. utils/hub_summary.py uses the shared
rules in utils/prio_regels.py, so the hub and the planning page make the
same line.

FILES:
- utils/prio.py
- utils/prio_regels.py (rules without Streamlit, also used by the hub)
- paginas/planning.py
- components/order_actie.py
- utils/tabel_stijl.py
- sql/2026-12-order-prio.sql, sql/2026-12-order-prio-per-machine.sql

TESTED:
- Automatic tests (tests/test_prio.py): urgency, line per machine
  most urgent first, late operations first, moving up after completion, fixed places go first
  and also move up, "Geen prio", saving a place (others move down,
  pushed out of the top 3 = automatic again), only the administrator
  sees the choice, the planning page shows the pills
- Hub summary (tests/test_hub_summary.py): same Prio per machine as the
  planning page, backlog per machine, fixed and "Geen prio" adjustments
- Screenshots with example data (planning and window)

TO VERIFY:
- Saving with the real database (Row Level Security: only Siddiq)
- Whether the line matches what the planners expect with real stock
