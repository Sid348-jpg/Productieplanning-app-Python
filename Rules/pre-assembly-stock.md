# Rules - Pre-assembly stock

BELONGS TO: Skills/pre-assembly-stock.md

- Stock = sum of all bookings of an article. It is not linked to Bemet or to
  the assembly planning.
- Gebouwd adds, Gebruikt subtracts (never more than the stock), Geteld sets
  the stock to the counted number (the difference is booked).
- Bookings cannot be changed or deleted; correct with Geteld.
- Article numbers are stored in capitals. Articles are never deleted, only
  set out of use.
- Minimum per article; 0 = no minimum. Red when stock is below the minimum.
- Push notification (per article on/off): only when a booking takes the stock
  from at or above the minimum to below it. If sending fails, the booking
  stays and the user sees a warning.
- Production date is optional (only for Gebouwd). Built per week uses the
  ISO week of the production date, otherwise of the booking.
- Read: everyone logged in (page only when assigned). Book and manage
  articles: the administrator and users with "Mag assemblage afvinken"
  (also enforced by Row Level Security).
