NAME:          Rules - Import production orders (OI_INPRO)
BELONGS TO:    Skills/import-production-orders-oi-inpro.md

RULES:
- Only the administrator may import.
- A new import replaces the entire previous order list.
- Status in OI_INPRO = progress of the order in Bemet:
  1 being entered, 2 costing awaiting completion, 3 quotation letter,
  4 include quotation, 5 order confirmation, 6 released for
  production, 7 given into production, 8 production papers printed,
  9 product internally complete/Exped., A arrange back order,
  B partial invoice/back order, C agreed partial delivery,
  D shipment complete, E fully invoiced, F secured,
  H prepare for history, I indirect, X production closed
- Orders with status 9, A, B, C, D, E, F, H, I and X are left out on
  import (they are complete or closed).
- The Orders page does not show the Bemet status; it shows the status
  from the planning instead (Gepland, In productie, Gestopt, Storing,
  Onderhoud, Order Gereed).
- Datum invoer (entry date) is filled for all orders and is the start
  of the lead time in the PCE (a start can never be before the entry
  date).
- OI_INPRO contains no old/closed orders; for that there is the
  separate import Order history (DO_ORDER).
