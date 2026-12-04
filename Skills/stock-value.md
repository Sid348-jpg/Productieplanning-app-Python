NAME:          Stock value
CATEGORY:      Finance
APP VERSION:   Python / Streamlit (Finance section of the Productieplanning)
STATUS:        New; tested with example data, not yet with the real
               database. The final Bemet report is still to be decided.

GOAL:
See the value of the stock (stock × cost price), in total and per
article group, so it is clear where the money in stock is.

USERS:
- Administrator and agreed colleagues only (see login-and-user-roles)

HOW IT WORKS:
1. The administrator opens the page "Voorraadwaardering" (menu heading Finance).
2. Optional: "Voorraadrapport uit Bemet inlezen" (read stock report):
   choose the txt report from Bemet and click "Opslaan als
   voorraadrapport".
3. The page uses the stored stock report (Finance); if there
   is none, the LM_MAT import from Beheer (read only). The
   source and date are shown at the top.
4. Filters:
   - "Negatieve voorraad meetellen" (count negative stock)
   - article group: the start of the article number (F, P, S, M, ...);
     several can be chosen; empty = all
   - search on article number or description
   - "Alleen artikelen met voorraad" (only articles with stock)
5. Tiles: stock value, number of articles, articles with stock but
   without cost price; a note when there is negative stock.
6. "Per artikelgroep": bar chart and table with number of articles,
   value and share in %.
7. "Per artikel": table sorted by value (highest first), with download
   as CSV for Excel.

INPUT:
- Bemet stock report (txt) with the columns Artikel nummer, Voorraad and
  Kostprijs (Artikel Omschrijving optional), e.g. LM_MAT.txt
- Or: LM_MAT import from Beheer (table gegevens, row
  "voorraad")

OUTPUT:
- Stock value on screen and as CSV
- Stored report: table finance_gegevens, row "voorraadrapport"

RULES:         see Rules/stock-value.md

TECHNICAL:
- Reading the report and calculation without database:
  utils/voorraadwaarde.py (lees_voorraadrapport, artikelgroep, waarde,
  met_waarde, filter_artikelen, samenvatting_per_groep, controles)
- Column names that are recognized are at the top of
  utils/voorraadwaarde.py; add names there when the final report has
  other column names.

FILES:
- paginas/finance_voorraadwaarde.py (page)
- utils/voorraadwaarde.py      (reading and calculation)
- utils/finance_opslag.py      (Supabase)

TESTED:
- tests/test_voorraadwaarde.py: reading the report, errors for a wrong
  file, amounts, article groups, negative stock, filters, summary
- tests/test_finance_paginas.py: page loads, filter on group F works
- Page in the browser with example data

TO VERIFY:
- With the final Bemet report and the real database
