# Follow orders (Orders volgen)

NAME:          Follow orders
CATEGORY:      Overviews
STATUS:        New; to be tried in the test app

GOAL:
A colleague (e.g. sales or logistics) keeps an eye on specific orders and
gets a push notification only for those.

USERS:
- The administrator, and users with the tick "Mag orders volgen"
  (Gegevensbeheer > Gebruikers, default off), on the pages they may see
- The PC that sends the messages (order_volgen.py)

HOW IT WORKS:
1. Production planning: tap the order, tick "Volg deze order" in the window.
   Assemblageplanning (Planning GW and THG): tap the article number, tick
   "Volg deze order" (a bell shows the followed lines).
   Page Productieorders: choose orders in "Orders die ik volg".
2. Once: the fold-out block "Meldingen instellen" shows the own channel name; subscribe
   to it in the ntfy app (phone) or on ntfy.sh/app in Edge/Chrome (pc).
3. order_volgen.py runs on the PC every 10 minutes (6:00-20:00, every day)
   and sends one message per person with what changed: started,
   delivery date changed, ready.
4. After "ready" the tick is removed automatically.

INPUT:   orders (OI_INPRO), order_starts, assembly export and ticks
OUTPUT:  push notification on the own channel

SETUP (once):
- Run sql/2026-12-orders-volgen.sql in Supabase.
- Give colleagues the tick "Mag orders volgen".
- On the PC: tools/taakplanner/controleer_taken.ps1 -Aanmaken
- No new secrets (uses BEHEERDER_EMAIL and BEHEERDER_WACHTWOORD).

FILES:
- utils/volg_melding.py (which message), utils/volg_opslag.py (app storage)
- components/orders_volgen.py, components/volg_uitleg.py,
  components/volg_venster.py
- paginas/orders.py, paginas/assemblage.py, components/order_actie.py
- order_volgen.py, tests/test_volg_melding.py

RULES:   see Rules/follow-orders.md

TESTED:  automatic tests with example data and a fake database. Not yet
         with the real database, real notifications or the Task Scheduler.
