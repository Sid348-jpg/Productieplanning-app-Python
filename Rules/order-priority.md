NAME:          Rules - Order priority (Prio 1-3 per machine)
BELONGS TO:    Skills/order-priority.md

RULES:
- Prio is per operation (production order + work center) and per
  machine (work center as shown in the planning, also after a move).
  Each machine has at most three places: Prio 1, Prio 2, Prio 3.
- In the line of a machine: operations that are not completed (not
  Order Gereed) that are late (red, see below), or of articles with a
  minimum stock above 0 and stock at or below the minimum.
- Late = the operation has planned hours in a week before the current
  week (the "Achterstand" column, red article number in the planning).
  Late operations always come first in the line, whatever the stock
  (also with enough stock or no minimum), because stock can run out in a
  few weeks or an external operation can still follow. Among them:
  earliest Start volgend first (then production number).
- Order after the late operations (most urgent first):
  1. stock 0 or less
  2. stock above 0 but below the minimum
  3. stock exactly at the minimum
  Same urgency: earliest Start volgend first (then production number).
- The first three of the line get Prio 1, 2, 3. A completed operation
  leaves the line, so the others move up and the next one becomes
  Prio 3. Stock changes (new LM_MAT import) can change the line.
- Adjusting: only the administrator (BEHEERDER_EMAIL, Siddiq), in the
  window Order starten/stoppen:
  - Prio 1/2/3: the operation gets that place, the others move down.
    The new top 3 of that machine is saved (rank 1-3) and stays in
    front of the automatic line; these also move up when one is
    completed. An operation pushed out of the top 3 becomes automatic
    again. Also possible for operations above the minimum.
  - Geen prio (rank 0): the operation is out of the line.
  - Automatisch: the adjustment of that operation is deleted.
- Table order_prio: productieordernr + bewerkingsplaats (key), prio
  (0 = geen prio, 1-3 = fixed rank). Old rows without work center are
  ignored.
- Database: everyone logged in may read; only
  siddiq.klein@degierdrivesystems.com may add, change or delete.
- Pill colors: Prio 1 red (#D0323A), Prio 2 orange, Prio 3 yellow.
- The order of the rows in the planning is not changed by the prio.
- Refreshed right away after saving, starting, stopping or reporting
  complete.
- Hub: the read-only hub summary shows the same Prio 1-3 per machine
  (shared rules in utils/prio_regels.py); the hub cannot change a prio.
