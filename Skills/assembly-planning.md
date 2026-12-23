# Assembly planning (Assemblageplanning)

NAME:          Assembly planning
CATEGORY:      Planning
STATUS:        New; to be tried in the test app

GOAL:
The same overview as the Excel "Draaitabel Assemblage - planning montage".

USERS:
- Administrator: imports the export
- Colleagues: view the planning (view only)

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
4. Each tab has a button "Print op A3 (PDF)": a PDF on A3 landscape with the
   table of that tab (the search applies). Open the PDF and print it on A3.
   Planning GW and THG are always shrunk to fit on one page.

INPUT:  Bemet export "Calc WerkVB" (CSV, semicolons, columns by name).
OUTPUT: table `gegevens`, name "assemblage".

FILES:
- paginas/assemblage.py
- utils/assemblage.py
- utils/assemblage_print.py (A3 PDF)
- paginas/beheer.py (import)
- tests/test_assemblage.py

NOTE: users with assigned pages only see it after the administrator gives
them the page in the tab Gebruikers.
