# Customer app (Klantenapp)

NAME:          Customer app
CATEGORY:      Overviews
STATUS:        Part 1 (database, security, passing on orders), part 2
               (page Klanten, push notification) and part 3 (the app the
               customer opens) built; live since December 2026

GOAL:
Customers follow their own orders, by invitation only.

USERS:
- Customer: sees the own orders (separate app, separate database)
- Sales with the tick "Mag klanten uitnodigen" and the administrator:
  invite, revoke, approve delivery dates (page Verkoop > Klanten)

HOW IT WORKS:
1. The assembly import (Calc WerkVB) also stores which lines are ready or
   shipped (table gegevens, name "assemblage_afgehandeld").
   Also the other articles from the same projects.
2. klant_doorgeven.py (PC) reads the planning and copies only the orders of
   invited customers to the customer database: motors and THG (hoofdproduct),
   plus the other articles of those projects, with potentiometer and gear set.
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
7. Page Klanten, "Mijn contactgegevens": everyone who invites fills in the
   own name and phone once (table verkopers). Not filled in: the customer
   only sees the email address.

THE CUSTOMER'S APP (folder klantenapp/):
- Separate Streamlit app, own web address, only the customer database
  (publishable key, never the service key). Loads nothing from the internal
  app, except the logo.
- Layout: tools/ontwerp_klantenapp/voorbeeld-klantenapp.html (approved):
  login, "Mijn orders" with search while typing and filter on status.
- One card per project (agreed) with all its products, the motor first; the
  progress bar only at the motor or THG. No project number: a card of its own.
  While searching or filtering the card shows "2 / 5 producten". Order of the
  cards: delivery date, shipped last.
- "Laatste wijziging" = the last time one of the orders changed, not the last
  time klant_doorgeven.py ran.
- After the temporary password an own password must be chosen first (at least
  8 characters). Inviting sets the mark tijdelijk_wachtwoord on the account
  (user_metadata); choosing an own password clears it.
- Dutch, English, German, French and Spanish: the language of the browser
  (other languages: English), or the list at the top (also in the address:
  ?taal=de). Descriptions from Bemet are shown as they are.
- Paint color on its own line below the description, in that color (screen
  approximation, RAL_KLEUR in klant_scherm.py; light colors on a dark
  background, unknown colors in normal text). klant_doorgeven.py stores it
  behind the description (" · RAL 5009"), so no extra column is needed.
- Contact below the orders: the salesperson who invited this customer.
- The login is not remembered: after closing or refreshing, log in again.
- Data is remembered for 10 seconds per visitor, never shared.
- App tile (home screen, installed app): white, red G in the ring of the
  logo, "Klant" below (chosen by the user). Apple gets it through an
  apple-touch-icon, Android and Windows through klantenapp/static/
  manifest.json; both are set by a script (TEGEL_JS in klant_scherm.py),
  because Streamlit has no setting for it.

INPUT:   assembly import, assembly ticks, invited customers
OUTPUT:  tables klant_gebruikers, klant_orders and leverdatum_voorstellen
         (customer database); push notification for sales

SETUP:
- Run sql/klantenapp/2026-12-klantenapp.sql in the project klantenapp (again
  for part 2: column gemeld; again for part 3: table verkopers;
  again for the project cards: columns potmeter, tandwielset, hoofdproduct).
- Run sql/2026-12-klanten-uitnodigen.sql in the project Productieplanning.
- Secrets on the PC and in Streamlit Cloud: KLANT_SUPABASE_URL,
  KLANT_SUPABASE_SERVICE_KEY.
- Import Calc WerkVB once with the new version.
- On the PC: tools/taakplanner/controleer_taken.ps1 -Aanmaken (every 10
  minutes, 6:00-20:00).
- Give sales the tick on the page Gebruikers.
- Customer's app: a separate app in Streamlit Cloud, main file
  klantenapp/app.py, Python 3.13, public (the login protects the data).
  Secrets, only these two: KLANT_SUPABASE_URL and
  KLANT_SUPABASE_PUBLISHABLE_KEY (Supabase, project klantenapp, Settings >
  API Keys). For testing: on branch test, and invite an own email address.

FILES:
- utils/klant_orders.py, klant_doorgeven.py
- utils/klant_toegang.py (inviting, approving, notification),
  paginas/klanten.py
- klantenapp/app.py (screens), klant_scherm.py (reading, cards),
  klant_teksten.py (all languages), requirements.txt (own, short list)
- klantenapp/static/ (app tiles and manifest.json)
- tools/ontwerp_klantenapp/ (approved example, made-up data; maak_tegel.js
  makes the tiles)
- utils/assemblage.py (in_overzicht, lees_afgehandeld), paginas/beheer.py
- sql/klantenapp/2026-12-klantenapp.sql, sql/2026-12-klanten-uitnodigen.sql
- tests/test_klant_orders.py, tests/test_klant_toegang.py,
  tests/test_klantenapp.py

RULES:   see Rules/customer-orders.md

TESTED:  automatic tests with made-up customers; the SQL and Row Level
         Security on a local Postgres; the customer's app in a browser
         against an imitation Supabase. In the test app with the real
         databases: inviting, logging in and passing on orders (by the user).
