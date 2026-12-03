NAME:          Rules - Scrap overview
BELONGS TO:    Skills/scrap-overview.md

RULES:
- The old scrap lists (Excel) are shown separately from the app
  registrations (choice "Gegevens"), never added together: since the
  app is used (19-11-2026) the same orders are in both.
- The choice only appears for users who may read afkeur_historie
  (Row Level Security); others only see the app registrations.
- Excel rows have no production order number: the column shows
  "Excel <date>" and every Excel row is its own row in the table; the
  summary then counts "regels" (rows) instead of "orders".
- Scrap % = scrap / (good + scrap) x 100%.
- Scrap cost = quantity scrap x cost price (not the sales price).
- Bar: 4 blocks of 25% (scale up to 100%).
- Every machine (work center) has its own list of causes; with the
  filter they can be viewed per group or all together.
- No separate tables per machine group or per work center anymore;
  those figures are shown via the filters in the summary at the top.
