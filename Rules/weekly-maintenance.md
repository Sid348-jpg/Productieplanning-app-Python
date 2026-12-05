NAME:          Rules - Weekly maintenance
BELONGS TO:    Skills/weekly-maintenance.md

RULES:
- Week = ISO week (Monday to Sunday), stored as e.g. 2026-W49. A
  machine is "gedaan deze week" when at least one check exists for the
  current week.
- Machines: the list in data/onderhoud.py (19 machines). DR0042 and
  DR0043 are split into their two machines (Sprint 65-2/65-3 and Star
  SR38-1/SR38-2).
- Required when saving:
  - filled in by (name)
  - coolant concentration in %, more than 0 and at most 100
  - at least one photo of the hydraulic level
  - a status
  - green only when every checkpoint is ticked; otherwise orange or red
  - orange and red: a description of what is wrong
- Colour of a machine = status of its latest check. Red whose
  breakdown report is Opgelost counts as green. Grey = no check yet.
- Orange: one email to ONDERHOUD_MAIL_ONTVANGERS, one SMS to
  SMS_ONTVANGERS_ONDERHOUD and one push notification to
  NTFY_KANAAL_ONDERHOUD (each only if configured).
- Red:
  - creates one breakdown report: type Storing, cause Machinestoring,
    description "Wekelijks onderhoud (rood): ...", start = time of the
    check, reported by = filled in by, status Open; for DR0042/DR0043
    only that machine, otherwise the work center
  - running orders on that machine are stopped (same rules as
    Storingen & onderhoud)
  - an email right away, then every day, until someone clicks
    "Monteur ingezet" or the report is In behandeling / Opgelost
  - at most one email (and one SMS and push notification) per machine
    per day
  - every email goes together with one SMS (see Rules/sms.md); the SMS
    is sent next to the email, not instead of it, while the SMS is
    being tried out; the same goes for the push notification (see
    Rules/push-notifications.md)
  - "Monteur ingezet" sets the breakdown report from Open to In
    behandeling; closing the report stays on Storingen & onderhoud
- Only the latest check of a machine counts for colour and emails.
- Everyone who is logged in may fill in checks, set responsible people
  and click "Monteur ingezet"; only the administrator may delete
  checks and photos (Row Level Security).
- Deleting a check (only the administrator, in the app: button
  "Controle verwijderen" at the top of the page, in a window, with a
  confirmation tick):
  - deletes the check and its photos (storage onderhoudsfotos);
  - if the check created a breakdown report (red): that report and its
    photos (storage storingsfotos) are deleted too;
  - first the check is deleted; if that is not allowed, nothing else is
    deleted;
  - orders stopped by that breakdown are NOT started again
    automatically; the app lists them as a warning;
  - the planning status is refreshed right away.
- Responsible person: free text, one per machine; one person can have
  several machines. Empty = no responsible person. Filled in via the
  button "Verantwoordelijken" at the top of the page (window).
- "Verantwoordelijken", "Ingevulde controles" and "Controle
  verwijderen" are buttons at the top of the page that open a window;
  there are no expanders at the bottom.
