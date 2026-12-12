NAME:          Rules - Scrap overview
BELONGS TO:    Skills/scrap-overview.md

RULES:
- The old scrap lists (Excel) can be shown separately from the app
  registrations (choice "Gegevens"), or together ("App en Excel
  samen"). Since the app is used (19-11-2026) the same orders are in
  both, so "samen" counts Excel rows dated before the day of the first
  app registration, plus Excel rows without a date, and from that day
  on only the app. The start day is shown under the choice.
- In "samen" the rows are sorted per machine by date (app: registration
  date, Excel: list date); the summary counts "orders/regels".
- The choice only appears for users who may read afkeur_historie
  (Row Level Security); others only see the app registrations.
- Excel rows have no production order number: the column shows
  "Excel <date>" and every Excel row is its own row in the table; the
  summary then counts "regels" (rows) instead of "orders".
- Scrap % = scrap / (good + scrap) x 100%.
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
