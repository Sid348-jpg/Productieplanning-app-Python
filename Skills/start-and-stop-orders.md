NAME:          Start and stop orders
CATEGORY:      Production
APP VERSION:   Python / Streamlit (previously also in React)
STATUS:        Done and working (local and online, also phone/tablet)

GOAL:
Operators report in the app when they start and stop an operation, and
on which machine. This shows which machine is working on which order,
and the actual times are available for the PCE calculation.

USERS:
- Colleague/operator: starts and stops orders
- Administrator: can do the same, and sees the data in PCE and Check

HOW IT WORKS:
1. The operator opens the Production planning and clicks/taps the row
   of the operation. Shortcut: on the Dashboard (floor plan) tap the
   machine, then Order starten or Order stoppen; the planning opens
   filtered on that machine (see skill Dashboard - floor plan machining).
2. The window "Order starten/stoppen" opens (in the middle of the
   screen).
3. Starting:
   - The machine defaults to the planned work center, but can be
     changed (e.g. during a breakdown or maintenance). All machine
     groups (A to F) are in the list.
   - Work centers with two machines (DR0042 = Sprint 65-2 and
     Sprint 65-3, DR0043 = Star SR38-1 and Star SR38-2): the operator
     must choose the machine itself (shown as e.g.
     "DR0042 - Sprint 65-2"), so each machine can run its own order.
   - The start time is "now", but can be adjusted if the start was
     forgotten: in steps of 5 minutes or typed in (buttons -1 hour,
     -5 min, +5 min, Now).
   - If the date or time field is left empty, the shift buttons count
     from now, and Start shows a message to fill in the date and time
     (the window does not crash).
   - If an earlier step in machine group G, H or I (Wassen, Afpersen, Brootsen) of the same
     order was not started in the app, a red warning shows; the operator
     must start that step first or fill in a reason (see skill Skipped
     steps).
   - The operator clicks Start; the status becomes "In productie"
     (in production).
4. Stopping:
   - The operator clicks Stop.
   - Optional: checkbox "onbemand gelopen" (ran unattended) and the
     number of hours the machine ran unattended (e.g. at night).
   - The app always asks: "Is de order gereed?" (is the order complete?)
     - No: the operator must fill in how many products were made on
       this operation (0 is allowed). The operator first chooses what
       is filled in: the total made on this operation so far (all
       stops together), or only the number made this time. Earlier
       reported stops are shown. Then "Stop order (niet gereed)"; the
       order is paused and continues later; status becomes "Gestopt"
       (stopped), shown with the number made, e.g. "Gestopt 120/500"
       (made / series size) in the Production planning and on the
       Stock page.
     - Yes: the scrap window opens (see skill Scrap registration); for
       washing (WAS001/WAS002) a short window with only the number of
       products and the operator name (no scrap, no setup time);
       after saving, the status becomes "Order Gereed" (order complete).
5. A stopped order can be started again later; every start and stop is
   stored separately.

INPUT:
- Machine (defaults to the planned work center; for DR0042/DR0043 the
  operator picks Sprint 65-2/65-3 or Star SR38-1/SR38-2)
- Start time (defaults to now, adjustable)
- Stop time (now)
- Checkbox ran unattended + number of unattended hours (optional)
- Answer to "Is de order gereed?" (yes/no)
- With No: number of products made (total so far or only this time)

OUTPUT:
- Starts and stops per operation in the database
- Status in the planning: In productie / Gestopt / Order Gereed
  (Gestopt with the number made, e.g. "Gestopt 120/500")
- Data for the PCE (time on the machine) and the Check tab

RULES:         see Rules/start-and-stop-orders.md

TECHNICAL:
- Storage: Supabase table "order_starts" (starts/stops per order, work
  center and machine; columns include onbemand, onbemand_uren and
  aantal_gemaakt (pieces made in that run, set when stopping with No,
  see sql/2026-12-aantal-gemaakt.sql); unique index
  een_order_per_machine allows one running order per machine, except
  for the milling machines FR001-FR005 (and old codes FR006-FR008) and
  the washing machines WAS001/WAS002, see
  sql/2026-12-wassen-meerdere-orders.sql)
- The machine column holds the work center code (e.g. DR004), or
  for DR0042/DR0043 the machine name (e.g. "Sprint 65-2"); the list
  of machines per work center is in data/machines.py
  (plaats_van_machine gives the work center back)
- Window in the middle of the screen: CSS in app.py

FILES:
- components/order_actie.py    (window Order starten/stoppen)
- components/venster.py        (keeps the window open on a reload)
- components/afkeur_popup.py   (opens after "complete? Yes")
- paginas/planning.py          (clicking a row opens the window)
- utils/status.py              (status from the starts/stops, number made)
- utils/tabel_stijl.py         (status pill, also "Gestopt 120/500")
- data/machines.py             (machines per work center, DR0042/DR0043)

TESTED:
- Start, stop and "complete? Yes/No" work
- Status colors in the planning change accordingly
- Several orders at the same time on one Milling machine works
- Several orders at the same time on WAS001/WAS002 (automatic test with
  example data; not yet tested on the live app)
- Works on phone and tablet (window neatly in the middle)
- Stop with No asks the number made and saves it (automatic test with
  example data; not yet tested on the live app)
- Two orders at the same time on DR0042 (one per machine) works
  (automatic test with example data; not yet tested on the live app)
