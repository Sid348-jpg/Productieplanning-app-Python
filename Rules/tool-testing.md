NAME:          Rules - Tool testing (Gereedschap testen)
BELONGS TO:    Skills/tool-testing.md

RULES:
- Operations: Draaien (turning), Frezen (milling), Vertanden (gear
  cutting). Each test must have a kind of operation ("Soort
  bewerking"):
  - Draaien: Voordraaien, Nadraaien, Afsteken, Insteken, Draadsnijden,
    Boren, Tappen, Ruimen, Spiebaansteken
  - Frezen: Voorfrezen, Nafrezen, Boren, Tappen, Ruimen, Draadfrezen
  - Vertanden: Schijffrezen, Afwikkelen
  Old tests without a kind are calculated as Voordraaien / Voorfrezen.
- A benchmark can only be chosen for tests of the same operation and
  the same kind (a benchmark without a kind fits every kind).
- Field "diameter": for turning the workpiece diameter, for milling the
  cutter diameter (mm).
- All cutting data are optional. If a value needed for a calculation is
  missing (or 0), that result shows "-".
- Article number: only F-articles (article group F, the part before
  the first dot, as on the Stock value page) from the stock (LM_MAT).
  Without imported stock the article number is typed by hand.
- Machine per operation: Draaien = machine group A, Frezen = group C,
  Vertanden = group D (data/bewerkingsplaatsen.py). A work center with
  several machines (DR0042, DR0043) shows each machine separately
  (data/machines.py); otherwise the description is the machine name.
- Roughness Ra, quality and a hand-entered volume per piece are no
  longer asked; volume per piece and total volume per cutting edge are
  not shown.
- A test can only be saved with a supplier and a tool type or tool
  code.
- A new supplier is added to the supplier list on saving (same name,
  ignoring upper/lower case, is not added twice).
- Suppliers are managed by the administrator only (Beheer, tab
  Leveranciers). Renaming or merging a supplier also changes the
  supplier name in all stored tests with the old name.
- A supplier cannot be renamed to a name another supplier already has
  (ignoring upper/lower case); use merge instead.
- Merging: the tests move to the supplier that stays; if that supplier
  has no logo, it gets the logo of the removed one. Merging and
  deleting need a confirmation tick first.
- A supplier can only be deleted when no test uses it.
- A logo is shown wherever the supplier name matches a supplier with a
  logo (form, overview, window). The chart and drop-down lists show no
  logos.
- Every logged-in user may change and delete every test (choice of the
  user, December 2026). The operation of a saved test cannot be
  changed. Changing keeps the benchmark settings. Deleting needs a
  confirmation tick, also removes the photos, and tests compared with
  the deleted test lose that comparison.
- Extra parameters are managed by the administrator (Beheer, tab
  Parameters). A new name is also changed in the stored tests of the
  same operation; a name that already exists for that operation is
  refused. Deleting a parameter removes it from the form; values in old
  tests are kept and still shown.
- The benchmark's cutting data are shown in the form as an example
  only; nothing is filled in automatically.
- Excel export: the tests in the overview with the active filters.
  PDF report: one test, always on one A4 page, with at most 4 photos.
  Neither stores anything.
- Mail to the supplier: via the user's own mail program (choice of the
  user). The address is typed every time and not stored; the PDF is
  attached by hand. The mail text names the salesman ("Verkoper") if
  filled in, the % against the benchmark for each measure that can be
  calculated, and a name made from the user's e-mail address.
- Dashboard tile: tests this month = tests with a date in the current
  month. Best test = the test with the largest drop in cost per piece
  against its own benchmark (rounded at least 1% cheaper); none =
  "Nog geen test goedkoper dan de benchmark".
- Every logged-in user may mark a test as benchmark and choose which
  benchmark a test is compared with.
- The benchmark is free to choose: it is not tied to an article,
  tool type or machine. Several benchmarks can exist at the same time;
  marking a new one does not switch off others.
- Each test is compared with at most one benchmark (its own choice).
  The choice list only shows benchmarks of the same operation; a test
  cannot be compared with itself. A benchmark itself is not compared
  with another benchmark when it is entered.
- If a test is no longer a benchmark, tests that were compared with it
  keep that comparison (it stays in their choice list). If the
  benchmark test is deleted, the comparison is cleared.
- Score in the overview: for Standtijd (pieces per cutting edge),
  Kosten/stuk, Tijd (machining time) and Q the difference with the
  benchmark in %, rounded to whole percents. Green = better, red =
  worse, no colour = 0% or not calculable. A benchmark shows "basis".
- Overview cards: one per benchmark (tests are grouped with the
  benchmark they are compared with; a benchmark is grouped with
  itself); within a card the benchmark first, then the tests newest
  first; tests without a benchmark in the last card.

