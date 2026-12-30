NAME:          Rules - Start and stop orders
BELONGS TO:    Skills/start-and-stop-orders.md

RULES:
- Status and completion report apply per operation
  (production order number + work center), not per whole order.
- Distinction:
  - work center = the row in the planning (for status and
    strike-through)
  - machine = what it actually ran on
- Milling (group C): several orders at the same time on one machine
  possible (housing and cover mixed), each started/stopped separately
  via its own row.
- Washing (WAS001, WAS002): also several orders at the same time on
  one machine, each started/stopped separately.
- A start needs an operator, a machine and a start date and time;
  the start time may not be in the future.
- Other groups: one order at a time per machine.
- DR0042 (Sprint 65-2, Sprint 65-3) and DR0043 (Star SR38-1,
  Star SR38-2) each consist of two machines: when starting, the
  operator must choose the machine. One order at a time per machine,
  so two orders at the same time per work center. Hours, status and
  planning still count on the work center (DR0042/DR0043).
- The scrap window and "move to another machine" after a breakdown
  use the same machine list.
- Groups G, H and I (Wassen, Afpersen, Brootsen; formerly F Overige): starting, stopping and scrap are possible; the
  scrap is described in own words (see Rules/scrap-registration.md).
- The window stays open when the page reloads (e.g. connection lost on
  a phone); it closes after a successful action, with the cross or by
  tapping next to it. After starting/stopping the planning returns to
  the machine group of the order.
- The time on the machine counts in the PCE only within the work
  schedule (night, weekend and days off count as zero), except the
  entered unattended hours: those are added.
- An open breakdown or maintenance report that has started stops the
  running orders on that machine automatically
  (see Rules/breakdowns-and-maintenance.md).
- Starting an operation while an earlier step in machine groups G, H, I (e.g.
  Wassen, Brootsen) of the same order was not started: warning, and a
  reason is required before starting (see Rules/skipped-steps.md).
- Stopping with "complete? No" requires the number of products made on
  this operation (0 is allowed). The operator chooses: total so far
  (all stops together) or only this time. Stored per run as the pieces
  made in that run; a total lower than what was reported before is
  refused.
- A stopped operation shows the sum of all its runs as
  "Gestopt made/series size" (series size from the weekly load). Old
  stops without a number show just "Gestopt". On the Stock page (per
  article) one stopped operation is shown; more stopped operations of
  the same article add "+1", "+2", ...
- The number made is shown with the start/stop booking in the bookings
  overview.
