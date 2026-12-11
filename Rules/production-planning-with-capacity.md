NAME:          Rules - Production planning with capacity
BELONGS TO:    Skills/production-planning-with-capacity.md

RULES:
- Machine groups: A Draaien, B Eisele - Emag, C Frezen,
  D Vertanden, E Heugel productie (VT005 Habrama, ZG002 Kasto,
  BN001/BN002 Donau), F Overige; DR006 without a group.
- Load % = planned hours / WeekCapa x 100%.
- Week columns: backlog + current week + 6 weeks; the current week has
  a different color.
- Backlog (hours in weeks before the current week) is shown in red.
- Order: groups together, work centers in a fixed display order
  (e.g. A: DR005 at the bottom; B: DR001 under ZG003; E: VT005, ZG002,
  BN001, BN002), within a work center by next start date from low to
  high.
- Customer name is not shown (always De Gier).
- Thick line between work centers; no separate color per work center
  (too busy).
- Status per operation (production order number + work center), as a
  colored pill without icon (the color says enough):
  - Gepland: in the planning, not started yet. NOT shown in the
    planning (empty status cell); only on the Stock page (purple pill).
  - In productie (green)
  - Gestopt (orange)
  - Storing (red pill): the machine is down right now due to a breakdown
  - Onderhoud (blue pill): the machine is down right now due to maintenance,
    or maintenance is still planned this week
  - Order Gereed (✅): the whole row light grey with grey text and
    the article number struck through
- Breakdown and maintenance in the status (source: page Storingen):
  - Only counts if the report is not Opgelost (resolved) and is
    running now (start time passed, end time not yet; no end time =
    until the end of the current week).
  - Running order: breakdown/maintenance only if the machine it runs
    on is down. Stopped or not yet started order: if the work center is
    down.
  - DR0042/DR0043: if only one machine is down, the work center is not
    down.
  - A not yet started order also gets Onderhoud if maintenance of the whole
    work center is still coming in its week (first planned week;
    backlog = current week). Maintenance that is Opgelost or already
    over does NOT count here (otherwise the icon stays after
    completion).
  - Order of most important status: In productie, Gestopt, Storing,
    Onderhoud, Gepland, Order Gereed.
  - Statuses are remembered for 15 minutes; after reporting,
    starting/stopping or reporting complete this is refreshed right
    away.
- Skipped step: directly after Status a narrow column ⚠ with a red
  pill showing the skipped group F step (first step, "+n" for more;
  hover shows all). It is shown on every operation of that production
  order (also completed ones). Rules for "skipped": see
  Rules/skipped-steps.md, except "Productie gereed in Bemet": that is
  not checked here (such an order is almost never still in the
  planning, and reading the order history makes the page slow). Uses
  the same remembered tables as the status, only for the orders in the
  planning; refreshed right away after starting/stopping.
- Prio: after the ⚠ column a column Prio with a pill Prio 1 (red),
  Prio 2 (orange), Prio 3 (yellow), at most three per machine. Rules:
  see Rules/order-priority.md. A completed operation shows no prio.
- Status column narrow (96 px): a status of two words is shown in a
  smaller font on two lines inside the pill; a status of one word
  (Storing, Onderhoud, Gestopt) stays on one line.
- Lines above the capacity table: "Nu in storing" / "Nu in onderhoud"
  with each machine as a pill in the color of that status (red /
  blue).
- Backlog: an operation with hours in the column Achterstand (weeks
  before the current week) gets a red article number cell (light red
  background, dark red underlined text). A completed operation stays
  grey.
- Moved operations (after resuming on another machine, see
  Rules/breakdowns-and-maintenance.md): the operation is shown under
  the new machine instead of the planned work center (from the import),
  including its hours in the capacity table. A later move of the same
  operation wins; chains are followed. If the import itself no longer
  has the operation on the old work center, the move has no effect.
- Removing a completion report (Order Gereed): only the administrator
  (BEHEERDER_EMAIL), in the window that opens when clicking a completed
  row. The whole registration with gereed = True of that operation
  (order + work center) is deleted, including quantities and
  measurement reports (also from storage). If the operation has runs,
  the administrator chooses what the status becomes:
  - "Terug naar Gepland": all runs of that operation get
    buiten_status = true; they no longer count for the status (they
    still count for PCE and utilization). A new start counts again.
  - "Weer In productie": the stop time of the last run is cleared, so
    that run continues (the time until it is stopped again counts as
    production time). Not possible if another order is running on that
    machine.
  Without runs the status becomes Gepland. The runs are changed first;
  if that fails, the completion report is not deleted.
- Capacity: breakdowns and maintenance are subtracted from the WeekCapa
  of that week, also when already completed (the hours were not
  available then).
- Article number blue underlined (clickable) and fixed on the left when
  scrolling horizontally; column headers stay in place when scrolling
  vertically.
- On phone/tablet: minimum column widths and taller rows, so a row is
  easy to tap.
