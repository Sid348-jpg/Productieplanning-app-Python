NAME:          Scrap registration
CATEGORY:      Production
APP VERSION:   Python / Streamlit (previously also in React)
STATUS:        Done and working (local and online)

GOAL:
When an operation is reported complete, record how many good and
scrapped parts were made, why there was scrap, who did the first-article
inspection, and store the measurement reports. The actual setup time
and cycle time are also entered here for the PCE.

USERS:
- Colleague/operator: fills in the scrap window when reporting complete
- Administrator: can edit or delete registrations

HOW IT WORKS:
1. The operator stops an order and answers "Ja" (yes) to
   "Is de order gereed?" (is the order complete?) (see skill Start and
   stop orders).
   Washing (WAS001/WAS002) does not get the scrap window but a short
   window "Wassen gereedmelden": only operator and number of washed
   products (+ "Order gereedmelden"); no scrap, no setup time, no
   first-article inspection, no setter, no measurement reports. The
   cycle time is calculated by the app (see skill Time check).
2. The scrap window opens (in the middle of the screen), with production
   order number, article number and work center already filled in.
3. The operator fills in:
   - operator name (drop-down list)
   - machine it was made on (for DR0042/DR0043 one of its two
     machines, e.g. Sprint 65-2; filled in from the start)
   - who did the first-article inspection
   - quantity good
   - scrap: one row per cause, each with a normal drop-down list
     ("Tik hier en kies een oorzaak") and a quantity; the button
     "Nog een oorzaak toevoegen" adds a row; empty rows are ignored
     (the causes belong to the machine group). Groups G, H and I (Wassen, Afpersen, Brootsen) have
     no fixed causes: the operator types a short description per row
     ("Wat was er mis?") with a quantity.
   - actual setup time in minutes
   - actual cycle time in seconds per piece
   - setter ("Insteller"): who set up the machine (drop-down list,
     a new name can be typed)
   - measurement reports: one or more files from the own device
4. The operator clicks Save ("Opslaan"). The window stays open (with
   everything already filled in) until Save or Cancel ("Annuleren"),
   also when the page reloads completely, e.g. after choosing a
   measurement report on a phone or tablet. It cannot be closed with a
   cross or by tapping next to it, so nothing is lost by accident.
   The fields are in a form: while filling in, the window does not
   reload (no flickering); the values are sent with a button. The
   total scrap is shown after "Nog een oorzaak toevoegen" or Save.
   After Save or Cancel the planning scrolls back to the machine group
   of the order.
5. The app stores the registration and uploads the measurement reports.
6. The operation gets the status "✅ Order Gereed" (order complete); in
   the planning the row turns grey and the article number is struck
   through.
   A forgotten measurement report can be added later: in the planning
   (click the completed row), on Non-conformiteiten (tap the order) or,
   for the administrator, in the tab Controle.
7. The administrator can remove a completion report from the planning
   (click the completed row, "Gereedmelding verwijderen"); the whole
   registration is then deleted.

INPUT:
- Operator name, machine, first-article inspection
- Quantity good
- Quantity scrap per cause
- Setup time (minutes) and cycle time (seconds per piece)
- Setter (insteller)
- Measurement reports (one or more files)

OUTPUT:
- Scrap registration in the database
- Measurement reports in online storage
- Status "Order Gereed" for the operation
- Data for the Scrap page, PCE and Check

RULES:         see Rules/scrap-registration.md

TECHNICAL:
- Registrations: Supabase table "afkeur_registraties"
  (including columns bewerkingsplaats, meetrapporten and insteller)
- Column insteller must be added once in Supabase:
  sql/2026-12-afkeur-insteller-en-tijden.sql (before this goes live,
  otherwise saving fails)
- Measurement reports: Supabase bucket "meetrapporten"
- Adding a report later: function meetrapport_bijvoegen, run
  sql/2027-01-meetrapport-bijvoegen.sql once in Supabase;
  utils/meetrapporten.py and components/meetrapporten.py
- Scrap causes per group: data/afkeur_oorzaken.py
- The window is kept open with components/venster.py (one open window
  at a time, drawn again on every page load; paginas/planning.py);
  Save and Cancel close it. The dialog has dismissible=False. Fields
  in st.form (enter_to_submit=False).
- Back to the machine group after Save/Cancel: session_state
  planning_scroll (work center), a small script in paginas/planning.py
  scrolls to the heading of that group.
- When saving, the planned setup time and cycle time from the weekly
  load are stored too (geplande_insteltijd_min, geplande_cyclustijd_sec),
  for the page Tijden (see Skills/time-check.md)

FILES:
- components/afkeur_popup.py   (the scrap window)
- data/afkeur_oorzaken.py      (causes per machine group A-D)
- components/order_actie.py    (opens the scrap window after "complete? Yes")
- paginas/planning.py          (keeps the scrap window open)
- components/venster.py        (keeps windows open)
- tests/test_afkeur_popup.py   (scrap rows, window stays open, save/cancel)

TESTED:
- Registration arrives in Supabase
- Uploading multiple measurement reports works
- Operation is struck through in the planning
