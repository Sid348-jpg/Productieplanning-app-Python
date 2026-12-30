# Assembly planning (Assemblageplanning)

NAME:          Assembly planning
CATEGORY:      Planning
STATUS:        New; to be tried in the test app

GOAL:
The same overview as the Excel "Draaitabel Assemblage - planning montage".

USERS:
- Administrator: imports the export
- Assembly: tick what they are building (right "Mag assemblage afvinken")
- Colleagues: view the planning

HOW IT WORKS:
1. The administrator opens Gegevensbeheer > Importeren > "Assemblageplanning
   importeren", chooses the Bemet CSV export "Calc WerkVB" and presses
   Importeren. The previous data is replaced.
   Automatic: auto_import.py on the PC reads the newest CSV with "WerkVB"
   in its name from C:\VSC\Data, if it changed since the last run.
2. Page "Assemblageplanning" (menu heading Assemblage) has five tabs, each a
   pivot table with a total row and column:
   - Planning GW: per day, to produce, this week and 4 weeks ahead (narrow
     quantity columns)
   - Planning THG: per day, to produce, this week and 4 weeks ahead (only the article series in the rules)
   - Overzicht GW: per week, all open weeks, plus special paint (P.LAK)
   - Overzicht THG: per week, all open weeks, THG articles
   - In both overviews a week quantity gets the colour of the ticks in the
     planning
   - Gereed GW: produced per day, chosen number of weeks back (default 4)
3. One search box filters all tabs.
- The page opens on Planning GW; for the users in THG_EERST
  (utils/assemblage.py) it opens on Planning THG.
4. Each tab has a button "Print op A3 (PDF)": a PDF on A3 landscape with the
   table of that tab (the search applies). Open the PDF and print it on A3.
   Planning GW and THG are always shrunk to fit on one page.
- All tables are fixed: columns cannot be moved, resized or sorted, and the
  header row stays at the top while scrolling. The tick columns stay
  on the left when scrolling sideways.
- Planning THG has two tick boxes before the customer name: Start (start
  order, blue) and Gereed (order ready, green). Start is only a mark;
  it does not start an order.
- Planning GW has four tick boxes before the customer name: in this
  order: Bouw (pre-assembly, blue), Spuit (painting, purple), Afbouw (final
  assembly, orange), Gereed (on the pallet for logistics, green). The row gets that colour, for everyone.
  Articles that are not painted (see the rules) have no Spuit box.
- Who may tick: the administrator, and users with "Mag assemblage afvinken"
  (Beheer > Gebruikers).
- On Planning GW and THG the article number can be tapped by everyone who
  sees the page: window with "Volg deze order" (see skill Follow orders).
- Database: run sql/2026-12-assemblage-vinkjes.sql once. Before that the
  page shows no tick boxes.

- Lines ticked "Gereed" are also sent as a push notification on Mon, Tue
  and Thu (see Skills/push-notifications.md).

INPUT:  Bemet export "Calc WerkVB" (CSV, semicolons, columns by name).
OUTPUT: table `gegevens`, name "assemblage"; ticks in `assemblage_status`.
        Ready or shipped lines: name "assemblage_afgehandeld" (for the
        customer app, see customer-orders.md).

FILES:
- paginas/assemblage.py
- utils/assemblage.py
- utils/assemblage_print.py (A3 PDF)
- utils/assemblage_opslag.py (ticks)
- components/assemblage_tabel.py (fixed table)
- sql/2026-12-assemblage-vinkjes.sql
- paginas/beheer.py (import)
- auto_import.py (automatic import)
- sql/bemet-calc-werkvb.sql (query of the Bemet export, runs in Bemet)
- tests/test_assemblage.py, tests/test_auto_import_assemblage.py

NOTE: users with assigned pages only see it after the administrator gives
them the page on the page Gebruikers.
