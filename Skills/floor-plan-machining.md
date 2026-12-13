NAME:          Floor plan machining (Plattegrond verspaning)
CATEGORY:      Planning and production
APP VERSION:   Python / Streamlit (also in the logistiek-app)
STATUS:        Fifth version: agreed floor plan with machine drawings, moving KUKA and UR10 robots and the
               "Ruw gietwerk" pallets (stored); other bin and pallet places still empty (number of racks still assumed)

GOAL:
Map the raw-material racks of the machining hall, so everyone knows where
material lies, and (next step) place material efficiently together with the
production planning.

USERS:
- Administrator: adds bundles to a location and removes them
- Colleagues (page assigned in the Gebruikers tab): look where material lies

HOW IT WORKS:
1. Page "Plattegrond verspaning" (menu heading Verspaning).
2. Real floor plan (SVG top view with fixed proportions; on a phone you
   swipe sideways instead of the boxes stacking under each other), built
   as the agreed design (PLANNED A and B below): each machine as a small
   drawing with status lamp (grey = status not known yet) and its work
   center, in the colours of the user's drawing. The working KUKA robots
   (Eisele/Emag and above the P90) and the UR10 robots (small cards: above
   the Star SR38-2 and Sprint 65-3, under the Star SR38-1 and Sprint 65-2) move: they pick a product left and put
   it down right (SVG animation, 6 s loop, no JavaScript). The KUKA under
   the H50-1 (next project) stands still, dashed, "later". The racks VSA/VSB
   are drawn from above with their 6 bays and 6 levels (blue = bundle,
   dashed = empty). Pallet places (Huis/Deksel per mill, Gietwerk te
   wassen 3 of max 8) and bin places (Halffabricaten 5x2, 3 at WAS001) are
   drawn as empty dashed places: nothing is stored there yet (PLANNED C).
3. Racks are for bars up to 6 m: 6 bays wide, 6 levels high. Bundles of
   bar material lie in them.
4. Tap a rack (or choose it below) to see its front view. Several bundles
   can lie on one location; they are drawn side by side, each bar as a
   steel-coloured circle (end view, stacked like a real bundle, at most 40
   drawn), with the diameter and "number × length" under it. Hover/hold
   shows all details incl. PO number and article.
   Tap a location to see the list of bundles there (type, diameter, number
   × length, PO number, article). The administrator adds a bundle: material
   type, diameter (mm), length (mm, default 6000), number of lengths (bars),
   PO number and article (LM_MAT) both optional; or chooses a bundle and
   removes it. The table under the drawing lists all bundles of the rack.
5. Bottom left (left of the Star, left to right): zone Draaibank / freesbank
   (Draaibank, Freesbank; names and work centers still to be given by the
   user), a wide walkway, then the zone "Ruw gietwerk": pallets, a number
   side by side (default 6, 1..12) and 3 high. Pallet code RG-column-row
   (column 1 = left, row 1 = bottom). Tap a pallet: see its article; users
   with the tick "Mag ruw gietwerk invullen" (and the administrator) choose
   an article number starting with E.R (from LM_MAT or typed), replace it,
   or remove the pallet (confirmation tick). They also set the number side
   by side (expander under the floor plan).
6. Search on material type, diameter (e.g. Ø60 or 60), PO number, article number,
   description or location code (e.g. VSA-02), also on the article number
   of the gietwerk pallets (E.R...) or RG-..: matching racks, locations
   and pallets get a red border.

INPUT:
- Stock list (LM_MAT import, gegevens row "voorraad") for articles
- Table verspaning_bundels (sql/2026-12-verspaning-bundels.sql): one row per
  bundle (location, materiaalsoort, diameter, lengte, aantal, po_nummer,
  artikelnummer, geplaatst_door, bijgewerkt)
- Tables ruw_gietwerk_pallets (plek, artikelnummer) and ruw_gietwerk_instelling
  (one row: breed) (sql/2026-12-ruw-gietwerk.sql); tick gebruikers_toegang.mag_gietwerk

OUTPUT:
- Bundles per location (material type, diameter, length, number of bars,
  PO number, article, who, when)

PLANNED (agreed with the user). A and B are built (layout, machine drawings,
moving robots); bins/pallets are still empty places, C and D are not built. Design example:
tools/ontwerp_plattegrond/ (plattegrond_voorbeeld.png/.svg = agreed floor plan,
"voorbeeld 7"; the scripts there draw it). Build the app to look like this.

A. Floor plan layout (top view, left to right as in the hall)
- Habrama / Kasto: unchanged.
- Eisele / robot / Emag: on top the material feed (aanvoer) of the Eisele,
  6 m roller conveyor, arrow into the Eisele. Left: floor place for material
  (6 m) and the Eisele buffer (6 m, same length), both places where bundles
  can be stored. Right, small cards stacked: Eisele (ZG003), KUKA robot
  (working, animated), Emag VL100 (DR001).
