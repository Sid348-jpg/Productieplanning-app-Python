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
2. At the top four counters (all open orders, without filters): open
   orders, delivery date passed, in production, not in the planning.
3. Filters: search, status, filter (all orders / delivery date passed).
4. The orders are shown in cards (new style, see skill Layout):
   "Leverdatum verstreken" (red), "Deze week (wk n)" (orange) and
   "Later" (grey); within a card by delivery date. Per order a tile:
   - a ring with the progress (Complete / Total)
   - article number, description and production number
   - status from the planning as a pill
   - blocks: delivery date (red when passed), "x van y gereed" and
     "nog z te produceren"
   The tiles are for viewing only (not clickable).
5. Field "Orders die ik volg" (see skill Follow orders).

INPUT:
- Open orders (OI_INPRO import)
- Planning and status (WB_WEEKBEZ import + starts/stops)

OUTPUT:
- Counters and cards with a tile per open order (progress, status)

RULES:         see Rules/orders-page.md

TECHNICAL:
- New style: utils/kaart_stijl.py; counters, groups and tiles of this
  page: utils/orders_kaarten.py (lever_groep, tellingen, groep_kaart)
- Status per order: utils/status.py (status_per_order)
- Pill colors: utils/tabel_stijl.py (PIL_STATUS)

FILES:
- paginas/orders.py       (the Orders page)
- utils/status.py         (status from the planning)
- utils/opslag.py         (loading from Supabase)
- utils/orders_kaarten.py (counters, groups, tiles)
- utils/kaart_stijl.py    (new style, shared)

TESTED:
- Orders, progress and status are correct
- Groups and counters: tests/test_kaart_stijl.py; checked in the
  browser with example data

OPEN QUESTION:
- Is the Orders page still needed if all information is also on the
  Stock page and in the Production planning?
