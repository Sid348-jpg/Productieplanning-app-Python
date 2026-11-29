NAME:          Dashboard
CATEGORY:      Overview
APP VERSION:   Python / Streamlit (previously also in React)
STATUS:        The Python source contains dashboard tiles and navigation.
               Live behavior and deployment still need independent verification.

GOAL:
One start page with the key figures in tiles. One click on a tile takes
you to the page with the details.

USERS:
- Administrator and colleagues: see at a glance how things stand

HOW IT WORKS (as implemented in source):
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

TESTED:
- The earlier React version was reported to have clickable tiles.
- Python dashboard behavior has not been independently tested in this review.

CURRENT SOURCE:
- Includes orders, planning, utilization, scrap, PCE and downtime tiles;
  the checks tile is shown to administrators.
- Tiles with a target page navigate on click; tiles without one do not.
- Figures and navigation still require verification against an authorized
  running app and representative data.
