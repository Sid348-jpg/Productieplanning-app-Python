NAME:          Rules - Stock value
BELONGS TO:    Skills/stock-value.md

RULES:
- Stock value per article = stock × cost price (Kostprijs from Bemet),
  not the sales price.
- Article group = the part of the article number before the first dot
  (F.1001 -> F, SP.12 -> SP). Without a dot: the letters at the start
  (M4004 -> M). No letters: "Overig".
- Amounts in the report like "€ 1.234,50": dots are thousands, comma is
  decimal (same as the LM_MAT import).
- Negative stock counts as 0 by default; with "Negatieve voorraad
  meetellen" it counts as negative (to be confirmed by the user).
- Articles with stock but without cost price are counted in a tile, so
  they can be fixed in Bemet.
- A new report replaces the previous one (no merging, no history).
- Source order: stored report (Finance) first, otherwise the LM_MAT
  import from Beheer.
- The Finance pages never write to the other tables (only to
  finance_gegevens).

OPEN QUESTIONS:
- Which Bemet report becomes the source, and with which columns?
- Should negative stock count or not?
- Should the stock value be kept per month (history) for a trend?
