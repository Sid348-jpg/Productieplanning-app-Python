NAME:          Rules - Push notifications (ntfy)
BELONGS TO:    Skills/push-notifications.md

RULES:
- Push notifications are the only automatic messages of the app: for
  new skipped steps, for weekly maintenance orange (once) and red
  (daily until Monteur ingezet), and for a bin placed on the parking
  place Gereed product (priority normal; on failure no retry, the user
  sees a message instead). The emails and SMS were removed.
- Gereed product reminder (agreed with the user): Mon-Fri at 7, 9, 11,
  13 and 15 h (Task Scheduler, gereed_herinnering.py). At 7 h a morning
  overview of all bins still standing; at the other times one message
  with the bins standing 2 hours or longer. Never outside Mon-Fri
  7:00-16:00 (the script checks this itself). Nothing standing long
  enough: no message. On failure no retry; the next run reports again.
- Gereed product deviation (agreed with the user): a bin on GEREED-* whose
  order is no longer open in Bemet (not in OI_INPRO = "eind gereedgemeld")
  means the app was used wrongly. Same channel and schedule, priority high,
  sent on every run (no 2 hour wait) until the bin is taken to stock. If the
  orders list is empty or unreadable, no check and no message.
- Assembly "klaar" (agreed with the user): for GW and THG, to the
  administrator and one colleague, Mon, Tue and Thu at 8:30 and 15:30. All lines
  ticked Gereed and not yet reported; each line once. So Wednesday moves to
  Thursday and Friday/weekend to Monday. A tick removed before the message
  is not reported. A missed run is caught up the same day (8:00-18:00),
  otherwise at the next moment.
- Pre-assembly below minimum: see Rules/pre-assembly-stock.md (priority
  normal).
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
