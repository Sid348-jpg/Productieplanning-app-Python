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
- Every logged-in user: fills in tests, marks a test as benchmark
  (current tool), chooses which benchmark a test is compared with,
  changes or deletes tests, downloads Excel and PDF
- Administrator: manages the suppliers and the extra parameters (page
  Beheer, tabs Leveranciers and Parameters)

HOW IT WORKS:
1. Menu "Gereedschap test" (menu heading Verspaning), tab "Nieuwe test".
2. General: operation ("Bewerking": Draaien, Frezen or Vertanden),
   kind of operation ("Soort bewerking", required, see
   Rules/tool-testing.md), date, article number (drop-down with all F-articles from the stock
   LM_MAT, "F.1234 - omschrijving"; type to search), machine
   (drop-down with the machines of the operation, e.g. "Sprint 65-3
   (DR0042)": Draaien = group A, Frezen = group C, Vertanden = group D),
   material (drop-down with materials entered before; "+ Nieuw..." for
   a new one), series size (pieces), supplier
   (drop-down; "+ Nieuw..." adds a new one; the supplier's logo is
   shown next to it (below it on a phone) if there is one), tool type (standard list plus
   types entered before; "Zelf invullen..." for a new type), tool
   code, holder type, operator and salesman ("Verkoper").
3. Cutting data ("Snijgegevens"): the fields depend on the kind of
   operation (see Rules/tool-testing.md); e.g. Insteken asks
   "Insteekdiepte" and "Steekbreedte", Draadsnijden asks "Spoed" and
   "Aantal snedes". All fields are optional; the more is
   filled in, the more the app calculates. When a benchmark is chosen
   below ("Vergelijk met benchmark"), a blue block above the fields
   shows the cutting data of that benchmark as an example.
   Spiebaansteken asks max depth, input spindle speed and feed (mm per
   input revolution); below the fields the app shows stroke length
   (always 32 mm), strokes per minute, number of strokes and cutting
   depth per stroke. Vertanden first asks the product (Tandwiel, Worm,
   Wormwiel); the L field is named after it (product thickness, gear
   length, radial infeed distance).
   For Voordraaien, Nadraaien, Voorfrezen and Nafrezen the toggle
   "Meerdere snedes (afgelegde weg uitrekenen)" replaces ap and L by a
   list of passes: each pass has a length and an ap; for milling also
   its own width ae (the single ae field is then hidden). "+ Snede
   toevoegen" adds a pass with the same values as the previous one
   (change them if the ap differs), "Laatste snede weg" removes the
   last one. Below the list: the travelled path ("Afgelegde weg") in
   mm, for turning the total ap and the diameter from start to end, and
   a table per pass (turning: length, ap, diameter, n, time; milling:
   length, ap, ae, time, volume). The calculation,
   the detail window, the PDF and the edit window (a small table) use
   the passes too.
3a. Barcode: at the top of "Nieuwe test" the expander "Barcode scannen of
   getal intikken": take a photo of the barcode (camera of the
   phone/tablet) or type / scan the number. Known barcode (saved with an
   earlier test): tool code, supplier, tool type and holder are filled in
   from the newest test with that barcode. New barcode: a note says it is
   linked to this test at "Test opslaan".
3b. Catalogue: above the barcode expander "Code of barcode zoeken in de
   catalogus": a typed code or scanned barcode that is in the tool
   catalogue fills code, description, supplier and price (see
   tool-catalogue.md). Tab "Instelblad" shows the benchmarks of one
   article (printable PDF), each as a card with grey blocks
   Gereedschap, Snijgegevens and Resultaten, and copies a benchmark to
   another article.
4. Extra parameters: free fields per operation (e.g. coolant pressure
   in bar). "+ Parameter toevoegen" adds a new field for that
   operation for everyone.
5. Results: tool life per cutting edge (in pieces or minutes), number
   of cutting edges, tool price, measured cycle time, remarks and
   photos. For Frezen also the number of inserts in the body (default
   1), price of the milling body and its life in pieces; the
   calculation shows both parts of the cost per piece.
