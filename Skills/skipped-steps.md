NAME:          Skipped steps (Overgeslagen stappen)
CATEGORY:      Performance
APP VERSION:   Python / Streamlit (only in the Python version)
STATUS:        Built on branch claude/quirky-pasteur-m9tcla; not yet live

GOAL:
Make sure operators start and stop every step in machine groups G, H and I (Wassen, Afpersen, Brootsen)
(Overige, e.g. Wassen, Brootsen, Afpersen) and on the Donau (BN001/BN002,
group E) in the app. If such a step is
skipped, the PCE and waiting times are wrong. The app warns the operator,
shows the skipped steps to everyone and sends the supervisors a push
notification.

USERS:
- Operator: gets a warning when starting an operation while an earlier
  group G/H/I step of the same order was not started; must give a reason
- Everyone: sees the list (PCE page, tab "Overgeslagen stappen") and the
  Dashboard tile "Overgeslagen stappen"
- Supervisors: get an automatic push notification with new skipped
  steps (ntfy channel NTFY_KANAAL_OVERGESLAGEN)
- Administrator: also sees them in Gegevensbeheer, tab Controle

HOW IT WORKS:
1. Route of an order = all operations with the same production order
   number, in order of the theoretical start date (Theoretische
   StartDatum) from the Bemet weekly load. Because a finished operation
   disappears from the weekly load, the app keeps the routes separately
   (gegevens "routes"), updated at every weekly load import (Gegevensbeheer
   and auto_import.py). The current weekly load is always added too.
2. Starting (window "Order starten/stoppen"): if a group G/H/I step comes
   earlier in the route and has no start in the app, a red warning shows
   which step. The operator must start/stop that step first, or fill in a
   reason; only then "Start order" works. The reason is saved with the
   start (column overgeslagen_reden, e.g. "BR001: forgotten").
3. Check: a group G/H/I step counts as skipped when it has no start in the
   app, while:
   - a later operation of the order was started or reported complete in
     the app, or
   - the order was reported "Productie gereed" in Bemet (DO_ORDER).
4. The skipped steps show:
   - on the PCE page, tab "Overgeslagen stappen" (period 7/30/90 days or
     all, filter per operator, newest on top), one tile per step (new style, see Skills/layout-mobile-and-hosting.md)
     with a red ⚠ pill;
   - on the Dashboard, tile "Overgeslagen stappen" (last 30 days, and how
     many in the last 7 days); clicking opens the PCE page;
   - in the check list (Gegevensbeheer, tab Controle) as "Stap
     overgeslagen" (red);
   - in the Productieplanning: a red pill with the skipped step in the
     narrow column ⚠ after Status, on every operation of that order.
5. Push notification: auto_import.py (runs automatically on the PC)
   checks after every run for new skipped steps and sends one push
   notification (ntfy) with all new ones to the supervisors: one line
   per step (order, work center, operator; at most 15, then "en nog N").
   Steps already reported are kept in
   C:\VSC\Data\overgeslagen_gemeld.json and are not reported again.
   The first time only the last 7 days are reported. If sending fails,
   nothing is kept and the steps are tried again at the next run.

INPUT:
- Weekly load (WB_WEEKBEZ): production number, work center, theoretical
  start date
- Starts (table order_starts), completion reports (afkeur_registraties)
- Productie gereed per order (table orderhistorie, DO_ORDER)
- Setting in .streamlit/secrets.toml (on the PC):
  NTFY_KANAAL_OVERGESLAGEN (NTFY_SERVER and NTFY_TOKEN optional), see
  Skills/push-notifications.md

OUTPUT:
- Warning + required reason when starting
- List of skipped steps, Dashboard tile, check list entry
- Push notification to the supervisors

RULES:         see Rules/skipped-steps.md

TECHNICAL:
- Rules and routes: utils/overgeslagen.py
- Check list: utils/controle.py (type "overgeslagen")
- Push notification: utils/ntfy.py (sending), new steps and text in
  utils/overgeslagen_melding.py, called from auto_import.py
- SQL: sql/2026-12-overgeslagen-stappen.sql (column overgeslagen_reden
  in order_starts; must be run before going live)

FILES:
- utils/overgeslagen.py          (routes, skipped-step rules)
- utils/overgeslagen_melding.py  (which steps are new, notification text)
- utils/ntfy.py                  (push notification via ntfy)
- components/overgeslagen_lijst.py (tab on the PCE page, tile figures)
- components/order_actie.py      (warning and reason when starting)
- paginas/pce.py, paginas/dashboard.py, paginas/beheer.py
- paginas/planning.py            (red pill in the planning)
- auto_import.py                 (routes update, push notification)

TESTED:
- Automatic tests (tests/test_overgeslagen.py): routes kept when an
  operation leaves the weekly load, order by start date, warning and
  required reason in the start window, skipped by later start / by
  Bemet Productie gereed, no double finding with "Gereed, zonder start",
  only new findings reported, notification text, tab on the PCE page
- Screenshots with example data (tab and start window)

TO VERIFY:
- Routes against real orders (are the start dates in the right order?).
