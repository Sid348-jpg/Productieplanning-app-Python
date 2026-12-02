NAME:          Rules - Tool testing (Gereedschap testen)
BELONGS TO:    Skills/tool-testing.md

RULES:
- Operations: Draaien (turning), Frezen (milling), Vertanden (gear
  cutting).
- Field "diameter": for turning the workpiece diameter, for milling the
  cutter diameter (mm).
- All cutting data are optional. If a value needed for a calculation is
  missing (or 0), that result shows "-".
- A test can only be saved with a supplier and a tool type or tool
  code.
- A new supplier is added to the supplier list on saving (same name,
  ignoring upper/lower case, is not added twice).
- Only the administrator can mark a test as benchmark.
- A benchmark applies per article number + operation. There is at most
  one benchmark per article number + operation; marking a new one
  switches off the old one. Tests without an article number share one
  benchmark per operation. (To be confirmed by the user: per article
  number + operation, per operation + tool type, or per machine.)

FORMULAS:
- Spindle speed n (rpm) = vc x 1000 / (pi x D)
- Milling feed rate vf (mm/min) = fz x z x n
- Machining time per piece (sec):
  - Turning: L / (f x n) x 60
  - Milling: L / vf x 60
  - Gear cutting: not calculated yet
- Chip volume Q (cm3/min):
  - Turning: vc x f x ap
  - Milling: ap x ae x vf / 1000
- Volume per piece (cm3): a value entered by hand always wins;
  otherwise
  - Turning: pi x D x ap x L / 1000 (approximation; exact would be
    pi x (D - ap) x ap x L / 1000, about 3% less in the example;
    to be decided by the user)
  - Milling: ap x ae x L / 1000
- Pieces per cutting edge: tool life in pieces as entered; tool life in
  minutes = minutes x 60 / machining time (or the measured cycle time
  if the machining time cannot be calculated).
- Total volume per cutting edge (cm3): with tool life in minutes
  Q x minutes; otherwise pieces per cutting edge x volume per piece.
- Tool cost per piece (EUR) = price / number of cutting edges /
  pieces per cutting edge (no number of cutting edges = 1).
- Difference with benchmark (%) = (value - benchmark) / benchmark x 100.
  For machining time and cost per piece lower is better (green when
  negative); for Q and volume higher is better.