6. Benchmark: tick "Dit is ons huidige gereedschap (benchmark)" to
   make this test a benchmark (per article + kind of operation only one
   benchmark: the previous one stops being a benchmark, with a message), or choose in "Vergelijk met benchmark"
   which benchmark (of the same operation) this test is compared with
   ("Geen benchmark" = not compared).
7. "Berekening" shows live: machining time, chip volume Q, tool cost
   per piece and tool price per series. With a chosen benchmark each
   value shows the difference in % (green is better, red is worse);
   for the price per series the difference in euros at the series size
   of this test.
8. "Test opslaan" stores the test (including the chosen benchmark) and
   uploads the photos; the form is emptied.
9. Tab "Overzicht" (new style, see skill Layout): one card per
   comparison (operation · kind · article of the benchmark), on top the
   benchmark (black stripe, pill "Benchmark · huidig"), below it the
   tests compared with it; tests without a benchmark in a last card
   "Zonder benchmark". Each test is a tile: supplier logo (or its first
   letter), supplier · tool code, type, the 4 scores as blocks
   (Standtijd, Kosten/stuk, Tijd, Q: difference with the benchmark in %
   with an arrow, green = better, red = worse, the real value below;
   the benchmark shows "basis") and blocks with date, operator and
   machine. All other data is in the window (step 11) and in Excel.
   The tabs at the top are round buttons; the form of "Nieuwe test" is
   in numbered cards (Algemeen, Snijgegevens, Extra parameters,
   Resultaten, Benchmark, Berekening); fields and order unchanged.
10. "Filters" (fold-out block): operation, kind of operation,
    article number, supplier,
    tool type and operator, each with several choices possible;
    "Wis filters" clears them. The line above the cards shows
    "x van y tests" and how many filters are active. "Excel downloaden"
    gives the shown tests (with the filters) as an Excel file:
    the same columns plus extra parameters and remarks.
11. Tap a tile: a window opens with the supplier's logo (if any) on top
    and all data of that test: benchmark
    switch and "Vergelijk met benchmark", score against the benchmark,
    general data, cutting data, results, extra parameters, remarks and
    photos. Below that:
    - "Rapport naar de leverancier": "PDF-rapport maken" makes a report
      of this test (logo, benchmark, calculation with % against the
      benchmark, all data, remarks and photos); then "PDF downloaden".
      Type the supplier's e-mail address and "Mail openen" opens your
      own mail program with address, subject and a short text (greeting
      to the salesman, results against the benchmark, your name). Add
      the downloaded PDF yourself as attachment;
    - "Wijzigen of verwijderen": all fields of the test can be changed
      (not the operation), photos removed or added, then "Wijzigingen
      opslaan". "Test verwijderen" after ticking the confirmation
      (also removes its photos).
12. Tab "Grafiek": choose a benchmark (default the one with the most
    tests; the list shows how many tests are compared with each). Three
    bar charts, each in its own card (two next to each other) with its
    own scale: Standtijd (stuks per snijkant), Kosten per stuk (€) and
    Bewerkingstijd (sec). One bar per test, the benchmark on top in
    black; other bars green
    (better), red (worse) or light grey (equal / not comparable), with
    a short label such as "+25% beter". Tap a bar for the exact value.

13. Administrator, page "Gegevensbeheer", tab "Leveranciers": add a new
    supplier at the top. Each supplier has a fold-out block with its
    number of tests ("geen logo" if it has no logo). In the block:
    - upload a logo (png, jpg or webp) and "Logo opslaan";
    - "Naam wijzigen" + "Naam opslaan": the tests with the old name get
      the new name too;
    - "Samenvoegen met": choose the supplier to keep, tick "Ja,
      samenvoegen" and click "Samenvoegen": the tests move to that
      supplier and this one is removed;
    - "Verwijderen" (only shown when the supplier has no tests), after
      ticking the confirmation.

