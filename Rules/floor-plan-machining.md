NAME:          Rules - Dashboard - floor plan machining (Plattegrond verspaning)
BELONGS TO:    Skills/floor-plan-machining.md

RULES:
- The layout is defined only in utils/stelling_indeling.py and must stay equal
  to the line "VSTEL" in logistiek/indeling.py of the logistiek-app (same
  location codes). Bundles are stored in table verspaning_bundels, not in
  logistiek_bakken (that table holds only one item per location).
- Machine order per group is left to right as on the user's floor plan; the
  floor plan follows the agreed design (tools/ontwerp_plattegrond/,
  voorbeeld 7). Positions only in utils/plattegrond_tekening.py, machine
  codes only in MACHINES (utils/stelling_indeling.py).
- Only working robots move (SVG animation, no JavaScript, nothing changes
  size, so the page does not jump). A robot that is not in use yet stands
  still, dashed, "later". The walking employee with the stacking cart is
  also only an SVG animation (fixed route, not linked to real data); it may
  not cover clickable places for long (it only stops briefly).
- Machine lamp on the floor plan = same colours as in the Productieplanning:
  red breakdown, blue maintenance, green order started, dark blue order stopped
  (not finished), grey nothing started. Breakdown/maintenance go before a
  running order. Starts with buiten_status and finished operations do not
  count. Orders that left the planning (weekly load) do not count either: a stopped
  order as soon as that operation is gone, a never stopped order only when the
  whole order is gone (it could still be running). No weekly load = no check.
- "Nog te stoppen" (only the administrator): runs without a stop time whose whole
  order left the planning. The administrator enters the real stop date and time
  (after the start, not in the future); nothing is filled in beforehand. Only the
  stop time is saved, the order is not reported complete.
- Lamp and order cards of DR0042/DR0043: per machine (Sprint 65-2/65-3, Star SR38-1/SR38-2).
- Every machine with a work center has a separate order card under its
  machine card (PO number + article number, stripe in the lamp colour);
  without an order a grey dashed card "geen order" stays (no jumping).
  Mills: 2 order cards between the machine and the pallets Huis/Deksel.
  Washing machines (WAS001, WAS002): also 2 order cards; more orders = "+N" on the second.
  The Machine window shows the order card as in the planning.
- On phone/tablet the floor plan opens in the middle (only once, never
  jumping back after swiping).
- The floor plan is the Dashboard: first page under Overzicht and the start
  page after login. The old start screen (large buttons) is removed; a user
  with the old page assigned gets this page.
- Machine window: only buttons to pages the user may open (same rights as the
  menu); Order stoppen also needs "Mag orders stoppen"; orders and breakdowns
  only for machines with a work center in the planning; Wekelijks onderhoud
  only for machines on that list. The machine is always filled in already.
- The windows Machine, Locatie and Bakken en pallets stay open when the page reloads
  completely (e.g. on the iPad); they close with the X, after saving or
  removing, or when going to another page. On phone and tablet they are a
  panel at the top of the page (with a close button), on a pc a window.
- Bundles, bins and pallets are filled from the production planning, not
  from LM_MAT: the operator chooses the order (required) by typing the PO
  number; the full number selects it without confirming again, part of a
  number shows the matching orders to tap. PO number and article come from
  the order. Every "PO-nummer" field opens the numeric keyboard (PO numbers
  are digits only).
- A tap on a floor bin or pallet opens its whole group large ("Bakken en
  pallets": bins Halffabricaten, Klaar voor P200, Gereed product, WAS001; pallets Gietwerk
  te wassen, Ruw gietwerk, and Huis + Deksel per mill); placing or removing
  happens only after tapping one place there (two steps). Rack (bundles): released orders (Bemet
  status 6, 7 or 8) not yet started on any machine. Bin/pallet places:
  released orders (status 6, 7 or 8), also when not yet started, plus
  orders started before; all still open, also while still running.
  Starts with buiten_status do not count. Ruw gietwerk keeps E articles
  with an optional PO number.
- Bins and pallets are stored in verspaning_dragers: order, article, number
  of bins/pallets (whole number >= 1).
  Several lines per place; adding never replaces what is there. Rack
  locations take bundles, bins and pallets; floor places only their own kind.
  Never show made-up articles.
- Racks are for bars up to 6 m: 6 bays wide, 6 levels high. The number of
  racks (2: VSA, VSB) is still assumed until the user's photo. Location
  code: rack-bay-level (VSA-02-3).
- Several bundles per location; adding never replaces what lies there.
  Removing is per line (bundle, bin or pallet), with a confirmation tick. Required: order,
  material type, diameter (mm) > 0, length (mm) > 0 and at most 6000,
  number of lengths > 0.
