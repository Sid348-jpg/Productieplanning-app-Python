NAME:          Rules - Tool costs per order
BELONGS TO:    Skills/tool-costs-per-order.md

RULES:
- Operators book no tools. Tool costs are calculated from the benchmark
  tests (Gereedschap test) linked to the article number.
- Cost per piece of an article = sum of the cost per piece of ALL
  benchmark tests with that article number (article number compared
  without spaces and case).
- Cost of an order = cost per piece of its article x pieces made
  ("Gereed" from the order status). Nothing made yet = 0.
- A benchmark without a cost per piece (price or tool life missing) does
  not count and is reported in a warning.
- An order whose article has no benchmark has no cost; it is listed
  under "Orders zonder benchmark".
- The cost uses the benchmark as it is now: changing or replacing a
  benchmark changes the costs of all orders of that article.
- Only open orders are shown (the orders table from the import).
- Per operation / machine / machine group: these come from the
  benchmark test; the machine group from the machine, otherwise from the
  operation (Draaien = A, Frezen = C, Vertanden = D).
- Costs are finance data: only the administrator and the addresses in
  GEREEDSCAP_KOSTEN_EMAILS (secrets) see the page.
- Never put real prices or names in code, tests or documentation.

OPEN QUESTIONS (ask the user, do not assume):
- Should completed orders (order history) also get a cost?
- Several benchmarks for the same operation of one article are all
  added up; is that what is wanted?
