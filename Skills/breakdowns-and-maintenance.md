NAME:          Breakdowns and maintenance
CATEGORY:      Production
APP VERSION:   Python / Streamlit (only in the Python version)
STATUS:        Done and working (local and online, also phone/tablet)

GOAL:
Record when a machine is down because of a breakdown (unplanned
downtime) or maintenance (planned downtime), or that something is wrong
with a machine while it keeps running (melding = report, orange). The app uses this for the
status of orders, the capacity in the planning and stopping running
orders, and shows how much downtime there has been.

USERS:
- Reporters (email addresses in STORING_MELDERS): report, update and
  delete
- Everyone who is logged in: views the reports

HOW IT WORKS:
1. The user opens the page "Storingen & onderhoud" (menu heading Onderhoud).
2. At the top are three counters (new style, see Skills/layout-mobile-and-hosting.md): unplanned downtime (days,
   red), planned downtime (days, blue) and the number of open reports.
   Each report is a white card with the machine drawing; the lamp and
   border are red for a breakdown, blue for maintenance, orange for a
   melding (machine keeps running) and grey when resolved.
3. Filters (in a white card): period (Dit jaar, Deze maand, Deze week, Alles = this year,
   this month, this week, all), machine group and work center.
4. The reporter clicks "+ Stilstand of melding" and fills in:
   - work center; for DR0042/DR0043 also the machine (one of the two
     or "Beide" = both)
   - type: Ongeplande stilstand (Storing = breakdown), Geplande
     stilstand (Onderhoud = maintenance) or Melding (draait door =
     something is wrong, the machine keeps running)
   - cause (list depends on the type; for a Melding typed freely) and
     description
   - start time, and optionally already the end time (e.g. planned
     maintenance)
   - reported by, status (Open / In behandeling / Opgelost = open /
     in progress / resolved); Opgelost ticks the end time box by itself
   - photos and files (e.g. technician's report)
   - number made per order that runs on that machine now (required): the
     order is stopped and can continue on another machine (Production
     planning: Order starten, choose the other machine)
5. After reporting: running orders on that machine are stopped
   automatically and the statuses in the app are refreshed right away.
   The app remembers which report stopped each run.
6. Reports are shown as cards under "Open meldingen" (open reports) and
   "Afgesloten meldingen" (closed reports, Opgelost). With "Bijwerken"
   (update) a report can be changed, closed or deleted. Choosing
   Opgelost there ticks the end time box and shows the end time fields.
   On a card with status Open, reporters see a checkbox
   "Monteursinzet geregeld" (technician arranged): ticking it sets the
   status to In behandeling without opening the report.
7. When a report is set to Opgelost or deleted, a window
   "Gestopte orders hervatten?" (resume stopped orders?) opens with every
   order that this report stopped automatically. Per order the reporter
   chooses:
   - "Hervatten op <machine>": a new run starts on the same machine
   - "Al verplaatst naar een andere machine": choose the machine; a new
     run starts there and the operation moves to that machine in the
     Production planning
   - "Niet hervatten": the order stays Gestopt
   One start time for all (default: end time of the report, or now).

INPUT:
- Reports from the reporters
- Red checks from Weekly maintenance (created via the database
  function onderhoud_rood_melden, see Skills/weekly-maintenance.md)
- List of work centers and machines (data/bewerkingsplaatsen.py,
  data/machines.py)
- Running orders (order_starts)
- Choices in the window "Gestopte orders hervatten?"

OUTPUT:
- Table storingen in Supabase (type, status, start/end, machine, cause,
  description, reported by, photos)
- Photos/files in Supabase storage "storingsfotos"
- Stopped running orders (order_starts.gestopt_door_storing = id of
  the report)
- Resumed runs (new rows in order_starts) and moved operations (table
  order_verplaatsingen)
- Used by: status on Planning/Orders/Stock, capacity in the Production
  planning, the lines "Nu in storing/onderhoud" and "Melding, draait
  door" (orange) above the planning, downtime on the Dashboard

RULES:         see Rules/breakdowns-and-maintenance.md

TECHNICAL:
- Report window, update window and resume window: st.dialog, kept
  open with components/venster.py (drawn again on every page load, so
  a lost connection on a phone does not close them). The report and
  update windows (with photos) only close with their buttons; the
  resume window also with the cross.
- The list of work centers includes groups G, H and I (Wassen, Afpersen, Brootsen).
- Status and capacity: utils/status.py (_stilstanden, _nu_in_storing,
  _onderhoud_in_week, beschikbaar_deel, stilstand_nu)
- Working time: utils/werktijd.py
- Statuses are remembered for 15 minutes; wis_status_cache() after every
  change
- Resume logic without database: utils/hervatten.py (te_hervatten,
  hervat_starttijd); moves in the planning: utils/status.py
  (verplaatsing_kaart, verplaatste_plaats)
- Supabase (to add once, see SQL below):
  - column order_starts.gestopt_door_storing (text, id of the report)
  - table order_verplaatsingen (id, productieordernr, van_plaats,
    naar_plaats, storing_id, aangemaakt_op)
  Without the column, orders are still stopped but the resume question
  cannot appear (a warning is shown).

SQL (Supabase -> SQL Editor; Row Level Security like order_starts):
  alter table order_starts add column gestopt_door_storing text;
  create table order_verplaatsingen (
    id bigint generated always as identity primary key,
    productieordernr text not null,
    van_plaats text not null,
    naar_plaats text not null,
    storing_id text,
    aangemaakt_op timestamptz not null default now()
  );

FILES:
- paginas/storingen.py          (page, report, update, window resume
                                 orders)
- utils/orders_stoppen.py       (stop running orders; also used by
                                 Weekly maintenance on red)
- components/storing_aantallen.py (question number made per order)
- utils/hervatten.py            (which orders can be resumed)
- utils/status.py               (status and capacity from the reports)
- data/machines.py              (machines per work center)
- data/bewerkingsplaatsen.py    (groups and order)
- paginas/planning.py           (lines "Nu in storing/onderhoud")

TO VERIFY (skill written afterwards from the code):
- Reporting, updating, closing and deleting work
- Running orders are stopped on an open report
- Status Storing/Onderhoud appears in the planning
- Completed maintenance no longer shows 🔧
- Resume window after Opgelost/Verwijderen with the real database
  (tested with a fake database: tests/test_storingen_pagina.py)
