NAME:          Import weekly load (WB_WEEKBEZ)
CATEGORY:      Imports
APP VERSION:   Python / Streamlit (previously also in React)
STATUS:        Done and working (local and online)

GOAL:
Bring all planned operations per work center (machine) from Bemet into
the app. This is the basis of the Production planning, the capacity
table, starting/stopping orders and the PCE calculation.

USERS:
- Administrator: imports the file
- Colleague: sees the result on the Production planning page and
  starts/stops orders from the planning

HOW IT WORKS:
1. The administrator creates the WB_WEEKBEZ export (weekly load list)
   in Bemet as a txt file.
2. The administrator opens the page "Gegevensbeheer" (menu heading Beheer) in the app.
3. The import for the weekly load states which file to load
   (WB_WEEKBEZ.txt).
4. The administrator selects the file.
5. The app reads all lines and converts them to operations.
6. Old work centers are converted to the current ones
   (see Rules/import-weekly-load-wb-weekbez.md).
7. The app stores the weekly load in the database. The previous weekly
   load is completely replaced.
8. The app shows a message with the number of operations and the total
   number of hours.
9. The app also keeps the planned hours per week and machine
   ("planning_historie"), see Rules. Used by Utilization.

INPUT:
- File WB_WEEKBEZ.txt (export from Bemet, txt)
- Columns: Status, Projectnummer, Klantnaam, Productienummer,
  Artikelnummer, Omschrijving, Theoretische StartDatum, LevDat,
  Startdatum volgend, Uren, Seriegrootte, Bewerkingsplaats, Cyclustijd,
  Doorlooptijd, Insteltijd, Weeknummer

OUTPUT:
- List of planned operations (about 175, over 2500 hours) with per
  operation: production number, article number, description, work
  center, hours, week number, next start date, batch size, setup time,
  cycle time
- Used by: Utilization (planned hours per week), Production planning (incl. capacity table), Start and stop
  orders, Scrap, PCE, status on Stock and Orders

RULES:         see Rules/import-weekly-load-wb-weekbez.md

TECHNICAL:
- Reading and converting: utils/importeren.py
- Fixed list of work centers, groups, capacity (WeekCapa in hours per
  week) and display order: data/bewerkingsplaatsen.py
- Storage: Supabase table "gegevens", row named "weekbezetting"
  (data as jsonb)
- Loading in the app: utils/opslag.py (laad_gegevens)

FILES:
- paginas/beheer.py            (import button for WB_WEEKBEZ)
- utils/importeren.py          (reads and converts WB_WEEKBEZ.txt)
- data/bewerkingsplaatsen.py   (47 work centers with group and
                                capacity, conversion DR0041/FR006-FR008)
- utils/opslag.py              (storing and loading from Supabase)
- paginas/planning.py          (shows the planning)
- utils/planning_historie.py   (keeping planned hours per week)

TESTED:
- Import of WB_WEEKBEZ.txt: about 175 operations read
- DR0041 is under DR0042, FR006-FR008 under FR001-FR003, VT001 under VT005,
  VS001 under VS002
- Production planning shows the new data, also online and on phone
