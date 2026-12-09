NAME:          Rules - Tool costs per order
BELONGS TO:    Skills/tool-costs-per-order.md

RULES:
- Operators book no tools. Tool costs are calculated from the benchmark
  tests (Gereedschap test) linked to the article number.
- Cost per piece of an article = sum of the cost per piece of its
  benchmark tests, one per operation + kind of operation (article number
  compared without spaces and case). Tool testing allows only one
  benchmark per article + kind; if older data still has two, the newest
  (test date) counts.
- Cost of an order = cost per piece of its article x pieces made:
  open orders "Gereed" from the order status, completed orders
  "Geproduceerd" from the order history. Nothing made yet = 0.
- A benchmark without a cost per piece (price or tool life missing) does
  not count and is reported in a warning.
- An order whose article has no benchmark has no cost; it is listed
  under "Orders zonder benchmark".
- The cost uses the benchmark as it is now: changing or replacing a
  benchmark changes the costs of all orders of that article.
- Open orders (orders import) and completed orders (order history,
  only orders that count as produced). An order in both counts once, as
  open. The year filter uses "Productie gereed" and only applies to
  completed orders.
- Per operation / machine / machine group: these come from the
  benchmark test; the machine group from the machine, otherwise from the
  operation (Draaien = A, Frezen = C, Vertanden = D).
- Costs are finance data: only the administrator and the addresses in
  GEREEDSCAP_KOSTEN_EMAILS (secrets) see the page.
- Never put real prices or names in code, tests or documentation.
