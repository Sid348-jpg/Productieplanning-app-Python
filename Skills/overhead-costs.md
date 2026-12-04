NAME:          Overhead costs
CATEGORY:      Finance
APP VERSION:   Python / Streamlit (tab "3. Overhead" on the page
               Machine-uurtarief)
STATUS:        New; tested with example data, not yet with the real
               database or real figures

GOAL:
Add up all indirect costs per year (overhead): everything that does not
belong to one machine or operator. Per line the user chooses whether it
is spread over the machine hours (goes into the machine hourly rate) or
becomes a surcharge % on material (for the cost price per article later).

USERS:
- Administrator and agreed colleagues only (see login-and-user-roles)

HOW IT WORKS:
1. Open "Machine-uurtarief" (Finance) and choose tab "3. Overhead".
2. "Wat hoort er niet in?" lists what is already in the machine hourly
   rate (to avoid counting it twice).
3. "Kostenposten": editable table (rows can be added and deleted) with
   category, cost item, amount per year and distribution
   ("Machine-uren" or "Materiaal"). It starts with a standard list of
   items (housing, general energy, IT and software, insurance, advice and
   certification, sales and marketing, fleet, general factory, purchasing
   and warehouse, general staff costs, office and other) without amounts.
4. "Indirect personeel per afdeling": table of departments with an
   optional total wage cost per year and the distribution. Starts with
   standard departments (management, office, sales, purchasing, work
   preparation and engineering, quality, warehouse and logistics,
   technical service, production supervisors).
5. "Medewerkers (optioneel)": indirect employees with name or personnel
   number, department, gross 4-week salary, shift allowance %, holiday
   pay %, employer costs %. The app calculates their wage cost per year
   (same formula as tab Personeel).
6. "Materiaalverbruik": purchase value of material per year, to turn
   the material overhead into a surcharge %.
7. "Uitkomst overhead": tiles total / over machine hours / on material
   (with surcharge %), a table per category and a table per department
   (warning when a department has both an amount and employees).
8. "↪️ Overnemen in machine-uurtarief": puts the machine-hours total in
   "Overhead als bedrag per jaar" (tab 1) and saves everything. If the
   overhead method in tab 1 is "Percentage", the page says to choose
   "Bedrag per jaar" or "Beide". Tab 1 also shows the calculator total.
9. "💾 Opslaan" also saves the overhead calculator.

INPUT:
- Amounts and employees filled in by the user

OUTPUT:
- Totals on screen; overhead amount per year for the machine hourly
  rate (after "Overnemen"); material surcharge % (for later use)
- Stored: table finance_gegevens, row "machine_tarieven", key
  "overhead" = {"kosten": [{categorie, post, bedrag_per_jaar,
  verdeling}], "afdelingen": [{afdeling, bedrag_per_jaar, verdeling}],
  "medewerkers": [{naam, afdeling, salary fields}],
  "materiaal_per_jaar": ...}

RULES:         see Rules/overhead-costs.md

TECHNICAL:
- Calculation without database: utils/overhead.py (bereken_overhead,
  afdelingen_overzicht, standaard_overhead, STANDAARD_KOSTEN,
  STANDAARD_AFDELINGEN); wage formula from utils/tarief.py
  (loonkosten_persoon)
- No saved calculator yet: the standard list is shown

FILES:
- paginas/finance_uurtarief.py   (tab 3)
- utils/overhead.py              (calculation and standard lists)
- utils/tarief.py                (wage formula)

TESTED:
- tests/test_overhead.py: totals per distribution, empty amounts,
  surcharge %, department amount + employees, unknown department,
  staff follows the department's distribution
- tests/test_finance_paginas.py: tab shows the totals, "Overnemen"
  saves the amount in the machine hourly rate
- Page in the browser with example data (not with the real database)

TO VERIFY:
- With real figures; the material surcharge is not used yet (cost price
  per article follows)
