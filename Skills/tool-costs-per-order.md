NAME:          Tool costs per order (Gereedschap boeken / Gereedschapskosten)
CATEGORY:      Production
APP VERSION:   Python / Streamlit
STATUS:        First version, to be tried on the test app; the SQL
               sql/2026-12-gereedschap-kosten.sql must be run first

GOAL:
Track what the tools (cutting tools, inserts, drills, ...) cost per
production order. Operators take tools from the cabinet themselves, so
they book them on the order in the app. This is NOT linked to the Guhring
cabinet (an export from the cabinet is too expensive for now).

USERS:
- Everyone logged in: page "Gereedschap boeken" (quantities only, no
  prices)
- Administrator + the addresses in GEREEDSCAP_KOSTEN_EMAILS: page
  "Gereedschapskosten" (costs per order)
- Only the administrator changes the price list

HOW IT WORKS:
1. Page "Gereedschap boeken" (menu heading Verspaning): a table of the
   open operations like the planning (without the week columns):
   Artikelnummer, Status, Prio, Productienr, Omschrijving, Machine, Start
   volgend, with the filters Machinegroep, Machine and Zoeken. Tap the row
   (article number) of the order; "← Andere order" goes back to the table.
   The columns are fixed (cannot be dragged or resized) and as wide as
   their longest text.
   "Order staat niet in de lijst" gives a search box with all orders.
   Then choose the machine (the machine the order is running on is
   already chosen, marked "draait nu"; otherwise the machine of the
   tapped row comes first and is chosen when its work center has one
   machine), choose the tool (tools already booked on this order are on top, with a star;
   "+ Nieuw gereedschap..." adds a tool with code and description; tick
   "Dit is een wisselplaat" and fill in the cutting edges per plate for
   inserts), fill in the quantity, choose "Nieuw" or "Nageslepen"
   (default Nieuw), tap "Boeken".
   For an insert the form asks "Platen in totaal" and "Snijkanten
   gebruikt (in totaal)".
   From the Dashboard: tile "Gereedschap boeken" -> machine group ->
   machine -> this page with the filters already on that machine, and
   that machine chosen in the form.
   Booking also works while the order is still running: in the window
   "Order starten / stoppen" a running order has the button
   "Gereedschap boeken", which opens this page with the order and
   machine chosen.
1b. Barcode: on "Gereedschap boeken" (after choosing the order) the expander
   "Barcode scannen of getal intikken" reads the barcode from a photo
   (camera of the phone/tablet), or the number can be typed or scanned with
   a separate scanner. The tool linked to that number is chosen. If the
   number is not linked yet, choose the tool (or "+ Nieuw gereedschap...")
   yourself: tapping "Boeken" links the barcode to it, so it works by
   itself next time. The same scan is on Gereedschap testen (only looks up,
   linking is done at booking). The links come from the import (below) or
   from this manual linking.
1a. Photo of the box: on "Gereedschap boeken", once the order is chosen,
   the expander "Foto van het doosje" reads the box (same as at Gereedschap
   testen). A known tool code is chosen; an unknown one fills "+ Nieuw
   gereedschap..." (code, description, kind, insert and edges) to check.
   A new tool also gets a "Soort gereedschap" (same list as the "Type
   gereedschap" at Gereedschap testen).
2. Below it the bookings of this order (quantities, date, who). You can
   delete your own booking (the administrator any booking).
3. Page "Gereedschapskosten" (only with access):
   - tab "Kosten per order": total, per order the number of tools, costs,
     pieces made (Gereed) and cost per made piece; pick one order to see
     its bookings with price and cost;
   - tab "Per bewerking, machine, groep": costs per operation (order +
     work center), per machine, per machine group (A Draaien, ...) or per
     kind of tool (Soort gereedschap, same list as at Gereedschap testen);
     bookings without a machine are under "Onbekend";
   - tab "Prijslijst": price per piece (per plate for inserts) and the
     columns "Wisselplaat" / "Snijkanten per plaat" and "Soort" per tool
     (administrator edits)
     and "Prijslijst of gereedschapslijst importeren": upload the
     supplier's Excel/CSV (e.g. Guhring), pick the columns (guessed from
     the headers), see per line New / Duurder / Goedkoper / Gelijk /
     Nieuwe prijs / Geen prijs with old and new price, then one click
     "Overnemen" (with "Kolom met het getal van de barcode" the barcode
     numbers of the Guhring cabinet export are linked to the tools;
     new tools are added to the list, changed prices saved;
     tools not in the file stay as they are). With "Kolom met prijs:
     (geen)" it is a tool list: only Nieuw / Al in de lijst, and only the
     new tools (code + description) are saved.
     "Kolom met Nieuw / Nageslepen" (guessed: "Artikel status" in the
     export of the tool cabinet): lines with status Nieuw give the new
     price, Nageslepen the reground price, other statuses (e.g.
     Gebruikt) no price. "Nageslepen prijs" = only the reground price
     changes. The price list has the columns "Prijs per stuk" (new) and
     "Prijs nageslepen".
4. ‼️ Warnings for orders without booked tools:
   - when an operator reports an order complete ("Is de order gereed?"
     -> Ja) on a cutting machine (group A-D) and nothing is booked on
     the order, a warning shows first; "Toch gereedmelden" continues,
     "Annuleren" goes back to book;
   - on the tab "Kosten per order" a list of orders that were started
     but have no bookings (only starts after the first booking).

INPUT: open orders (table gegevens, "orders"); bookings and price list.
OUTPUT: costs per order = sum of quantity x current price.

FILES:
- paginas/gereedschap_boeken.py, paginas/gereedschap_kosten.py,
  paginas/startscherm.py (the Dashboard tile)
- components/barcode_scan.py, utils/barcode.py, sql/2026-12-gereedschap-barcodes.sql
  (barcode of the box),
- components/doosje_foto.py, utils/doosje_lezen.py (photo of the box),
  sql/2026-12-gereedschap-soort.sql (column soort),
  utils/gereedschap_kosten.py (calculation), utils/gereedschap_kosten_opslag.py,
  utils/gereedschap_prijzen_import.py (price import),
  components/order_actie.py (the warning at "Order gereed")
- sql/2026-12-gereedschap-kosten.sql (tables and access),
  sql/2026-12-gereedschap-nageslepen.sql (reground price and booking)
- tests/test_gereedschap_kosten.py, test_gereedschap_prijzen_import.py,
  test_gereedschap_boeken_pagina.py, test_gereedschap_waarschuwing.py

TEST STATUS: automatic tests with example data; not yet tried on the
real database or on the test app.
