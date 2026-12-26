# Customer app (Klantenapp)

NAME:          Customer app
CATEGORY:      Overviews
STATUS:        Part 1 (database, security, passing on orders) and part 2
               (page Klanten, push notification) built; not live. Still
               to build: part 3, the app the customer opens

GOAL:
Customers follow their own orders, by invitation only.

USERS:
- Customer: sees the own orders (separate app, separate database)
- Sales with the tick "Mag klanten uitnodigen" and the administrator:
  invite, revoke, approve delivery dates (page Verkoop > Klanten)

HOW IT WORKS:
1. The assembly import (Calc WerkVB) also stores which lines are ready or
   shipped (table gegevens, name "assemblage_afgehandeld").
2. klant_doorgeven.py (PC) reads the planning and copies only the orders of
   invited customers to the customer database.
3. A changed delivery date is put in leverdatum_voorstellen; the customer
   keeps seeing the old date until sales approves.
4. Page Klanten, inviting: choose the customer (name from Bemet) and fill in
   the email address. The app makes the account and shows a temporary
   password once; sales passes it on. "Intrekken" closes the access at once.
   Password lost: revoke and invite again.
5. Page Klanten, delivery dates: old and new date per order, "Goedkeuren"
   shows the new date to the customer.
6. klant_doorgeven.py also sends sales one push notification with the new
   waiting dates (own channel, "Meldingen instellen" on the page).

PART 3 (to be built, agreed with the user):
- Separate Streamlit app for the customer, own web address, only the
  customer database (publishable key, never the service key).
- Layout: tools/ontwerp_klantenapp/voorbeeld-klantenapp.html (approved):
  login, "Mijn orders" with search, filter on status and a progress bar per
  order. Also: choose an own password after the temporary one.
- Dutch and English. Descriptions from Bemet are shown as they are.
- Contact: name, phone and email of the salesperson who invited this
  customer. Sales fills in the own details once on the page Klanten; needs an
  extension of the customer database (first give the SQL to the user).
- Test account: invite an own email address in the test app.

INPUT:   assembly import, assembly ticks, invited customers
OUTPUT:  tables klant_gebruikers, klant_orders and leverdatum_voorstellen
         (customer database); push notification for sales

SETUP:
- Run sql/klantenapp/2026-12-klantenapp.sql in the project klantenapp (again
  for part 2: column gemeld).
- Run sql/2026-12-klanten-uitnodigen.sql in the project Productieplanning.
- Secrets on the PC and in Streamlit Cloud: KLANT_SUPABASE_URL,
  KLANT_SUPABASE_SERVICE_KEY.
- Import Calc WerkVB once with the new version.
- On the PC: tools/taakplanner/controleer_taken.ps1 -Aanmaken (every 10
  minutes, 6:00-20:00).
- Give sales the tick on the page Gebruikers.

FILES:
- utils/klant_orders.py, klant_doorgeven.py
- utils/klant_toegang.py (inviting, approving, notification),
  paginas/klanten.py
- tools/ontwerp_klantenapp/ (approved example for part 3, made-up data)
- utils/assemblage.py (in_overzicht, lees_afgehandeld), paginas/beheer.py
- sql/klantenapp/2026-12-klantenapp.sql, sql/2026-12-klanten-uitnodigen.sql
- tests/test_klant_orders.py, tests/test_klant_toegang.py

RULES:   see Rules/customer-orders.md

TESTED:  automatic tests with made-up customers; the SQL and Row Level
         Security on a local Postgres. Not with the real databases.
