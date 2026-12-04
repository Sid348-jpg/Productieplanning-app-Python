NAME:          Dashboard
CATEGORY:      Overview
APP VERSION:   Python / Streamlit (previously also in React)
STATUS:        Python version: to be built (page contains only the
               title "Dashboard"). React version: worked with tiles.
               Note: paginas/dashboard.py now contains more (tiles,
               downtime); this skill still needs to be checked against it.

GOAL:
One start page with the key figures in tiles. One click on a tile takes
you to the page with the details.

USERS:
- Administrator and colleagues: see at a glance how things stand

HOW IT WORKS (as intended):
1. After logging in, the user opens the page "Dashboard".
2. The Dashboard shows tiles with the key figures.
3. The user clicks a tile and goes to the matching page.

INPUT:
- Data from the other pages (orders, stock, planning, scrap, PCE,
  check)

OUTPUT:
- Tiles with key figures, clickable to the detail page

RULES:         see Rules/dashboard.md

TECHNICAL:
- Menu and navigation: st.navigation in app.py

FILES:
- paginas/dashboard.py    (the Dashboard page)
- app.py                  (menu and navigation)
- utils/menu.py           (page names; tile titles use the same names:
                           Productieorders, Machinebenutting,
                           Non-conformiteiten, Gereedschap test)

TESTED:
- In the React version: clickable tiles including the Scrap tile,
  worked on phone and tablet.
- In the Python version: nothing to test yet.

TO BUILD (Python version):
- Take over the tiles from the React version (including the Scrap tile)
- Make tiles clickable to the matching page
- PCE tile (average PCE)
- Open checks tile (number from the Check tab)
