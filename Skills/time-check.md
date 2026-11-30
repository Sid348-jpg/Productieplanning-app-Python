NAME:          Time check (setup time and cycle time)
CATEGORY:      Performance
APP VERSION:   Python / Streamlit (only in the Python version)
STATUS:        New; tested with example data, not yet with the real database

GOAL:
Check per operator and article number how the actual setup time and
cycle time (filled in when reporting complete) compare to the planned
times from Bemet, so differences between operators and articles become
visible.

USERS:
- Administrator only (page hidden for others)

HOW IT WORKS:
1. The administrator opens the page "Tijden" (⏲️).
2. Filters: period (Laatste maand, Laatste 3 maanden, Laatste 12
   maanden, Alles), machine group, machine, operator and a search on
   article number.
3. Table "Per operator en artikelnummer": number of registrations,
   average actual and planned setup time (minutes) and cycle time
   (seconds per piece), and the difference in % with a color.
4. "Alle registraties" (all registrations): one row per registration
   with date, order, machine, operator, article and the same times.

INPUT:
- Scrap registrations (afkeur_registraties): insteltijd_min,
  cyclustijd_sec, operator, artikelnummer, machine, and the planned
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
- Supabase (to add once):
  alter table afkeur_registraties
    add column geplande_insteltijd_min numeric,
    add column geplande_cyclustijd_sec numeric;
  Without these columns saving still works (without planned times).

FILES:
- paginas/tijden.py            (page)
- utils/tijden.py              (calculation)
- components/afkeur_popup.py   (stores the planned times)
- app.py                       (menu, administrator only)

TESTED:
- tests/test_tijden.py (calculation, units, colors, fallback)
- Page in the browser with example data

TO VERIFY:
- With the real database and real Bemet times (units)
- Whether the color limits (5% / 20%) are right
