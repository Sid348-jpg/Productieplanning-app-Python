NAME:          Rules - Stock page with article window
BELONGS TO:    Skills/stock-page-with-article-window.md

RULES:
- The sales price column is not shown (it is read in).
- Status is shown as a colored pill (pil_renderer, utils/tabel_stijl.py).
- Status per article:
  - Gepland (purple): the article is in the production planning but
    not started yet
  - In productie (green), Gestopt (orange), Storing (red),
    Onderhoud (blue), Order Gereed: the status from the planning
    (rules: see Rules/production-planning-with-capacity.md)
  - Several orders: the most important status counts (In productie,
    Gestopt, Storing, Onderhoud, Gepland, Order Gereed)
  - No status: the article is not in the planning
  - If the order disappears from the planning, the status disappears.
- "How often produced" counts orders from the order history with
  status 9 to X and Geproduceerd > 0, in the year of Productie gereed.
- Article number blue underlined (clickable) and fixed on the left when
  scrolling horizontally; column headers stay in place when scrolling
  vertically.
- Status filters use the status per article (the most important one):
  Gepland = only Gepland; Gepland en in productie = Gepland or
  In productie; Gestopt = only Gestopt.
- Columns are fixed: they cannot be dragged to another place.
