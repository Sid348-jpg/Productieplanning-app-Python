NAME:          Rules - Time check (setup time and cycle time)
BELONGS TO:    Skills/time-check.md

RULES:
- Only the administrator (BEHEERDER_EMAIL) sees the page.
- Units never mixed: setup time always in minutes, cycle time always in
  seconds per piece. In the weekly load (WB_WEEKBEZ) both are in
  minutes; the cycle time is converted (x 60).
- Only registrations with a filled-in setup time or cycle time count
  (also registrations that are not "gereed").
- Planned time: first what was stored with the registration; if that is
  missing, from the current weekly load (order + work center). A value
  of 0 counts as not filled in. If neither is known: "-".
- Grouped per setter (insteller, chosen in the scrap window) and
  article number. The operator (who filled in the scrap) is shown for
  information only, not used for grouping.
- Registrations without a setter (from before the field existed) are
  grouped under setter "Onbekend".
- Per setter and article number: averages of actual and planned
  times; the difference is calculated only over registrations where
  both actual and planned are known.
- Difference % = (actual - planned) / planned x 100. Positive = slower
  than planned.
- Colors: up to +5% (or faster) green, up to +20% orange, above +20%
  red (GRENS_GROEN and GRENS_ORANJE in utils/tijden.py).
- Default period: last 12 months, based on the date of the
  registration.
