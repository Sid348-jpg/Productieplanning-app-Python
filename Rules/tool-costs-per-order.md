NAME:          Rules - Tool costs per order
BELONGS TO:    Skills/tool-costs-per-order.md

RULES:
- Cost per order = sum of (booked quantity x price per piece of that
  tool). A tool without a price counts as 0 and is listed in a warning.
- The price is the CURRENT price: changing a price changes the costs of
  all earlier bookings too. (Open question: should a booking keep the
  price of its day?)
- Cost per made piece = costs / pieces made ("Gereed" from the order
  status); empty while nothing is made yet.
- A booking has an order, an operation (work center) and a machine. The
  machine group comes from the work center. The benchmark tool price per
  operation (tool testing) is planned for later, not built yet.
- The table shows the operations of the planning (weekly load), like the
  planning page: completed ones grey and struck through.
- The ‼️ warning at "Order gereed" only applies to cutting machine groups
  A-D (not group E, e.g. washing). It never blocks: the operator can
  continue.
- Inserts (wisselplaten): the price is per plate and the cost is the
  total number of plates x price. The cutting edges used are only
  recorded (for tool life) and do not change the cost. Booking an insert
  requires the cutting edges used (at least 1); more edges than plates x
  edges per plate gives a warning and is not saved.
- Whether a tool is an insert, and its cutting edges per plate, is set at
  the tool (when created, or by the administrator in the price list).
- Tool list import (no price column): only adds new tools (code +
  description); existing tools and prices are not changed.
- Every tool has two prices: new and reground (nageslepen). A booking is
  new or reground (chosen when booking, default new) and uses that price;
  a reground booking without reground price counts as "no price" (no
  fallback to the new price). A price of 0 counts as no price.
- Import from the cabinet export: the tool code is the column "Artikel"
  (not the barcode or supplier number); status Nieuw gives the new price,
  Nageslepen the reground price; other statuses (e.g. Gebruikt) no price.
- Price import: matching on tool code (case does not matter); duplicate
  codes in the file count once (first line with a price above 0, per
  status); new tools without a price are still added to the list (without
  price); prices are only saved after "Overnemen" and only by
  the administrator. Tools missing from the file are not changed or deleted.
- Prices and costs are finance data: only siddiq.klein@degierdrivesystems.com,
  arjen.vanbergen@..., deon.els@..., thijs.dejong@...,
  wouter.vanmeijgaarden@... (all @degierdrivesystems.com). Same addresses
  in the SQL (Row Level Security) and in the app (BEHEERDER_EMAIL and
  GEREEDSCAP_KOSTEN_EMAILS in the secrets).
- Everyone logged in may book and add a new tool, but never sees prices.
  A booking is always saved under the booker's own address.
- Deleting a booking: the booker or the administrator.
- Only the administrator changes prices; prices are ex VAT.
- Never put real prices or names in code, tests or documentation.

- Barcodes: table gereedschap_barcodes (barcode number -> tool code).
  Matching ignores spaces, a trailing ".0" (Excel) and leading zeros; a
  tool code equal to the number also matches. An already linked barcode is
  never changed by the app (only the administrator can). Everyone may link
  a new barcode, only while booking. The barcode is read with the free
  library zxing-cpp; no key or account needed.
- Photo of the box on Gereedschap boeken: same rules as in
  Rules/tool-testing.md. A read code that matches a known tool (case and
  spaces ignored) selects it; otherwise a new tool is filled in, never
  saved without the user tapping "Boeken".
- Kind of tool ("Soort gereedschap") is the same list as the tool type
  at Gereedschap testen; tools without a kind are "Onbekend" in the costs.
  Only the administrator changes the kind of an existing tool.

OPEN QUESTIONS (ask the user, do not assume):
- Should a booking keep the price of its day (price history)?
- Benchmark tool price per operation: how exactly (later)?
