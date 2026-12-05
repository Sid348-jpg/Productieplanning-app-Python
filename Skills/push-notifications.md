NAME:          Push notifications (ntfy)
CATEGORY:      Administration and technical
APP VERSION:   Python / Streamlit
STATUS:        New (branch claude/great-shannon-gtxbno), to be tried out next
               to the emails; later the emails may be switched off

GOAL:
The messages the app now sends by email also arrive on the phone (also
iPhone) as a push notification, for free, via the app ntfy. Chosen
instead of sending SMS from the user's own number, which an iPhone does
not allow. For now the notification is sent next to the email.

USERS:
- Supervisors: subscribe in the ntfy app to the channel in
  NTFY_KANAAL_OVERGESLAGEN (new skipped steps)
- Maintenance group: subscribe to the channel in NTFY_KANAAL_ONDERHOUD
  (weekly maintenance orange once, red daily until Monteur ingezet)

HOW IT WORKS:
1. Install the free app ntfy (App Store / Play Store), tap +, fill in
   the channel name (from the secrets) and keep server ntfy.sh.
2. Wherever an email is sent for skipped steps or weekly maintenance,
   one push notification is sent to the channel as well, at the same
   moment and with the same "only once" bookkeeping.
3. Contents:
   - skipped steps: title "N overgeslagen stappen", one line per step
     (order, work center, operator; at most 15, then "en nog N")
   - weekly maintenance: title and text as the email; red is sent with
     priority urgent (also comes through louder), orange normal
4. Tapping the notification opens the app (APP_URL, if set).
5. Email, SMS and push notification work independently: any one of
   them alone is enough.

INPUT:
- Secrets (.streamlit/secrets.toml on the PC and the Streamlit Cloud
  secrets, never in the code):
  - NTFY_KANAAL_ONDERHOUD: channel name (Streamlit Cloud and the PC)
  - NTFY_KANAAL_OVERGESLAGEN: channel name (on the PC, auto_import.py)
  - NTFY_SERVER: optional, default https://ntfy.sh
  - NTFY_TOKEN: optional, only for a protected (own or paid) server
  - APP_URL: optional, link when tapping the notification

OUTPUT:
- One push notification per message on the channel

TECHNICAL:
- utils/ntfy.py: settings, sending with a JSON POST to the server
  (standard library, no extra package). Texts longer than 3500
  characters are shortened.
- Texts: utils/mail.py (melding_tekst) and utils/onderhoud.py
  (melding_tekst)
- Sending: auto_import.py and utils/onderhoud_mail.py (one list of
  channels: mail, sms, pushmelding)

FILES:
- utils/ntfy.py
- utils/mail.py, utils/onderhoud.py, utils/onderhoud_mail.py
- auto_import.py, onderhoud_herinnering.py, paginas/onderhoud.py
- tests/test_ntfy.py

TESTED:
- Automatic tests (tests/test_ntfy.py) with a fake ntfy: settings,
  texts, the request sent, an error from the server, only push
  notification for weekly maintenance (and not twice on one day)
- auto_import.py tried with example data: push works while SMS fails,
  the steps are kept as reported, no repeat the next run

TO VERIFY:
- A real notification arrives on an iPhone with the ntfy app
