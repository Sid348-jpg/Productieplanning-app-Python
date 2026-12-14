NAME:          Tool costs per order (Gereedschapskosten)
CATEGORY:      Production
APP VERSION:   Python / Streamlit
STATUS:        Calculated from the benchmarks (no booking by operators);
               to be tried on the test app

GOAL:
Show what the tools (inserts, end mills, drills, ...) cost per
production order, without operators having to book anything. The cost is
calculated back from the benchmark tests (page "Gereedschap test"), which
are linked to the article number.

USERS:
- Administrator + the addresses in GEREEDSCAP_KOSTEN_EMAILS: page
  "Gereedschapskosten" (menu heading Verspaning)
- Operators do nothing for this (the page "Gereedschap boeken", the
  Dashboard tile, the button at "Order starten / stoppen" and the
  warning at "Order gereed" were removed)

HOW IT WORKS:
1. In "Gereedschap test" a test is marked as benchmark (our current
   tool) with an article number. Its cost per piece comes from the
   test: price / cutting edges / pieces per cutting edge (see
   Rules/tool-testing.md).
2. Page "Gereedschapskosten" (new style: choices, totals and tables
   in white cards, new style, see Skills/layout-mobile-and-hosting.md): on top choose "Orders" (Alles / Open /
   Afgerond) and "Jaar afgerond" (year of Productie gereed, only for
   completed orders). Tab "Kosten per order": per order the status
   (Open / Afgerond), date complete, article, pieces made (Gereed), number of benchmarks of that
   article, cost per piece (sum of the benchmarks of the article, one
   per kind of operation, e.g. voordraaien + voorfrezen) and cost (cost per piece x Gereed). On top the
   total and "Orders met een benchmark x van y". Below:
   - a warning when a benchmark has no cost per piece (price or tool
     life missing in the test);
   - fold-out "Orders zonder benchmark";
   - "Benchmarks van één order": pick an order to see its benchmarks
     (operation, machine, supplier, tool, cost per piece, cost).
3. Tab "Per artikel, bewerking, machine, groep": costs of the chosen
   orders per article, per operation (e.g. "Draaien · Voordraaien"),
   per machine or per machine group, all taken from the benchmark test.

INPUT: open orders (table gegevens, "orders"); completed orders
(table orderhistorie, from the DO_ORDER import: produced orders with
"Geproduceerd" and "Productie gereed"); tests
(gereedschap_testen) that are benchmark and have an article number.
OUTPUT: costs per order = sum of benchmark cost per piece x pieces made.

FILES:
- paginas/gereedschap_kosten.py
- utils/orderhistorie.py (afgeronde_orders)
- utils/gereedschap_kosten.py (calculation)
- tests/test_gereedschap_kosten.py, tests/test_gereedschap_kosten_pagina.py

TECHNICAL:
- The old tables gereedschap_artikelen, gereedschap_boekingen and
  gereedschap_prijzen (sql/2026-12-gereedschap-kosten.sql) are no longer
  used by the app; their data was kept.

TEST STATUS: automatic tests with example data; not yet tried on the
real database or on the test app.
