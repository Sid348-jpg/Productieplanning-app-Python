NAME:          Rules - Skipped steps
BELONGS TO:    Skills/skipped-steps.md

RULES:
- Every operation in machine group E (Overige) must be started and
  stopped in the app. CONT01 (Controle) is never checked.
- Route of an order = all operations with the same production order
  number, ordered by the theoretical start date from the weekly load.
  Same start date (or no date): the order is unknown, so no warning and
  no finding for that pair.
- Waiting time between operations = stop of one operation until the
  start of the next (unchanged, see Rules/pce-calculation.md).
- A group E step is skipped when it was not started in the app, while a
  later operation of the order was started or reported complete in the
  app, or the order is "Productie gereed" in Bemet.
- Only orders with at least one start in the app count (old orders from
  before the app are left out).
- A step reported complete without a start is not counted twice: it
  stays "Gereed, zonder start in de app" in the check list.
- When starting an operation with an earlier skipped group E step, the
  operator gets a warning and must fill in a reason; the reason is saved
  and shown in the list and the email. The step still counts as skipped.
- The list and the Dashboard tile are visible to everyone.
- In the Productieplanning every operation of an order with a skipped
  step gets a red pill (column ⚠ after Status) with the skipped step.
  For speed the planning only uses "a later operation was started or
  reported complete in the app", not "Productie gereed in Bemet".
- The email goes only to the addresses in LEIDINGGEVENDE_EMAILS, from
  the noreply address; each skipped step is mailed once. Passwords only
  in secrets.toml, never in the code.
- Next to the email, one SMS goes to SMS_ONTVANGERS_OVERGESLAGEN (see
  Rules/sms.md), and one push notification to NTFY_KANAAL_OVERGESLAGEN
  (see Rules/push-notifications.md). If at least one of them arrived,
  the steps count as reported (no repeat of the ones that did arrive);
  if none arrived, they are tried again at the next run.
- The check does not change any data.