14. Administrator, page "Gegevensbeheer", tab "Parameters": choose the
    operation; each extra parameter shows in how many tests it is
    filled in. Change name, unit or order ("Volgorde", low = on top)
    and "Opslaan", or delete after ticking the confirmation. New
    parameters are still added in the form.
15. Dashboard: tile "Gereedschap testen" with the number of tests this
    month, the best test (largest drop in cost per piece against its
    benchmark, e.g. "Beste: Iscar -20% kosten/stuk") and the total.
    Click opens the page.

INPUT:
- General data, cutting data, extra parameters, results (see above)
- Photos (one or more; on a phone the upload button can also take a
  photo with the camera)

OUTPUT:
- Test in the database, photos in online storage
- Which test is a benchmark and which benchmark each test is
  compared with (stored)
- Calculated values and score against the benchmark (on screen,
  not stored)

RULES:         see Rules/tool-testing.md

TECHNICAL:
- Tests: Supabase table "gereedschap_testen" (extra parameters in
  column "parameters", photo paths in column "fotos", "is_benchmark",
  "benchmark_id" = the test it is compared with, "ingevoerd_door" =
  email of the user who saved)
- Columns toerental (input speed for Spiebaansteken) and
  vertand_product (Tandwiel/Worm/Wormwiel) must be added once in
  Supabase: sql/2026-12-gereedschap-spiebaan-vertanden.sql (before this
  goes live, otherwise saving fails).
- Columns soort_bewerking, spoed, aantal_snedes and snedes (jsonb,
  list of {lengte, ap} and for milling ae) must be added once
  in Supabase: sql/2026-12-gereedschap-soort-bewerking.sql (before this
  goes live, otherwise saving fails). Insteekdiepte is stored in
  snedediepte_ap, steekbreedte in snedebreedte_ae.
- Columns aantal_wisselplaten, prijs_freesbody and levensduur_freesbody
  (milling): sql/2026-12-gereedschap-freesbody.sql (already run in
  Supabase, December 2026).
- Columns materiaal and seriegrootte must be added once in Supabase:
  sql/2026-12-gereedschap-materiaal-serie.sql (before this goes live,
  otherwise saving fails). Machine is stored in column
  "bewerkingsplaats" (e.g. "Sprint 65-3"). Columns ruwheid_ra and
  kwaliteit still exist (old data kept) but are no longer used.
- Column benchmark_id and database function
  gereedschap_benchmark_instellen must be added once in Supabase:
  sql/2026-12-gereedschap-benchmark.sql (before this goes live,
  otherwise saving fails). The function lets every logged-in user
  change is_benchmark and benchmark_id of an existing test.
- Column barcode (text) must be added once in Supabase:
  sql/2026-12-gereedschap-barcode-test.sql (before this goes live,
  otherwise saving a test with a scanned barcode fails).
- Barcode reading: utils/barcode.py (zxing-cpp), components/barcode_scan.py.
- Rights to change and delete tests for every logged-in user (and to
  delete photos in fotos/): sql/2026-12-gereedschap-iedereen-wijzigen.sql
  (before this goes live; otherwise only the administrator can).
- Excel uses xlsxwriter, PDF uses reportlab (requirements.txt).
- The PDF always fits on one A4 page: compact two-column layout
  (left general data, right cutting data, results, extra parameters);
  if it is still too long, everything is made smaller step by step.
  At most 4 photos, made smaller (max. 1000 px) so the PDF can be
  mailed; more photos: "+ n foto('s) meer in de app".
- The PDF is made when "PDF-rapport maken" is pressed and then offered
  as a normal download. (A download that makes the file only on click
  did not work on Streamlit Cloud.) Mail is a mailto link: the app
  sends nothing itself and stores no e-mail addresses.
- Extra parameters: Supabase table "gereedschap_parameters"
  (bewerking, naam, eenheid, volgorde)
