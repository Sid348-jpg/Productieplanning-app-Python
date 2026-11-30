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
   of the operation.
2. The window "Order starten/stoppen" opens (in the middle of the
   screen).
3. Starting:
   - The machine defaults to the planned work center, but can be
     changed (e.g. during a breakdown or maintenance).
   - The start time is "now", but can be adjusted if the start was
     forgotten: in steps of 5 minutes or typed in (buttons -1 hour,
     -5 min, +5 min, Now).
   - If the date or time field is left empty, the shift buttons count
     from now, and Start shows a message to fill in the date and time
     (the window does not crash).
   - The operator clicks Start; the status becomes "In productie"
     (in production).
4. Stopping:
   - The operator clicks Stop.
   - Optional: checkbox "onbemand gelopen" (ran unattended) and the
     number of hours the machine ran unattended (e.g. at night).
   - The app always asks: "Is de order gereed?" (is the order complete?)
     - No: the order is paused and continues later; status becomes
       "Gestopt" (stopped).
     - Yes: the scrap window opens (see skill Scrap registration);
       after saving, the status becomes "Order Gereed" (order complete).
5. A stopped order can be started again later; every start and stop is
   stored separately.

INPUT:
- Machine (defaults to the planned work center)
- Start time (defaults to now, adjustable)
- Stop time (now)
- Checkbox ran unattended + number of unattended hours (optional)
- Answer to "Is de order gereed?" (yes/no)

OUTPUT:
- Starts and stops per operation in the database
- Status in the planning: In productie / Gestopt / Order Gereed
- Data for the PCE (time on the machine) and the Check tab

RULES:         see Rules/start-and-stop-orders.md

TECHNICAL:
- Storage: Supabase table "order_starts" (starts/stops per order, work
  center and machine; columns include onbemand and onbemand_uren; no
  unique constraint anymore so group C can run several orders at the
  same time; the check is done in the app)
- Window in the middle of the screen: CSS in app.py

FILES:
- components/order_actie.py    (window Order starten/stoppen)
- components/afkeur_popup.py   (opens after "complete? Yes")
- paginas/planning.py          (clicking a row opens the window)
- utils/status.py              (status from the starts/stops)

TESTED:
- Start, stop and "complete? Yes/No" work
- Status colors in the planning change accordingly
- Several orders at the same time on one Milling machine works
- Works on phone and tablet (window neatly in the middle)
