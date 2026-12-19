NAME:          Rules - Import produced hours (AO_TIJDR)
BELONGS TO:    Skills/import-produced-hours-ao-tijdr.md

RULES:
- Only the administrator may import.
- Import a new file per week.
- Old weeks are always kept; a re-imported week replaces only that
  week.
- The file is UTF-16 with fixed column widths (no separator).
- Merged/discontinued work centers are converted the same way as for
  the weekly load: DR0041 → DR0042, FR006 → FR001, FR007 → FR002, FR008 → FR003 (old app codes), VT001 → VT005,
  VS001 → VS002.
- Utilization % = produced hours / WeekCapa x 100%
  (WeekCapa = capacity in hours per week from the fixed list of work
  centers).
- The produced hours are on the Utilization page and, per order via the
  Calculatienummer, in the PCE (see Rules/pce-calculation.md); not in the
  Production planning.
