NAME:          Machine hourly rate
CATEGORY:      Finance
APP VERSION:   Python / Streamlit (Finance section of the Productieplanning)
STATUS:        New; tested with example data, not yet with the real
               database or real figures

GOAL:
Calculate as accurately as possible the machine hourly rate
(machine-uurtarief) per work center (bewerkingsplaats): all costs of the
machine per year divided by the productive hours per year. On top of
that the integral cost price per hour (machine + operator + overhead),
optionally a sales rate with profit, and the expected and realized
value of the machine hours. De Gier makes its own product, so the
integral cost price is the main result.

USERS:
- Administrator and agreed colleagues only (see login-and-user-roles)

HOW IT WORKS:
1. The administrator opens the page "Machine-uurtarieven" (menu heading Finance).
2. "Hoe wordt het machine-uurtarief berekend?" explains the formulas,
   with a calculation example using made-up figures.
3. Tab "1. Algemene gegevens" (general data, for all work centers):
   - interest %, cost per m² per year, electricity price per kWh,
     working weeks per year, expected utilization of the capacity %
   - "Overhead": choose percentage, amount per year, or both, and fill
     in the matching field(s); the amount per year can be calculated in
     tab 3 and taken over with "Overnemen" (see overhead-costs)
   - "Verkooptarief (optioneel)": switch to show a sales rate with a
     profit %; off by default
4. Tab "2. Personeel" (staff): an editable table with one row per
   employee (rows can be added and deleted): name or personnel number,
   machine group (A-F or "Zonder groep"), gross 4-week salary, shift
   allowance %, holiday pay %, employer costs %, productive hours per
   year. Below it:
   - "Loonkosten per medewerker": base wage, shift allowance, holiday
     pay, employer costs, total per year and per hour per employee
     (warning for employees without productive hours)
   - "Loonkosten per machinegroep": number of employees, wage costs per
     year, productive hours and wage cost per hour per group
5. Tab "3. Overhead": overhead calculator, see Skills/overhead-costs.md.
   Tab "4. Gegevens per bewerkingsplaats": an editable table with one
   row per work center (filter on machine group; work centers without a
   group can be shown too). Per work center: purchase price, residual
   value, service life, floor area, power, average load %, maintenance,
   tools and consumables, insurance, other costs (all per year),
   productive hours (optional, manual) and operator per machine hour.
   A block can be pasted from Excel.
5a. "📊 Werken met Excel" (expander under the save button):
   - "⬇️ Download Excel": all input of the page as it is now (also unsaved
     changes), one sheet per part: Uitleg, Algemeen, Personeel, Overhead
     kosten, Overhead afdelingen, Overhead medewerkers, Bewerkingsplaatsen
     (all work centers, with group and WeekCapa for reference)
   - "Excel uploaden": reads such a file back and adds it to the page
     (see the rules for merging). If values differ from what is on the
     page, a list (sheet, row, field, now, in Excel) is shown with
     "✅ Akkoord: vervangen en aanvullen" or "Alleen aanvullen (niets
     vervangen)" (only shown when there is also something to add); without differences one button "📥 Inlezen"
   - after reading, the page shows the result as unsaved
     ("Excel ingelezen, nog niet opgeslagen"); "Opslaan" stores it,
     "↩️ Ingelezen Excel niet gebruiken" goes back
6. "💾 Opslaan" (save) stores the general data, the staff, the
   overhead calculator and all work centers.
7. Tab "5. Uitkomst" (result):
   - tiles: machine costs per year, expected value per year, realized
     value (booked hours of the last 52 weeks); value = hours × integral
     cost price (or × sales rate when that is switched on)
   - table per work center: productive hours and their source, costs per
     year, machine hourly rate, operator per hour, overhead per hour,
     integral cost price per hour, (sales rate), expected value, booked
     hours, realized value
   - "Opbouw per bewerkingsplaats": per cost item the amount per year and
     per hour, then operator, overhead and integral cost price, with
     warnings for missing or wrong data (also missing wage costs)

INPUT:
- General data and data per work center (filled in by the administrator)
- Work centers, groups and WeekCapa: data/bewerkingsplaatsen.py
- Booked hours per work center per week: AO_TIJDR import
  (Beheer; table gegevens, row "geproduceerd"; read only)

OUTPUT:
- Rates and income on screen
- Stored input: Supabase table finance_gegevens, row "machine_tarieven"
  (data = {"algemeen": {...}, "personeel": [{naam, groep, ...}],
  "overhead": {...} (see overhead-costs),
  "machines": {work center: {...}}})

RULES:         see Rules/machine-hourly-rate.md

TECHNICAL:
- Calculation without database: utils/tarief.py (bereken,
  bereken_alle, loonkosten_persoon, loon_per_groep, productieve_uren,
  kosten_per_jaar,
  gewerkte_uren_per_plaats, laatste_weken)
- Excel download, reading and merging: utils/tarief_excel.py
  (excel_bestand, lees_excel, samenvoegen, tekst_waarde); the file is
  only built when the download button is clicked. Read Excel that is not
  saved yet is kept in st.session_state.tarief_concept.
- Storage and reading: utils/finance_opslag.py (laad_finance, bewaar_finance,
  laad_planning)
- Table finance_gegevens: create once with sql/finance_gegevens.sql.
  Without the table the page still calculates, but saving is disabled
  and a warning is shown.
- Editor key contains the group filter: unsaved changes are lost when
  another group is chosen (the page says to save first).

FILES:
- paginas/finance_uurtarief.py         (page)
- utils/tarief.py               (calculation)
- utils/tarief_excel.py         (Excel download and upload)
- utils/finance_opslag.py       (Supabase)
- utils/opmaak.py               (euro and number formatting)
- data/bewerkingsplaatsen.py    (work centers, groups, WeekCapa)
- sql/finance_gegevens.sql      (table, agreed email addresses only)

TESTED:
- tests/test_tarief.py: calculation example, wage costs per employee
  (holiday pay not over shift allowance, no hours), wage per group
  weighted by hours, wage per machine group, operator factor, overhead as percentage / amount
  spread over all hours / both, sales rate only when switched on,
  productive hours (manual / WeekCapa / unknown), warnings, empty
  values, booked hours of the last weeks incl. old work centers
- tests/test_tarief_excel.py: download and read back gives the same
  data, empty cells add and erase nothing, new rows added, different
  values only replaced after approval, text values (5,5 / a / Beide / ja),
  wrong values and unknown work centers reported
- tests/test_finance_paginas.py: page loads with example data, saving works,
  warning without the table, read Excel shown as unsaved and saved,
  uploaded Excel with only changed values asks for approval, same Excel
  gives "Niets nieuws gevonden"
- Page in the browser with example data (not with the real database)

TO VERIFY:
- With the real database (table finance_gegevens and Row Level Security)
- Real figures per machine (see open questions in the rules)
