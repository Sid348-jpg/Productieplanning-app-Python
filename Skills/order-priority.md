NAME:          Order priority (Prio 1-3)
CATEGORY:      Planning
APP VERSION:   Python / Streamlit (only in the Python version)
STATUS:        Built on branch claude/festive-bell-qit9mn; not yet live

GOAL:
See at a glance in the Productieplanning which planned orders are
urgent because the stock of the article is at or below the minimum
stock, so the most urgent ones are made first.

USERS:
- Everyone: sees the Prio pill in the planning
- Administrator (Siddiq): adjusts the prio per production order

HOW IT WORKS:
1. For every production order in the planning that still has an
   operation that is not completed, the app looks up the stock and
   minimum stock of the article (LM_MAT import).
2. The order gets a pill in the column Prio (after the ⚠ column):
   Prio 1 (red), Prio 2 (orange) or Prio 3 (yellow). See the rules.
3. The administrator clicks a row; at the top of the window
   "Order starten/stoppen" is "Prio van deze order" with the automatic
   prio and pills: Automatisch, Prio 1, Prio 2, Prio 3, Geen prio.
   After choosing, "Prio opslaan" saves it for the whole production
   order. "Automatisch" removes the adjustment again.

INPUT:
- Weekly load (planning), stock (LM_MAT: voorraad, minimum)
- Adjusted prio's (table order_prio)

OUTPUT:
- Prio pill per operation in the planning

RULES:         see Rules/order-priority.md

TECHNICAL:
- Rules and saving: utils/prio.py
- Pill: pil_renderer (utils/tabel_stijl.py)
- Choice in the window: components/order_actie.py (_prio_aanpassen)
- SQL: sql/2026-12-order-prio.sql (table order_prio; must be run
  before adjusting works; without it only the automatic prio shows)

FILES:
- utils/prio.py
- paginas/planning.py
- components/order_actie.py
- utils/tabel_stijl.py
- sql/2026-12-order-prio.sql

TESTED:
- Automatic tests (tests/test_prio.py): automatic prio 1/2/3, no prio
  without minimum, completed orders without prio, adjusted prio wins,
  "Geen prio", only the administrator sees the choice, saving and back
  to automatic, pills and columns in the planning (Gepland hidden)
- Screenshots with example data (planning and window)

TO VERIFY:
- Saving with the real database (Row Level Security: only Siddiq)
- Whether the automatic prio matches what the planners expect with
  real stock figures
