NAME:          Import production orders (OI_INPRO)
CATEGORY:      Imports
APP VERSION:   Python / Streamlit (previously also in React)
STATUS:        Done and working (local and online)

GOAL:
Bring the open production orders from Bemet into the app. The orders
are used on the Orders page, for the status per article and for the
start date (datum invoer, entry date) in the PCE calculation.

USERS:
- Administrator: imports the file
- Colleague: sees the result on the Orders page, Stock page and in the
  PCE

HOW IT WORKS:
1. The administrator creates the OI_INPRO export in Bemet as a txt file.
2. The administrator opens the page "Gegevensbeheer" (menu heading Beheer) in the app.
3. The import for the orders states which file to load (OI_INPRO.txt).
4. The administrator selects the file.
5. The app reads all lines and leaves out orders with a closed status.
6. The app stores the orders in the database. The previous order list
   is completely replaced.
7. The app shows a message with the number of orders read.

INPUT:
- File OI_INPRO.txt (export from Bemet, txt)
- Columns used: ProductieNummer, Artikelnummer, Bestelhoeveelheid,
  Gereed, Status, Leverdatum, Datum invoer

OUTPUT:
- List of open production orders (about 160) with per order:
  production number, article number, total, complete, to produce,
  delivery date, entry date
- Used by: Orders page, Stock page (status), PCE page (entry date),
  Dashboard

RULES:         see Rules/import-production-orders-oi-inpro.md

TECHNICAL:
- Reading and converting: utils/importeren.py
- Storage: Supabase table "gegevens", row named "orders"
  (data as jsonb)
- Loading in the app: utils/opslag.py (laad_gegevens)
- Status per order: utils/status.py (status_per_order)

FILES:
- paginas/beheer.py      (import button for OI_INPRO)
- utils/importeren.py    (reads and converts OI_INPRO.txt)
- utils/opslag.py        (storing and loading from Supabase)
- utils/status.py        (status from the planning per order)
- paginas/orders.py      (shows the orders)

TESTED:
- Import of OI_INPRO.txt: about 160 open orders read
- Closed statuses are left out
- Orders page shows the new data, also online and on phone
