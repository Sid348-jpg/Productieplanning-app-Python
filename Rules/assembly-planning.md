# Rules - Assembly planning

BELONGS TO: Skills/assembly-planning.md

Same rules as the Power Query of the Excel "Draaitabel Assemblage".

- To produce = Seriegrootte - Geproduceerd. Open = not 0 and status not D, E
  or X.
- GW: article P.GW, P.GXP, P.HKK, P.VDL., P.MW120, P.HO16001100;
  description TW1, TW2 or KL300 0.8; P.FH./P.DL./P.CT. with description GW.
- THG: only article numbers starting with P.THG40.L, P.THG30.2.L, P.THG30.3.L,
  P.THG30.R, P.THG40.R, P.THG25, P.THG55, P.THG76, SP.THG24S or SP.THG49S
  (upper or lower case). Not P.THG30.RB.
- Never in GW or THG: .BVM., .KAB., P.GXP10.DE.01, P.LAK.
- Special paint: article P.LAK.
- Week = ISO week of "Productie gereed"; the day columns use Leverdatum.
- Planning tabs: overdue, this week and the weeks after it: GW 4 weeks,
  THG 4 weeks.
- Overzicht GW and Overzicht THG: all open weeks. A quantity cell gets the
  status colour only if all orders in it have the same status; otherwise it
  stays white. Totals and special paint are not coloured; neither is print.
- Planning GW has narrow quantity columns; week and delivery date are on two
  lines in the header.
- Gereed GW: to produce = 0, from the chosen number of weeks back.
- PM+TWS = column "Tandwielset (TWS)" and the chosen potentiometer value.
- Tables are fixed (no moving, resizing or sorting columns); header and tick columns stay put.
- GW tick order: Bouw, Spuit, Afbouw, Gereed.
- Not painted (no Spuit tick): article numbers starting with P.KL300,
  P.HO, P.MW, P.GWM or P.GXP (upper or lower case).
- Print: A3 landscape, one tab per PDF, same rows and totals as on screen;
  header row repeats on each page, and if the days/weeks do not fit side by
  side the table continues in a next block with the same text columns.
- Print of Planning GW and THG: always exactly one A3 page; if too large,
  the whole print is scaled down.
- All colleagues may view; only the administrator imports.
- Bemet export (sql/bemet-calc-werkvb.sql): status above 5 and "Productie
  gereed" from 01-01-2026, no end date.
- Years: at import the app keeps the current and the next year, by "Productie
  gereed" (not date of sale: sold in 2026 for 2027 stays in). This moves along
  every year. The previous year is kept too, so unfinished orders do not
  disappear at the turn of the year.
- Automatic import: only the newest "WerkVB" CSV counts; an empty or wrong
  file never replaces the planning.
- marcin.kurian@degierdrivesystems.com: the page opens on Planning THG
  (same tabs, same order). Everyone else: Planning GW.
- GW ticks: Bouw, Spuit, Afbouw, Gereed. THG ticks: Start (stored as
  'bouwen') and Gereed (stored as 'klaar'). Stored values: bouwen, spuiten,
  afbouwen, klaar.
- Gereed means: completely finished, on the pallet for logistics.
- Ticks: one per order line (production number + article), ticking another
  replaces it, unticking removes it. They stay after a new import.
- Ticked Gereed is reported by push notification (Rules/push-notifications.md).
- Only the administrator and users with "Mag assemblage afvinken" may tick
  (also enforced by Row Level Security).
