NAME:          Floor plan machining (Plattegrond verspaning)
CATEGORY:      Planning and production
APP VERSION:   Python / Streamlit (also in the logistiek-app)
STATUS:        Third version: real floor plan, 6 m racks, several bundles per location (number of racks still assumed)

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
   swipe sideways instead of the boxes stacking under each other):
   machine groups left to right as in the hall, in the colours of the user's
   drawing, with the work center (bewerkingsplaats) under each machine:
   Habrama / Kasto (pink), Eisele / Emag (purple), Frezen HEC500D 2, H50-3,
   H50-2, H50-1 (orange), Star SR38-1 (green; SR38-2 shown dashed, not drawn
   yet), Sprint 65-3, 65-2, 65-1, Sprint 50 (blue), Vertanden P90, P60, P200
   (yellow), and the material racks (red area). Each rack is drawn from
   above with its 6 bays and, per bay, the 6 levels as small bars (blue =
   bundle, dashed = empty).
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
5. Search on material type, diameter (e.g. Ø60 or 60), PO number, article number,
   description or location code (e.g. VSA-02): matching racks and
   locations get a red border.

INPUT:
- Stock list (LM_MAT import, gegevens row "voorraad") for articles
- Table verspaning_bundels (sql/2026-12-verspaning-bundels.sql): one row per
  bundle (location, materiaalsoort, diameter, lengte, aantal, po_nummer,
  artikelnummer, geplaatst_door, bijgewerkt)

OUTPUT:
- Bundles per location (material type, diameter, length, number of bars,
  PO number, article, who, when)

PLANNED (decided with the user, not built yet):
- Bundle drawing style A: round honeycomb, one flat colour, as compact as
  possible (example: scratch image "voorbeelden"); thicker bars drawn bigger.
- Racks configurable by the administrator in the app: number of racks,
  number of bays, and the heights of the loose beams (liggers) per bay
  (heights can differ per bay and change over time).
- Floor places on the floor plan, first one: floor next to the Eisele.
- Several bundles per order: same diameter, length and type; entered at
  once with "aantal bundels"; searching a PO shows all its places.
- Placement proposal: top 3 places with reason (fits between beams and in
  the bay; same PO/material together; near the planned machine and at an
  easy height for orders that start soon; heavy low). Bay width and max
  load per beam still to be found out by the user.

RULES:         see Rules/floor-plan-machining.md

TECHNICAL:
- Layout: utils/stelling_indeling.py (same codes as logistiek/indeling.py)
- Drawing: utils/stelling_tekening.py; clicks: components/klikbare_tekening.py
- Storage: utils/stelling_opslag.py (table verspaning_bundels)
- Page: paginas/stellingen.py

FILES:
- paginas/stellingen.py, utils/stelling_indeling.py, utils/stelling_tekening.py,
  utils/stelling_opslag.py, components/klikbare_tekening.py, utils/menu.py

TESTED:
- tests/test_stellingen.py (location codes, search incl. diameter, bundle
  labels and checks, several bundles as circles, machine order, clickable
  drawing, escaping).
