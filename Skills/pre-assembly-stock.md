# Pre-assembly stock (Voormontage)

NAME:          Pre-assembly stock
CATEGORY:      Planning
STATUS:        New; to be tried in the test app

GOAL:
Keep the assembly department's own stock of pre-assembled parts (e.g. for
KL300) that are not stock articles in Bemet.

USERS:
- Administrator and users with "Mag assemblage afvinken" (e.g. Maeve): book
  and manage articles
- Colleagues with the page assigned: view

HOW IT WORKS:
Page "Voormontage" (menu heading Assemblage), three tabs:
- Voorraad: one card per article with the stock (red below the minimum),
  search box and "Alleen onder minimum". "Boeken" opens a window: Gebouwd
  (optional production date), Gebruikt or Geteld.
- Historie: built per week and all bookings of the last 8 weeks.
- Artikelen (only who may book): add an article (number, description,
  current count, minimum, push notification) or change one; unticking
  "In gebruik" hides it.
- A push notification is sent when a booking drops the stock below the
  minimum (per article on/off).
- Database: run sql/2026-12-voormontage.sql once. Before that the page only
  says it is not set up.
- Secret for notifications (Streamlit Cloud): NTFY_KANAAL_VOORMONTAGE
  (make one with tools/ntfy_kanaal/kanaalnaam.py voormontage).

INPUT:  entered by hand in the app.
OUTPUT: tables `voormontage_producten`, `voormontage_mutaties`, view
        `voormontage_voorraad`; push notification (ntfy).

FILES:
- paginas/voormontage.py
- utils/voormontage.py (rules, notification)
- utils/voormontage_opslag.py
- sql/2026-12-voormontage.sql
- tests/test_voormontage.py

NOTE: users with assigned pages only see it after the administrator gives
them the page in the tab Gebruikers.
