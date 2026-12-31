NAME:          Rules - Utilization
BELONGS TO:    Skills/utilization.md

RULES:
- Three figures per machine and in the total:
  - Belading % = planned hours / WeekCapa x 100%
  - Benutting % = produced hours / WeekCapa x 100%
  - Planbetrouwbaarheid % = produced hours / planned hours x 100%
  Blocks and meters stop at 100%; above 100% the % itself stays.
- Planned hours of a week that has started or is over are the hours kept
  at the import (Rules/import-weekly-load-wb-weekbez.md), not the
  planning of now (finished operations leave the planning). A future
  week uses the planning of now.
- No planbetrouwbaarheid ("-") for a future week, for a week of before
  the planning was kept, or when nothing was planned.
- Backlog (achterstand) = all planned hours of the planning of now in
  weeks before the current week (not only the week before), without the
  operations reported complete in the app (Order Gereed). Shown only
  for the current week: in the total and per machine as "Achterstand x
  u" with "belading incl. achterstand" (planned + backlog / capacity).
  Backlog is never added to a week's own belading.
- Weeks in the choice: all weeks with produced hours, the current week
  and the next 8 weeks that have planning. Default: the current week.
- Shown per work center (machine), not added up per machine group;
  with the filter the machines can be viewed per group.
- Merged/discontinued work centers: DR0041 counts toward DR0042,
  VT001 toward VT005, VS001 toward VS002 (WeekCapa 120), FR006, FR007, FR008
  (old app codes) toward FR001, FR002, FR003.
- AFPERS belongs to group H (Afpersen); WAS001/WAS002 to G (Wassen), BR001 to I (Brootsen).
- Reserve machines (currently DR003 Sprint 50, "reserve": True in
  data/bewerkingsplaatsen.py): shown per machine as normal with %, but
  in the totals (Total selection and dashboard tile) only the produced
  hours count, not the capacity. The total can then go above 100%:
  that means the reserve was really needed.
- In the Production planning (capacity table) a reserve machine counts
  with 0 hours of capacity: everything planned on it is extra and
  weighs on the group. Per machine it is shown as "reserve" on its
  card.
- Utilization is only on this page, not in the Production planning.
- Colors: belading blue, benutting green, planbetrouwbaarheid orange
  (same on the meters, blocks and explanation). 5 blocks of 20% per
  figure (rounded). The card border is neutral.
- The lamp on the machine drawing is the status of the Dashboard (storing
  red, onderhoud blue, in productie green, gestopt dark blue, else grey), for
  a work center with two machines the worst of both.
