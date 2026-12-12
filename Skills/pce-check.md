NAME:          PCE check
CATEGORY:      Performance
APP VERSION:   Python / Streamlit (previously also in React)
STATUS:        Done and working (local and online)

GOAL:
Show which orders were not (fully) completed in the app. This lets the
administrator monitor whether operators fill in the app properly and
use it well, so the PCE and scrap figures are correct.

USERS:
- Administrator: checks the list and talks to operators
- Colleagues: can view the list

HOW IT WORKS:
1. The user opens the page "Procesefficiëntie (PCE)" (menu heading Kwaliteit) and chooses the tab "Controle" (check).
2. The app goes through all operations with starts, stops and
   completion reports.
3. Operations where something is missing or wrong are added to the
   list, with per finding a tile (new style, see Skills/layout-mobile-and-hosting.md): article number, order
   number, a pill with the type, and small blocks with since when, work
   center, machine, operator and the message (red when too late).
4. When the problem is solved (e.g. measurement report added or order
   stopped), the row disappears from the list.

INPUT:
- Starts and stops (Supabase table "order_starts")
- Scrap registrations and measurement reports
  (Supabase table "afkeur_registraties")
- Machine groups (fixed list of work centers)

OUTPUT:
- List of open checks per operation, with the reason (including
  "Stap overgeslagen", see skill Skipped steps)

RULES:         see Rules/pce-check.md

TECHNICAL:
- Check rules: utils/controle.py

FILES:
- paginas/pce.py          (tab Controle)
- utils/controle.py       (decides which operations go in the list)

TESTED:
- Completion reports without measurement report (group A-D) appear in
  the list
- List works online

TO VERIFY:
- Which other messages are in utils/controle.py (e.g. started but not
  stopped), so they can be described here too.

TO BUILD:
- Dashboard tile with the number of open checks.
