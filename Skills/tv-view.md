NAME:          TV view (TV-weergave)
CATEGORY:      Overview / planning and production
APP VERSION:   Python / Streamlit
STATUS:        Built; not yet tried on a real TV, phone or tablet

GOAL:
Look at the floor plan on a TV, pc, tablet or phone without being able to
change anything.

USERS:
- Everyone who got the page "TV-weergave" (Beheer > Gebruikers) and the
  administrator. An account with only this page suits a TV in the workshop.

HOW IT WORKS:
1. Menu Overzicht > TV-weergave: the same floor plan as the Dashboard.
2. Tap a machine or robot: status and order card. Tap a bin, pallet or
   pallet group: what lies there. Tap a rack: front view; tap a place in it.
3. The page reloads itself every 5 minutes; an open window stays open.
4. A Google TV has no built-in browser: cast a Chrome tab from a computer,
   or install a browser app on the TV.

INPUT:         the same data as the Dashboard (Skills/floor-plan-machining.md)
OUTPUT:        only viewing

RULES:         see Rules/tv-view.md

FILES:
- paginas/tv.py
- utils/plattegrond_gegevens.py (data shared with the Dashboard)
- utils/menu.py

TESTED:
- tests/test_tv.py: page and windows load, no buttons or input fields, also
  for the administrator. Tapping, reloading and layout on a real device are
  not tested.
