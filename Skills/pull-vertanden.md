NAME:          Pull to vertanden (Klaar om te vertanden)
CATEGORY:      Planning
APP VERSION:   Python / Streamlit
STATUS:        Built on branch planning-pull-vertanden; not yet in the test app

GOAL:
Shorten the waiting time between Draaien and Vertanden (the biggest
waiting time). The vertander pulls work from a list of orders whose
material is really there, instead of waiting for the planning (push).
Delivery dates stay safe: late operations always come first.

USERS:
- Operators of the vertanden machines (VT002, VT003, VT004): see the list
  and the pill; start the order from it.
- Everyone with the Productieplanning page: sees the pill.

HOW IT WORKS:
1. A bin with a production order is placed (by hand, or automatically after reporting the previous
   operation complete) on a parking place Vertanden
   (HALF-01..10, or P200-1..8 "Klaar voor P200") on the floor plan.
2. The planning gives the next operation of that order the pill
   "Materiaal ligt klaar" with how long it has been there (e.g. "2 d 3 u").
3. At the top of the group "D - Vertanden" is the block "Klaar om te
   vertanden": the operations whose material lies on the parking place,
   most urgent first (see rules). Tap a tile = window Order
   starten/stoppen, as everywhere in the planning.
4. When the bin is placed, one ntfy push notification goes out (same
   channel as Gereed product). While the bin stays, a reminder every 2
   days (vertand_herinnering.py, Task Scheduler, every working day at 7 h).

INPUT:
- Floor plan (bins on HALF- and P200- places, table verspaning_dragers)
- Weekly load, stock (as the Prio)

OUTPUT:
- Pill and block in the planning; ntfy notification and reminders

RULES:         see Rules/pull-vertanden.md

TECHNICAL:
- Since when: utils/plek_orders.py (plek_sinds_per_order)
- Order of the list: utils/prio.py (klaar_volgorde)
- Page: paginas/planning.py (teken_tegel, block "Klaar om te vertanden")
- Notification: utils/vertand_melding.py, vertand_herinnering.py

FILES:
- paginas/planning.py, utils/plek_orders.py, utils/prio.py
- utils/vertand_melding.py, vertand_herinnering.py, paginas/stellingen.py
- tests/test_pull_vertanden.py

TESTED:
- Automatic tests (tests/test_pull_vertanden.py): order of the list,
  since when, notification and reminder every 2 days (also weekend),
  planning page shows the block and the pill
- Not yet tried in the app with the real database or on a phone

TO VERIFY:
- Task Scheduler task for vertand_herinnering.py on the PC (check with
  tools/taakplanner/controleer_taken.ps1)
- Uitbesteding (UB): operations outside the house are reported complete
  and are not in the list; a separate place on the floor plan is still
  to be designed
