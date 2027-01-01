NAME:          Dashboard - floor plan machining (Plattegrond verspaning)
CATEGORY:      Overview / planning and production
APP VERSION:   Python / Streamlit (also in the logistiek-app)
STATUS:        Fifth version: the floor plan is the Dashboard (start page). Machines are clickable
               (orders, breakdown, maintenance); bins, pallets and bundles can be placed
               and removed; UR10 robots, draaibank/freesbank and the "Ruw gietwerk"
               pallets (number of racks still assumed)

GOAL:
One start page for the shop floor: the machining hall from above. Tap a
machine to start/stop an order or report a breakdown or maintenance; tap a
rack, bin place or pallet place to see, place or remove material, bins and
pallets. (Replaces the old start screen with large buttons.)

USERS:
- Everyone with the page "Dashboard" (Beheer > Gebruikers): looks where
  material lies; machine buttons only to the pages they may open.
- Users with the tick "Mag materiaal plaatsen" (Beheer > Gebruikers) and the
  administrator: place and remove bundles, bins and pallets.

HOW IT WORKS:
0. Machines (all machine cards are clickable, and the 6 working robots too, see "Robots" below): a window with
   only the buttons for pages the user may open (same page rights as the
   menu, Beheer > Gebruikers):
   - Order starten / Order stoppen (stoppen only with "Mag orders stoppen"):
     Productieplanning with machine group and machine already set, hint
     "tik op de regel van de order" (as the old start screen did).
   - Storing melden / Onderhoud melden (gepland): page Storingen & onderhoud
     opens with the window "Stilstand melden", work center (and machine for
     DR0042/DR0043) and kind already filled in.
   - Wekelijks onderhoud (machines on the weekly maintenance list): page
     Wekelijks onderhoud opens with the check list of that machine (not when
     the machine has a breakdown/maintenance this week: then a message).
   Robots (KUKA Eisele, KUKA Vertanden, UR10 Star SR38-2/-1, UR10 Sprint 65-3/-2; ROBOTS in
   utils/stelling_indeling.py): tap = window with only Storing melden and Onderhoud melden
   (gepland), filled in with the robot. A robot is no Bemet work center: the codes RB001..RB006
   exist only in Storingen & onderhoud (group "Robots", ROBOT_INFO), no effect on the planning.
   Status lamp top right on the robot card: red = breakdown, blue = maintenance, green = works,
   grey = under construction (robot_lamp in utils/planning_kaarten.py). On the Storingen cards a robot melding shows the moving robot picture with the lamp. The KUKA under the H50-1
   ("later") is not clickable.
   Administrator: at the bottom the red button "N artikelen: tijden in
   Bemet aanpassen" (moved from the old start screen), and "N orders nog
   te stoppen": orders that left the planning but were never stopped; the
   window asks the real stop time (components/nog_te_stoppen.py).
1. Page "Dashboard" (menu heading Overzicht, first page, opens after login).
   Users that had the old Dashboard (paginas/startscherm.py) assigned get
   this page automatically.
