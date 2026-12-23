# Assembly planning (Assemblageplanning)

NAME:          Assembly planning
CATEGORY:      Planning
STATUS:        New; to be tried in the test app

GOAL:
See per week which orders still have to be assembled.

USERS:
- Administrator: imports the export
- Colleagues: view the planning (view only)

HOW IT WORKS:
1. The administrator opens Gegevensbeheer > Importeren > "Assemblageplanning
   importeren", chooses the Bemet CSV export "Calc WerkVB" and presses
   Importeren. The previous planning is replaced.
2. Page "Assemblageplanning" (menu heading Assemblage) shows the order lines
   grouped: "Te laat" first, then per week of the delivery date (Leverdatum).
3. Search on article, description, customer or order number; filter on
   product group.
4. Each line: article, description, quantity, made (if any), delivery date,
   customer, production number.

INPUT:  Bemet export "Calc WerkVB" (CSV, semicolons, columns by name).
OUTPUT: table `gegevens`, name "assemblage".

FILES:
- paginas/assemblage.py
- utils/assemblage.py
- paginas/beheer.py (import)
- tests/test_assemblage.py

NOTE: users with assigned pages only see it after the administrator gives
them the page in the tab Gebruikers.
