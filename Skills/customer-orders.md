# Customer app (Klantenapp)

NAME:          Customer app
CATEGORY:      Overviews
STATUS:        Part 1 built (database, security, passing on orders); not
               live. Still to build: inviting, approving dates, the app

GOAL:
Customers follow their own orders, by invitation only.

USERS:
- Customer: sees the own orders (separate app, separate database)
- Sales with the tick "Mag klanten uitnodigen" and the administrator:
  invite, revoke, approve delivery dates (part 2)

HOW IT WORKS:
1. The assembly import (Calc WerkVB) also stores which lines are ready or
   shipped (table gegevens, name "assemblage_afgehandeld").
2. klant_doorgeven.py (PC) reads the planning and copies only the orders of
   invited customers to the customer database.
3. A changed delivery date is put in leverdatum_voorstellen; the customer
   keeps seeing the old date until sales approves.

INPUT:   assembly import, assembly ticks, invited customers
OUTPUT:  tables klant_orders and leverdatum_voorstellen (customer database)

SETUP (later, together with part 2):
- Run sql/klantenapp/2026-12-klantenapp.sql in the customer project.
- Secrets on the PC: KLANT_SUPABASE_URL, KLANT_SUPABASE_SERVICE_KEY.
- Import Calc WerkVB once with the new version.
- Add klant_doorgeven.py to tools/taakplanner/controleer_taken.ps1.

FILES:
- utils/klant_orders.py, klant_doorgeven.py
- utils/assemblage.py (in_overzicht, lees_afgehandeld), paginas/beheer.py
- sql/klantenapp/2026-12-klantenapp.sql, tests/test_klant_orders.py

RULES:   see Rules/customer-orders.md

TESTED:  automatic tests with made-up customers; the SQL and Row Level
         Security on a local Postgres. Not with the real databases.