- Automatic placing: reporting an operation complete (not: stopping with "complete? No", not a
  breakdown) puts the bins on the parking place of the next operation; placing by hand stays possible.
  - Next operation = next step number of the order in the weekly load (33285700/010 -> /020), skipping
    completed ones; same number (the normal case in the export): next theoretical start date.
    Own operation already gone from the weekly load: its date comes from the saved routes. Already started or not certain: nothing.
  - VT002 -> P200; VT003, VT004 -> HALF; WAS001, WAS002 -> WAS001. After milling (group C) to washing:
    nothing (castings on pallets). Other next operations: nothing.
  - Outsourcing (UB), by the end of the article number: IH = wash first, after washing (nothing left) to
    UB Harderij (UBH-1..8); CH = after gear cutting to UB Harderij, no washing; EZ = after the last
    operation to Verzinken (UBV-1..8), no washing (not after milling). Already ordered: nothing.
  - No IH/CH/EZ and nothing left after washing (CONT01 does not count): Gereed product, with the
    notification to the inspectors.
  - A bin leaves UBH/UBV by itself when the outsourcing is ordered (Besteld = J, database trigger on
    uitbesteding); the order is then on the card "Uitbesteed (nu weg)". Back from the supplier: by hand.
  - The operator fills in the number of bins (default 1, 0 = do not place). First empty place; all
    full: the place with the fewest lines. An order already on a parking place is not placed twice.
  - Everyone who reports complete (database function, only within 15 minutes after the report); by hand
    only with "Mag materiaal plaatsen". HALF/P200: same notification as by hand.
  - Failure never blocks reporting complete: the app then asks to place the bins by hand.
  - Removing the completion report does not remove the bins: do that by hand.
- "Nog te verplaatsen" (administrator, or the tick "Mag bakken herplaatsen"): only bins on the parking
  place of a work center (HALF = VT003/VT004, P200 = VT002, WAS001 = WAS001/WAS002) whose operation is
  complete: reported complete in the app, or gone from the weekly load (Bemet). Never bins on Gereed
  product, UB Harderij, Verzinken or pallets. Orders without a bin: see "No bin found" below.
  - Worked out again from the data after every completion report and every import. Nothing moves by
    itself: somebody confirms per bin. The advice follows the rules of Automatic placing, counted from
    the last completed operation; next operation already started, no parking place, or already a bin of
    the order there = remove. Order of operations not certain = no advice, the user chooses.
  - An operation counts as gone from the weekly load only when the saved route knows it (moved
    operations count at their new work center) or when the whole order is gone. Empty weekly load = no list.
  - Place: first empty one, may be changed. All full: warning, and the place with the fewest lines is
    proposed. Number of bins: as registered, may be changed (1..99).
  - The old line stays (weggehaald_op/door), the new place is a new line. Same notification as by hand.
  - The database checks the tick and that the operation is complete (function herplaats_bak).
  - No bin found: also orders with a completed operation (app or Bemet) whose bin belongs on a parking
    place by the rules of Automatic placing, while no bin of the order stands anywhere. Not when the next
    operation is started, the order is running, the sequence is not certain, or the outsourcing was ever
    ordered (also when already received). Default 1 bin, may be changed; nothing is placed without confirming.
    - Only orders in the weekly load or still open in Bemet (OI_INPRO): orders closed in Bemet do not count.
    - Somebody took the bin from that parking place by hand, or confirmed "Niet neerzetten": the order does
      not come back (looked up in the last 90 days). Removed automatically at a start that was undone: it does.
    - "Niet neerzetten" is stored as a line that is removed at once ("gemeld als al weg: ..."); such a line
      is no waiting time. The database (function zet_vergeten_bak) checks the tick, that an operation is
      complete, and never places a second bin.
- "Status herstellen" (administrator, or the tick "Mag status herstellen"): an operation in the planning
  that was stopped but not reported complete goes back to Gepland, after a confirmation tick. All its
  starts get buiten_status = true and stay stored. Not while it runs, not after a completion report.
  The bin that was removed from its place at the start does not come back by itself.
- On GEREED places (parkeerplaats gereed) removing is called "Naar voorraad".
- Removing only counts when the database really changed a line (still without
  weggehaald_op); otherwise show an error, never "Weggehaald".
- Removing never deletes: the line gets weggehaald_op (and who). When an
  order starts on a machine (new order_starts row without stop time), the
  database removes it from all its places with the start time (never
  before the time it was placed). This history is the waiting time per
  order and place, collected for the PCE; the PCE does not use it yet.
- Each bar is drawn as a circle (max 40 per bundle); PO number and article
  are shown in the tooltip, the location window and the table.
- The top view is a real floor plan with fixed proportions (SVG); it may
  not fall apart into stacked boxes on a phone (swipe sideways instead).
- Zooming is only with the buttons + / − / ↺ (1x to 3x), not with
  pinch-zoom (off on iPhone/iPad). Zoomed in, the box keeps its height and
  scrolls inside, so the page does not jump.
- RLS of verspaning_bundels and verspaning_dragers: everyone logged in can
  read; the administrator (siddiq.klein@...) and users with
  gebruikers_toegang.mag_plaatsen can add or remove (agreed with the user).
  In the app only they see the input fields (session_state.mag_plaatsen).
