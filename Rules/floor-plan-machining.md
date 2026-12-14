NAME:          Rules - Dashboard - floor plan machining (Plattegrond verspaning)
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
- The floor plan is the Dashboard: first page under Overzicht and the start
  page after login. The old start screen (large buttons) is removed; a user
  with the old page assigned gets this page.
- Machine window: only buttons to pages the user may open (same rights as the
  menu); Order stoppen also needs "Mag orders stoppen"; orders and breakdowns
  only for machines with a work center in the planning; Wekelijks onderhoud
  only for machines on that list. The machine is always filled in already.
- Bins and pallets are stored in verspaning_dragers: article (LM_MAT,
  required), PO number (optional), number of bins/pallets (whole number >= 1).
  Several lines per place; adding never replaces what is there. Rack
  locations take bundles, bins and pallets; floor places only their own kind.
  Never show made-up articles.
- Racks are for bars up to 6 m: 6 bays wide, 6 levels high. The number of
  racks (2: VSA, VSB) is still assumed until the user's photo. Location
  code: rack-bay-level (VSA-02-3).
- Several bundles per location; adding never replaces what lies there.
  Removing is per line (bundle, bin or pallet), with a confirmation tick. Required: material
  type, diameter (mm) > 0, length (mm) > 0 and at most 6000, number of
  lengths > 0. PO number and article (LM_MAT) are optional.
- Each bar is drawn as a circle (max 40 per bundle); PO number and article
  are shown in the tooltip, the location window and the table.
- The top view is a real floor plan with fixed proportions (SVG); it may
  not fall apart into stacked boxes on a phone (swipe sideways instead).
- RLS of verspaning_bundels and verspaning_dragers: everyone logged in can
  read; the administrator (siddiq.klein@...) and users with
  gebruikers_toegang.mag_plaatsen can add or remove (agreed with the user).
  In the app only they see the input fields (session_state.mag_plaatsen).
- Star SR38-2 and SR38-1 are both drawn normally, work center DR0043.
- UR10 robots (working, moving, small cards): above Star SR38-2 and Sprint
  65-3, under Star SR38-1 and Sprint 65-2.
- Bottom row left to right: Draaibank, Freesbank, wide walkway, Ruw
  gietwerk, Star, Sprints, Vertanden.
- Ruw gietwerk: pallet places RG-column-row, 3 high, 1..12 side by side
  (default 6). Article number must start with E.R. Making it narrower is
  refused while pallets stand in the columns that would fall away. Setting
  the width: administrator and the tick mag_plaatsen (RLS).
- The next version must follow the agreed design in
  tools/ontwerp_plattegrond/ (plattegrond_voorbeeld.png); change the layout
  only after showing the user an example first.
- Machine status lamps stay grey (not yet from the planning); robots are not
  clickable in the app (only in the hub viewer, for information).

- The hub viewer (utils/hub_viewer.py) stays read-only: items contain only
  title, subtitle, lines, an optional view and an optional status
  (production, fault, maintenance, idle, unknown); never buttons or actions.
  Changing its tables or columns needs the owner's approval.
