NAME:          Rules - Utilization
BELONGS TO:    Skills/utilization.md

RULES:
- Utilization % = produced hours / WeekCapa x 100%.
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
- Colors (unchanged): green from 80%, orange from 50%, red below 50%,
  grey = no capacity. 5 blocks of 20% on the
  machine cards (rounded).
