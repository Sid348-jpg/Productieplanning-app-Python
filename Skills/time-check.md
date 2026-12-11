NAME:          Time check (setup time and cycle time)
CATEGORY:      Performance
APP VERSION:   Python / Streamlit (only in the Python version)
STATUS:        Done and working (tested by the user in the test app)

GOAL:
Check per article number (an article comes back several times a year)
how the actual setup time and cycle time (filled in when reporting
complete) compare to the planned times from Bemet, and signal when the
time in Bemet must be changed. The setter (insteller) and operator are
shown per registration.

USERS:
- Administrator only (page and Dashboard counter hidden for others)

HOW IT WORKS:
1. The administrator opens the page "Tijdsanalyse" (menu heading
   Verspaning, only visible for the administrator).
2. "Bemet aanpassen (N)" (open at the top, only when there is
   something): per article and per time (setup / cycle) the planned
   time, the deviation of the last time and the advised new time,
   with the button "Aangepast in Bemet". The app cannot change Bemet
   itself (it only imports); the administrator changes it in Bemet and
   then presses the button.
3. Filters: period (Laatste maand, Laatste 3 maanden, Laatste 12
   maanden, Alles), machine group, machine, setter, operator and a
   search on article number.
4. "Net gemaakt (laatste 7 dagen)": cards in the style of the machine
   cards of Wekelijks onderhoud: machine drawing with signal lamp,
   border and button in the color of the biggest difference of the
   last time (grey = no planned time), article, date, machine, setter,
   setup and cycle time actual / planned, label "Bemet aanpassen".
   "Bekijk historie" opens a window with all registrations of that
   article, new to old.
5. "Alle artikelnummers": one expander per article, last made at the
   top (at most 100; search or a shorter period for the rest). The
   label shows the last date, how often made and the average
   difference; inside: the Bemet advice (if any) and the registrations
   new to old.
6. Push notification: when a saved registration (scrap window) gives
   an article a signal, a push notification "Bemet aanpassen:
   <article>" with the advice goes to the channel NTFY_KANAAL_TIJDEN
   (see Skills/push-notifications.md).
7. Dashboard: the administrator sees under the cards a red button
   "N artikelen: tijden in Bemet aanpassen" that opens this page.

INPUT:
- Scrap registrations (afkeur_registraties): insteltijd_min,
  cyclustijd_sec, insteller, operator, artikelnummer, machine, and the planned
  times stored at saving (geplande_insteltijd_min,
  geplande_cyclustijd_sec)
- Weekly load (WB_WEEKBEZ): Insteltijd and Cyclustijd, both in minutes,
  as fallback for older registrations

- Bemet changes (bemet_aanpassingen): when "Aangepast in Bemet" was
  pressed, per article number and soort (instel / cyclus)

OUTPUT:
- Overview on screen
- Table bemet_aanpassingen (button "Aangepast in Bemet")
- Push notification on channel NTFY_KANAAL_TIJDEN

RULES:         see Rules/time-check.md

TECHNICAL:
- Calculation without database: utils/tijden.py (geplande_tijden,
  tijden_regels, verschil_procent, kleur_verschil, per_artikel,
  bemet_signaal, signalen_per_artikel, melding_tekst)
- Loading (cached, ONTHOUDEN + data_versie), saving and the push
  notification: utils/tijden_opslag.py. Registrations are fetched in
  parts of 1000 (Supabase limit), only rows with a filled-in time.
- Supabase (to add once): sql/2026-12-bemet-aanpassingen.sql (table
  bemet_aanpassingen, only the administrator may read and add).
  Without the table the page works, but "Aangepast in Bemet" fails.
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
- utils/tijden_opslag.py       (loading, saving, push notification)
- components/afkeur_popup.py   (stores the planned times, push)
- paginas/startscherm.py       (Dashboard counter)
- utils/menu.py                (menu Verspaning, administrator only)
- sql/2026-12-bemet-aanpassingen.sql

TESTED:
- tests/test_tijden.py (calculation, units, colors, fallback, signal,
  advice, per article)
- tests/test_tijden_pagina.py (page, button, Dashboard counter, push)
- Page in the browser with example data (also phone width)
- With the real database in the test app (user)

TO VERIFY:
- Whether the color limits (5% / 20%) are right
- Signal per time separately: two deviations of more than 10% in a row
  also count when one is faster and the other slower
- The push notification ignores "Aangepast in Bemet" for colleagues
  (they cannot read that table); only a new registration that itself
  deviates gives a notification
