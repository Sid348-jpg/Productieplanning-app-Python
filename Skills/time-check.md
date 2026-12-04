NAME:          Time check (setup time and cycle time)
CATEGORY:      Performance
APP VERSION:   Python / Streamlit (only in the Python version)
STATUS:        Done and working (tested by the user in the test app)

GOAL:
Check per setter (insteller) and article number how the actual setup time and
cycle time (filled in when reporting complete) compare to the planned
times from Bemet, so differences between setters and articles become
visible. The operator (who filled in the scrap) is shown for
information only.

USERS:
- Administrator only (page hidden for others)

HOW IT WORKS:
1. The administrator opens the page "Tijdsanalyse" (menu heading Beheer).
2. Filters: period (Laatste maand, Laatste 3 maanden, Laatste 12
   maanden, Alles), machine group, machine, setter, operator and a
   search on article number.
3. Table "Per insteller en artikelnummer": the operator(s) who filled
   in the scrap (grey, for information), number of registrations,
   average actual and planned setup time (minutes) and cycle time
   (seconds per piece), and the difference in % with a color.
4. "Alle registraties" (all registrations): one row per registration
   with date, order, machine, setter, operator, article and the same
   times.

INPUT:
- Scrap registrations (afkeur_registraties): insteltijd_min,
  cyclustijd_sec, insteller, operator, artikelnummer, machine, and the planned
  times stored at saving (geplande_insteltijd_min,
  geplande_cyclustijd_sec)
- Weekly load (WB_WEEKBEZ): Insteltijd and Cyclustijd, both in minutes,
  as fallback for older registrations

OUTPUT:
- Overview on screen (nothing is written)

RULES:         see Rules/time-check.md

TECHNICAL:
- Calculation without database: utils/tijden.py (geplande_tijden,
  tijden_regels, overzicht, verschil_procent, kleur_verschil)
- Planned times are stored when saving in the scrap window
  (components/afkeur_popup.py), because the order often disappears from
  the weekly load after a new import
- Supabase (to add once): sql/2026-12-afkeur-insteller-en-tijden.sql
  (columns geplande_insteltijd_min, geplande_cyclustijd_sec and
  insteller). Without the planned-time columns saving still works
  (without planned times); without insteller saving fails.

FILES:
- paginas/tijden.py            (page)
- utils/tijden.py              (calculation)
- components/afkeur_popup.py   (stores the planned times)
- app.py                       (menu, administrator only)

TESTED:
- tests/test_tijden.py (calculation, units, colors, fallback)
- Page in the browser with example data
- With the real database in the test app (user)

TO VERIFY:
- Whether the color limits (5% / 20%) are right
