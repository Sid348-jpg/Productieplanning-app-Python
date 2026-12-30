NAME:          Rules - PCE calculation
BELONGS TO:    Skills/pce-calculation.md

RULES:
- PCE = processing time / lead time x 100%
- One order = all operations with the same number before the "/"
  (the part after the "/" is the operation step, e.g. turning).
  Dates (InProductieDatum, entry date, ready date) are looked up on the
  full numbers and on the number before the "/"; the earliest start
  counts.
- Processing time per operation =
  setup time + cycle time x all parts (good + scrap)
  (setup time in minutes, cycle time in seconds per piece)
- Exception Washing (work center WAS...): processing time = the time on
  the washing machine (start to stop, within the schedule, shared time
  split like other machines). Only started and stopped runs count; no
  completion report with setup/cycle time is needed (if there is one,
  it is not used for washing). So the PCE of the washing step itself is
  determined by the waiting time before it.
  Several orders washed at the same time on one machine: the processing
  time is split, but the lead time of each order counts the full time in
  the machine (also with unattended hours), so its PCE gets lower.
- Start of the order (start of the lead time):
  1. InProductieDatum (DO_ORDER), otherwise
  2. entry date (OI_INPRO), otherwise
  3. "inkoop besteld" (purchase ordered), if there is a purchasing line.
  A start can never be before the start of the order.
- The time before the 1st operation has two parts: "Invoer order"
  (start of the order until the material is ordered) and "Wachten op
  materiaal" (material ordered until material ready = the material
  delivery time). The material is ordered when the order is created.
  - "Invoer order" is "Voorbereiding" (preparation): it counts in the
    lead time, but not as waiting time.
  - "Wachten op materiaal" counts as waiting time (in the order's
    waiting time, the average waiting time and sorting by waiting time;
    orange in the timeline). Only without a machine group / work center
    filter, like the preparation. PCE does not change by this.
- Preparation WITH a purchasing line (matched on the production order
  number before the "/"):
  - Invoer order = start of the order -> "inkoop besteld"
    (earliest "Datum ingevoerd" of the purchasing lines)
  - Wachten op materiaal = "inkoop besteld" -> "materiaal klaar"
    (per purchasing line "Datum verwacht", or "Datum ontvangen" if that
    is later; the latest of all lines)
  - only purchasing lines with both "inkoop besteld" and "materiaal
    klaar" count
  - the dates are cut off to the period start of the order -> 1st
    operation, so nothing counts twice or negative
  - the order card shows the purchasing dates and the supplier
- Preparation WITHOUT a purchasing line: standard time of 6 working days:
  1 day Invoer order, 5 days Wachten op materiaal.
  At most the time from the start of the order to the 1st operation.
  In whole days, rounded up.
- Waiting time =
  - "Wachten op materiaal" (see above)
  - time between end of preparation ("materiaal klaar" with a
    purchasing line) and start of the 1st operation
  - time between stop of an operation and start of the next
- Exception Milling (group C): material is always in stock, so no
  preparation (also not from purchasing dates); the time from the start
  of the order to the 1st operation counts as waiting time.
- Time only counts within the work schedule:
  - Mon-Thu 06:00-22:45, Friday 06:00-22:00, 2 hours break every day
  - last 2 weeks of the year day shift only, 38 hours per week
  - night, weekend and days off count as zero
  - except entered unattended hours: those are added
- Orders running at the same time on one machine (e.g. housing and
  cover at Milling): the shared time on the machine is split in
  proportion to the cycle time (e.g. 440 sec and 310 sec), not the full
  time for each. They remain 2 separate production orders. For washing
  this only applies to the processing time, not to the lead time.
- Column names: "Wachttijd" (waiting time) and "Bewerkingstijd"
  (processing time).
- No separate table "PCE per work center"; the filters are enough.
- Each order shows its route, recognised from its machine steps in the
  same way as "PCE per route" (utils/pce_route.py, route_van); no route
  found -> "Geen route".
- The machine group filter and group tiles show groups A-E and F
  (Overige, for washing).

RULES (time on parking places):
- Only placements with a PO number on a place with a place status
  (utils/plek_orders.plek_status), placed within the chosen period and
  at most the last 90 days (history period).
- Time = placed until removed (by hand, or automatically when the order
  starts on a machine), within the work schedule like the PCE waiting
  time; still there = until now. Shown in working days (14.75 hours).
- Per place status: placements, still there now, average and longest.
- Monitoring only: not part of the PCE or "PCE per route" (yet).
