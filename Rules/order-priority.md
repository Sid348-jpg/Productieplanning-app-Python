NAME:          Rules - Order priority (Prio 1-3)
BELONGS TO:    Skills/order-priority.md

RULES:
- Only articles with a minimum stock above 0 get an automatic prio.
- Automatic prio, from the stock of the article (LM_MAT, column
  voorraad) against the minimum stock:
  - Prio 1: stock 0 or less
  - Prio 2: stock above 0 but below the minimum
  - Prio 3: stock exactly at the minimum
  - Stock above the minimum: no prio
- Only orders in the planning (weekly load) count; an order whose
  operations are all completed (Order Gereed) gets no prio, and a
  completed operation shows no prio.
- The prio is per production order (number without /001): all
  operations of that order show the same pill.
- Only the administrator (BEHEERDER_EMAIL, Siddiq) can adjust it, in
  the window Order starten/stoppen. Choices: Automatisch (no
  adjustment), Prio 1, Prio 2, Prio 3, Geen prio. An adjusted prio
  always wins over the automatic one, also for orders above the
  minimum. Saved in table order_prio (prio 0 = geen prio);
  Automatisch deletes the row.
- Database: everyone logged in may read order_prio; only
  siddiq.klein@degierdrivesystems.com may add, change or delete.
- Pill colors: Prio 1 red (#D0323A), Prio 2 orange, Prio 3 yellow.
- The order of the planning is not changed by the prio.
- Remembered for 5 minutes; refreshed right away after saving.
