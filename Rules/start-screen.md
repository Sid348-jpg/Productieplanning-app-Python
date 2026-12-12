NAME:          Rules - Start screen (Dashboard)
BELONGS TO:    Skills/start-screen.md

RULES:
- The Dashboard is the start page after logging in.
- All buttons are large, have a drawing and are clickable over the
  whole card.
- Order starten and Order stoppen: machine group -> machine ->
  Productieplanning filtered on that machine (group and machine set).
- Machine groups and machines are the same as in the planning (groups
  A to F from data/bewerkingsplaatsen.py); DR0042 and DR0043 are shown
  per machine, both open the planning of their work center.
- Machine drawings are the same as on Wekelijks onderhoud.
- Voorraad opens Voorraadbeheer, Onderhoud opens Wekelijks onderhoud,
  Storing opens Storingen & onderhoud.
- The page only reads the (cached) table storingen, for the red lamp of
  machines with a breakdown or maintenance that has started at Order starten
  (same rule as Weekly maintenance); if that fails the lamps stay green.
  Must stay instant.
- In the planning, a machine chosen on the Dashboard stays in the
  Machine list even when nothing is planned on it; choosing another
  machine group resets the Machine filter to "Alle machines".
- Switching between the steps (main screen, machine group, machine) never
  asks the server: all steps are in the page and shown with CSS (#).
- The steps after the main screen stay in the container of height 1
  (key dg_schermen) so they never flash on screen while loading.
- Card shape (border, padding) is inline in the card, not only in the CSS,
  so nothing jumps when the CSS arrives.
- Voorraad, Onderhoud and Storing are real links (work without the
  script); the script only makes them a quick in-app navigation and must
  leave the phone menu closed.
- Drawing for WAS001/WAS002 (Wassen) is a dishwasher.
- Order stoppen (button and steps) is only shown to users with
  mag_stoppen (session_state.mag_stoppen); see Rules/login-and-user-roles.md.
