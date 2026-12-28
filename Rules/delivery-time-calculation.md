NAME:          Rules - Delivery time calculation (Levertijd berekenen)
BELONGS TO:    Skills/delivery-time-calculation.md

AGREED WITH THE USER:
- Machines may be planned up to 100% of the WeekCapa. Free hours =
  capacity minus planned hours, breakdowns, maintenance and days off.
- Orders with a 2nd operation or outsourcing always go first.
- "Datum nodig" is the date on which the order must be ready.
- "Datum nodig" empty or already passed: the stock decides. The further
  the article is under its minimum, the earlier its turn; orders with a
  2nd operation or outsourcing still go first.
- No fixed times: times come from the same Bemet data as the PCE and
  outsourcing. A missing time is never filled in: the order gets
  "Geen datum" and the page shows what is missing.
- An order starts as late as possible before the next machine; can it be
  ready earlier than wanted, then the whole chain starts later.
- Above the maximum WIP a new order first starts earlier (as close as
  possible to the wanted date, so it stays on time); only when there is
  no room earlier it moves to later.
  Maximum for the whole hall: 55 orders until the administrator saves
  another number (WIP_MAX_BEGIN). Vertanden (group D) has its own
  maximum: 25 (WIP_VERTANDEN_BEGIN). Saved empty = no limit.
- Access: administrator first, others only when the page is assigned.
- Nothing changes in Bemet.

HOW IT IS CALCULATED:
- Whole working days; each time is rounded up. The next step starts at
  the earliest on the working day after the previous one ends.
- One order uses at most one machine of a work center per day.
- Times are the median of real observations: invoer (start date to
  purchase ordered), materiaal (ordered to really received), wachten
  (stop to start of the next step, per pair of steps, measured in the
  app; missing pairs come from the produced hours: whole working days
  between the last booking and the first booking of the next step, per
  calculation number), uitbesteding (last booked operation before
  receipt to received; the purchase entry date is not used, it is often
  before the order is made). Inductie harden, Inzetharden and Verzinken
  each have their own time.
- End: 1 working day after the last operation (chosen by the user;
  "Productie gereed" in DO_ORDER is a planned date).
- Machines and hours come from earlier completed orders of the same
  article: production number -> calculation number -> produced hours.
  - An operation counts when at least half of those orders had it.
  - Hours: per piece, the median of the 3 orders with the most similar
    quantity, times the new quantity.
  - Machine: the one of the newest order (not a reserve machine if
    another one was used).
  - Orders started before the first booked week do not count.
  - Outsourcing: as in earlier orders, otherwise from the end of the
    article number (IH, CH, EZ); always after the last operation.
  - No linked earlier order: no date.
- WIP = orders on the floor per week, from the first machine start up to
  and including the last step (outsourcing included). Only orders with
  at least one machining step.
- WIP for Vertanden = started orders that still have to be gear cut: from
  the first machine start up to and including the last step in group D.
- Wanted date after the last planned week (26 weeks), no free hours or
  no room in the WIP: no date, the page shows the reason.
- Reserve machines and work centers without WeekCapa have no known
  capacity: such an order is incomplete. CONT01 is skipped.
- The last two weeks of the year (day shift only): half of the hours.
  Only on this page, not in the Production planning.
- Wassen and Afpersen are normal steps, but do not count as 2nd
  operation for the priority.
- Articles that do not go through machining (S., F.PM., F.MP.) are in
  their own tab, without delivery date and outside the calculation.
- OI_THROUGHPUT (Bemet lead time in working days) is only shown next to
  the calculated delivery time, never used in it.
- An order without known machines and hours gets no date.
- A file with production numbers is refused: those orders are already in
  the planning.
- On time = proposed date on or before the wanted date.

PROVISIONAL (to be confirmed by the user):
- Within a priority group: first the orders without a usable date and
  with stock under the minimum, then the earliest wanted date, then the
  orders without date and without shortage.
- OI_DATLASTINPRO is not used.
- Hours planned above the capacity move to the next weeks and use the
  free hours there.
- Measured waiting time includes the queue for the next machine, which
  the capacity calculation also counts: dates can be too late.
- An order whose old work center still is in the stored Bemet route
  after replanning counts as started in the WIP.
- BN001, BN002, BU001 and ZG002 have no step name, so no waiting time
  can be measured for them: an order there directly before or after
  another machine gets no date.
