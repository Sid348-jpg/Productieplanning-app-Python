NAME:          Rules - Downtime costs
BELONGS TO:    Skills/downtime-costs.md

RULES (confirmed by the user):
- Only working time counts: hours within the work schedule (Mon-Thu
  06:00-22:45, Fri 06:00-22:00, pause spread over the day, last weeks
  of the year day shift only), without weekends and days off. Same
  calculation as the capacity in the Production planning.
- The rate per hour is chosen on the page: integral cost price
  (default), machine + operator, or machine hourly rate only. The
  rates come from the page Machine-uurtarief.
- Breakdown (Storing, unplanned) and maintenance (Onderhoud, planned)
  both count, but are always shown separately.

RULES (calculation):
- Costs per report = working hours × share of the work center × rate
  per hour.
- Share: DR0042/DR0043 have two machines; a report for one machine
  counts for half, "Beide" (both) or empty counts in full. Other work
  centers always count in full.
- Old work centers are converted to the current ones (DR0041 -> DR0042
  etc.).
- Report without end time, or end time in the future: counts until now
  (only costs that have already been made).
- Period filter: only the part of a report within the period counts.
- Per month: a report over several months is split by the working hours
  in each month.
- Work center without a rate: hours are shown, costs are not counted,
  and a warning names the work center.
- Times in the database are UTC; the app converts to Dutch time.
- The Finance pages only read the tables storingen and vrije_dagen.
