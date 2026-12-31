NAME:          Rules - Orders page
BELONGS TO:    Skills/orders-page.md

RULES:
- Only open orders (closed statuses are already left out on import).
- Customer name is not shown.
- To produce = Total - Complete.
- Progress = Complete / Total (as a ring, in %).
- The Bemet status is not shown; instead the status from the planning:
  Gepland (purple), In productie (green), Gestopt (dark blue), Storing
  (red), Onderhoud (🔧), Order Gereed (✅). Rules for
  breakdown/maintenance: see Rules/production-planning-with-capacity.md.
- Groups by delivery date: before today = "Leverdatum verstreken"
  (red); in the same ISO week as today = "Deze week" (orange);
  otherwise or without a date = "Later" (grey). Sorted by delivery date.
- Counters at the top count all open orders (filters do not change
  them): open orders, delivery date passed (before today), in
  production (status In productie), not in the planning (no status).
