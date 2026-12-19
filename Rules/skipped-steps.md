NAME:          Rules - Skipped steps
BELONGS TO:    Skills/skipped-steps.md

RULES:
- Every operation in machine groups G, H and I (Wassen, Afpersen, Brootsen) and on the Donau
  (BN001/BN002, group E) must be started and
  stopped in the app. CONT01 (Controle) is never checked.
- Route of an order = all operations with the same production order
  number, ordered by the theoretical start date from the weekly load.
  Same start date (or no date): the order is unknown, so no warning and
  no finding for that pair.
- Waiting time between operations = stop of one operation until the
  start of the next (unchanged, see Rules/pce-calculation.md).
- A step in group G, H or I is skipped when it was not started in the app, while a
  later operation of the order was started or reported complete in the
  app, or the order is "Productie gereed" in Bemet.
- Only orders with at least one start in the app count (old orders from
  before the app are left out).
- A step reported complete without a start is not counted twice: it
  stays "Gereed, zonder start in de app" in the check list.
- When starting an operation with an earlier skipped group F step, the
  operator gets a warning and must fill in a reason; the reason is saved
  and shown in the list. The step still counts as skipped.
- The list and the Dashboard tile are visible to everyone.
- In the Productieplanning every operation of an order with a skipped
  step gets a red pill (column ⚠ after Status) with the skipped step.
  For speed the planning only uses "a later operation was started or
  reported complete in the app", not "Productie gereed in Bemet".
- One push notification goes to the ntfy channel in
  NTFY_KANAAL_OVERGESLAGEN (see Rules/push-notifications.md); each
  skipped step is reported once. If sending fails, the steps are tried
  again at the next run. The channel name only in secrets.toml, never
  in the code.
- The check does not change any data.