2. Real floor plan (SVG top view with fixed proportions; on a phone you
   swipe sideways instead of the boxes stacking under each other), built
   as the agreed design (PLANNED A and B below): each machine as a small
   drawing with status lamp and its work center, in the colours of the
   user's drawing, clickable (see 0). Lamp per machine (same colours as the
   lamp in the Productieplanning, utils/planning_kaarten.machine_lamp):
   red = breakdown now, blue = maintenance now, green = order started
   (running), dark blue = last order stopped but not finished, grey = nothing
   started. Under every machine with a work center a separate order card:
   PO number and article number, stripe on the left in the lamp colour
   (running order, or the last stopped one; not when the order has left the
   planning, see rules); no order = grey dashed card
   "geen order" (so the floor plan never changes size). Mills get 2 order
   cards (two orders can run at once), between the machine and the pallets
   Huis/Deksel; the washing machines WAS001 and WAS002 also get 2 cards;
   other machines 1 card ("+N" when more orders run). Eisele
   and Emag: one line "PO · article" (little room). To make room some
   machine cards are lower (zones unchanged); the UR10s under Star SR38-1
   and Sprint 65-2 moved down. Tapping an order card = tapping the machine. The Machine window shows the order
   card as in the planning (article, description, order, status).
   On a phone/tablet the floor plan opens in the middle (scrolled once on
   the first drawing, not again after the user swiped). The working KUKA robots
   (Eisele/Emag and above the P90) and the UR10 robots (small cards: above
   the Star SR38-2 and the Sprint 65-3, under the Star SR38-1 and the Sprint
   65-2) move (and are clickable): they pick a product left and put
   it down right (SVG animation, 6 s loop, no JavaScript). The KUKA above
   the P90 and the UR10s at Star SR38-1 and SR38-2 get a yellow/black
   "UNDER CONSTRUCTION" banner just above the name, under the robot picture (`in_aanbouw=True` in
   `robot()` / `_met_robots()`). The KUKA under
   the H50-1 (next project) stands still, dashed, "later". The racks VSA/VSB
   are drawn from above with their 6 bays and 6 levels (blue = bundle,
   dashed = empty; grey = bin, brown = pallet). Pallet places (Huis/Deksel
   per mill, Gietwerk te wassen 4 of max 8) and bin places (Halffabricaten
   5x2, 6 at WAS001 (3 wide, 2 high), 8 Gereed product, 8 Klaar voor P200) are clickable: empty = dashed, filled = the bin or
   pallet with a white label (article number, number of bins/pallets;
   "+N" when more lines lie there).
2b. Voorbeeld 8 (tools/ontwerp_plattegrond/plattegrond_voorbeeld_8.png):
   - A wide forklift path (heftruckpad) over the full width between the top
     and the bottom row.
   - An animated employee (seen from above, yellow helmet) pushes a narrow
     stacking cart (stapelkar) with a red De Gier bin full of products
     (`_medewerker`, SVG animateMotion, no JavaScript, about 38 s loop):
     bins at the washing machines (WAS001) -> over the heftruckpad to the
     parking place Gereed product -> down the aisle between Sprints and
     Vertanden and over the walkway under the Halffabricaten -> back the same
     way. He stops 2.5 s at each of the three places, cart facing the bins.
     It is only an illustration: it does not follow real orders or bins.
   - Eisele / robot / Emag: the cards Eisele, KUKA and Emag are lower (the
     zone keeps its size); at the bottom of the zone the parking place
     "Gereed product" with 8 De Gier-bin places (GEREED-1..8). Finished
     products stand there to be checked (quantity and washing quality) and
     then put into stock. Placing a bin there sends a push notification
     (ntfy, channel NTFY_KANAAL_GEREED) to the fixed checkers; the message
     after saving says whether it was sent. While the bin stays, the checkers
     get reminders (Mon-Fri 7-15 h, see Skills/push-notifications.md). After checking they tap
     "Naar voorraad" on the place in the app (same action as Weghalen, other name).
   - The washing part moved from Frezen to the top of Vertanden: Gietwerk
     te wassen (4 pallets) above WAS001 / walkway / WAS002, the bins next
     to WAS001 3 wide and 2 high. The bottom row is higher for it.
2d. Zoom: buttons + / − / ↺ above the floor plan, on the right (not on the drawing) (and of
    the rack front view): 1x, 1.5x, 2x, 3x. Zoomed in, the box keeps its
    height and you scroll inside it with one finger (the page does not
    grow); the visible centre stays in view. Pinch-zoom stays off on
    iPhone/iPad (app.py). The zoom stays when the drawing is redrawn.
    Built in components/klikbare_tekening.py (JS) and CSS .zoomknoppen in
    utils/stelling_tekening.py.
