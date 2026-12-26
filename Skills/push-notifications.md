NAME:          Push notifications (ntfy)
CATEGORY:      Administration and technical
APP VERSION:   Python / Streamlit
STATUS:        Live; tested on an iPhone. Replaces the emails (and the
               SMS via CM.com that was tried), which have been removed

GOAL:
The app's automatic messages (skipped steps and weekly maintenance)
arrive on the phone (also iPhone) as a push notification, for free,
via the app ntfy. Chosen instead of email and SMS (an iPhone does not
allow an app to send SMS from the user's own number).

USERS:
- Supervisors: subscribe in the ntfy app to the channel in
  NTFY_KANAAL_OVERGESLAGEN (new skipped steps)
- Maintenance group: subscribe to the channel in NTFY_KANAAL_ONDERHOUD
  (weekly maintenance orange once, red daily until Monteur ingezet)
- Checkers of finished product: subscribe to the channel in
  NTFY_KANAAL_GEREED (a bin placed on the parking place Gereed product,
  see Skills/floor-plan-machining.md, and reminders while it stays)
- Administrator and one colleague: subscribe to the channel in
  NTFY_KANAAL_ASSEMBLAGE (assembly orders ticked "klaar")
- Administrator: subscribe to the channel in NTFY_KANAAL_TIJDEN
  ("Bemet aanpassen", see Skills/time-check.md)

HOW IT WORKS:
1. Install the free app ntfy (App Store / Play Store), tap +, fill in
   the channel name (from the secrets) and keep server ntfy.sh.
2. One push notification is sent for new skipped steps (auto_import.py
   on the PC) and for weekly maintenance orange (once) and red (daily
   until Monteur ingezet; page and onderhoud_herinnering.py).
3. Contents:
   - skipped steps: title "N overgeslagen stappen", one line per step
     (order, work center, operator; at most 15, then "en nog N")
   - weekly maintenance: machine, what is wrong, future risk, who and
     which week; red is sent with
     priority urgent (also comes through louder), orange normal
3a. Gereed product reminder: gereed_herinnering.py on the PC (Windows
   Task Scheduler, Mon-Fri at 7:00, 9:00, 11:00, 13:00 and 15:00).
   At 7:00 one "Ochtendoverzicht gereed product" with all bins still on
   GEREED-1..8; at the other times one "Herinnering" with the bins that
   have stood there 2 hours or longer (place, order, article, how long;
   at most 15, then "en nog N"). Outside Mon-Fri 7:00-16:00 nothing is
   sent. Extra: a bin still on GEREED whose order is no longer open in
   Bemet (not in OI_INPRO any more = "eind gereedgemeld") gets its own
   high priority message "Let op: ... order al eind gereedgemeld in
   Bemet" on every run until the bin is taken to stock; it means the app
   was not used correctly. Skipped when the orders list cannot be read.
   It reads verspaning_dragers (not removed, place GEREED-*); no
   database change. The PC must be on.
3b. Assembly "klaar": assemblage_herinnering.py on the PC (Mon, Tue and
   Thu at 8:30 and 15:30). One message with all orders (GW and THG)
   ticked "Gereed" since the previous message: GW/THG, order, article,
   customer (at most 30, then "en nog N"). Ticks from Wednesday go with
   Thursday morning, from Friday and the weekend with Monday morning.
   Nothing new: no message. Reported orders are kept in
   C:\VSC\Data\assemblage_gemeld.json. No database change.
4. Tapping the notification opens the app (APP_URL, if set).
5. Without a channel in the secrets no notification is sent (no error).

6. Followed orders: each user has an own channel, stored in the database
   (see Skills/follow-orders.md).
7. Changed delivery dates of customers waiting for approval: to the
   salesperson, on the same own channel (see Skills/customer-orders.md).

INPUT:
- Secrets (.streamlit/secrets.toml on the PC and the Streamlit Cloud
  secrets, never in the code):
  - NTFY_KANAAL_ONDERHOUD: channel name (Streamlit Cloud and the PC)
  - NTFY_KANAAL_OVERGESLAGEN: channel name (on the PC, auto_import.py)
  - NTFY_KANAAL_TIJDEN: channel name (Streamlit Cloud, Bemet aanpassen)
  - NTFY_KANAAL_GEREED: channel name (Streamlit Cloud, gereed product,
    and on the PC for gereed_herinnering.py)
  - NTFY_KANAAL_ASSEMBLAGE: channel name (on the PC,
    assemblage_herinnering.py)
  - NTFY_SERVER: optional, default https://ntfy.sh
  - NTFY_TOKEN: optional, only for a protected (own or paid) server
  - APP_URL: optional, link when tapping the notification

OUTPUT:
- One push notification per message on the channel

TECHNICAL:
- tools/ntfy_kanaal/kanaalnaam.py: prints a new, hard to guess channel
  name (gereed, tijden) and where to fill it in; sends and saves nothing.
- utils/ntfy.py: settings, sending with a JSON POST to the server
  (standard library, no extra package). Texts longer than 3500
  characters are shortened.
- NTFY_UIT=1 (environment variable) switches all notifications off.
  The tests (tests/conftest.py) and the speed test set it: before
  this, the page test of weekly maintenance read the real secrets and
  sent example notifications (P60, Sprint 50, week 2026-W49) to the
  real channel on every test run.
- Texts: utils/overgeslagen_melding.py (melding_tekst) and
  utils/onderhoud.py (melding_tekst)
- Sending: auto_import.py and utils/onderhoud_melding.py

- tools/taakplanner/controleer_taken.ps1 (on the PC): checks that the
  gereed, vertand, maintenance and assembly reminders are in the Task Scheduler; with -Aanmaken
  it creates the missing ones.

FILES:
- utils/assemblage_melding.py, assemblage_herinnering.py,
  tests/test_assemblage_melding.py
- utils/ntfy.py, utils/gereed_melding.py, utils/vertand_melding.py
  (bin on parking place Vertanden: see Skills/pull-vertanden.md)
- utils/overgeslagen_melding.py, utils/onderhoud.py,
  utils/onderhoud_melding.py
- auto_import.py, onderhoud_herinnering.py, gereed_herinnering.py,
  paginas/onderhoud.py
- tests/test_ntfy.py

TESTED:
- Automatic tests (tests/test_ntfy.py) with a fake ntfy: settings,
  texts, the request sent, an error from the server, only push
  notification for weekly maintenance (and not twice on one day),
  gereed product reminder (morning overview, 2 hours, working hours)
- auto_import.py tried with example data: failed sending is tried
  again, a sent notification is not repeated the next run

TO VERIFY:
- Assembly "klaar": channel in the secrets, task on the PC, first
  message arrives
- Real notifications arrive on an iPhone with the ntfy app (done)
- Gereed product reminder: Task Scheduler task on the PC set up and
  the first reminders arrive