- Layout voorbeeld 8 (agreed): wide forklift path between the rows; the
  Eisele zone does not grow (cards smaller) and holds the parking place
  Gereed product (GEREED-1..8, bins); the washing part is in Vertanden:
  Gietwerk te wassen (GIET-1..4) above the washing machines, bins at
  WAS001 3 wide x 2 high (WAS001-1..6).
- Klaar voor P200 (P200-1..8): behaves as Halffabricaten (status
  Parkeerplaats vertanden, notification, reminder, urgency frame).
- Gereed product: placing a bin sends one push notification (ntfy channel
  NTFY_KANAAL_GEREED) to the fixed checkers. Filling uses the same order
  rule as the other bin places. If sending fails, the bin is still saved
  and the user is told to inform the checkers themselves (no retry).
  While bins stay, reminders follow (Rules/push-notifications.md).
- Star SR38-2 and SR38-1 are both drawn normally, work center DR0043.
- UR10 robots (working, moving, small cards): above Star SR38-2 and Sprint
  65-3, under Star SR38-1 and Sprint 65-2.
- The KUKA above the P90 and the UR10s at Star SR38-1 and SR38-2 carry a
  yellow/black "UNDER CONSTRUCTION" banner between the robot picture and
  its name (they still move; the card keeps its size).
- Between the cards (zones) runs a light grey walkway (#d3d7dc) with a
  white dashed centre line.
- Left zone: CTX400 (DR005) and HEC500D 1 (FR005) side by side, Broots
  (BR001) above the HEC500D 1; each with lamp, order card and machine window.
- Bottom row left to right: CTX400 / HEC500D 1 / Broots, wide walkway, Ruw
  gietwerk, Star, Sprints, Vertanden.
- Ruw gietwerk: pallet places RG-column-row, 3 high, 1..12 side by side
  (default 6). Article number must start with E. Making it narrower is
  refused while pallets stand in the columns that would fall away. Setting
  the width: administrator and the tick mag_plaatsen (RLS).
- The next version must follow the agreed design in
  tools/ontwerp_plattegrond/ (plattegrond_voorbeeld.png); change the layout
  only after showing the user an example first.
- The 6 working robots are clickable with only Storing melden and Onderhoud melden (same page
  rights as for machines), with a status lamp (red breakdown, blue maintenance, green works, grey
  under construction). Robots are not work centers: their codes (RB001..RB006) only exist in
  Storingen & onderhoud and never count in the planning or capacity. The KUKA "later" under the
  H50-1 is not clickable.
- Centraal magazijn (voorbeeld 10, to be approved): top left across the forklift path; Kardex, narrow
  walkway, UB Harderij and Verzinken (4 x 2, for De Gier bins like Gereed product; Kardex across from the Broots). These two parking places work like the others (UBH-, UBV-); the Kardex is only drawn.
- The Centraal magazijn card ends just right of the parking places. Next to it the card "Uitbesteed
  (nu weg)": Verzinkerij (1 row of 6 De Gier bins) and Harderij (a row Sabo and a row Bodycote, 6 each).
  Orders appear there automatically from the purchasing data (table uitbesteding): one bin per
  production order and supplier, from the date the purchase line was entered (Datum ingevoerd) when
  Besteld = J, until Ontvangen = J. Galvanizing -> Verzinkerij; hardening -> Sabo or Bodycote by the
  supplier name; other work or suppliers are not shown. Oldest first; more than 6 orders share the
  last place. No placing by hand; bins placed by hand earlier stay until removed. These automatic
  bins are not saved (no waiting-time history) and do not change the order status.
- Pallet Huis/Deksel at the mills: the article number must start with E
  (unmachined casting); the PO number is optional.
- Bins with a PO number on the parking places (Gereed product, Halffabricaten, Klaar voor P200, bins at WAS001; not
  the pallets) get a coloured frame with a sign: "!" red = behind schedule, 1 red, 2 orange,
  3 yellow = prio; no frame = no hurry. What counts is the first operation of the order that is not
  started and not completed: late (planned hours before the current week) -> "!", else its prio on
  that machine. No such operation left: any operation of the order late -> "!", else the stock
  urgency of the article (Rules/order-priority.md: 1 out of stock, 2 below, 3 at minimum).
  "!" goes before prio; with several bins on one place the most urgent wins.
- The sign is drawn large on the bin itself (all these parking places), instead of the label;
  the article number is in the large bins window.
- Late bins get a number per parking place group (HALF, P200, GEREED, WAS001): "!1" = take first,
  then "!2", ... Same order as the line of a machine (Rules/order-priority.md): prio set by the
  administrator first, then earliest Start volgend of the next operation (none left: of the late
  operations), then production number; "Geen prio" last. Same order in two bins = same number. The
  large bins window also shows per bin the turn, the planned start date and the work center.
