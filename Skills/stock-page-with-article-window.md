NAME:          Stock page with article window
CATEGORY:      Stock
APP VERSION:   Python / Streamlit (previously also in React, without
               article window)
STATUS:        Working (local and online, also phone/tablet);
               see TO VERIFY

GOAL:
Quickly look up the stock of an article and see whether it is in the
planning. With one click on an article, see all information about it:
production orders, PCE, scrap, how often it was made this year and the
measurement reports.

USERS:
- Administrator and colleagues: look up articles and view the details

HOW IT WORKS:
1. The user opens the page "Voorraadbeheer" (menu heading Logistiek).
2. At the top are a search bar and a filter. Filter options: Alle
   artikelen, Alleen artikelen in de planning, Gepland, Gepland en in
   productie, Gestopt, Voorraad onder minimum, Meer gereserveerd dan
   voorraad, Uitbesteed (alles), Uitbesteed: ligt bij leverancier,
   Uitbesteed: nog niet besteld (see Skills/outsourcing.md).
   Next to it is a separate "Testfilter (proef)" box with trial filters
   for sales: Direct leverbaar, Niet leverbaar en niet gepland, Tekort
   maar al gepland, Bijna onder minimum, Geen voorraad, Voorraad zonder
   beweging. It works together with the normal filter. After the trial
   the useful ones move to the normal filter and the box is removed.
3. While typing in the search bar the list is filtered right away
   (live search).
4. Search and filters are in a white card (new style, see
   Skills/layout-mobile-and-hosting.md). Below it one tile per article:
   article number, description, status pill and small blocks with
   stock, reserved, available (red when below 0), minimum and cost
   price. A stopped article shows the number made in its pill, e.g.
   "Gestopt 120/500" (see skill Start and stop orders). 30 tiles at a time, "Toon meer" for the next 30 (starts
   again at 30 when the search or a filter changes).
5. The user taps a tile (anywhere); the article window opens (in the
   middle of the screen).
6. The article window shows tiles and cards with:
   - the production orders of this article, each with the status from
     the planning
   - PCE per order
   - quantity produced and scrap (quantity and %)
   - how often the article was produced this year
   - measurement reports to download

INPUT:
- Stock and cost price (LM_MAT import)
- Open orders (OI_INPRO import)
- Planning and status (WB_WEEKBEZ import + starts/stops)
- Scrap registrations and measurement reports
- Order history (DO_ORDER import)

OUTPUT:
- Stock tiles with status per article
- Article window with all data of one article

RULES:         see Rules/stock-page-with-article-window.md

TECHNICAL:
- Tiles: utils/voorraad_kaarten.py with ks.klik_tegel() (invisible
  button over the tile), one tap opens the window
- Live search: streamlit-keyup
- Status: utils/status.py
- Status pill colors: utils/tabel_stijl.py (PIL_STATUS)

FILES:
- paginas/voorraad.py              (the Stock page)
- components/artikel_details.py    (the article window)
- utils/status.py                  (status from the planning)
- utils/voorraad_filter.py         (the filter options and test filters)
- utils/orderhistorie.py           (articles produced this year)
- utils/opslag.py                  (loading from Supabase)
- utils/voorraad_kaarten.py        (tiles in the new style)

TESTED:
- Live search and filter work
- Status column with colors works (status shown as a colored pill,
  same colors as in the planning; Gepland is shown here, not in the
  planning)
- Tiles in the app with example data (speed test tool, no errors)

TO VERIFY:
- Whether the article window (tiles and cards) has been fully tested
  and shows all parts.
