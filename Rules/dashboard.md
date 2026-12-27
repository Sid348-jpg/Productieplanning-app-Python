NAME:          Rules - Dashboard
BELONGS TO:    Skills/dashboard.md

RULES:
- Every tile is clickable and opens the matching page.
- The scrap % counts every part once per order (Rules/scrap-overview.md).
- Scrap tile shows: scrap %, quantity scrap and scrap cost (cost based
  on cost price).
- Tile "Overgeslagen stappen" (everyone): number of skipped group G/H/I
  steps in the last 30 days (red, green at 0) and how many in the last
  7 days; opens the PCE page (see Rules/skipped-steps.md).

RULES (PCE per route):
- The route of an order is recognized from its operations (work
  centers), in this order:
    Emag / Eisele (group B: DR001 Emag, ZG003 Eisele,
      ZG001 Behringer = the old Eisele)           -> route 6
    Vertanden (VT...)                              -> route 1
    Brootsen (BR...)                               -> route 2
    Frezen (FR..., group C) and Afpersen (AFPERS)  -> route 5
    Frezen only                                    -> route 4
    Draaien (group A or DR...)                     -> route 3
  Orders with none of these are not shown.
- Step per work center: WAS... = Wassen, AFPERS = Afpersen, BR... =
  Brootsen, VT... = Vertanden, FR.../group C = Frezen, group B =
  Emag / Eisele, group A or DR... = Draaien. Other work centers (e.g.
  Kasto, Donau) are not a step in a route.
- PCE of a step = processing time / (waiting time before the step +
  time on the machine) x 100%, the same formula as per operation on the
  PCE page. Several orders: sums first, then divide.
- PCE of a route = processing time / lead time of the whole order (same
  as the order PCE on the PCE page). Inboeken is not part of it.
- Invoer order = start of the order until "inkoop besteld"; Wachten op
  materiaal = "inkoop besteld" until "materiaal klaar" (the material
  delivery time). The material is ordered when the order is created, so
  this step is waiting, not ordering. Same values as the PCE page. Routes 4 and 5 (Frezen) have no
  Wachten op materiaal step (material is in stock).
- Inboeken = end of the last operation until the date "Productie
  gereed" from DO_ORDER (table orderhistorie), within the work schedule.
- Only complete orders are shown: every operation Bemet planned for the
  order (saved routes, group A to F, without CONT01) is started,
  stopped and reported complete with setup and cycle time in the app
  (washing: only started and stopped, see Rules/pce-calculation.md),
  and the order is "Productie gereed" in Bemet (step Inboeken). Orders
  not in the saved Bemet routes: all machine steps of the recognized
  route must be there. The number of incomplete orders is shown below
  the block; the PCE page still shows all orders.
- Parking steps: Parkeerplaats vertanden (HALF-..., P200-...) before Vertanden,
  Parkeerplaats wassen (GIET-..., WAS001-...) before Wassen, Parkeerplaats
  gereed controle (GEREED-...) after Wassen, before Inboeken (not in
  route 5, no washing). Duration = placed (bijgewerkt) until removed
  (weggehaald_op) of the bakken/pallets with that PO number, within the
  work schedule; several bakken on the same kind of spot: first placed
  until last removed. Numbers with the same part before the "/" are one
  order (as in the PCE). Only removed placements count, from the history
  of the last 90 days (HISTORIE_DAGEN). Orders without a placement do
  not count for that step and give no warning. The red waiting arrow
  before a machine step still shows the whole waiting time (the parking
  time is part of it).
- Waiting times and durations are averages in working days (14.75
  hours), only over the orders that have that step.
- Period: orders whose last operation stopped in the last 1, 3 or 6
  months (30, 91 or 182 days).
- Layout: every step and every waiting time is an arrow (chevron);
  the arrows join up. Steps without a machine are light grey, machine
  steps light red, waiting times De Gier red (#D0323A) with white text.
  A waiting-time arrow comes before every machine step.
- Washing must be started and stopped in the app (no completion report
  needed; processing time = time on the washing machine); orders
  without it are shown as a warning at the step Wassen.

RULES (speed):
- Data and heavy calculations are remembered for 15 minutes (ONTHOUDEN
  in utils/opslag.py). Changes made in the app (start/stop, complete,
  scrap, breakdown, imports and days off on Gegevensbeheer) raise the
  data version (data_versie / nieuwe_versie), so they show right away.
  Data that comes from outside the app (automatic import) shows within
  15 minutes; the administrator can use "Gegevens verversen".
- The PCE tile and "PCE per route" (1 maand) share one PCE calculation.
- The table orderhistorie is read once for both dates (InProductieDatum
  and Productie gereed).
- Choosing another period at "PCE per route" only reloads that block.
