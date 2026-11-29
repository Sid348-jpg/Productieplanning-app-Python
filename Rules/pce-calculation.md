NAME:          Rules - PCE calculation
BELONGS TO:    Skills/pce-calculation.md

REVIEW REQUIRED: The entry-date rule below differs from the checked-in
calculation, which prefers the production-start date and falls back to the
entry date. The app owner must confirm the intended rule.

RULES:
- PCE = processing time / lead time x 100%
- Processing time per operation =
  setup time + cycle time x all parts (good + scrap)
  (setup time in minutes, cycle time in seconds per piece)
- Lead time starts at the entry date; a start can never be before the
  entry date.
- Preparation = 6 working days after the entry date:
  1 day creating the order + purchasing, 5 days material delivery time
  (currently a fixed value, later actual purchasing data).
  - Does count in the lead time, but separately as "Voorbereiding"
    (preparation), not as waiting time.
  - In whole days, rounded up.
- Waiting time =
  - time between end of preparation and start of the 1st operation
  - time between stop of an operation and start of the next
- Exception Milling (group C): material is always in stock, so no
  preparation; the time from entry date to the 1st operation counts as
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
