NAME:          Rules - Breakdowns and maintenance
BELONGS TO:    Skills/breakdowns-and-maintenance.md

RULES:
- The type is called "Storing" or "Onderhoud" in the database; in the
  app "Ongeplande stilstand" (unplanned downtime, red) and "Geplande
  stilstand" (planned downtime, blue).
- Status: Open, In behandeling (in progress), Opgelost (resolved). With
  Opgelost an end time is required; the end time must be after the
  start time.
- Times in steps of 5 minutes, Dutch time.
- No end time = the machine is down until the end of the current week
  (for status and capacity; beyond that is unknown).
- Report for one machine of DR0042/DR0043: only that machine is down,
  not the work center as a whole. "Beide" (both) = whole work center.
- Running orders are stopped automatically when reporting/updating,
  only if the report is not Opgelost and has already started:
  - stop time = start time of the report, but not before the start of
    the order
  - orders started after the machine was running again keep running
  - matched on the machine the order runs on
- Status of orders (see Rules/production-planning-with-capacity.md):
  - breakdown/maintenance only counts if the report is not Opgelost
    and is running now
  - completed maintenance (Opgelost or over) no longer shows 🔧 for
    planned orders
- Capacity: all downtime (also completed) is subtracted from the
  WeekCapa, within working hours (Mon-Thu 06:00-22:45, Fri
  06:00-22:00); for DR0042/DR0043 each machine counts for half.
- Downtime in days = end time - start time (open report: until now);
  in the tiles only the part within the selected period.
- Only email addresses in STORING_MELDERS (secrets.toml) see the
  buttons; if that list is missing, everyone sees them and Supabase
  guards who may save.
- When deleting, the photos/files are also removed from storage.
