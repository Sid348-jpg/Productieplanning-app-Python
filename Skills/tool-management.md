NAME:          Tool management (Gereedschapsbeheer)
CATEGORY:      Production
APP VERSION:   Python / Streamlit
STATUS:        Step 1 built (holders, location, search, move); needs
               sql/2026-12-gereedschapsbeheer.sql; not yet tested with the
               real database. Counters are not built yet.

GOAL:
The milling shop can see where each assembled holder (holder + tool) is
and with which dimensions.

USERS:
- Everyone who has the page: search and move holders
- Administrator and users with "Mag houders toevoegen en wijzigen"
  (Beheer > Gebruikers): add, change and delete holders

HOW IT WORKS:
1. Menu Verspaning > "Gereedschapsbeheer".
2. Tab "Zoeken en verplaatsen": filter on text (holder number, tool code,
   description), kind, location, diameter and minimum gauge length
   (uitsteeklengte). Choose a holder to move it, change it or see the last
   10 moves.
3. Tab "Nieuwe holder" (only with the right): holder number, taper,
   clamping, kind, tool code, diameter, corner radius, gauge length, total
   length, teeth, description (empty: taken from the tool catalogue) and
   location.

PLANNED (not built):
Counters per assembled tool, added when an operation is reported complete:
pieces, milled path (mm per piece) and cutting time (path / feed), with
history when the tool is replaced.

FILES:
paginas/gereedschap_beheer.py, utils/houders.py,
sql/2026-12-gereedschapsbeheer.sql, tests/test_houders.py
