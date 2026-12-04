NAME:          Rules - Overhead costs
BELONGS TO:    Skills/overhead-costs.md

WHAT IS OVERHEAD:
- All costs per year that do not belong to one machine or operator:
  indirect staff, housing (office, canteen, warehouse), general energy,
  IT and software, insurance, advice and certification, sales and
  marketing, fleet, general factory resources, general staff costs,
  office and other.
- NOT in the overhead (already in the machine hourly rate, otherwise
  counted twice): floor area under the machines, electricity of the
  machines, maintenance / tools / insurance / other costs per machine,
  depreciation and interest of the machines, operators (tab Personeel).

FORMULAS:
- Empty amounts count as 0. Amounts per year, in euros excluding VAT.
- Indirect employee wage cost per year = same formula as tab Personeel
  (4-week salary × 13, + shift allowance, + holiday pay over the base
  wage, + employer costs over all of it). No productive hours needed.
- Department total = amount filled in for the department + wage costs of
  its employees (both count; warning when both are filled in).
- Employees with an unknown department: "Zonder afdeling", spread over
  machine hours.
- Employees follow the distribution of their department.
- Distribution per line (chosen by the user):
  - "Machine-uren": counts in the overhead amount per year of the
    machine hourly rate (spread over the productive hours of all
    filled-in work centers, see machine-hourly-rate).
  - "Materiaal": material surcharge % = material overhead ÷ purchase
    value of material per year × 100. No purchase value -> no %.
- Standard distribution: purchasing, warehouse and logistics, racks and
  incoming freight on "Materiaal"; everything else on "Machine-uren".
  The user can change it per line.

TAKING OVER (choice of the user: a button, not automatic):
- "Overnemen in machine-uurtarief" sets "Overhead als bedrag per jaar"
  (tab 1) to the machine-hours total and saves. It does not change the
  overhead method; with "Percentage" the page asks to choose "Bedrag per
  jaar" or "Beide".
- Without "Overnemen" the amount in tab 1 stays as it was (can still be
  typed by hand).

STORAGE:
- Saved with the machine hourly rate (row "machine_tarieven", key
  "overhead"); only the agreed email addresses may read and write.
- Names and salaries of indirect staff are personal data: a personnel
  number may be used instead of a name. Never put real names, salaries
  or amounts in code, tests or docs.

OPEN QUESTIONS (ask the user, do not assume):
- Material surcharge: used in the cost price per article (next step);
  over which material value exactly (purchase value or cost price from
  Bemet)?
- Should sales / management costs later get their own surcharge on the
  cost price (instead of machine hours)?
