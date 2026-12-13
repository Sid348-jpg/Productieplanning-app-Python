NAME:          Rules - Floor plan machining (Plattegrond verspaning)
BELONGS TO:    Skills/floor-plan-machining.md

RULES:
- The layout is defined only in utils/stelling_indeling.py and must stay equal
  to the line "VSTEL" in logistiek/indeling.py of the logistiek-app (same
  location codes). Bundles are stored in table verspaning_bundels, not in
  logistiek_bakken (that table holds only one item per location).
- Machine order per group is left to right as on the user's floor plan; the
  floor plan follows the agreed design (tools/ontwerp_plattegrond/,
  voorbeeld 7). Positions only in utils/plattegrond_tekening.py, machine
  codes only in MACHINES (utils/stelling_indeling.py).
- Only working robots move (SVG animation, no JavaScript, nothing changes
  size, so the page does not jump). A robot that is not in use yet stands
  still, dashed, "later".
- Machine status lamps are grey until the status comes from the planning.
- Bin and pallet places are drawn empty until their storage is built; never
  show made-up articles there. Built: the "Ruw gietwerk" pallets.
- Ruw gietwerk: one article per pallet, the article number must start with
  E.R (also checked in the database). 3 high, number side by side 1..12
  (default 6). Making it narrower is refused while pallets stand in the
  columns that would fall away. Filling, removing and the width: only the
  administrator and users with the tick mag_gietwerk (gebruikers_toegang,
  default off); everyone logged in can read (RLS in
  sql/2026-12-ruw-gietwerk.sql). Removing needs a confirmation tick.
- UR10 robots (working, moving, small cards): above Star SR38-2 and Sprint
  65-3, under Star SR38-1 and Sprint 65-2.
- Bottom row left to right: Draaibank, Freesbank, wide walkway, Ruw
  gietwerk, Star (SR38-2, SR38-1 side by side), Sprints, Vertanden.
- Racks are for bars up to 6 m: 6 bays wide, 6 levels high. The number of
  racks (2: VSA, VSB) is still assumed until the user's photo. Location
  code: rack-bay-level (VSA-02-3).
- Several bundles per location; adding never replaces what lies there.
  Removing is per bundle, with a confirmation tick. Required: material
  type, diameter (mm) > 0, length (mm) > 0 and at most 6000, number of
  lengths > 0. PO number and article (LM_MAT) are optional.
- Each bar is drawn as a circle (max 40 per bundle); PO number and article
  are shown in the tooltip, the location window and the table.
- The top view is a real floor plan with fixed proportions (SVG); it may
  not fall apart into stacked boxes on a phone (swipe sideways instead).
- RLS of verspaning_bundels: everyone logged in can read; only the
  administrator (siddiq.klein@...) can add or remove. In the app only
  is_beheerder sees the input fields.
- Star SR38-2 and SR38-1 are both drawn normally, work center DR0043.
- The next version must follow the agreed design in
  tools/ontwerp_plattegrond/ (plattegrond_voorbeeld.png); change the layout
  only after showing the user an example first.
- Machines are not clickable yet; the work center code is there for the next
  step (link with the planning).
