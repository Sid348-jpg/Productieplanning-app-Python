NAME:          Import scrap history (Excel scrap lists)
CATEGORY:      Imports
APP VERSION:   Python / Streamlit (only in the Python version)
STATUS:        Built, not yet live (table must be created in Supabase first)

GOAL:
Bring the old scrap lists that were kept in Excel (one per machine
group, for the whole year) into the app, so all scrap of the year can
be seen in one place. They go into a separate table first; what is
done with them afterwards (e.g. showing them on the Scrap page) is
decided later. They are shown on the Scrap page via the choice
"Oude afkeurlijsten (Excel)" (see Skills/scrap-overview.md), separate
from the app registrations.

USERS:
- Administrator: imports the files (as often as wanted)

HOW IT WORKS:
1. The administrator opens the page "Gegevensbeheer" (menu heading Beheer), tab
   Importeren, block "Afkeurlijsten importeren".
2. The administrator selects one or more Excel files (.xlsx):
   Sprints/CTX, EMAG, Hecs, Vertanding.
3. Per file the app proposes the list from the file name (the
   administrator can change it) and shows: number of rows, period,
   produced, scrap, rows without date, rows without a known machine,
   and a table "Wat er verbeterd wordt" (what is corrected).
4. One button "Importeren" saves all selected lists. Per list the rows
   already in the app are replaced; other lists stay.

INPUT:
- Excel scrap lists, sheet Blad1: rows 1-6 summary (skipped), row 7
  column headers, from row 8 one row per order/run.
- Used: artikelnummer, Omschrijving, aantal geproduceerd, afkeur
  totaal, datum, the cause columns (between datum and percentage
  afkeur), machine, Ingevoerd door, Probleem.
- Not used: setup and cycle times (entered elsewhere in the app), price
  and cost columns (the app calculates costs itself), sheet Blad2
  (article list).

OUTPUT:
- Table afkeur_historie, one row per Excel row, with machine group,
  work center, machine, produced, good, scrap, scrap per cause
  (same format as afkeur_registraties) and what was corrected.

RULES:         see Rules/import-scrap-history-excel.md

TECHNICAL:
- Reading and converting: utils/afkeur_historie.py
- Machine names and cause names: tables at the top of
  utils/afkeur_historie.py (MACHINE_NAMEN, OORZAAK_KOLOMMEN)
- Storage: Supabase table "afkeur_historie",
  created with sql/2026-12-afkeur-historie.sql
  (Row Level Security: only siddiq.klein@degierdrivesystems.com may
  read and write)
- Needs the package openpyxl (requirements.txt)

FILES:
- utils/afkeur_historie.py            (read, convert, save)
- components/beheer_afkeurlijsten.py  (block on Beheer)
- paginas/beheer.py                   (shows the block)
- sql/2026-12-afkeur-historie.sql     (table)
- tests/test_afkeur_historie.py

TESTED:
- Automatic tests with made-up example lists (machines, dates, causes,
  saving per list)
- The four real lists of 2026 read in a local test page with a fake
  database: EMAG 43, Hecs 194, Vertanding 56, Sprints/CTX 305 rows
- Not yet tested against the real Supabase (table does not exist yet)
