NAME:          Rules - Tool catalogue (Gereedschapscatalogus)
BELONGS TO:    Skills/tool-catalogue.md

RULES:
- Everyone logged in may read the catalogue; only the administrator
  imports (Row Level Security in sql/2026-12-gereedschap-catalogus.sql).
- Import never deletes items; same supplier + code (case-insensitive) is
  one item. Rows without a code are skipped. A code twice in one file:
  the last row counts.
- Brand column: each row is stored under its brand. A brand that matches
  an existing supplier name (ignoring case, spaces and ü/u) gets that
  name. Empty brand cell: the supplier chosen at the import. The same
  code with two brands is two items.
- Prices: Dutch (1.234,50) and plain (12.50) notation are read.
- A test price follows the newest price list (agreed with the user): when
  supplier and tool code of a test are in the catalogue, the catalogue
  price is used everywhere (overview, reports, tool costs per order). The
  price of the test day is not kept.
- Barcodes are compared as numbers without leading zeros (EAN/UPC).
- Copy a benchmark to another article: only tool and cutting data are
  copied (supplier, code, description, type, holder, barcode, price,
  number of edges, cutting data, extra parameters). Tool life, times,
  machine, series, operator, remarks and photos stay empty and are
  filled in per article. The copy is a benchmark of the new article; if
  that article already has a benchmark for the same operation and kind,
  nothing is copied (never replace it silently).
- Never put real prices in code, tests or documentation.
