NAME:          Skipped steps (Overgeslagen stappen)
CATEGORY:      Performance
APP VERSION:   Python / Streamlit (only in the Python version)
STATUS:        Built on branch claude/quirky-pasteur-m9tcla; not yet live

GOAL:
Make sure operators start and stop every step in machine group E
(Overige, e.g. Wassen, Brootsen, Afpersen) in the app. If such a step is
skipped, the PCE and waiting times are wrong. The app warns the operator,
shows the skipped steps to everyone and mails the supervisors.

USERS:
- Operator: gets a warning when starting an operation while an earlier
  group E step of the same order was not started; must give a reason
- Everyone: sees the list (PCE page, tab "Overgeslagen stappen") and the
  Dashboard tile "Overgeslagen stappen"
- Supervisors: get an automatic email with new skipped steps, and a
  short SMS (SMS_ONTVANGERS_OVERGESLAGEN) and a push notification
  (ntfy channel NTFY_KANAAL_OVERGESLAGEN)
- Administrator: also sees them in Gegevensbeheer, tab Controle

HOW IT WORKS:
1. Route of an order = all operations with the same production order
   number, in order of the theoretical start date (Theoretische
   StartDatum) from the Bemet weekly load. Because a finished operation
   disappears from the weekly load, the app keeps the routes separately
   (gegevens "routes"), updated at every weekly load import (Gegevensbeheer
   and auto_import.py). The current weekly load is always added too.
2. Starting (window "Order starten/stoppen"): if a group E step comes
   earlier in the route and has no start in the app, a red warning shows
   which step. The operator must start/stop that step first, or fill in a
   reason; only then "Start order" works. The reason is saved with the
   start (column overgeslagen_reden, e.g. "BR001: forgotten").
3. Check: a group E step counts as skipped when it has no start in the
   app, while:
   - a later operation of the order was started or reported complete in
     the app, or
   - the order was reported "Productie gereed" in Bemet (DO_ORDER).
4. The skipped steps show:
   - on the PCE page, tab "Overgeslagen stappen" (period 7/30/90 days or
     all, filter per operator, newest on top);
   - on the Dashboard, tile "Overgeslagen stappen" (last 30 days, and how
     many in the last 7 days); clicking opens the PCE page;
   - in the check list (Gegevensbeheer, tab Controle) as "Stap
     overgeslagen" (red);
   - in the Productieplanning: a red pill with the skipped step in the
     narrow column ⚠ after Status, on every operation of that order.
5. Email: auto_import.py (runs automatically on the PC) checks after
   every run for new skipped steps and sends one email with all new ones
   to the supervisors. Steps already mailed are kept in
   C:\VSC\Data\overgeslagen_gemeld.json and are not mailed again. The
   first time only the last 7 days are mailed.
   Next to the email one short SMS is sent (number of new skipped steps
   and the first order) via CM.com, see Skills/sms.md, and one push
   notification with all new steps via ntfy, see
   Skills/push-notifications.md. A step counts as reported when the
   email, the SMS or the push notification arrived.

INPUT:
- Weekly load (WB_WEEKBEZ): production number, work center, theoretical
  start date
- Starts (table order_starts), completion reports (afkeur_registraties)
- Productie gereed per order (table orderhistorie, DO_ORDER)
- Mail settings in .streamlit/secrets.toml (on the PC), the same mail
  account as the other app emails: SMTP_GEBRUIKER (noreply address, also
  the sender), SMTP_WACHTWOORD, optional SMTP_SERVER (default
  smtp.office365.com) and SMTP_POORT (default 587); recipients in
  LEIDINGGEVENDE_EMAILS (list)
- SMS settings in the same file: CM_PRODUCTTOKEN,
  SMS_ONTVANGERS_OVERGESLAGEN (list of phone numbers), SMS_AFZENDER
  (optional)
- Push notification settings in the same file: NTFY_KANAAL_OVERGESLAGEN
  (NTFY_SERVER and NTFY_TOKEN optional)

OUTPUT:
- Warning + required reason when starting
- List of skipped steps, Dashboard tile, check list entry
- Email, SMS and push notification to the supervisors

RULES:         see Rules/skipped-steps.md

TECHNICAL:
- Rules and routes: utils/overgeslagen.py
- Check list: utils/controle.py (type "overgeslagen")
- Email: utils/mail.py, called from auto_import.py
- SMS: utils/sms.py (sending), text in utils/mail.py (sms_tekst)
- Push notification: utils/ntfy.py (sending), text in utils/mail.py
  (melding_tekst)
- SQL: sql/2026-12-overgeslagen-stappen.sql (column overgeslagen_reden
  in order_starts; must be run before going live)

FILES:
- utils/overgeslagen.py          (routes, skipped-step rules)
- utils/mail.py                  (email text and sending, SMS text)
- utils/sms.py                   (SMS via CM.com)
- utils/ntfy.py                  (push notification via ntfy)
- components/overgeslagen_lijst.py (tab on the PCE page, tile figures)
- components/order_actie.py      (warning and reason when starting)
- paginas/pce.py, paginas/dashboard.py, paginas/beheer.py
- paginas/planning.py            (red pill in the planning)
- auto_import.py                 (routes update, email)

TESTED:
- Automatic tests (tests/test_overgeslagen.py): routes kept when an
  operation leaves the weekly load, order by start date, warning and
  required reason in the start window, skipped by later start / by
  Bemet Productie gereed, no double finding with "Gereed, zonder start",
  only new findings mailed, mail text, tab on the PCE page
- Screenshots with example data (tab and start window)

TO VERIFY:
- Sending from the noreply address (Office 365 must allow SMTP AUTH for
  that mailbox).
- Routes against real orders (are the start dates in the right order?).