2e. Voorbeeld 10 (to be approved, tools/ontwerp_plattegrond/plattegrond_voorbeeld_10.png): zone "Centraal magazijn"
    top left, across the forklift path from the bottom-left zones: from the path upwards the Kardex
    paternoster cabinet, a narrow walkway, parking place UB Harderij and above it Verzinken (each
    4 wide, 2 high). Kardex straight across from the Broots; parking places are for De Gier bins (like Gereed product). UB Harderij (UBH-1..8) and Verzinken (UBV-1..8) are clickable bin places; the Kardex is only drawn (_magazijn in utils/plattegrond_tekening.py).
2f. Card "Uitbesteed (nu weg)" right of Centraal magazijn: De Gier bins at Verzinkerij (ZINK-1..6), Sabo
    (SABO-1..6) and Bodycote (BODY-1..6). Filled automatically from the outsourced purchase lines
    (uitbesteed_bakken in utils/uitbesteding.py); tap a bin to see PO, supplier and expected date. The bin shows
    the article number (UITBESTEED in utils/stelling_indeling.py, _uitbesteed in utils/plattegrond_tekening.py).
2c. Between the cards (zones) runs a light grey walkway with a white dashed
    centre line (GANGEN in utils/plattegrond_tekening.py); between the top
    and bottom row that is the forklift path.
2a. Bottom row, left to right: zone Draaibank / freesbank (CTX400 = DR005 and
   HEC500D 1 = FR005, with the Broots = BR001 above the HEC500D 1; all three
   have lamp, order card and machine window like the other machines), a
   wide walkway, the zone "Ruw gietwerk", then Star (SR38-2, SR38-1 side by
   side), Sprints, Vertanden. Ruw gietwerk: pallet places, a number side by
   side (default 6, 1..12) and 3 high, code RG-column-row (column 1 = left,
   row 1 = bottom). Placing works like any pallet place (window Locatie),
   but only article numbers starting with E (from LM_MAT or typed).
   With the tick "Mag materiaal plaatsen" (and the administrator) the
   number side by side is set in the expander under the floor plan
   (table ruw_gietwerk_instelling, sql/2026-12-ruw-gietwerk.sql).
3. Racks are for bars up to 6 m: 6 bays wide, 6 levels high. Bundles of
   bar material lie in them.
