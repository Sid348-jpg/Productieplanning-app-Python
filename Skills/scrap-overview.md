NAME:          Scrap overview
CATEGORY:      Quality
APP VERSION:   Python / Streamlit (previously also in React)
STATUS:        Done and working (local and online)

GOAL:
See how much scrap there is, what causes it and what it costs: per order,
per machine (work center) and per machine group. This shows which
machines or causes need attention.

USERS:
- Administrator and colleagues: view the overview
- Administrator: can edit or delete registrations

HOW IT WORKS:
1. The user opens the page "Non-conformiteiten" (menu heading Kwaliteit; via the menu or the Non-conformiteiten tile on
   the Dashboard).
2. If the user may read the old scrap lists (Excel, table
   afkeur_historie), a choice "Gegevens" appears at the top:
   "Gereedmeldingen (app)" (default), "Oude afkeurlijsten (Excel)" or
   "App en Excel samen". The rest of the page works the same for all
   three. "Samen" counts Excel only up to the day of the first app
   registration (see the rules), so nothing is counted twice.
3. At the top are the filters:
   - machine group (or all groups)
   - work center (or all machines)
3. Below that is a summary of the selection: total produced, total
   scrap, scrap % and scrap cost.
4. Below that, the orders are grouped per article number: one
   expandable block per article (not per machine), showing the number
   of orders, scrap, scrap % and scrap cost of that article. Articles
   with the highest scrap cost come first; 30 at a time, with a
   "Toon meer" button for the rest.
5. Opening an article shows a card per production order (newest
   first): order number, work center, operator, good, scrap, scrap %,
   cost, a bar with blocks and the scrap causes. The card border has
   the colour of the scrap % (green / orange / red).
6. When an order has measurement reports, its card has a button
   "Meetrapport (n)" that opens a window to open or download them.

INPUT:
- Scrap registrations (from the scrap window)
- Cost price per article (from the LM_MAT import, completed with the
  obsolete articles from LM_MAT_VERVALLEN)
- Machine groups and work centers (fixed list)

OUTPUT:
- Summary per selection (all machines, per group or per machine)
- Per article: cards per production order with scrap, cost and causes
- Measurement reports to open from the order card

RULES:         see Rules/scrap-overview.md

TECHNICAL:
- Data: Supabase table "afkeur_registraties"
- Old scrap lists: table "afkeur_historie" (see
  Skills/import-scrap-history-excel.md), converted with
  utils/afkeur_historie.py (historie_als_registraties)
- Measurement reports: Supabase bucket "meetrapporten"
- Cost price: stock from table "gegevens" (LM_MAT import); article
  numbers are compared without dots, spaces and letter case

FILES:
- paginas/afkeur.py            (the Scrap page)
- data/bewerkingsplaatsen.py   (groups for the filters)
- data/afkeur_oorzaken.py      (names of the causes)
- utils/opslag.py              (loading stock/cost price)

TESTED:
- Filters on group and work center work
- Summary, scrap % and cost are correct
- Measurement reports can be opened
