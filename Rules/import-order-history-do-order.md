NAME:          Rules - Import order history (DO_ORDER)
BELONGS TO:    Skills/import-order-history-do-order.md

RULES:
- Only the administrator may import.
- Import as often as wanted; never throw away old orders.
- Only articles starting with F. or P. are included (filter both in the
  Bemet export and in the app).
- An order counts as produced if:
  status is 9 to X  AND  Geproduceerd > 0
  (status 9 = order complete in production)
- The year of the order follows from the date "Productie gereed".
- Note: "Productie gereed" is the planned date on which the order must
  be packed on the pallet, not the actual completion date. Orders can
  therefore have a date in 2027; sometimes Productie gereed equals the
  delivery time.
- The order history is in its own table, not in the table "gegevens"
  (the list is too large).
