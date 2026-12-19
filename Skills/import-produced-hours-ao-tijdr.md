NAME:          Import produced hours (AO_TIJDR)
CATEGORY:      Imports
APP VERSION:   Python / Streamlit (previously also in React)
STATUS:        Done and working (local and online)

GOAL:
Bring the actually worked hours per work center (machine) per week from
Bemet into the app. With this the Utilization page shows what
percentage of the capacity was actually produced, and which machines
run well or need more attention.

USERS:
- Administrator: imports the file (once a week)
- Colleague: sees the result on the Utilization page

HOW IT WORKS:
1. The administrator creates the AO_TIJDR export (time registration) in
   Bemet as a txt file, for one week.
2. The administrator opens the page "Gegevensbeheer" (menu heading Beheer) in the app.
3. The import for produced hours states which file to load
   (AO_TIJDR.txt).
4. The administrator selects the file.
5. The app reads all lines and adds up the worked time per work center
   per week.
6. The app adds the week to the weeks already stored:
   - A new week is added.
   - A week that already existed is replaced (only that week).
   - All other weeks are kept.
7. The app shows a message with the number of lines and the total
   number of hours.

INPUT:
- File AO_TIJDR.txt (export from Bemet, txt), one file per week
- Columns used: Bewerkingsplaats, Jaar-Wk, Datum, Gewerkte tijd,
  Calculatienummer

OUTPUT:
- Produced hours per work center per week (e.g. week 2026-45:
  76 lines, 598.26 hours)
- Used by: Utilization page (produced hours as % of the WeekCapa per
  work center)

RULES:         see Rules/import-produced-hours-ao-tijdr.md

TECHNICAL:
- Reading, converting and merging with old weeks: utils/importeren.py
- Capacity per work center: data/bewerkingsplaatsen.py
- Storage: Supabase table "gegevens", row named "geproduceerd"
  (data as jsonb)
- Loading in the app: utils/opslag.py (laad_gegevens)

FILES:
- paginas/beheer.py            (import button for AO_TIJDR)
- utils/importeren.py          (reads AO_TIJDR.txt and merges weeks)
- data/bewerkingsplaatsen.py   (WeekCapa per work center)
- utils/opslag.py              (storing and loading from Supabase)
- paginas/benutting.py         (shows the utilization)

TESTED:
- Import of week 2026-45: 76 lines, 598.26 hours
- Re-importing the same week replaces only that week, old weeks remain
- Utilization page shows the percentages, also online

ALSO USED BY:
- PCE page: actual hours per order via the Calculatienummer (= production
  order number), see Skills/pce-calculation.md.

IDEA FOR LATER:
- Planned versus actual costs per order (Finance only).
