NAME:          Rules - Pull to vertanden
BELONGS TO:    Skills/pull-vertanden.md

RULES:
- Material is "klaar" only when the order stands on a parking place
  Vertanden (HALF- or P200-) on the floor plan. Newest placement of the order
  wins (as for the other place statuses).
- The pill and the list are on the next operation of the order that is
  still Gepland (not started, not complete). Started, stopped and
  completed operations do not appear in the list.
- Bemet stays leading for delivery dates (customer reservations). The
  list only shows what can be started now; it never hides late work.
- Order of the list: (1) late operations (Achterstand) first, earliest
  Start volgend first; (2) then stock 0 or less, below the minimum, at
  the minimum, the rest; (3) same: earliest Start volgend first, no date
  last. Same rules as the Prio (Rules/order-priority.md).
- Orders outside the house (UB, uitbesteding) are reported complete per
  operation, so they are not in the list. The final completion is
  reported when they are back.
- ntfy: one message when a bin is placed on a HALF- or P200- place, then a
  reminder after 2, 4, 6, ... days while it stays (one message with all
  bins). Only Mon-Fri 7:00-16:00 (the script runs every working day at
  7 h). On Monday the weekend days count too, so a reminder due in the
  weekend is not lost. Same channel as Gereed product
  (NTFY_KANAAL_GEREED); no channel = no message, no error. On failure
  no retry; the next day reports again.
- Tests never send real notifications (see Rules/push-notifications.md).
