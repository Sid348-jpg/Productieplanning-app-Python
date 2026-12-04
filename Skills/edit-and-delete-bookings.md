NAME:          Edit and delete bookings
CATEGORY:      Management
APP VERSION:   Python / Streamlit
STATUS:        Built and tested with example data; in the test app, not yet
               tested with the real Supabase

GOAL:
Fix wrong bookings without working in Supabase: a wrong start or stop
time, an order started by mistake, a wrongly entered setup time or cycle
time, or an incorrect completion report.

USERS:
- Administrator: can edit and delete all bookings of an operation
- Colleague/operator: does not see this block

HOW IT WORKS:
1. The administrator taps a row in the Productieplanning; the window
   "Order starten / stoppen" opens.
2. At the bottom is the switch
   "Boekingen wijzigen of verwijderen (beheerder)". Turn it on.
3. The app shows all bookings of this operation (production order +
   work center), fresh from the database:
   - start/stop bookings: machine, operator, start, stop, unmanned
   - completion reports and scrap: good, scrap, setup time, cycle time,
     measurement reports
4. Each booking has two buttons:
   - Wijzigen: the fields appear, change them and press Opslaan
   - Verwijderen: first confirm with "Ja, verwijderen"
5. After saving or deleting, everyone sees the new state right away
   (status in planning, PCE, scrap, time check).

INPUT:
- Start/stop: machine, operator, start date and time, stopped yes/no,
  stop date and time, unmanned yes/no, unmanned hours
- Completion report: machine, operator, first-article inspection by,
  number good, scrap lines (cause + number), setup time (min), cycle
  time (sec), keep or remove measurement reports, completed yes/no

OUTPUT:
- Changed or deleted row in order_starts or afkeur_registraties
- Removed measurement reports are also deleted from storage

RULES:         see Rules/edit-and-delete-bookings.md

TECHNICAL:
- Tables: order_starts and afkeur_registraties (edit = update,
  delete = delete, by id)
- Measurement reports: bucket "meetrapporten" (remove)
- Supabase must allow the administrator UPDATE and DELETE on both tables
  and DELETE on the bucket (Row Level Security / storage policies)

FILES:
- components/boekingen_beheer.py  (the block with Wijzigen/Verwijderen)
- components/order_actie.py       (shows the block to the administrator)

TESTED:
- With a fake database: changing setup time, giving a running order a
  stop time, deleting a start/stop booking, deleting a completion report
  (measurement report deleted too) all worked.
- Not yet tested with the real Supabase (test app).