- Suppliers: Supabase table "leveranciers" (naam, logo_pad)
- Photos and logos: Supabase bucket "gereedschap", folders fotos/ and
  logos/; shown via temporary links (1 hour)
- The tables and bucket were created by hand in Supabase; there is no
  SQL file for them in sql/ (only for the benchmark change).
- Calculated values are not stored; they are calculated again from the
  stored input every time.

FILES:
- paginas/gereedschap.py              (the page)
- utils/gereedschap_berekening.py     (formulas, score)
- utils/gereedschap_opslag.py         (Supabase: tests, parameters,
                                       suppliers, photos, benchmark)
- utils/gereedschap_overzicht.py      (filters, Excel rows, cards per
                                      benchmark and tiles: groepen, test_tegel)
- utils/kaart_stijl.py               (new style, shared)
- utils/gereedschap_grafiek.py        (data for the chart tab)
- utils/gereedschap_keuzes.py         (machines per operation,
                                       F-articles from the stock,
                                       cutting-data fields per operation)
- utils/gereedschap_export.py         (Excel and PDF)
- components/gereedschap_wijzigen.py  (change / delete a test)
- components/beheer_parameters.py     (tab Parameters on Beheer)
- paginas/dashboard.py                (tile Gereedschap testen)
- tests/test_beheer_parameters.py, tests/test_gereedschap_wijzigen.py,
  tests/test_gereedschap_export.py, tests/test_dashboard_gereedschap.py
- sql/2026-12-gereedschap-iedereen-wijzigen.sql (rights)
- components/gereedschap_details.py   (window with all data of a test)
- app.py                              (menu item)
- tests/test_gereedschap_berekening.py (formulas, checked by hand)
- tests/test_gereedschap_pagina.py    (fill in, calculate, choose
                                       benchmark, save, score in
                                       overview, change in overview,
                                       photos)
- tests/test_gereedschap_overzicht.py (filters, table rows)
- tests/test_gereedschap_grafiek.py   (chart data: better/worse, labels)
- tests/test_gereedschap_keuzes.py    (machine list, F-articles)
- components/beheer_leveranciers.py   (tab Leveranciers on Beheer)
- paginas/beheer.py                   (Beheer page, adds the tab)
- tests/test_beheer_leveranciers.py   (rename, merge, delete, add,
                                       logo upload)
- sql/2026-12-gereedschap-materiaal-serie.sql (material, series size)
- sql/2026-12-gereedschap-benchmark.sql (column + function)

TESTED:
- Formulas for turning and milling checked by hand (automatic tests)
- Page with a fake database: fill in, calculation, choose benchmark,
  save, score in the overview, filters, window with all data, set
  benchmark and change comparison in the window, several benchmarks
  at once
- In the browser on phone (iPhone 13), tablet portrait and landscape
  (iPad Mini): form, overview, filters, tapping a row, window
  (December 2026 new style: overview tiles, tapping a tile, chart and
  form cards checked in the browser with example data;
  tests/test_gereedschap_pagina.py, tests/test_kaart_stijl.py)
- SQL file run in Supabase by the user
- Tab Leveranciers with a fake database: add, rename (tests follow),
  name that already exists refused, merge (tests and logo move),
  delete only without tests, logo upload
- Logos (fake database, real images): form, overview and window on
  phone (iPhone 13) and tablet landscape (iPad Mini)
- Tab Parameters, edit/delete in the window, benchmark cutting data
  in the form, dashboard tile, Excel and PDF (automatic tests with a
  fake database; Excel and PDF opened and checked); form, Excel
  download, PDF download and edit block also in the browser (iPhone 13)
- Not yet confirmed: edit/delete, PDF with real photos and logo in the
  real app; tab Leveranciers in the real app, saving and setting the benchmark in the real
  Supabase, photos in the window with the real storage, taking a
  photo with a phone

STILL TO DO:
- Chip volume Q for Spiebaansteken and Vertanden (not asked yet)

The fields article number, tool / code and holder type convert typed text to capital letters (new test and edit).
