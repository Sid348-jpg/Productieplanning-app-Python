NAME:          Rules - Breakdowns and maintenance
BELONGS TO:    Skills/breakdowns-and-maintenance.md

RULES:
- The type is called "Storing" or "Onderhoud" in the database; in the
  app "Ongeplande stilstand" (unplanned downtime, red) and "Geplande
  stilstand" (planned downtime, blue).
- Type "Melding" (in the app "Melding (draait door)", orange): something
  is wrong with the machine but it keeps running. Cause is typed
  freely (no list); photos can be added. A melding never stops orders,
  does not reduce capacity, does not count as downtime (tiles,
  Dashboard, downtime costs) and does not give an order the status
  Storing/Onderhoud. An open melding (not Opgelost, running now) is
  shown above the planning as "Melding, draait door" (orange pill),
  and the machine lamp in the planning turns orange (unless storing
  or onderhoud: red/blue go first).
- Status: Open, In behandeling (in progress), Opgelost (resolved). With
  Opgelost an end time is required; the end time must be after the
  start time. Choosing Opgelost (new report or "Bijwerken") ticks the end time box
  by itself (proposed: now); choosing another status undoes that.
- Checkbox "Monteursinzet geregeld" on the card: only for reporters,
  only on reports with status Open (both types). Ticking it sets the
  status to In behandeling; it is not stored separately and cannot be
  undone with the checkbox (use Bijwerken to change the status).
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
  - the id of the report is stored with the stopped run
    (gestopt_door_storing)
  - the number of products made is required for every order that will be
    stopped (same question as Order stoppen: total so far or only this
    time, 0 is allowed); the report cannot be saved without it. Stored
    per run in order_starts.aantal_gemaakt. Also with red in Weekly
    maintenance. Not asked for a Melding, for Opgelost or when the
    downtime has not started yet (nothing is stopped then)
- Resuming after a report (only when the status changes to Opgelost,
  or when the report is deleted):
  - the app asks per automatically stopped order: resume on the same
    machine, already moved to another machine, or do not resume
  - not asked for an operation that is already reported complete,
    already running again or started again after the stop
  - start time: end time of the report; no end time or end time in the
    future -> now (rounded to 5 minutes); never in the future
  - the operator of the stopped run is used for the new run
  - resume on the same machine: same work center and machine as before
  - moved: the new run gets the new machine as work center and machine,
    and the operation hangs under the new machine in the Production
    planning (table order_verplaatsingen); moving to DR0042/DR0043
    means choosing one of its two machines (e.g. Sprint 65-3): the
    machine is that machine, the work center is DR0042/DR0043
  - if a run is already open on the target machine, nothing happens for
    that order (no start, no move) and a warning is shown
  - "Niets doen" (do nothing) or closing the window: all orders stay
    Gestopt; operators can still start them from the planning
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
- Deleting many closed reports at once: see Rules/clear-old-data.md.
