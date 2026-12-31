NAME:          Rules - Stock page with article window
BELONGS TO:    Skills/stock-page-with-article-window.md

RULES:
- The sales price column is not shown (it is read in).
- Status is shown as a colored pill (colors PIL_STATUS, utils/tabel_stijl.py).
- Status per article:
  - Gepland (purple): the article is in the production planning but
    not started yet
  - In productie (green), Gestopt (dark blue), Storing (red),
    Onderhoud (blue), Order Gereed: the status from the planning
    (rules: see Rules/production-planning-with-capacity.md); Gestopt
    with the number made (see Rules/start-and-stop-orders.md)
  - Several orders: the most important status counts (In productie,
    Gestopt, Storing, Onderhoud, Gepland, Order Gereed)
  - No status: the article is not in the planning
  - If the order disappears from the planning, the status disappears.
- "How often produced" counts orders from the order history with
  status 9 to X and Geproduceerd > 0, in the year of Productie gereed.
- Produced and scrap per production order in the article window: every
  part counts once, see Rules/scrap-overview.md. Steps with their own
  number (12345/010, 12345/020) each show the figures of the whole order,
  also the PCE; the average PCE counts every order once.
- One tile per article in the order of the import, 30 at a time
  ("Toon meer"); the whole tile can be tapped. Available below 0 is a
  red block.
- Status filters use the status per article (the most important one):
  Gepland = only Gepland; Gepland en in productie = Gepland or
  In productie; Gestopt = only Gestopt.
- Test filters (trial for sales), combined with the normal filter:
  - Direct leverbaar: beschikbaar > 0
  - Niet leverbaar en niet gepland: beschikbaar <= 0 and no status
  - Tekort maar al gepland: beschikbaar < 0 and a status (in the planning)
  - Bijna onder minimum: minimum > 0 and minimum <= voorraad < 1.5 x minimum
    (factor 1.5 is a trial value)
  - Geen voorraad: voorraad <= 0
  - Voorraad zonder beweging: voorraad > 0 and not produced this year
    (same count as "how often produced"). The order history is only
    fetched when this filter is chosen.
