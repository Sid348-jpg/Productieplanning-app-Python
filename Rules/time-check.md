NAME:          Rules - Time check (setup time and cycle time)
BELONGS TO:    Skills/time-check.md

RULES:
- Washing: cycle time (seconds per piece) = processing time / number of
  washed products. Processing time = all runs (start until stop) of
  that order on that work center added up, without subtracting breaks
  or non-working time; runs without a stop time do not count. Setup
  time is stored as 0 (counts as not filled in, so only the cycle time
  is compared; and the operation still counts in the PCE). No time or
  number: no cycle time.
- Several orders washed at the same time on one machine: each order
  keeps its full washing time in the cycle time (not split).
- Only the administrator (BEHEERDER_EMAIL) sees the page (menu
  Verspaning; not assignable to colleagues) and the Dashboard counter.
- Units never mixed: setup time always in minutes, cycle time always in
  seconds per piece. In the weekly load (WB_WEEKBEZ) both are in
  minutes; the cycle time is converted (x 60).
- Only registrations with a filled-in setup time or cycle time count
  (also registrations that are not "gereed").
- Planned time: first what was stored with the registration; if that is
  missing, from the current weekly load (order + work center). A value
  of 0 counts as not filled in. If neither is known: "-".
- One operation = article number + work center (bewerkingsplaats):
  counting, average, signal, advice and "Aangepast in Bemet" are per
  operation, never mixed. The counters count articles.
- Grouped per operation (cards, 30 at a time), last made at the
  top; registrations new to old. Setter and operator are shown per registration.
- Registrations without a setter (from before the field existed) show
  setter "Onbekend".
- Average difference per operation: only over registrations where both
  actual and planned are known.
- "Laatste 3 orders": the 3 newest registrations, always at the top,
  not filtered. Card color = biggest difference of that registration.
- "Aanpassen in Bemet" comes right after it: one red card that folds
  open, one line per operation inside, also not filtered.
- "Alle artikelnummers": 3 cards visible (EERSTE_ARTIKELEN), the rest
  under "Meer artikelen (N)"; with a search term or a filter other than
  the default, all results show directly (30 at a time).
- Article window: the 3 newest registrations shown, older ones under
  the fold-out line "Oudere registraties (N)" (NIEUWSTE_IN_VENSTER).
- Difference % = (actual - planned) / planned x 100. Positive = slower
  than planned.
- Colors: up to +5% (or faster) green, up to +20% orange, above +20%
  red (GRENS_GROEN and GRENS_ORANJE in utils/tijden.py).
- Default period: last 12 months, based on the date of the
  registration.
- Signal "Bemet aanpassen", per operation and separately for setup and
  cycle time, both directions (slower and faster), over registrations
  with actual and planned: the last 2 each deviate more than 10%, or
  the last one deviates more than 25% (BEMET_* in utils/tijden.py).
  The signal ignores the page filters.
- Advice: the middle value (median) of the last 3 actual times; with
  2 the average of those 2, with 1 that value.
- "Aangepast in Bemet" (only the administrator): afterwards only
  registrations after that moment count for that operation and time.
  Rows without a work center (older) count for all operations of the
  article. A green confirmation shows that it is saved.
- Push notification (NTFY_KANAAL_TIJDEN) only when the registration
  just saved deviates itself and gives a signal; never blocks saving.
