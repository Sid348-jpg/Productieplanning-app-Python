NAME:          Rules - TV view (TV-weergave)
BELONGS TO:    Skills/tv-view.md

RULES:
- View only, for everyone (also the administrator): no starting or stopping
  orders, no breakdown or maintenance reports, no placing or removing bins,
  pallets or bundles, no other input.
- Same floor plan, colours and frames as the Dashboard
  (Rules/floor-plan-machining.md).
- No cost price or other money amounts (finance data).
- Planning calculation must stay equal to paginas/planning.py.
- The whole page reloads every 5 minutes (also keeps the login alive).
