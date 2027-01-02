NAME:          Rules - Scrap registration
BELONGS TO:    Skills/scrap-registration.md

RULES:
- Washing (work centers WAS...): short window "Wassen gereedmelden"
  with only operator and number of washed products (required, more
  than 0). Saved as a normal registration with 0 scrap, setup time 0
  (= no setup time), empty first-article inspection and setter, and the
  cycle time calculated by the app (see Rules/time-check.md).
- Scrap causes per machine group:
  A Draaien (turning), B Eisele - Emag, C Frezen (milling),
  D Vertanden (gear cutting), E Heugel productie (rack production:
  Habrama, Kasto, Donau; same list as D) (each its own list).
  Group F (Overige, other) has no fixed causes:
  per row a free description (max 100 characters) with a quantity;
  it is stored as the cause. Scrap in groups G, H and I is rare.
- Cause "Instellen machine" (machine setup): at most 3 scrapped parts.
- Group C (Frezen) also has the cause "Trilling pakkingsvlak" (from the old
  Hecs scrap list).
- Operator names and machine numbers are remembered in the drop-down
  list after the first entry.
- The setter (insteller, who set up the machine) is required. It is
  not shown on the Scrap page; there the operator who filled in the
  scrap is shown, as before. The setter is used on the page Tijden
  (per setter).
- Setup time always in minutes, cycle time always in seconds per piece
  (so they never get mixed up).
- If the next operation has a parking place, the window (also Wassen) asks the number of bins; they are
  placed when reporting complete (see Rules/floor-plan-machining.md, Automatic placing).
- No text "voorlopige PCE" (provisional PCE) in the window (was
  confusing).
- The scrap window only closes via Save ("Opslaan", when saving
  succeeded) or Cancel ("Annuleren"); not via a cross, Escape or
  tapping next to it, and not when the page reloads.
- Scrap is entered as rows of cause (drop-down, or description for
  groups G, H and I) + quantity; a row with a quantity but no cause, or a cause
  without a quantity, gives a message; completely empty rows are
  ignored.
- While filling in, the window does not reload (form); after Save or
  Cancel the planning returns to the machine group of the order.
- Several measurement reports at once are possible (for Milling
  sometimes as many as 10 per order).
- When reporting complete without a measurement report (group A to E)
  a message appears in the Check tab, and the planning says that the
  report can be added later.
- Every logged-in user may add measurement reports later (only add, via
  the database function meetrapport_bijvoegen); no time limit.
- Logged-in users may read and add registrations; only the
  administrator may change or delete them.
- Removing a completion report deletes the whole registration with
  gereed = True of that operation, including its measurement reports
  (see Rules/production-planning-with-capacity.md).
- Scrap % = scrap / (good + scrap) x 100%.
- Scrap cost = quantity scrap x cost price (from LM_MAT).
