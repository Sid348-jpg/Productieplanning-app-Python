NAME:          Rules - Production planning with capacity
BELONGS TO:    Skills/production-planning-with-capacity.md

RULES:
- Machine groups: A Draaien, B Eisele - Emag, C Frezen,
  D Vertanden, E Heugel productie (VT005 Habrama, ZG002 Kasto,
  BN001/BN002 Donau), F Overige (now empty), G Wassen, H Afpersen, I Brootsen; DR006 without a group.
- Load % = planned hours / WeekCapa x 100%.
- Capacity cards: per week (current week + 6 weeks) a bar that fills to
  the load %: green under 85%, orange 85-100%, red above 100%, grey
  striped = machine down the whole week. Backlog (hours in weeks before
  the current week) is a red badge. Lamp and border of the card: the
  worst color of the card. A reserve machine shows its hours without %.
- Week limit (agreed with the user): machines with a WeekCapa of 60
  (not the reserve machine) take at most 60 hours per week; DR0042 and
  DR0043 at most 120, and one operation at most 60 (one machine). Goal:
  ready for Startdatum volgend / delivery date.
  - Per week the operations with the latest Startdatum volgend stay.
  - The excess goes to the nearest earlier week with room, never later
    and never before the current week. Operations already in a week are
    not pushed out by it.
  - No room anywhere: it goes into the current week (above 100%), tile
    chip "Niet op tijd haalbaar: x u".
  - Orange tile chip "x u naar voren uit Wk n" for moved hours.
  - Backlog and completed operations are not moved (completed ones do
    occupy room). Downtime does not change the limit.
  - Only in the Production planning; Bemet and other pages are unchanged.
- Planning tiles: hours per week as small blocks (only weeks with
  hours; current week yellow), backlog as a red block.
- Order: groups together, work centers in a fixed display order
  (e.g. A: DR005 at the bottom; B: DR001 under ZG003; E: VT005, ZG002,
  BN001, BN002), within a work center by next start date from low to
  high.
- Customer name is not shown (always De Gier).
- One card per work center (machine) with its drawing; the lamp shows
  the machine status: storing red, onderhoud blue, open melding
  (machine keeps running, see Rules/breakdowns-and-maintenance.md)
  orange, in productie green, gestopt dark blue, otherwise grey.
- Status per operation (production order number + work center), as a
  colored pill without icon (the color says enough):
  - Gepland: in the planning, not started yet. NOT shown in the
    planning (empty status cell); only on the Stock page (purple pill).
  - In productie (green)
  - Gestopt (dark blue)
  - Storing (red pill): the machine is down right now due to a breakdown
  - Onderhoud (blue pill): the machine is down right now due to maintenance,
    or maintenance is still planned this week
  - Order Gereed (✅): the whole tile pale with the article number
    struck through
- Place status (from the floor plan, for the PCE later): what lies on a
  place gives a status (agreed with the user):
  VSA/VSB = Materiaal binnen, HALF + P200 = Parkeerplaats vertanden,
  GIET + WAS001 = Parkeerplaats wassen, HUIS/DEKSEL = Gietwerk onbewerkt,
  GEREED = Parkeerplaats gereed controle, RG = Ruw gietwerk voorraad.
  - Linked by PO number; an order on several places: the newest placement wins.
  - Shown on the next operation of that order that is not started and not
    complete (earliest Startdatum volgend, then earliest week).
  - Only replaces Gepland (empty cell): In productie, Gestopt, Storing and
    Onderhoud win. app_status itself stays Gepland (counting, prio, stock
    page unchanged); the text is in app_status_tekst and app_plek_status.
  - Placing and removing always keeps the times (history), also when the
    status is not visible. Starting the order removes it from the place.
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
- Skipped step: on the tile a red
  pill showing the skipped group G/H/I step (first step, "+n" for more;
  hover shows all). It is shown on every operation of that production
  order (also completed ones). Rules for "skipped": see
  Rules/skipped-steps.md, except "Productie gereed in Bemet": that is
  not checked here (such an order is almost never still in the
  planning, and reading the order history makes the page slow). Uses
  the same remembered tables as the status, only for the orders in the
  planning; refreshed right away after starting/stopping.
- Prio: on the tile a pill Prio 1 (red),
  Prio 2 (orange), Prio 3 (yellow), at most three per machine. Rules:
  see Rules/order-priority.md. A completed operation shows no prio.
- Status: a pill on the tile and a colored stripe on the left of the
  tile in the color of the status.
- Lines above the capacity cards: "Nu in storing" / "Nu in onderhoud"
  with each machine as a pill in the color of that status (red /
  blue).
- Backlog: an operation with hours in weeks before the current week
  gets a red block "Achterstand x u" on its tile. A completed operation
  (Order Gereed) is no backlog: those hours count nowhere anymore (tile,
  capacity cards, totals, TV); its hours from the current week on stay.
- Moved operations (after resuming on another machine, see
  Rules/breakdowns-and-maintenance.md): the operation is shown under
  the new machine instead of the planned work center (from the import),
  including its hours in the capacity cards. A later move of the same
  operation wins; chains are followed. If the import itself no longer
  has the operation on the old work center, the move has no effect.
- Removing a completion report (Order Gereed): only the administrator
  (BEHEERDER_EMAIL), in the window that opens when tapping a completed
  tile. The whole registration with gereed = True of that operation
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
- The whole tile can be tapped (invisible button over the tile); tiles
  are large enough for phone and tablet.
