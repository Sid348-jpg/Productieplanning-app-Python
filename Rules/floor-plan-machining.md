NAME:          Rules - Floor plan machining (Plattegrond verspaning)
BELONGS TO:    Skills/floor-plan-machining.md

RULES:
- The layout is defined only in utils/stelling_indeling.py and must stay equal
  to the line "VSTEL" in logistiek/indeling.py of the logistiek-app (same
  location codes, shared table logistiek_bakken).
- Machine order per group is left to right as on the user's floor plan.
- Racks are for bars up to 6 m: 6 bays wide, 6 levels high. The number of
  racks (2: VSA, VSB) is still assumed until the user's photo. Location
  code: rack-bay-level (VSA-02-3).
- One bundle per location; saving replaces what lay there. Required:
  material type, diameter (mm) > 0, length (mm) > 0 and at most 6000,
  number of bars > 0. Article (LM_MAT) is optional (stored as "" when empty,
  so the logistiek-app column artikelnummer stays filled).
- The top view is a real floor plan with fixed proportions (SVG); it may
  not fall apart into stacked boxes on a phone (swipe sideways instead).
- Only the administrator can save or remove (Row Level Security of
  logistiek_bakken: only the administrator for now). Others see the page
  only when it is assigned to them; with the current RLS they see empty racks.
- Star SR38-2 is not on the floor plan yet (shown dashed).
- Machines are not clickable yet; the work center code is there for the next
  step (link with the planning).
