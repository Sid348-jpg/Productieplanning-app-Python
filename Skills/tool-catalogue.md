NAME:          Tool catalogue (Gereedschapscatalogus)
CATEGORY:      Production
APP VERSION:   Python / Streamlit
STATUS:        Built; needs sql/2026-12-gereedschap-catalogus.sql; not yet
               tested with a real price list

GOAL:
Use the price lists of tool suppliers (first Guhring, later others) as a
database: code, description, price and barcode/EAN. Gereedschap test fills
its fields from it, and a new price list updates the prices.

USERS:
- Everyone logged in: reads the catalogue (via Gereedschap test)
- Administrator: imports price lists (Beheer, tab "Catalogus")

HOW IT WORKS:
1. Beheer > Catalogus: pick the supplier (or a new one), upload the Excel
   or CSV price list. The app guesses which column is code, description,
   price, barcode/EAN and brand ("Merk / leverancier per regel"); the
   choices show the Excel column letter (e.g. "H - EAN"); check and
   change them. With a brand column every row goes under its own brand
   (a list from one supplier can hold several brands); the chosen
   supplier is only used for rows without a brand. The app shows the
   count per brand and warns when the codes look like barcodes. It shows how many items
   are new, have a new price or are unchanged, then "Importeren".
2. Import = upsert on supplier + code: existing codes get the new price,
   description and barcode; new codes are added; nothing is deleted.
3. Gereedschap test > Nieuwe test: type a code or scan/type a barcode.
   Found in the catalogue: code, description, supplier and price are
   filled in (check them); the barcode is saved with the test.
4. Prices of saved tests follow the newest price list (see rules): the
   app replaces the test price by the catalogue price when the supplier
   and tool code match. This also changes the tool costs per order.
5. Tab "Instelblad" (Gereedschap test): choose an article, see its
   benchmarks (tool, cutting data, results), download them as PDF, and
   "Kopiëren naar ander artikel" for a benchmark.

TABLES: gereedschap_catalogus (leverancier, code, omschrijving, prijs, ean,
bijgewerkt; unique leverancier + code), gereedschap_testen.omschrijving.
