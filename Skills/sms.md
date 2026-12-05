NAME:          Text messages (SMS)
CATEGORY:      Administration and technical
APP VERSION:   Python / Streamlit
STATUS:        New (branch claude/great-shannon-gtxbno), to be tried out next
               to the emails; later the emails may be switched off

GOAL:
The messages the app now sends by email also arrive on a phone as a
short text message (SMS), via the Dutch SMS service CM.com. For now the
SMS is sent next to the email; once it works well, the email can go.

USERS:
- Supervisors (SMS_ONTVANGERS_OVERGESLAGEN): SMS about new skipped steps
- Maintenance group (SMS_ONTVANGERS_ONDERHOUD): SMS at weekly
  maintenance orange (once) and red (daily until Monteur ingezet)

HOW IT WORKS:
1. Wherever an email is sent for skipped steps or weekly maintenance,
   one SMS is sent as well, at the same moment and with the same
   "only once" bookkeeping (see Skills/skipped-steps.md and
   Skills/weekly-maintenance.md).
2. The SMS is always exactly one SMS (at most 160 characters): number /
   machine, what is wrong (shortened with "..." if needed) and where to
   look in the app. The details stay in the email and the app.
3. Email and SMS work independently: if only the SMS settings are
   filled in, only an SMS is sent (and the other way round).
4. Examples:
   - "Productieplanning: 2 overgeslagen stappen. O.a. order 900002:
     WAS001. Zie mail of app: PCE > Overgeslagen stappen."
   - "ROOD: P60 staat stil, monteur nodig. Pomp lekt. Klik in de app op
     Monteur ingezet als het geregeld is."

INPUT:
- Secrets (.streamlit/secrets.toml on the PC and the Streamlit Cloud
  secrets, never in the code):
  - CM_PRODUCTTOKEN: the product token of the CM.com account
  - SMS_AFZENDER: optional sender name, at most 11 letters/digits
    (default "DeGier")
  - SMS_ONTVANGERS_OVERGESLAGEN: list of phone numbers (on the PC,
    used by auto_import.py)
  - SMS_ONTVANGERS_ONDERHOUD: list of phone numbers (Streamlit Cloud
    and the PC, used by the page and onderhoud_herinnering.py)

OUTPUT:
- One SMS per message to all numbers in the list

TECHNICAL:
- utils/sms.py: settings, phone number format (06... becomes
  0031..., +31... becomes 0031...), characters outside the normal SMS
  character set replaced (ë -> e, € -> EUR) so one SMS stays 160
  characters, sending with a JSON POST to
  https://gw.messaging.cm.com/v1.0/message (standard library, no extra
  package). An error from CM.com is passed on with its explanation.
- SMS texts: utils/mail.py (sms_tekst, skipped steps) and
  utils/onderhoud.py (sms_tekst, weekly maintenance)
- Sending: auto_import.py (skipped steps), utils/onderhoud_mail.py
  (weekly maintenance, page and onderhoud_herinnering.py)

FILES:
- utils/sms.py
- utils/mail.py, utils/onderhoud.py, utils/onderhoud_mail.py
- auto_import.py, onderhoud_herinnering.py, paginas/onderhoud.py
- tests/test_sms.py

TESTED:
- Automatic tests (tests/test_sms.py) with a fake CM.com: phone
  numbers, settings, always one SMS, texts, the request sent to CM.com,
  an error from CM.com, SMS only, email works but SMS fails (no double
  email), everything fails (tried again later)

TO VERIFY:
- CM.com account and product token; a real SMS arrives
- The API format against the CM.com documentation (built from the known
  format; the documentation site could not be opened from the build
  environment)
- Sender name "DeGier" is accepted by CM.com
