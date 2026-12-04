NAME:          Import order history (DO_ORDER)
CATEGORY:      Imports
APP VERSION:   Python / Streamlit (only in the Python version)
STATUS:        Done and working (local and online)

GOAL:
Also bring the old and closed production orders into the app. With this
the app can show how often an article was produced this year. That is
needed to see which products are made often, so the minimum stock can
be reviewed.

USERS:
- Administrator: imports the file (as often as wanted)
- Colleague: sees the result in the article window on the Stock page

HOW IT WORKS:
1. The administrator creates the DO_ORDER export in Bemet as a txt file
   (orders of this year), with the export filter on article number
   (do_matnr) and production date (do_prdate).
2. The administrator opens the page "Gegevensbeheer" (menu heading Beheer) in the app.
3. The import for the order history states which file to load
   (DO_ORDER.txt).
4. The administrator selects the file.
5. The app reads all lines and keeps only articles starting with F. or
   P.
6. The app merges the orders with the order history already stored:
   - An order that is already known is updated.
   - A new order is added.
   - Old orders not in the file are kept.
7. The app shows a message with the number of orders and how many of
   them count as produced.

INPUT:
- File DO_ORDER.txt (export from Bemet, txt)
- Data used: production number, article number, status, produced
  (quantity), production complete (date)

OUTPUT:
- Order history with one row per production number
  (about 8400 orders after cleanup)
- Used by: article window on the Stock page
  ("how often produced this year")

RULES:         see Rules/import-order-history-do-order.md

TECHNICAL:
- Reading, filtering and merging: utils/importeren.py
- Storage: own Supabase table "orderhistorie"
  (one row per production number; logged-in users read, only the
  administrator writes)

FILES:
- paginas/beheer.py              (import button for DO_ORDER)
- utils/importeren.py            (reads, filters F./P. and merges)
- components/artikel_details.py  (article window on Stock,
                                  "how often produced")

TESTED:
- First import: 20702 orders, 8645 produced
- After filtering on F. and P. and cleanup: 8375 orders left
- Re-importing updates known orders without losing old ones

TO BUILD:
- Overview of products made more than 8 times a year (to review the
  minimum stock).