4. Tap a rack (or choose it below) to see its front view. Several bundles
   can lie on one location; they are drawn side by side, each bar as a
   steel-coloured circle (end view, stacked like a real bundle, at most 40
   drawn), with the diameter and "number × length" under it. Hover/hold
   shows all details incl. PO number and article.
   Tapping a De Gier bin or pallet on the floor (groups Halffabricaten,
   Klaar voor P200,
   Gereed product, bins at WAS001, Gietwerk te wassen, Ruw gietwerk (only
   the drawn places, top row first) and per mill "Pallets bij <machine>"
   (Huis + Deksel); BAK_GROEPEN in utils/stelling_indeling.py) opens the
   large window "Bakken en pallets": every place of that group as a card
   (Bak 3, Pallet 2, Pallet 3.2, Huis, Deksel) with article, description,
   PO number, number of bins/pallets and how long it has been there,
   readable on a phone (cards wrap 2 wide). Tap a card (outlined red) to
   get the same place/remove form as "Locatie" below the cards.
   Tap a rack location to open the window
   "Locatie" (same window as in the logistiek-app): the list of what lies
   there, then (with the right) "Wat plaats je?": Materiaal, Bak or Pallet
   (rack locations: all three; floor places: only bin or only pallet).
   The order is chosen by typing its PO number in the field "PO-nummer"
   (numeric keyboard on phone/tablet, set in app.py): the full number is
   enough, no second confirmation; part of a number shows the matching
   orders to tap (plek_orders.zoek_order). A second field "Artikel (filter)"
   narrows the orders on (part of) the F. article number or description
   (plek_orders.filter_artikel); with only an article typed the matching
   orders are shown to tap.
   - Materiaal (bundle): the order from the production planning (required;
     only released orders, Bemet status 6/7/8 in OI_INPRO, not yet started
     on any machine; PO number and article come from the order, not from
     LM_MAT), plus material type, diameter (mm), length (mm, default 6000)
     and number of lengths (bars), typed by the operator.
   - Pallet Huis/Deksel at the mills (unmachined castings): article must be
     an E. article (pick from stock or type it), PO number optional; no order
     from the production planning needed.
   - Bak / Pallet (parking places): the order from the production planning
     (required; released orders (status 6/7/8, also not yet started) and
     orders started before, still open in OI_INPRO; article from the order)
     and the number of bins/pallets (whole number, at least 1). Ruw gietwerk
     places stay as they were (E article, PO number optional).
   - Weghalen: choose one line (bundle, bin or pallet), tick "Ja, haal dit
     weg", Weghalen. The line is kept with "weggehaald_op" (history).
     On GEREED places the same form is called "Naar voorraad" (tick "Ja,
     gecontroleerd en naar voorraad"). If the database did not save it
     (already removed, or no right), the app shows an error, not "Weggehaald".
   - Automatic placing: after reporting complete the bins go to the parking place of the next operation;
     the window has a field "Aantal bakken naar parkeerplaats ..." (utils/auto_parkeren.py, database
     function in sql/2026-12-bak-na-gereedmelden.sql, test tests/test_auto_parkeren.py).
   - Automatic: as soon as an order starts on a machine, the database
     removes it from all its places (trigger on order_starts, start time =
     end of waiting).
   Every line shows how long it has been there ("staat er 2 d 3 u").
4a. Toggle "Wachttijd per order (waar en hoe lang)" under the rack table:
   per placement with a PO number of the last 90 days: PO, article, place,
   placed, removed, how long it stood and who/what removed it. Collected
   for a more exact waiting time in the PCE (the PCE calculation does not
   use it yet; the PCE page shows the time per place status, toggle
   "Tijd op parkeerplaatsen", see Skills/pce-calculation.md).
   The table under the drawing lists everything in the rack.
5. Search on material type, diameter (e.g. Ø60 or 60), PO number, article number,
   description or location code (e.g. VSA-02): matching racks and
   locations get a red border.

INPUT:
- Stock list (LM_MAT import, gegevens row "voorraad") for articles
- Orders: OI_INPRO (gegevens row "orders") and table order_starts
- Table verspaning_bundels (sql/2026-12-verspaning-bundels.sql): one row per
  bundle (location, materiaalsoort, diameter, lengte, aantal, po_nummer,
  artikelnummer, geplaatst_door, bijgewerkt)
- Table verspaning_dragers (sql/2026-12-plattegrond-plaatsen.sql): one row per
  bin/pallet line (location, soort bak/pallet, artikelnummer, po_nummer,
  aantal = number of bins/pallets, geplaatst_door, bijgewerkt)
- gebruikers_toegang.mag_plaatsen (same SQL file): the tick per user
- History (sql/2026-12-plekken-historie.sql): columns weggehaald_op and
  weggehaald_door on both tables, trigger verspaning_order_gestart on
  order_starts

OUTPUT:
- Bundles, bins and pallets per location (who, when); navigation to the
  planning, breakdowns and weekly maintenance with the machine chosen

PLANNED (agreed with the user). A and B are built (layout, machine drawings,
moving robots); bin and pallet places can be filled (part of C); the rest of
C (configurable racks, Eisele floor/buffer as bundle places, "aantal
bundels", Gietwerk places by the administrator) and D are not built. Design example:
tools/ontwerp_plattegrond/ (plattegrond_voorbeeld.png/.svg = agreed floor plan,
"voorbeeld 7"; the scripts there draw it). Build the app to look like this.

A. Floor plan layout (top view, left to right as in the hall)
- Habrama / Kasto: unchanged.
- Eisele / robot / Emag: on top the material feed (aanvoer) of the Eisele,
  6 m roller conveyor, arrow into the Eisele. Left: floor place for material
  (6 m) and the Eisele buffer (6 m, same length), both places where bundles
  can be stored. Right, small cards stacked: Eisele (ZG003), KUKA robot
  (working, animated), Emag VL100 (DR001).
- Frezen: small cards against the top edge: HEC500D 2 (FR004), H50-3 (FR003),
  H50-2 (FR002), H50-1 (FR001). Under each mill 2 small pallets side by side
  with raw castings: Huis (left) and Deksel (right). Under the H50-1 first a
  KUKA robot (next project: dashed, "later", not animated), the 2 pallets
  under that robot.
  Above the washing machines: card "Gietwerk te wassen" with pallet places;
  the administrator adds/removes places himself, max 8 (now 3).
  Against the bottom edge of the Frezen card: 3 De Gier bins (upright),
  WAS001, a walkway, WAS002 (small cards).
- Materiaalstellingen VSA/VSB: as now (configurable, see C).
- Star: SR38-2 left, SR38-1 right, both drawn normally, both DR0043
  (3 machines share work center DR0043).
- Sprints: unchanged (card a bit narrower).
- Vertanden: top row KUKA robot (working, animated) above the P90, then the
  rack "Halffabricaten" (5 De Gier bins wide, 2 high, upright), then P200.
  Above the P200 the block "Klaar voor P200": 8 De Gier bins turned a
  quarter (4 below each other, 2 rows side by side).
  A walkway; bottom row P90, wide walkway, P60 (P60 opposite the P200).

B. Graphics
- Machines: the existing drawings with status lamp from
  components/machine_tekening.py (zagen, draaien, langdraaien for Star,
  frezen, vertanden, wassen). Lamp colour = machine status (later from the
  planning); grey when unknown.
- KUKA robot: own drawing in the same style (orange arm, black lines);
  working robots are animated (tools/ontwerp_plattegrond/robot_animatie.py:
  picks a product left, puts it down right, 6 s loop, SVG/SMIL).
- De Gier bins and euro pallets: copy _bak and _pallet from the logistiek-app
  (logistiek/tekening.py on branch claude/gallant-shannon-7eq9hw): grey bin
  on legs with white label (article number, quantity); pallet with load and
  white label. All pallets in the small size.
- Bundles in the racks: style A (round honeycomb, one flat colour, as
  compact as possible; tools/ontwerp_plattegrond/bundels_voorbeeld.png);
  thicker bars drawn bigger.

C. Racks and places
- Racks configurable by the administrator in the app: number of racks,
  number of bays, and the heights of the loose beams (liggers) per bay
  (can differ per bay and change over time). Bay width and max load per
  beam: the user still finds out. Real numbers: photo of the user.
- Bundle places: racks, floor place Eisele, buffer Eisele. Per bundle:
  material type, diameter, length, number of lengths, PO number, article.
  Several bundles per order (same diameter/length/type): entered at once
  with "aantal bundels"; searching a PO shows all its places.
- Bin places (Halffabricaten 5x2, 3 bins at WAS001) and pallet places
  (Huis/Deksel per mill, Gietwerk te wassen): article number, PO number and
  the number of bins/pallets (agreed; built). Codes: HALF-01..10,
  P200-1..8, WAS001-1..6, <work center>-HUIS / -DEKSEL (e.g. FR001-HUIS), GIET-1..4,
  GEREED-1..8.

D. Placement proposal
- When entering a bundle: top 3 places with reason (fits between the beams
  and in the bay; same PO/material together; near the planned machine and
  at an easy height for orders that start soon; heavy low). Needs the link
  with the planning; build last.

- At the bottom of the Dashboard, for users with the tick: "... nog te verplaatsen" (bins on the parking
  place of an operation that is already complete, in the app or in Bemet, and orders whose bin was never
  placed) and "Status herstellen" (an
  operation started by mistake back to Gepland). Each opens a window: choose, check the advice, confirm.

RULES:         see Rules/floor-plan-machining.md

TECHNICAL:
- Layout: utils/stelling_indeling.py (racks, same codes as logistiek/indeling.py;
  MACHINES = name -> work center and drawing type; VLOERPLEKKEN = bin/pallet
  places on the floor; plek_info; machine_acties = which machine buttons)
- Machine window: switch_page with session_state.planning_keuze (planning),
  or open_venster(STILSTAND_MELDEN / AFVINKLIJST) from components/venster.py
  plus the prefilled widget keys sm_plaats, sm_machine, sm_soort
- Windows Machine, Locatie and Bakken en pallets: a tap does open_venster(VENSTER_...)
  and the page draws the open window on every run (venster_van_pagina),
  so a full reload does not close it; on_dismiss and saving call
  sluit_venster(). On phone and tablet (user agent) toon_venster shows the
  same content as a panel at the top of the page (placeholder paneelvak,
  st.fragment, close button, scrolls there once) instead of an st.dialog,
  because a floating window falls half away in the Streamlit Cloud frame.
- Page rights: app.py puts the visible pages in session_state.zichtbare_paginas
  and the tick in session_state.mag_plaatsen
- Floor plan: utils/plattegrond_tekening.py (positions as in the agreed design);
  robot: components/robot_tekening.py (svg() moving, stil() standing still);
  machines: components/machine_tekening.py
- Rack drawings: utils/stelling_tekening.py; clicks: components/klikbare_tekening.py
- Storage: utils/stelling_opslag.py (tables verspaning_bundels and
  verspaning_dragers, together per location with soort materiaal/bak/pallet;
  only lines without weggehaald_op; historie() for the waiting times)
- Order choices and waiting time: utils/plek_orders.py
- Machine status: utils/status.py toestand_per_machine / machine_toestand (order_starts,
  afkeur_registraties gereed, storingen; machine key = machine_sleutel); opening in the
  middle: data-midden on the floor plan, JS in components/klikbare_tekening.py
- Page: paginas/stellingen.py
- Frames around urgent bins on the parking places (floor plan and the large bins window):
  utils/plek_prio.py (which sign per place, colours, turn of late bins "!1", "!2"); the planning is only read when such a bin with
  a PO number is there. Test: tests/test_plek_prio.py
- Notification gereed product: utils/gereed_melding.py (text and sending)
- Repair windows: components/herstellen.py; which bins and operations: utils/bakken_controle.py (works on
  the remembered data, so an automatic import shows within 15 minutes); database functions herplaats_bak
  and zet_bewerking_op_gepland (sql/2026-12-bakken-en-status-herstellen.sql), zet_vergeten_bak for orders
  without a bin (sql/2026-12-bak-neerzetten-vergeten.sql). Test: tests/test_herstellen.py

FILES:
- paginas/stellingen.py, utils/plattegrond_gegevens.py, utils/stelling_indeling.py, utils/stelling_tekening.py,
  utils/plattegrond_tekening.py, components/robot_tekening.py,
  utils/stelling_opslag.py, components/klikbare_tekening.py, utils/menu.py,
  components/venster.py, utils/gebruikers.py, components/beheer_gebruikers.py, app.py,
  sql/2026-12-plattegrond-plaatsen.sql, utils/ruw_gietwerk.py, utils/gietwerk_opslag.py,
  sql/2026-12-ruw-gietwerk.sql, utils/plek_orders.py, sql/2026-12-plekken-historie.sql,
  utils/gereed_melding.py

TESTED:
- tests/test_stellingen.py (location codes, search incl. diameter, bundle
  labels and checks, several bundles as circles, machine order, moving robots, clickable
  drawing, escaping, floor places, bins/pallets, machine buttons per right, the
  breakdown window and check list opening with the machine filled in, old Dashboard
  page mapped to the new one, page loads); tests/test_ruw_gietwerk.py (RG codes,
  width, E check, search, clickable pallets, UR10 robots, order of the bottom row,
  width setting only with the tick); tests/test_plek_orders.py (orders for
  the rack and for parking places, duration text, history, removing keeps
  the line, history toggle). The order list inside the Locatie window and
  the database trigger are not tested automatically. tests/test_machine_toestand.py
  (lamp status per machine, label with PO number, opening in the middle marker).
