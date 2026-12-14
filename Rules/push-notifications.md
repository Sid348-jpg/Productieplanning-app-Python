NAME:          Rules - Push notifications (ntfy)
BELONGS TO:    Skills/push-notifications.md

RULES:
- Push notifications are the only automatic messages of the app: for
  new skipped steps, for weekly maintenance orange (once) and red
  (daily until Monteur ingezet), and for a bin placed on the parking
  place Gereed product (priority normal; on failure no retry, the user
  sees a message instead). The emails and SMS were removed.
- On the public server ntfy.sh anyone who knows the channel name can
  read the messages. The channel name must therefore be long and hard
  to guess (letters, digits, - and _, at most 64), and is only in the
  secrets, never in code, tests or documentation. The messages contain
  no finance data.
- Weekly maintenance red: priority urgent; orange and skipped steps:
  priority normal.
- If sending fails, the message is tried again the next time (the
  "already reported" bookkeeping is only saved after it was sent).
- Missing settings are not an error: then simply no notification.
- Tests and the speed test never send real notifications, even when
  they read the real secrets: with environment variable NTFY_UIT=1
  (set in tests/conftest.py and tools/snelheid/meet.sh) no
  notification is sent. Tests of the notification itself use the
  fixture ntfy_aan, which still blocks real sending.
