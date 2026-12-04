NAME:          Days off
CATEGORY:      Administration
APP VERSION:   Python / Streamlit (only in the Python version)
STATUS:        Done and working (local and online)

GOAL:
Record days on which no work is done (mandatory days off, public
holidays, bridge days), so the app takes them into account when
calculating with working time, especially in the PCE.

USERS:
- Administrator: fills in and edits the days off
- Colleague: only notices it in the result (PCE does not count those
  days)

HOW IT WORKS:
1. The administrator opens the page "Gegevensbeheer" (menu heading Beheer) in the app.
2. The administrator chooses the tab "Vrije dagen" (days off).
3. There is an editable table with the days off.
4. The administrator can:
   - add, change or delete rows in the table
   - copy a list from Excel and paste it into the table
5. The administrator saves the table; the days off go to the database.
6. When calculating the PCE, the app skips the days off.

INPUT:
- Date of the day off
- Description (e.g. Christmas, bridge day)

OUTPUT:
- List of days off in the database
- Used by: PCE calculation (working time, waiting time, preparation)

RULES:         see Rules/days-off.md

TECHNICAL:
- Storage: Supabase table "vrije_dagen"
  (logged-in users read, only the administrator writes)
- Calculating with working time: utils/werktijd.py
- Fixed work schedule: data/werktijden.py

FILES:
- paginas/beheer.py     (tab "Vrije dagen" with editable table)
- utils/werktijd.py     (calculates working time, skips days off)
- data/werktijden.py    (fixed work schedule)
- utils/pce.py          (uses the working time in the PCE)

TESTED:
- Filling in days off and pasting from Excel works
- PCE skips the days off
