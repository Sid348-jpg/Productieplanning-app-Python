NAME:          Rules - Import everything from one report (APP_EXPORT)
BELONGS TO:    Skills/import-app-export.md

RULES:
- Checks before anything is stored: all five parts present, every line
  exactly 21 fields, no unknown part, no empty result list, dates and
  numbers in the expected form. On an error nothing from the file is
  stored.
- If the stored list of obsolete articles is empty, the stock and the
  list are not stored (the other parts are). Otherwise obsolete
  articles would end up in the stock.
- Obsolete article: the description starts with "vv" (any case, so
  "VVD" too), or it is already in the stored list. The list is only
  extended and updated, never shortened. No filtering on article group.
- Orders page: only articles starting with F or S and status 8.
- Order history: only F and P, all statuses.
- Assembly planning: only P and SP. Not taken over from this file while
  APP_EXPORT_ASSEMBLAGE is False: the report holds more orders than
  Calc WerkVB, so more would become visible in the planning and the
  customer app.
- Purchasing: material with Besteld = N is skipped (Datum ingevoerd
  counts as order date in the PCE). For outsourcing (3012, 3070) those
  lines stay. Cost type 3011 is not used.
- Outsourcing lines are sorted before the keys are made (purchase
  order number, date entered; without number last), so that the number
  in the key does not change between exports.
- Weekly load numbers have 4 decimals and hours from time registration
  2, as in the separate exports.
- Produced hours: the report holds whole weeks (this and the two
  previous); a week in the file replaces that week in the app.
- A warning is logged when the newest change in the weekly load is
  older than 2 days: press Verversen in Bemet and export again.
- Trial mode stores nothing from this file. Real mode always skips the
  txt files that the report replaces (also when APP_EXPORT.xlsx is
  missing; that is logged as an error), so an old txt file never
  overwrites newer data. A skipped file counts as processed.
- Real mode refuses APP_EXPORT.xlsx when it is more than a day older
  than one of those txt files.
- Real mode refuses the whole file when its orders, weekly load or
  stock hold less than 50% of the lines now in the app (half-filled
  report). If the drop is real, upload a txt export on Beheer first.
- Outsourcing: after storing, an open line in the app whose order is in
  the file but whose key is not, is closed (never deleted).
