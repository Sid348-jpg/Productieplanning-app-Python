# Rules - Follow orders

BELONGS TO: Skills/follow-orders.md

- Only the administrator and users with "Mag orders volgen" (column
  mag_volgen, default off) may follow (agreed with the user). Without it
  there is no tick box, bell or list, and order_volgen.py sends nothing;
  the followed orders are kept and count again when the tick returns. This
  is checked by the app and the script, not by Row Level Security.
- Each user reads and changes only their own rows. The administrator
  (siddiq.klein@degierdrivesystems.com) can read and change all rows, which
  the PC script needs.
- Each user has an own, random ntfy channel; messages only for own orders.
- A follow is per production number + article, per source (machining or
  assembly).
- Messages: started (only the first time), delivery date changed, ready.
  Ticking an order gives no message for what already happened.
- Started: machining = a first start booked in the app; assembly = Bouw,
  Spuit or Afbouw ticked (THG: Start).
- Ready: machining = no longer open in Bemet (OI_INPRO); assembly = tick
  Gereed, or nothing left to produce according to the assembly export. So
  it depends on how often Bemet is imported.
- After "ready" the follow is removed. An empty or unreadable order list
  never counts as ready.
- A failed message is sent again the next run.
