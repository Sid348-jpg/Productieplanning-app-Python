# Rules - Assembly planning

BELONGS TO: Skills/assembly-planning.md

Same rules as the Power Query of the Excel "Draaitabel Assemblage".

- To produce = Seriegrootte - Geproduceerd. Open = not 0 and status not D, E
  or X.
- GW: article P.GW, P.GXP, P.HKK, P.VDL., P.MW120, P.HO16001100;
  description TW1, TW2 or KL300 0.8; P.FH./P.DL./P.CT. with description GW.
- THG: article P.TH.
- Never in GW or THG: .BVM., .KAB., P.GXP10.DE.01, P.LAK.
- Special paint: article P.LAK.
- Week = ISO week of "Productie gereed"; the day columns use Leverdatum.
- Planning tabs: everything up to and including 2 weeks after this week
  (overdue included).
- Gereed GW: to produce = 0, from the chosen number of weeks back.
- PM+TWS = column "Tandwielset (TWS)" and the chosen potentiometer value.
- Tables are fixed (no moving, resizing or sorting columns); header and tick columns stay put.
- Tick order: Gaan bouwen, Spuiten, Afbouwen, Klaar.
- All colleagues may view; only the administrator imports.
- Ticks: one per order line (production number + article), ticking another
  replaces it, unticking removes it. They stay after a new import.
- Only the administrator and users with "Mag assemblage afvinken" may tick
  (also enforced by Row Level Security).
