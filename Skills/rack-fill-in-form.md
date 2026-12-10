NAME:          Rack fill-in form (Stellingformulier)
CATEGORY:      Logistics
APP VERSION:   Python / Streamlit
STATUS:        Built; no database (print only)

GOAL:
Print an empty form in the shape of a warehouse rack, so people can write
down by hand what is on each place (article code and quantity). A first
step before the rack is kept digitally.

USERS:
- Everyone who has the page (the administrator assigns it per user)

HOW IT WORKS:
1. Logistiek > Stellingformulier: fill in rack (e.g. A01), section from
   and to, number of levels, places per level and lines per place.
   Everything may stay empty except the numbers (then it is written by
   hand on the form).
2. "Formulier maken", then "Formulier downloaden (PDF)".
3. The PDF has one A4 (landscape) page per section: levels from top to
   bottom (A = floor), each place with its place code (e.g. A01 01 B02)
   and lines for article code and quantity.

FILES: paginas/stelling.py, utils/stelling_formulier.py,
tests/test_stelling_formulier.py. TABLES: none.
