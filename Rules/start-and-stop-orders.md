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
- A start needs an operator, a machine and a start date and time;
  the start time may not be in the future.
- Other groups: one order at a time per machine.
- Group E (Overige): no starting/scrap yet until the scrap causes for
  that group are decided.
- The time on the machine counts in the PCE only within the work
  schedule (night, weekend and days off count as zero), except the
  entered unattended hours: those are added.
- An open breakdown or maintenance report that has started stops the
  running orders on that machine automatically
  (see Rules/breakdowns-and-maintenance.md).