- Frezen: small cards against the top edge: HEC500D 2 (FR004), H50-3 (FR003),
  H50-2 (FR002), H50-1 (FR001). Under each mill 2 small pallets side by side
  with raw castings: Huis (left) and Deksel (right). Under the H50-1 first a
  KUKA robot (next project: dashed, "later", not animated), the 2 pallets
  under that robot.
  Above the washing machines: card "Gietwerk te wassen" with pallet places;
  the administrator adds/removes places himself, max 8 (now 3).
  Against the bottom edge of the Frezen card: 3 De Gier bins (upright),
  WAS001, a walkway, WAS002 (small cards).
- Materiaalstellingen VSA/VSB: as now (configurable, see C).
- Star: SR38-2 left, SR38-1 right, both drawn normally, both DR0043
  (3 machines share work center DR0043).
- Sprints: unchanged (card a bit narrower).
- Vertanden: top row KUKA robot (working, animated) above the P90, then the
  rack "Halffabricaten" (5 De Gier bins wide, 2 high, upright), then P200.
  A walkway; bottom row P90, wide walkway, P60 (P60 opposite the P200).

B. Graphics
- Machines: the existing drawings with status lamp from
  components/machine_tekening.py (zagen, draaien, langdraaien for Star,
  frezen, vertanden, wassen). Lamp colour = machine status (later from the
  planning); grey when unknown.
- KUKA robot: own drawing in the same style (orange arm, black lines);
  working robots are animated (tools/ontwerp_plattegrond/robot_animatie.py:
  picks a product left, puts it down right, 6 s loop, SVG/SMIL).
- De Gier bins and euro pallets: copy _bak and _pallet from the logistiek-app
  (logistiek/tekening.py on branch claude/gallant-shannon-7eq9hw): grey bin
  on legs with white label (article number, quantity); pallet with load and
  white label. All pallets in the small size.
- Bundles in the racks: style A (round honeycomb, one flat colour, as
  compact as possible; tools/ontwerp_plattegrond/bundels_voorbeeld.png);
  thicker bars drawn bigger.

C. Racks and places
- Racks configurable by the administrator in the app: number of racks,
  number of bays, and the heights of the loose beams (liggers) per bay
  (can differ per bay and change over time). Bay width and max load per
  beam: the user still finds out. Real numbers: photo of the user.
- Bundle places: racks, floor place Eisele, buffer Eisele. Per bundle:
  material type, diameter, length, number of lengths, PO number, article.
  Several bundles per order (same diameter/length/type): entered at once
  with "aantal bundels"; searching a PO shows all its places.
- Bin places (Halffabricaten 5x2, 3 bins at WAS001): article number, PO
  number, quantity, number of bins.
- Pallet places (Huis/Deksel per mill, Gietwerk te wassen): probably article
  number, PO number, quantity (confirm with the user).

D. Placement proposal
- When entering a bundle: top 3 places with reason (fits between the beams
  and in the bay; same PO/material together; near the planned machine and
  at an easy height for orders that start soon; heavy low). Needs the link
  with the planning; build last.

RULES:         see Rules/floor-plan-machining.md

TECHNICAL:
- Layout: utils/stelling_indeling.py (racks, same codes as logistiek/indeling.py;
  MACHINES = name -> work center and drawing type)
- Floor plan: utils/plattegrond_tekening.py (positions as in the agreed design);
  robot: components/robot_tekening.py (svg() moving, stil() standing still);
  machines: components/machine_tekening.py
- Rack drawings: utils/stelling_tekening.py; clicks: components/klikbare_tekening.py
- Storage: utils/stelling_opslag.py (table verspaning_bundels);
  ruw gietwerk: utils/ruw_gietwerk.py (codes, checks, search) and utils/gietwerk_opslag.py
- Page: paginas/stellingen.py

FILES:
- paginas/stellingen.py, utils/stelling_indeling.py, utils/stelling_tekening.py,
  utils/plattegrond_tekening.py, components/robot_tekening.py,
  utils/stelling_opslag.py, components/klikbare_tekening.py, utils/menu.py,
  utils/ruw_gietwerk.py, utils/gietwerk_opslag.py, sql/2026-12-ruw-gietwerk.sql

TESTED:
- tests/test_stellingen.py (location codes, search incl. diameter, bundle
  labels and checks, several bundles as circles, machine order, moving robots, clickable
  drawing, escaping); tests/test_ruw_gietwerk.py (pallet codes, width, E.R
  check, search, clickable pallets, tick, page with and without tick).
