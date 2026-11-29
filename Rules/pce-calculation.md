NAME:          Rules - PCE calculation
BELONGS TO:    Skills/pce-calculation.md

RULES:
- PCE = processing time / lead time x 100%
- Processing time per operation =
  setup time + cycle time x all parts (good + scrap)
  (setup time in minutes, cycle time in seconds per piece)
- Lead time starts at the start date: InProductieDatum (DO_ORDER),
  otherwise the entry date (OI_INPRO). A start can never be before the
  start date.
- Preparation with purchase data (table inkoop_levertijden, matched on
  the base production number without /001):
  - Creating the order + purchasing = start date to "inkoop besteld"
    (earliest Datum ingevoerd of the purchase lines).
  - Waiting for material = "inkoop besteld" to "materiaal klaar"
    (per purchase line the later of Datum verwacht and Datum ontvangen;
    of those the latest).
  - Both moments are kept between the start date and the 1st operation.
  - Without "inkoop besteld" everything up to "materiaal klaar" counts
    as waiting for material.
  - Time after "materiaal klaar" up to the 1st operation is waiting
    time.
- Preparation without purchase data = 6 working days after the start
  date: 1 day creating the order + purchasing, 5 days material delivery
  time (fixed value), at most the time up to the 1st operation.
- Preparation does count in the lead time, but separately as
  "Voorbereiding" (preparation), not as waiting time. Shown in whole
  days, rounded up.
- Waiting time =
  - time between end of preparation and start of the 1st operation
  - time between stop of an operation and start of the next
- Exception Milling (group C): material is always in stock, so no
  preparation (also not with purchase data); the time from start date to the 1st operation counts as
  waiting time.
- Time only counts within the work schedule:
  - Mon-Thu 06:00-22:45, Friday 06:00-22:00, 2 hours break every day
  - last 2 weeks of the year day shift only, 38 hours per week
  - night, weekend and days off count as zero
  - except entered unattended hours: those are added
- Orders running at the same time on one machine (e.g. housing and
  cover at Milling): the shared time on the machine is split in
  proportion to the cycle time (e.g. 440 sec and 310 sec), not the full
  time for each. They remain 2 separate production orders.
- Column names: "Wachttijd" (waiting time) and "Bewerkingstijd"
  (processing time).
- No separate table "PCE per work center"; the filters are enough.
