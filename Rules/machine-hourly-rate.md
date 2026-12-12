NAME:          Rules - Machine hourly rate
BELONGS TO:    Skills/machine-hourly-rate.md

FORMULAS (standard method for machine hourly rates; to be confirmed by
the user, see OPEN QUESTIONS):
- Machine hourly rate = total machine costs per year ÷ productive hours
  per year.
- Costs per year:
  - Depreciation = (purchase price − residual value) ÷ service life
    (linear). No service life -> 0 and a warning.
  - Interest = (purchase price + residual value) ÷ 2 × interest %
    (average tied-up capital).
  - Space = floor area (m²) × cost per m² per year.
  - Energy = power (kW) × average load % × productive hours × price per
    kWh.
  - Maintenance, tools and consumables, insurance, other costs: amount
    per year as filled in.
- Productive hours per year:
  - filled in manually (> 0): that number
  - otherwise: WeekCapa × working weeks per year × expected utilization %
  - otherwise unknown: no rates, warning "Productieve uren onbekend"
- Wage costs per employee (tab Personeel; rules confirmed by the user):
  - base wage = gross 4-week salary × 13 (periods per year)
  - shift allowance = base wage × shift allowance %
  - holiday pay = base wage × holiday pay % (only over the base wage,
    not over the shift allowance)
  - employer costs = (base wage + shift allowance + holiday pay) ×
    employer costs %
  - total per year = all of the above
  - per hour = total ÷ productive hours of that employee (per person,
    without holidays, sickness, public holidays and breaks)
  - employee without productive hours: does not count in the group,
    warning
- Wage cost per hour per machine group (A-F and "Zonder groep") =
  total wage costs of the employees in the group ÷ their total
  productive hours (weighted by hours, not a plain average).
  No employees in the group -> 0.
- Operator per hour = wage cost per hour of the machine group of the
  work center × operator per machine hour (1 = one operator per
  machine, 0.5 = one operator for two machines, 0 = unattended).
  Operator per machine hour > 0 but no wage cost -> warning.
- Overhead is kept separate from the wage cost (otherwise it is counted
  twice). The user chooses:
  - "procent": (machine hourly rate + operator) × overhead %
  - "bedrag": overhead amount per year ÷ productive hours of ALL work
    centers that are filled in = the same amount per machine hour
  - "beide": both added up
  - The amount per year can come from the overhead calculator (tab 3,
    button "Overnemen"; see Rules/overhead-costs.md).
- Integral cost price per hour = machine hourly rate + operator +
  overhead. This is the main result (De Gier makes its own product).
- Sales rate (optional, off by default) = integral cost price × (1 +
  profit %).
- Value per hour = sales rate if switched on, otherwise integral cost
  price.
- Expected value = productive hours × value per hour.
- Realized value = booked hours (AO_TIJDR, last 52 weeks present in the
  import) × value per hour. Old work centers are converted to the
  current ones (DR0041 -> DR0042 etc., same as Benutting).

INPUT RULES:
- Empty or invalid values count as 0.
- Residual value higher than purchase price -> warning.
- Only work centers with at least one value filled in are shown in the
  result.
- Amounts in euros excluding VAT.

EXCEL (download and upload; confirmed by the user):
- The download contains all input currently on the page, also unsaved
  changes.
- Uploading adds to the page, it never removes anything:
  - empty cells are ignored (they do not erase a value);
  - rows are matched on name (Personeel, Overhead medewerkers), cost
    item (Overhead kosten), department (Overhead afdelingen) or work
    center (Bewerkingsplaatsen), ignoring upper/lower case; new rows are
    added;
  - a field that is empty on the page is filled in;
  - a field that already has a different value is only replaced after
    the user approves ("Akkoord: vervangen en aanvullen"); otherwise
    "Alleen aanvullen" keeps the current value.
- A missing sheet is skipped. Unknown work centers, unknown rows in
  Algemeen and invalid values are skipped with a warning. Old work
  centers are converted to the current ones (same as Benutting).
- Read data is not saved until "Opslaan" is clicked.
- The Excel contains salaries: only for the agreed people (see below).

STORAGE:
- Staff data (names and salaries) is personal data: only the
  agreed email addresses can see it; a personnel number may be used instead of a
  name. Never put real names or salaries in code, tests or docs.
- Only the agreed email addresses may read and write (table
  finance_gegevens, Row Level Security; see login-and-user-roles).
- Saving replaces the previous version (no history).

OPEN QUESTIONS (ask the user, do not assume):
- Depreciation on purchase price or on replacement value?
- DR0042 and DR0043 are two machines each: fill in combined values for
  the work center, or split per machine?
- Should the realized hours come from AO_TIJDR (booked hours) or from
  start/stop times (Start and stop orders)?
- Working weeks per year and expected utilization: which values?
- Overhead amount per year: spread over the productive hours of the
  filled-in machines only (current choice), or over all capacity?
