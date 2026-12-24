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
2. Page "Assemblageplanning" (menu heading Assemblage) has four tabs, each a
   pivot table with a total row and column:
   - Planning GW: per day, to produce
   - Planning THG: per day, to produce
   - Overzicht GW: per week, all open weeks, plus special paint (P.LAK)
   - Gereed GW: produced per day, chosen number of weeks back (default 4)
3. One search box filters all tabs.
- All tables are fixed: columns cannot be moved, resized or sorted, and the
  header row stays at the top while scrolling. The tick columns stay
  on the left when scrolling sideways.
- Planning GW and THG have four tick boxes before the customer name, in this
  order: Bouw (gaan bouwen, blue), Spuit (spuiten, purple), Afb. (afbouwen,
  orange), Klaar (green). The row gets that colour, for everyone.
- Who may tick: the administrator, and users with "Mag assemblage afvinken"
  (Gegevensbeheer > Gebruikers).
- Database: run sql/2026-12-assemblage-vinkjes.sql once. Before that the
  page shows no tick boxes.

INPUT:  Bemet export "Calc WerkVB" (CSV, semicolons, columns by name).
OUTPUT: table `gegevens`, name "assemblage"; ticks in `assemblage_status`.

FILES:
- paginas/assemblage.py
- utils/assemblage.py
- utils/assemblage_opslag.py (ticks)
- components/assemblage_tabel.py (fixed table)
- sql/2026-12-assemblage-vinkjes.sql
- paginas/beheer.py (import)
- tests/test_assemblage.py

NOTE: users with assigned pages only see it after the administrator gives
them the page in the tab Gebruikers.
