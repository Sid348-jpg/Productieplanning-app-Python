NAME:          Floor plan machining (Plattegrond verspaning)
CATEGORY:      Planning and production
APP VERSION:   Python / Streamlit (also in the logistiek-app)
STATUS:        First version (material racks still assumed)

GOAL:
Map the raw-material racks of the machining hall, so everyone knows where
material lies, and (next step) place material efficiently together with the
production planning.

USERS:
- Administrator: places, changes and removes material on a location
- Colleagues (page assigned in the Gebruikers tab): look where material lies

HOW IT WORKS:
1. Page "Plattegrond verspaning" (menu heading Verspaning).
2. Top view in the style of the assembly floor plan of the logistiek-app:
   machine groups left to right as in the hall, in the colours of the user's
   drawing, with the work center (bewerkingsplaats) under each machine:
   Habrama / Kasto (pink), Eisele / Emag (purple), Frezen HEC500D 2, H50-3,
   H50-2, H50-1 (orange), Star SR38-1 (green; SR38-2 shown dashed, not drawn
   yet), Sprint 65-3, 65-2, 65-1, Sprint 50 (blue), Vertanden P90, P60, P200
   (yellow), and the material rack (red).
3. Tap a rack (or choose it below) to see its front view; tap a location to
   see what lies there. The administrator can choose an article (LM_MAT),
   a quantity and save, or remove it.
4. Search on article number, description or location code (e.g. VSA-02):
   matching racks and locations get a red border.

INPUT:
- Stock list (LM_MAT import, gegevens row "voorraad") for articles
- Table logistiek_bakken (shared with the logistiek-app)

OUTPUT:
- Locations with material (location, article, quantity, who, when)

RULES:         see Rules/floor-plan-machining.md

TECHNICAL:
- Layout: utils/stelling_indeling.py (same codes as logistiek/indeling.py)
- Drawing: utils/stelling_tekening.py; clicks: components/klikbare_tekening.py
- Storage: utils/stelling_opslag.py (table logistiek_bakken)
- Page: paginas/stellingen.py

FILES:
- paginas/stellingen.py, utils/stelling_indeling.py, utils/stelling_tekening.py,
  utils/stelling_opslag.py, components/klikbare_tekening.py, utils/menu.py

TESTED:
- tests/test_stellingen.py (location codes, search, machine order, clickable
  drawing, escaping); page loads with example data.
