NAME:          Dashboard
CATEGORY:      Overview
APP VERSION:   Python / Streamlit (previously also in React)
STATUS:        Python version: to be built (page contains only the
               title "Dashboard"). React version: worked with tiles.
               Note: paginas/dashboard.py now contains more (tiles,
               downtime); this skill still needs to be checked against it.

NOTE:          This page is called "Kengetallen" in the menu (heading
               Overzicht); it is not the start page. The start page
               "Dashboard" is the floor plan (Skills/floor-plan-machining.md).

GOAL:
One page with the key figures in tiles. One click on a tile takes
you to the page with the details.

USERS:
- Administrator and colleagues: see at a glance how things stand

HOW IT WORKS (as intended):
1. The user opens the page "Kengetallen" (menu heading Overzicht).
2. The Dashboard shows tiles with the key figures (new style, see Skills/layout-mobile-and-hosting.md): white
   tiles with round corners, border in the color of the figure; "PCE
   per route" is a white card.
   One of them is "Overgeslagen stappen" (skipped steps, everyone; see
   skill Skipped steps).
3. The user clicks a tile and goes to the matching page.
4. Below the tiles is the block "PCE per route" (only complete orders:
   all planned operations and Inboeken filled in) with a period filter
   (1 maand / 3 maanden / 6 maanden, default 1 maand):
   - the total PCE of all orders in the routes and the number of orders;
   - one row per route, with the steps one after the other:
       Route 1  Invoer order - Wachten op materiaal - Draaien
                - Parkeerplaats vertanden - Vertanden - Parkeerplaats wassen
                - Wassen - Parkeerplaats gereed controle - Inboeken
       Route 2  Invoer order - Wachten op materiaal - Draaien - Brootsen
                - Parkeerplaats wassen - Wassen
                - Parkeerplaats gereed controle - Inboeken
       Route 3  Invoer order - Wachten op materiaal - Draaien
                - Parkeerplaats wassen - Wassen
                - Parkeerplaats gereed controle - Inboeken
       Route 4  Invoer order - Frezen - Parkeerplaats wassen - Wassen
                - Parkeerplaats gereed controle - Inboeken
       Route 5  Invoer order - Frezen - Afpersen - Inboeken
       Route 6  Invoer order - Wachten op materiaal - Emag / Eisele
                - Parkeerplaats wassen - Wassen
                - Parkeerplaats gereed controle - Inboeken
   - left the route with its number of orders and the PCE of the route;
   - machine steps show their PCE (green/orange/red as on the PCE page);
   - steps without a machine (Invoer order, Wachten op materiaal,
     Inboeken) show the average duration in working days;
   - parking steps (Parkeerplaats vertanden / wassen / gereed controle,
     light blue) show the average time the order stood on that kind of
     spot on the floor plan ("gem. op plek", in working days);
   - between the steps, before every machine step: a De Gier red arrow
     with the average waiting time in working days (all steps are
     arrows that join up);
   - a step that is missing for some orders of the route (e.g. washing
     not started/stopped in the app, or no "Productie gereed" date for
     Inboeken) shows an orange warning "x van y orders ...".

INPUT:
- Data from the other pages (orders, stock, planning, scrap, PCE,
  check)

OUTPUT:
- Tiles with key figures, clickable to the detail page

RULES:         see Rules/dashboard.md

TECHNICAL:
- Menu and navigation: st.navigation in app.py
- PCE per route: utils/pce_route.py (uses bereken_pce from utils/pce.py
  and the date "productie_gereed" from the table orderhistorie)
- Speed: calculations are remembered for 15 minutes with the data
  version as part of the key (utils/opslag.py: ONTHOUDEN, data_versie,
  nieuwe_versie); a change in the app raises the version so the
  dashboard is recalculated right away. The PCE tile and PCE per route
  share pce_per_order; the period choice is a fragment (only that block
  reloads). Tested in tests/test_onthouden.py.

FILES:
- paginas/dashboard.py    (the Dashboard page)
- utils/pce_route.py      (PCE per route: steps, routes, parking steps
                           (plek_duren), HTML)
- app.py                  (menu and navigation)
- utils/menu.py           (page names; tile titles use the same names:
                           Productieorders, Machinebenutting,
                           Non-conformiteiten, Gereedschap test)

TESTED:
- In the React version: clickable tiles including the Scrap tile,
  worked on phone and tablet.
- PCE per route: tests/test_pce_route.py (step per work center, route
  recognition, score per step and route, missing washing times,
  period filter) and screenshots with made-up example orders.
- Not yet checked with the real data.

TO BUILD (Python version):
- Take over the tiles from the React version (including the Scrap tile)
- Make tiles clickable to the matching page
- PCE tile (average PCE)
- Open checks tile (number from the Check tab)
