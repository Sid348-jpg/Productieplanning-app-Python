NAME:          Weekly maintenance
CATEGORY:      Production
APP VERSION:   Python / Streamlit
STATUS:        New (branch wekelijks-onderhoud), to be tested with the real database

GOAL:
Every machine gets a weekly preventive maintenance check with a
checklist. Each machine has a responsible person (one person can have
several machines). After the check the machine gets a colour: green
(all in order), orange (something must be fixed, machine can keep
running) or red (machine is down, a technician is needed). Orange and
red send an email, a short text message (SMS) and a push notification
(ntfy) to the maintenance group.

USERS:
- Everyone who is logged in: fills in the checklist, sets the
  responsible person, reports "Monteur ingezet" (technician assigned)
- Maintenance group (ONDERHOUD_MAIL_ONTVANGERS): receives the emails
- SMS recipients (SMS_ONTVANGERS_ONDERHOUD): receive the text messages
- Subscribers of the ntfy channel NTFY_KANAAL_ONDERHOUD: receive the
  push notifications

HOW IT WORKS:
1. Menu heading Onderhoud, page "Wekelijks onderhoud" (next to
   "Storingen & onderhoud").
2. At the top: tiles with how many machines are done this week and how
   many are green, orange and red.
3. Below: one card per machine, per machine group, with a drawing of
   the machine type and a signal lamp, border and button in the colour
   of the latest check (grey = never checked), the responsible person
   and "Gedaan deze week" / "Nog doen deze week".
4. The button "Afvinklijst" on a card opens the checklist (window):
   - checkpoints for that machine type (turning, Swiss-type turning,
     milling, gear cutting, sawing) plus the general points, including
     tidying the drawer cabinet (ladekast) and checking hand tools
   - coolant: the concentration in % must be filled in
   - hydraulics: a photo of the level is required
   - own remark, "what can cause problems in the future" and extra
     photos
   - status green / orange / red; with orange or red a description of
     the problem is required
   - filled in by (defaults to the responsible person)
5. Save:
   - green, orange or red is stored for this machine and week
   - orange: one email to the maintenance group
   - red: a breakdown report (Ongeplande stilstand, cause
     Machinestoring) is created on "Storingen & onderhoud", running
     orders on that machine are stopped, and an email is sent
6. Section "Aandacht nodig": all machines that are orange or red, with
   the description, future risk and photos. For red: name + button
   "Monteur ingezet". This stops the daily email and sets the
   breakdown report to "In behandeling".
7. At the top of the page are buttons that each open a window (a
   window only refreshes itself on input, so the page does not jump and
   nothing collapses):
   - "Verantwoordelijken": a table to fill in the responsible person
     per machine, then "Opslaan";
   - "Ingevulde controles": all checks filled in so far;
   - "Controle verwijderen" (only the administrator), see below.

INPUT:
- Checklists filled in by operators, photos
- Machines and checkpoints: data/onderhoud.py
- Breakdown reports (status), to see whether red is resolved

OUTPUT:
- Table onderhoud_controles (one row per check)
- Table onderhoud_verantwoordelijken (machine -> responsible person)
- Photos in Supabase storage "onderhoudsfotos"
- On red: a row in storingen (via database function
  onderhoud_rood_melden) and stopped runs in order_starts
- Emails via the company mailbox (SMTP)
- Text messages (SMS) via CM.com, next to the email
- Push notifications via ntfy, next to the email

DELETING A CHECK (administrator only):
- Button "Controle verwijderen" at the top of the page, only visible
  for the administrator (Siddiq). In the window choose the check, tick
  "Ja, verwijder ..." and click "Verwijderen".
- Deletes the check and its photos, and for red also the breakdown
  report that was created automatically, with its photos.
- Orders that were stopped by that breakdown stay Gestopt; the app
  names them so they can be started again in the planning.
- Code: utils/onderhoud_verwijderen.py; tests:
  tests/test_onderhoud_verwijderen.py

TECHNICAL:
- Drawings: components/machine_tekening.py (SVG per machine type,
  shown as a data-URI image because st.html drops inline SVG)
- Page: paginas/onderhoud.py; checklist window: st.dialog kept open
  with components/venster.py
- Rules without database: utils/onderhoud.py (week code, check of the
  input, colour, who gets an email when)
- Email: utils/onderhoud_mail.py (SMTP with STARTTLS). Before sending,
  laatste_mail_op is set with a conditional update, so a machine never
  gets two emails on one day (also when the app and the script run at
  the same time). If sending fails, the date is reset.
- SMS: utils/sms.py (CM.com JSON API, see Skills/sms.md). Sent right
  after the email, with the same once-per-day date. The date is only
  reset when neither the email nor the SMS arrived; if one of the two
  failed, the other is not sent again and the error is shown/logged.
  Email and SMS work independently: either one alone is enough.
- Push notification: utils/ntfy.py (see Skills/push-notifications.md),
  same rules as the SMS. Red has priority urgent, orange normal.
- Daily email for red: onderhoud_herinnering.py, run every morning by
  the Windows Task Scheduler (like auto_import.py). The page also tries
  once per day per session when it is opened.
- Stopping running orders: utils/orders_stoppen.py (shared with
  Storingen & onderhoud)
- Secrets: SMTP_SERVER, SMTP_POORT (587), SMTP_GEBRUIKER,
  SMTP_WACHTWOORD, ONDERHOUD_MAIL_ONTVANGERS (list), APP_URL (optional);
  for SMS: CM_PRODUCTTOKEN, SMS_ONTVANGERS_ONDERHOUD (list of phone
  numbers), SMS_AFZENDER (optional); for push notifications:
  NTFY_KANAAL_ONDERHOUD, NTFY_SERVER and NTFY_TOKEN (both optional)
- SQL: sql/2026-12-wekelijks-onderhoud.sql (tables, Row Level Security,
  storage bucket, functions onderhoud_rood_melden and
  onderhoud_monteur_ingezet; these run as security definer because
  only the breakdown reporters may write to storingen themselves)

FILES:
- paginas/onderhoud.py
- components/machine_tekening.py
- data/onderhoud.py
- utils/onderhoud.py
- utils/onderhoud_mail.py
- utils/sms.py
- utils/ntfy.py
- utils/orders_stoppen.py
- utils/onderhoud_verwijderen.py  (deleting a check)
- onderhoud_herinnering.py
- sql/2026-12-wekelijks-onderhoud.sql
- tests/test_onderhoud.py
- tests/test_onderhoud_verwijderen.py
- tests/test_sms.py
- tests/test_ntfy.py

TO VERIFY:
- Saving with photos on a phone/tablet with the real database
- Red creates the breakdown report and stops running orders
- Emails arrive (orange once, red daily until Monteur ingezet)
- Text messages arrive the same way (after the CM.com account is set up)
- Task Scheduler runs onderhoud_herinnering.py every morning
- Deleting a check with the real database (also the breakdown report
  and the photos in both storage buckets)
