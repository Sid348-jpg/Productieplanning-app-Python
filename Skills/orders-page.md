NAME:          Orders page
CATEGORY:      Orders
APP VERSION:   Python / Streamlit (previously also in React)
STATUS:        Done and working (local and online, also phone/tablet)

GOAL:
An overview of all open production orders, with how much is already
complete, how much still has to be produced and what the status in the
planning is.

USERS:
- Administrator and colleagues: view the open orders

HOW IT WORKS:
1. The user opens the page "Productieorders" (menu heading Verspaning).
2. The table shows all open production orders with per order:
   - article number (first)
   - production number
   - Total (order quantity)
   - Complete
   - To produce
   - Progress (bar)
   - delivery date
   - status from the planning
3. The user can scroll horizontally; the article number stays on the
   left.

INPUT:
- Open orders (OI_INPRO import)
- Planning and status (WB_WEEKBEZ import + starts/stops)

OUTPUT:
- Table with open orders, progress and status

RULES:         see Rules/orders-page.md

TECHNICAL:
- Table: AgGrid (streamlit-aggrid)
- Status per order: utils/status.py (status_per_order)
- Table style and font: utils/tabel_stijl.py (Segoe UI)

FILES:
- paginas/orders.py       (the Orders page)
- utils/status.py         (status from the planning)
- utils/opslag.py         (loading from Supabase)
- utils/tabel_stijl.py    (style of the table)

TESTED:
- Orders, progress and status are correct
- Works on phone and tablet (article number fixed on the left)

OPEN QUESTION:
- Is the Orders page still needed if all information is also on the
  Stock page and in the Production planning?
