NAME:          Rules - Start screen (Dashboard)
BELONGS TO:    Skills/start-screen.md

RULES:
- The Dashboard is the start page after logging in.
- All buttons are large, have a drawing and are clickable over the
  whole card.
- Order starten and Order stoppen: machine group -> machine ->
  Productieplanning filtered on that machine (group and machine set).
- Machine groups and machines are the same as in the planning (groups
  A to E from data/bewerkingsplaatsen.py); DR0042 and DR0043 are shown
  per machine, both open the planning of their work center.
- Machine drawings are the same as on Wekelijks onderhoud.
- Voorraad opens Voorraadbeheer, Onderhoud opens Wekelijks onderhoud,
  Storing opens Storingen & onderhoud.
- The page reads nothing from the database (must stay instant).
- In the planning, a machine chosen on the Dashboard stays in the
  Machine list even when nothing is planned on it; choosing another
  machine group resets the Machine filter to "Alle machines".
