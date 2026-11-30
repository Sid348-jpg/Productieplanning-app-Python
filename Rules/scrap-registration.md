NAME:          Rules - Scrap registration
BELONGS TO:    Skills/scrap-registration.md

RULES:
- Scrap causes per machine group:
  A Draaien (turning), B Eisele - Emag, C Frezen (milling),
  D Vertanden - Kasto - Boren (gear cutting - Kasto - drilling)
  (each its own list). For group E (Overige, other) and machines
  without a group the causes are still to be supplied.
- Cause "Instellen machine" (machine setup): at most 3 scrapped parts.
- Operator names and machine numbers are remembered in the drop-down
  list after the first entry.
- Setup time always in minutes, cycle time always in seconds per piece
  (so they never get mixed up).
- No text "voorlopige PCE" (provisional PCE) in the window (was
  confusing).
- Several measurement reports at once are possible (for Milling
  sometimes as many as 10 per order).
- When reporting complete without a measurement report (group A to D)
  a message appears in the Check tab.
- Logged-in users may read and add registrations; only the
  administrator may change or delete them.
- Removing a completion report deletes the whole registration with
  gereed = True of that operation, including its measurement reports
  (see Rules/production-planning-with-capacity.md).
- Scrap % = scrap / (good + scrap) x 100%.
- Scrap cost = quantity scrap x cost price (from LM_MAT).