- Overview filters: within one filter any of the chosen values
  matches; different filters must all match; an empty filter means
  "all". The score of a test is also shown when its benchmark is
  filtered out (the card then still shows the benchmark's name).
- Standtijd % in the overview compares pieces per cutting edge (tool
  life in minutes is converted first), so tests in minutes and in
  pieces can be compared.

- Chart: only tests that are compared with the chosen benchmark
  ("Vergelijk met benchmark"). A test without a value for a measure is
  left out of that chart; a chart with fewer than 2 bars is not drawn.
  Colours: benchmark dark grey, better green (#1a7f37), worse red
  (#D0323A), equal (rounded 0%) or not comparable light grey; the label
  always says "beter"/"slechter" too, so the colour is never the only
  cue. Each measure has its own chart and scale (never two units on one
  axis).

FORMULAS:
- Spindle speed n (rpm) = vc x 1000 / (pi x D)
- Milling feed rate vf (mm/min) = fz x z x n
- Machining time per piece (sec), per kind of operation:
  - Voordraaien, Nadraaien: L / (f x n) x 60
  - Insteken: insteekdiepte / (f x n) x 60 (one plunge to depth; a
    groove wider than the insert: use the measured cycle time)
  - Afsteken: (D / 2) / (f x n) x 60, n at diameter D (constant speed;
    in reality n rises towards the centre, so this is an upper limit)
  - Draadsnijden: aantal snedes x L / (P x n) x 60 (P = spoed)
  - Tappen: 2 x L / (P x n) x 60 (in and out at the same speed)
  - Boren, Ruimen: L / (f x n) x 60 (L = depth)
  - Voorfrezen, Nafrezen, Draadfrezen: L / vf x 60 (Draadfrezen: L =
    tool path length from the CNC program)
  - Spiebaansteken (2:1 holder): max depth / (f x n_in) x 60, with
    n_in = input spindle speed (rpm) and f = feed in mm per input
    revolution (the feed brings the tool to depth while it strokes).
    Strokes per minute = n_in x 2; number of strokes = time (min) x
    strokes per minute; cutting depth per stroke = max depth / number
    of strokes. The stroke length is always 32 mm (fixed, shown only).
  - Vertanden (Schijffrezen and Afwikkelen): L / vf x 60, with
    n = vc x 1000 / (pi x cutter diameter) and vf = fz x number of
    cutter teeth x n. Not multiplied by the number of workpiece teeth.
    L depends on the product: Tandwiel = product thickness, Worm =
    gear length ("vertandlengte"), Wormwiel = radial infeed distance.
    Tooth height ("Tandhoogte") is stored in snedediepte_ap (shown
    only, not used in the time).
- Chip volume Q (cm3/min):
  - Voordraaien, Nadraaien: vc x f x ap
  - Insteken, Afsteken: vc x f x steekbreedte
  - Boren: D x f x vc / 4
  - Voorfrezen, Nafrezen: ap x ae x vf / 1000
  - Others (incl. Spiebaansteken and Vertanden): not calculated
- The formulas above, the kinds of operation and the passes calculator
  were confirmed by the user (December 2026).
- Several passes ("Meerdere snedes", only Voordraaien, Nadraaien,
  Voorfrezen, Nafrezen): each pass has its own length L and ap, for
  milling also its own ae (empty = the single ae of the test, as in old
  tests); only
  passes with L > 0 and ap > 0 count. Travelled path = sum of the
  lengths (stored in snijlengte). Turning: outer turning is assumed;
  pass 1 starts at diameter D and after each pass the diameter is
  2 x ap smaller; n is calculated per pass from vc (constant cutting
  speed). Per pass: time = L / (f x n) x 60, volume = pi x D x ap x L /
  1000 (D = diameter at the start of that pass). Milling: vf is the
  same for every pass; time = L / vf x 60, volume = ap x ae x L / 1000.
  Totals: machining time = sum of the pass times, volume per piece =
  sum of the pass volumes, Q = total volume / (time / 60). With passes
  the single ap and L fields are not used. The total ap is only shown
  for turning (milling passes can lie next to each other).
- Volume per piece (cm3): a value entered by hand always wins;
  otherwise
  - Turning: pi x D x ap x L / 1000 (approximation; exact would be
    pi x (D - ap) x ap x L / 1000, about 3% less in the example;
    the approximation is confirmed by the user, December 2026)
  - Milling: ap x ae x L / 1000
- Pieces per cutting edge: tool life in pieces as entered; tool life in
  minutes = minutes x 60 / machining time (or the measured cycle time
  if the machining time cannot be calculated).
- Total volume per cutting edge (cm3): with tool life in minutes
  Q x minutes; otherwise pieces per cutting edge x volume per piece.
- Tool cost per piece (EUR) = price / number of cutting edges /
  pieces per cutting edge (no number of cutting edges = 1).
  Frezen: (price x number of inserts / cutting edges / pieces per cutting
  edge) + (price of the milling body / life of the body in pieces). No
  number of inserts = 1 (old tests, solid carbide). The body only counts
  when both its price and life are filled in. This cost is used
  everywhere (score, series, charts, tool costs per order). Agreed with
  the user, December 2026.
- Copying a benchmark to another article also copies the number of
  inserts and the body price, not the body life (pieces differ per
  article).
- Tool price per series (EUR) = tool cost per piece x series size.
- Difference in price per series with the benchmark (EUR) =
  (cost per piece - cost per piece of the benchmark) x series size of
  this test (so both at the same series size; - is cheaper).
- Difference with benchmark (%) = (value - benchmark) / benchmark x 100.
  For machining time and cost per piece lower is better (green when
  negative); for tool life (pieces per cutting edge), Q and volume
  higher is better.

- Only one benchmark per article + operation + kind of operation (old
  tests without a kind count as Voordraaien / Voorfrezen). Making a test
  benchmark (new test, the switch in the window, or changing the article
  or kind of a benchmark) makes the other benchmark with the same
  article, operation and kind a normal test again; the user sees a
  message. Tests without an article number are not limited.
- Barcode: the scanned number is saved with the test at "Test opslaan"
  (spaces and Excel ".0" removed; leading zeros do not matter when
  comparing). Scanning a known barcode fills tool code, supplier, tool
  type and holder from the newest test with that barcode; the user
  checks and can change everything.
- The catalogue price always wins over the price typed in a test (see
  Rules/tool-catalogue.md); the typed price stays only for codes that are
  not in the catalogue.
- Article number, tool / code and holder type are always stored in capital letters (typed text is converted right away; also when editing a test).
