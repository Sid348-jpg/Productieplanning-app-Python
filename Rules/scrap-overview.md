NAME:          Rules - Scrap overview
BELONGS TO:    Skills/scrap-overview.md

RULES:
- The old scrap lists (Excel) can be shown separately from the app
  registrations (choice "Gegevens"), or together ("App en Excel
  samen"). Since the app is used (19-11-2026) the same orders are in
  both, so "samen" counts Excel rows dated before the day of the first
  app registration, plus Excel rows without a date, and from that day
  on only the app. The start day is shown under the choice.
- Orders are grouped per article number (one expandable block per
  article), not per machine. Articles are sorted by scrap cost (highest
  first), then by quantity scrap. Inside an article the newest order
  comes first (app: order number, in "samen" registration date; Excel:
  list date). In "samen" the summary counts "orders/regels".
- The article number is never struck through or faded, also not when
  the order is completed (gereed).
- Measurement reports are opened by tapping the tile of the production
  order (every order from the app can be tapped, also to add a report); there is no separate
  list for measurement reports.
- The choice only appears for users who may read afkeur_historie
  (Row Level Security); others only see the app registrations.
- Excel rows have no production order number: the column shows
  "Excel <date>" and every Excel row is its own row in the table; the
  summary then counts "regels" (rows) instead of "orders".
- Counting per production order (agreed with the user): the same parts
  pass several operations, so they count once (utils/afkeur_telling.py):
  - produced = the operation with the most parts (good + scrap)
  - scrap = the scrap of all operations added up
  - good = produced - scrap (what goes to stock)
  Numbers with the same part before the "/" are steps of one order
  (12345/010 and 12345/020 = order 12345, confirmed by the user). With a filter on group or work center only the operations in the filter count. The
  same counting is used in the article window (Voorraadbeheer, per
  production number) and on the tile Non-conformiteiten (Kengetallen).
- Scrap % = scrap / produced x 100%.
- Scrap cost = quantity scrap x cost price (not the sales price).
- The cost price comes from the stock list (LM_MAT); when that has no
  price, from the list of obsolete articles (LM_MAT_VERVALLEN). Article numbers
  are matched in upper case, ignoring dots, spaces, underscores and
  other non-letters/digits. A price of 0 counts as "no price".
  Articles without a price are listed in a warning and count as
  EUR 0.00; no price is ever guessed.
- No warning for articles the planner marked as not needed (test
  products, list GEEN_MELDING_ZONDER_PRIJS in utils/afkeur_historie.py,
  now only F.WW76.01.NF03_GWK_VDL_Tes). They still count as EUR 0.00.
- Colors of the scrap %: green under 5%, orange 5-10%, red from 10%
  (tile stripe, pill and the lamp of the machine card).
- Every machine (work center) has its own list of causes; with the
  filter they can be viewed per group or all together.
- No separate tables per machine group or per work center anymore;
  those figures are shown via the filters in the summary at the top.
