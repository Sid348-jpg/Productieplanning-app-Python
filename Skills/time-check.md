NAME:          Time check (setup time and cycle time)
CATEGORY:      Performance
APP VERSION:   Python / Streamlit (only in the Python version)
STATUS:        Done and working (tested by the user in the test app)

GOAL:
Check per article number (an article comes back several times a year)
how the actual setup time and cycle time (filled in when reporting
complete) compare to the planned times from Bemet, and signal when the
time in Bemet must be changed. The setter (insteller) and operator are
shown per registration. Each work center of an article is a separate
operation with its own count, signal and advice.

USERS:
- Administrator only (page and Dashboard counter hidden for others)

HOW IT WORKS:
1. The administrator opens the page "Tijdsanalyse" (menu heading
   Verspaning, only visible for the administrator). Light grey
   background of the new style (see Skills/layout-mobile-and-hosting.md).
2. "Laatste 3 orders" (at the very top, no filters): the last 3
   registrations as cards in the style of the machine cards of
   Wekelijks onderhoud: machine drawing on the left (signal lamp),
   text on the right, border and button in the color of the biggest
   difference (grey = no planned time): article, date, machine,
   setter, setup and cycle time actual / planned, label "Bemet
   aanpassen". "Bekijk historie" opens a window with that article.
3. "Aanpassen in Bemet - N artikelen" (only when there is something, no
   filters): one red card that folds open. Inside, one line per operation
   (article + work center)
   with per time the planned time -> advised time and the deviation of
   the last time, and a button "Openen". "Openen" opens the window with
   the article: advice, button "Aangepast in Bemet", the 3 newest
   registrations; older ones folded away under "Oudere registraties (N)".
   After the button the window closes, the line disappears and a green
   confirmation shows at the top.
   The app cannot change Bemet itself (it only imports); the
   administrator changes it in Bemet and then presses the button.
4. "Alle artikelnummers": first one white card with the search on
   article number and, folded away under "Filters", period (Laatste
   maand, Laatste 3 maanden, Laatste 12 maanden, Alles), machine
   group, machine, setter and operator.
5. Below it one card per operation (same style), last made at the top:
   work center, last date, how often made, average difference of setup and cycle
   time, label "Bemet aanpassen". Color = biggest average difference.
   "Openen" opens the window with the article. Only the first 3 cards
   are shown; the rest is under the fold-out line "Meer artikelen (N)".
   When searching or a filter differs from the default, all results
   show directly. 30 cards at a time, "Toon meer" for the next 30.
   In the window registrations show as a table on a wide screen and
   as small blocks on a phone (max 640 px wide).
6. Push notification: when a saved registration (scrap window) gives
   an article a signal, a push notification "Bemet aanpassen:
   <article>" with the advice goes to the channel NTFY_KANAAL_TIJDEN
   (see Skills/push-notifications.md).
7. Dashboard: the administrator sees under the cards a red button
   "N artikelen: tijden in Bemet aanpassen" that opens this page.

8. Washing (WAS001/WAS002): the operator only fills in the number of
   washed products; the app calculates the cycle time (processing time
   / number of products), stores it with the registration and compares
   it with the cycle time from Bemet like any other article (signal,
   advice, push notification). Washing has no setup time.

INPUT:
- Scrap registrations (afkeur_registraties): insteltijd_min,
  cyclustijd_sec, insteller, operator, artikelnummer, machine, and the planned
  times stored at saving (geplande_insteltijd_min,
  geplande_cyclustijd_sec)
- Weekly load (WB_WEEKBEZ): Insteltijd and Cyclustijd, both in minutes,
  as fallback for older registrations

- Bemet changes (bemet_aanpassingen): when "Aangepast in Bemet" was
  pressed, per article number, work center and soort (instel / cyclus)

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
  Without the table (or its column bewerkingsplaats) the page works,
  but "Aangepast in Bemet" fails.
- Planned times are stored when saving in the scrap window
  (components/afkeur_popup.py), because the order often disappears from
  the weekly load after a new import
- Supabase (to add once): sql/2026-12-afkeur-insteller-en-tijden.sql
  (columns geplande_insteltijd_min, geplande_cyclustijd_sec and
  insteller). Without the planned-time columns saving still works
  (without planned times); without insteller saving fails.

FILES:
- paginas/tijden.py            (page)
- utils/tijden.py              (calculation, also washing cycle time:
                                is_wassen, bewerkingstijd_sec,
                                cyclustijd_wassen)
- utils/tijden_opslag.py       (loading, saving, push notification)
- components/afkeur_popup.py   (stores the planned times, push; short
                                window for washing: wassen_popup)
- paginas/stellingen.py        (Dashboard counter)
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
