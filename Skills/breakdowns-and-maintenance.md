NAME:          Breakdowns and maintenance
CATEGORY:      Production
APP VERSION:   Python / Streamlit (only in the Python version)
STATUS:        Done and working (local and online, also phone/tablet)

GOAL:
Record when a machine is down because of a breakdown (unplanned
downtime) or maintenance (planned downtime). The app uses this for the
status of orders, the capacity in the planning and stopping running
orders, and shows how much downtime there has been.

USERS:
- Reporters (email addresses in STORING_MELDERS): report, update and
  delete
- Everyone who is logged in: views the reports

HOW IT WORKS:
1. The user opens the page "Storingen" (🛠️).
2. At the top are three tiles: unplanned downtime (days), planned
   downtime (days) and the number of open reports.
3. Filters: period (Dit jaar, Deze maand, Deze week, Alles = this year,
   this month, this week, all), machine group and work center.
4. The reporter clicks "+ Stilstand melden" (report downtime) and fills
   in:
   - work center; for DR0042/DR0043 also the machine (one of the two
     or "Beide" = both)
   - type: Ongeplande stilstand (Storing = breakdown) or Geplande
     stilstand (Onderhoud = maintenance)
   - cause (list depends on the type) and description
   - start time, and optionally already the end time (e.g. planned
     maintenance)
   - reported by, status (Open / In behandeling / Opgelost = open /
     in progress / resolved)
   - photos and files (e.g. technician's report)
5. After reporting: running orders on that machine are stopped
   automatically and the statuses in the app are refreshed right away.
6. Reports are shown as cards under "Open meldingen" (open reports) and
   "Afgesloten meldingen" (closed reports, Opgelost). With "Bijwerken"
   (update) a report can be changed, closed or deleted.

INPUT:
- Reports from the reporters
- List of work centers and machines (data/bewerkingsplaatsen.py,
  data/machines.py)
- Running orders (order_starts)

OUTPUT:
- Table storingen in Supabase (type, status, start/end, machine, cause,
  description, reported by, photos)
- Photos/files in Supabase storage "storingsfotos"
- Stopped running orders
- Used by: status on Planning/Orders/Stock, capacity in the Production
  planning, the lines "Nu in storing/onderhoud" above the planning,
  downtime on the Dashboard

RULES:         see Rules/breakdowns-and-maintenance.md

TECHNICAL:
- Report window and update window: st.dialog
- Status and capacity: utils/status.py (_stilstanden, _nu_in_storing,
  _onderhoud_in_week, beschikbaar_deel, stilstand_nu)
- Working time: utils/werktijd.py
- Statuses are remembered for 5 minutes; wis_status_cache() after every
  change

FILES:
- paginas/storingen.py          (page, report, update, stop orders)
- utils/status.py               (status and capacity from the reports)
- data/machines.py              (machines per work center)
- data/bewerkingsplaatsen.py    (groups and order)
- paginas/planning.py           (lines "Nu in storing/onderhoud")

TO VERIFY (skill written afterwards from the code):
- Reporting, updating, closing and deleting work
- Running orders are stopped on an open report
- Status Storing/Onderhoud appears in the planning
- Completed maintenance no longer shows 🔧
