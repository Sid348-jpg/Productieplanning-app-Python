NAME:          Rules - Floor plan machining (Plattegrond verspaning)
BELONGS TO:    Skills/floor-plan-machining.md

RULES:
- The layout is defined only in utils/stelling_indeling.py and must stay equal
  to the line "VSTEL" in logistiek/indeling.py of the logistiek-app (same
  location codes, shared table logistiek_bakken).
- Machine order per group is left to right as on the user's floor plan.
- The racks are assumed until the user gives the real numbers: 2 racks
  (VSA, VSB), 4 bays each, 5 levels. Location code: rack-bay-level (VSA-02-3).
- One article per location; saving replaces what lay there. Quantity > 0.
- Only the administrator can save or remove (Row Level Security of
  logistiek_bakken: only the administrator for now). Others see the page
  only when it is assigned to them; with the current RLS they see empty racks.
- Star SR38-2 is not on the floor plan yet (shown dashed).
- Machines are not clickable yet; the work center code is there for the next
  step (link with the planning).
