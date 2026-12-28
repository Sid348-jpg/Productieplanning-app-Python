NAME:          Outsourcing (Uitbesteding: harderij, verzinken)
CATEGORY:      Imports
APP VERSION:   Python / Streamlit (only in the Python version)
STATUS:        Built on branch claude/dazzling-tesla-6pi41w; not yet live

GOAL:
Know which production orders are at an outside supplier for hardening
(harderij) or galvanizing (verzinken), who has them and when they are
expected back, and keep this work out of the material purchasing dates.

USERS:
- Administrator: puts the export files in the import folder
- Everyone: sees "Uitbesteed: Harderij bij Bodycote, verwacht dd-mm-jjjj" (Besteld = J) or
  "Daarna uitbesteden: Verzinken bij Chromolux" (Besteld = N)
  on the order tile on the Orders page (red when the expected date has passed)

HOW IT WORKS:
1. Bemet exports the outsourced purchase lines per process/supplier, e.g.
   TOTINKOOP_UB_IH.txt (inductie harden, Sabo) and TOTINKOOP_UB_B.txt
   (Bodycote). Galvanizing: TOTINKOOP_UB_VERZ.txt (Chromolux, Kostensoort 3070).
2. auto_import.py recognises a file with "_UB" in its name as outsourcing
   (the columns are the same as TOTINKOOP, so the header alone cannot tell).
3. Each line is stored in table "uitbesteding" (one row per purchase line,
   updated at every run, history stays). Process = Harderij (text contains
   "hard"), Verzinken ("verzink") or Overig.
4. Not yet ordered hardening: supplier from the article number (IH = Sabo
   Boxtel, CH = Bodycote), see the rules.
5. A line is open until the column Ontvangen is "J".
6. The Orders page shows open lines per production order.
7. The Dashboard card "Uitbesteed (nu weg)" shows a bin per ordered open line
   automatically (Rules/floor-plan-machining.md).

INPUT:
- TOTINKOOP_UB_*.txt (Bemet), Kostensoort 3012 (harderij) or 3070 (verzinken)

OUTPUT:
- Table "uitbesteding": production number, purchase number, process,
  description, supplier, ordered, expected, received, quantity, received
  quantity, open. No prices.
- Chip on the order tile (Orders page)
- Bins on the Dashboard card "Uitbesteed (nu weg)"
- Three filters on the Stock page (Uitbesteed: alles / ligt bij leverancier /
  nog niet besteld); an article counts when one of its open production
  orders has such a line

RULES:         see Rules/outsourcing.md

TECHNICAL:
- By hand: page Beheer > Importeren, "Inkoop en uitbesteding importeren"
  (components/beheer_inkoop.py)
- Reading: utils/importeren.py (lees_uitbesteding, bewerking_van,
  is_uitbesteding_lijst); lees_inkoop skips Kostensoort 3012 (harderij) or 3070 (verzinken)
- Saving: auto_import.py (importeer_uitbesteding)
- Showing: utils/uitbesteding.py, utils/orders_kaarten.py, paginas/orders.py, paginas/voorraad.py
  (filter), utils/voorraad_filter.py
- SQL: sql/2026-12-uitbesteding.sql (must be run before going live)

TESTED:
- tests/test_uitbesteding.py (reading, process split, no prices, not read as
  purchasing, text and "te laat", chip on the tile)

TO DO / OPEN:
- PCE: show outsourced time as its own part (not as waiting time)
- Planning and Dashboard tile
