NAME:          Rules - Orders page
BELONGS TO:    Skills/orders-page.md

RULES:
- Only open orders (closed statuses are already left out on import).
- Customer name is not shown.
- To produce = Total - Complete.
- Progress = Complete / Total (as a bar).
- The Bemet status is not shown; instead the status from the planning:
  Gepland (purple), In productie (green), Gestopt (orange), Storing
  (red), Onderhoud (🔧), Order Gereed (blue). Rules for
  breakdown/maintenance: see Rules/production-planning-with-capacity.md.
- Article number fixed on the left when scrolling horizontally; column
  headers stay in place when scrolling vertically.
