NAME:          Rules - Edit and delete bookings
BELONGS TO:    Skills/edit-and-delete-bookings.md

RULES:
- Only the administrator (BEHEERDER_EMAIL) sees the block.
- The stop time must be after the start time.
- The same checks as in the scrap window: cause and number per scrap
  line, maximum number of parts per cause, and with a completion report
  setup time and cycle time are required.
- Deleting a completion report or turning "gereedgemeld" off: the
  operation then goes back to Gestopt or In productie.
- If nothing is changed (Supabase returns no row), the app shows a
  message: Row Level Security does not allow it.
