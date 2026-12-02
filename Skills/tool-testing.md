NAME:          Tool testing (Gereedschap testen)
CATEGORY:      Production
APP VERSION:   Python / Streamlit
STATUS:        Basic version working (Nieuwe test + simple Overzicht);
               not yet tested against the real database

GOAL:
Record tests of cutting tools (inserts, end mills, drills, ...) from
different suppliers and compare them with the tool we use now (the
benchmark): tool life, machining time, chip volume and tool cost per
piece. This shows which tool is better and what a change would save.

USERS:
- Colleague/operator: fills in a new test
- Administrator: marks a test as benchmark (current tool)

HOW IT WORKS:
1. Menu "Gereedschap testen", tab "Nieuwe test".
2. General: operation ("Bewerking": Draaien, Frezen or Vertanden),
   date, article number, work center (machine), supplier
   (drop-down; "+ Nieuw..." adds a new one; the supplier's logo is
   shown next to it if there is one), tool type (standard list plus
   types entered before; "Zelf invullen..." for a new type), tool
   code, holder type, operator and salesman ("Verkoper").
3. Cutting data ("Snijgegevens"): the fields depend on the operation
   (see Rules/tool-testing.md). All fields are optional; the more is
   filled in, the more the app calculates. Volume per piece can be
   entered by hand.
4. Extra parameters: free fields per operation (e.g. coolant pressure
   in bar). "+ Parameter toevoegen" adds a new field for that
   operation for everyone.
5. Results: tool life per cutting edge (in pieces or minutes), number
   of cutting edges, tool price, measured cycle time, roughness Ra,
   quality, remarks and photos.
6. "Berekening" shows live: machining time, chip volume Q, volume per
   piece, total volume per cutting edge and tool cost per piece. If
   there is a benchmark for this article + operation, each value shows
   the difference in % (green is better, red is worse).
7. The administrator can tick "Dit is ons huidige gereedschap
   (benchmark)"; the previous benchmark for the same article +
   operation is then switched off automatically.
8. "Test opslaan" stores the test and uploads the photos; the form is
   emptied.
9. Tab "Overzicht": all tests (newest first) with the calculated
   values; the benchmark has a check mark.

INPUT:
- General data, cutting data, extra parameters, results (see above)
- Photos (one or more; on a phone the upload button can also take a
  photo with the camera)

OUTPUT:
- Test in the database, photos in online storage
- Calculated values and difference with the benchmark (on screen,
  not stored)

RULES:         see Rules/tool-testing.md

TECHNICAL:
- Tests: Supabase table "gereedschap_testen" (extra parameters in
  column "parameters", photo paths in column "fotos", "is_benchmark",
  "ingevoerd_door" = email of the user who saved)
- Extra parameters: Supabase table "gereedschap_parameters"
  (bewerking, naam, eenheid, volgorde)
- Suppliers: Supabase table "leveranciers" (naam, logo_pad)
- Photos and logos: Supabase bucket "gereedschap", folders fotos/ and
  logos/; shown via temporary links (1 hour)
- The tables and bucket were created by hand in Supabase; there is no
  SQL file for them in sql/.
- Calculated values are not stored; they are calculated again from the
  stored input every time.

FILES:
- paginas/gereedschap.py              (the page)
- utils/gereedschap_berekening.py     (formulas)
- utils/gereedschap_opslag.py         (Supabase: tests, parameters,
                                       suppliers, photos, benchmark)
- app.py                              (menu item)
- tests/test_gereedschap_berekening.py (formulas, checked by hand)
- tests/test_gereedschap_pagina.py    (fill in, calculate, save,
                                       benchmark, overview, photos)

TESTED:
- Formulas for turning and milling checked by hand (automatic tests)
- Page with a fake database: fill in, calculation, save with
  benchmark, difference with benchmark, overview, new benchmark
  switches off the old one, phone layout
- Not yet: saving in the real Supabase, taking a photo with a phone

STILL TO DO:
- Administrator: tab Leveranciers (logo, rename, merge) and tab
  Parameters on the Beheer page; edit/delete tests and switch the
  benchmark from the overview
- Overview: AgGrid, filters, % difference columns, detail window with
  photos, chart
- Form: work center and article number as drop-down lists, show the
  benchmark's cutting data
- Gear cutting (Vertanden): formulas for time and Q
