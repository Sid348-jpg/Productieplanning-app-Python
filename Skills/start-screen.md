NAME:          Start screen (Dashboard)
CATEGORY:      Overview
APP VERSION:   Python / Streamlit
STATUS:        New (branch claude/production-dashboard-redesign-8mu17g),
               to be tested on the test app (phone/tablet)

GOAL:
A simple start page for the shop floor with large, clickable buttons
with a drawing, so an operator gets to the right place in one or two
taps. The key figures that used to be on the Dashboard are now on the
page "Kengetallen" (see skill Dashboard).

USERS:
- Everyone who is logged in (operators, administrator)

HOW IT WORKS:
1. After logging in the app opens the page "Dashboard" (menu heading
   Overzicht, first page).
2. Five large buttons, each with a drawing:
   - Order starten (green play button)
   - Order stoppen (red stop button)
   - Voorraad      -> page Voorraadbeheer
   - Onderhoud     -> page Wekelijks onderhoud
   - Storing       -> page Storingen & onderhoud (breakdowns and
                      planned maintenance)
3. Order starten / Order stoppen:
   - step 1: choose the machine group (A Draaien, B Eisele - Emag,
     C Frezen, D Vertanden - Kasto - Boren, E Overige), each with a
     machine drawing;
   - step 2: choose the machine (all machines of that group, each with
     its drawing; DR0042 and DR0043 are shown per machine: Sprint
     65-2/65-3, Star SR38-1/SR38-2);
   - the Productieplanning opens with the filters Machinegroep and
     Machine already set to that machine, with the hint "Order starten
     op <machine>: tik op de regel van de order."; tapping a row opens
     the usual window Order starten/stoppen.
   - "Terug" goes back one step.
4. The signal lamp on the machine drawings is green for Order starten
   and red for Order stoppen (it shows the chosen action, not the
   maintenance status).
5. After going to another page, the Dashboard starts at the main
   screen again.

INPUT:
- Taps only; no data is read from the database.

OUTPUT:
- Opens the chosen page; for start/stop the planning filtered on the
  chosen machine.

RULES:         see Rules/start-screen.md

TECHNICAL:
- The whole card is clickable: an invisible button lies over the card
  (same trick as the tiles on Kengetallen).
- Steps are kept in session_state (dash_actie, dash_groep) and changed
  in button callbacks, so a tap needs only one rebuild.
- Choosing a machine stores session_state.planning_keuze (groep,
  plaats, machine, actie); the planning reads it once and sets its
  selectboxes (keys planning_groep, planning_machine).
- Machine drawings: components/machine_tekening.py (the same as Weekly
  maintenance; added: wassen, brootsen, afpersen, boren for group E).
  Button drawings: components/dashboard_iconen.py.

FILES:
- paginas/startscherm.py         (the page)
- utils/startscherm.py           (groups, machines per group, drawing)
- components/dashboard_iconen.py (drawings of the large buttons)
- components/machine_tekening.py (machine drawings)
- paginas/planning.py            (filters set from the Dashboard)
- utils/menu.py, app.py          (menu; Dashboard is the start page)

TESTED:
- tests/test_startscherm.py: groups, machines per group (Sprints and
  Stars per machine), drawing per machine, steps main screen -> group
  -> machine -> back, machine choice stored for the planning.
- Speed test (example data): opens in about 0.1 s, built once, 0
  database queries.
- Not yet tested on a real phone/tablet.
