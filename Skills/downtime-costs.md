NAME:          Downtime costs
CATEGORY:      Finance
APP VERSION:   Python / Streamlit (Finance section of the Productieplanning)
STATUS:        New; tested with example data, not yet with the real
               database

GOAL:
Show in euros what downtime costs: breakdowns (unplanned) and
maintenance (planned), per month, per work center and per report, so
it is clear which machines and causes cost the most money.

USERS:
- Administrator and agreed colleagues only (see login-and-user-roles)

HOW IT WORKS:
1. The administrator opens the page "Stilstandkosten" (menu heading Finance).
2. Filters:
   - period: Dit jaar, Deze maand, Laatste 12 maanden, Alles
   - rate per hour ("Tarief per uur"): integral cost price (machine +
     operator + overhead), machine + operator, or machine hourly rate
     only
   - machine group
3. Tiles: total downtime costs, breakdown costs and maintenance costs
   (each with the working hours of downtime).
4. Warning for work centers with downtime but without a rate (they do
   not count in the costs yet).
5. "Per maand": bar chart per month, breakdown (red) and maintenance
   (grey) separately.
6. "Per bewerkingsplaats": rate per hour, hours and costs of breakdown
   and maintenance, total; most expensive first.
7. "Per melding": every report with start, end ("nog open"), work
   center, machine (DR0042/DR0043), type, cause, working hours and
   costs; filter on type.

INPUT:
- Reports from the page Storingen (table
  storingen: bewerkingsplaats, machine, soort, oorzaak, status,
  start_tijd, eind_tijd); read only
- Days off (table vrije_dagen, utils/vrije_dagen.py); read only
- Rates per work center from the page Machine-uurtarief (table
  finance_gegevens, row machine_tarieven)
- Work schedule: data/werktijden.py

OUTPUT:
- Overview on screen (nothing is written)

RULES:         see Rules/downtime-costs.md

TECHNICAL:
- Calculation without database: utils/stilstand.py (lokale_tijd,
  aandeel_machines, stilstand_regels, met_kosten, per_plaats,
  per_maand, periode_start)
- Working time within the schedule: utils/werktijd.py (rooster_minuten)
- Rates: utils/tarief.py (tarieven_uit_opslag)
- Reading tables: utils/finance_opslag.py (laad_tabel)

FILES:
- paginas/finance_stilstandkosten.py (page)
- utils/stilstand.py           (calculation)
- utils/werktijd.py, data/werktijden.py (working time)
- data/machines.py             (machines per work center)

TESTED:
- tests/test_stilstand.py: times to Dutch time, only working time,
  weekend and days off do not count, open report until now, future
  maintenance does not count yet, period cut-off, half for one machine
  of DR0042, costs per report and per work center, no rate, split per
  month
- tests/test_finance_paginas.py: page loads with example data, changing the
  rate works
- Page in the browser with example data

TO VERIFY:
- With the real reports and real rates
