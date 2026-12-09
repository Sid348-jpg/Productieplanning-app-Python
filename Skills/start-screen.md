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
2. Six large buttons ("Order stoppen" only for users who may stop orders, see skill Login and user roles), each with a drawing:
   - Order starten (green play button)
   - Order stoppen (red stop button)
   - Gereedschap boeken (orange, end mill and insert): same steps as
     Order starten (machine group, then machine); after the machine the
     page "Gereedschap boeken" opens with only the orders of that machine
     (planned there or running there), where you pick the article number
     / PO, and the machine already chosen (see skill Tool costs per order)
   - Voorraad      -> page Voorraadbeheer
   - Onderhoud     -> page Wekelijks onderhoud
   - Storing       -> page Storingen & onderhoud (breakdowns and
                      planned maintenance)
3. Order starten / Order stoppen (each step shows at once, no loading):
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
   and red for Order stoppen (it shows the chosen action). Exception: at
   Order starten the lamp of a machine with a breakdown or (planned)
   maintenance that has started (from its start time) is red.
5. After going to another page, the Dashboard starts at the main
   screen again (no # in the address).

INPUT:
- Taps; only the table storingen is read (cached, see
  utils/status.py machines_stil_deze_week) for the red lamp.

OUTPUT:
- Opens the chosen page; for start/stop the planning filtered on the
  chosen machine.

RULES:         see Rules/start-screen.md

TECHNICAL:
- Speed: all steps (main screen, groups, machines) are in the page at once;
  switching steps happens in the browser, not on the server (0 messages
  to the server, about 30 ms). Which step is visible is decided by the
  part after the # in the address bar (CSS :target and :has). Anchors
  are empty fixed spans (id dg-starten, dg-starten-A, ...); cards and
  "Terug" are plain links to them; the browser Back button works too.
- The steps after the main screen sit in one container of fixed height 1
  (key dg_schermen): Streamlit loads st.html and its CSS slightly later
  than native elements, so without this all steps flashed on screen
  (page up to 8400 px) while loading. The CSS makes the container
  normal size as soon as a step is chosen.
- The main screen is one st.html block (loads at once, nothing shifts
  below it). The card shape is inline in the card (not in the CSS).
  Layout shift in the speed test: 0.13 (old Dashboard 0.35).
- Voorraad, Onderhoud and Storing are plain links (href /voorraad, ...)
  with data-dg-menu; a small script (st.html with
  unsafe_allow_javascript) clicks the matching link in Streamlit's own
  menu, so it is a quick in-app navigation (about 0.1 s). On a phone
  the menu would pop open, so the script keeps it hidden and closes it.
  Without the script the plain link still works (full page load).
- Only the last tap (a machine) goes to the server: an invisible
  button over the card sets session_state.planning_keuze (groep,
  plaats, machine, actie) and switches to the planning, which reads it
  once and sets its selectboxes (keys planning_groep, planning_machine).
- Machine drawings: components/machine_tekening.py (the same as Weekly
  maintenance; added: wassen = dishwasher, brootsen, afpersen, boren
  for group E). Button drawings: components/dashboard_iconen.py.

FILES:
- paginas/startscherm.py         (the page)
- utils/startscherm.py           (groups, machines per group, drawing)
- components/dashboard_iconen.py (drawings of the large buttons)
- components/machine_tekening.py (machine drawings)
- paginas/planning.py            (filters set from the Dashboard)
- utils/menu.py, app.py          (menu; Dashboard is the start page)

TESTED:
- tests/test_startscherm.py: groups, machines per group (Sprints and
  Stars per machine), drawing per machine (dishwasher), all steps and
  anchors are in the page, menu links, machine choice stored for the
  planning, planning opens filtered on the chosen machine.
- Browser test (iPhone and desktop, example data): switching steps 30 ms
  with 0 server messages; Voorraad/Onderhoud/Storing open in about 0.1 s
  without a full reload; the phone menu stays closed.
- Speed test (example data): built once, 0 database queries, layout
  shift 0.13 (old Dashboard 0.35); page never taller than the screen
  while loading.
- Not yet tested on a real phone/tablet.
