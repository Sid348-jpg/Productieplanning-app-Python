NAME:          Rules - PCE calculation
BELONGS TO:    Skills/pce-calculation.md

RULES:
- PCE = processing time / lead time x 100%
- Processing time per operation =
  setup time + cycle time x all parts (good + scrap)
  (setup time in minutes, cycle time in seconds per piece)
- Start of the order (start of the lead time):
  1. InProductieDatum (DO_ORDER), otherwise
  2. entry date (OI_INPRO), otherwise
  3. "inkoop besteld" (purchase ordered), if there is a purchasing line.
  A start can never be before the start of the order.
- Preparation does count in the lead time, but separately as
  "Voorbereiding" (preparation), not as waiting time. It has two parts:
  "Invoer order" (start of the order until the material is ordered) and
  "Wachten op materiaal" (material ordered until material ready = the
  material delivery time). The material is ordered when the order is
  created, so the second part is called waiting, not ordering.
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
  time for each. They remain 2 separate production orders.
- Processing time (bewerkingstijd): when AO_TIJDR has hours for the order
  (Calculatienummer = production order number; if not found, the part
  before the "/"), the actual hours replace the calculated ones. Without
  actual hours the calculation from setup and cycle time stays.
- Nacalculatie shows hours only (planned from weekbezetting, actual from
  AO_TIJDR), visible to everyone. Costs are not shown here; planned versus
  actual costs would be Finance only.
- Column names: "Wachttijd" (waiting time) and "Bewerkingstijd"
  (processing time).
- No separate table "PCE per work center"; the filters are enough.
