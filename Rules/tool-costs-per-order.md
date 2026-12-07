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

OPEN QUESTIONS (ask the user, do not assume):
- Booking by machine, and cost per machine?
- A "no tools booked yet" warning on finished orders?
