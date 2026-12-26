# Rules - Customer app

BELONGS TO: Skills/customer-orders.md

- Customers never get an account in the database of the production planning
  (everyone logged in there may read). They have a separate project.
- Only orders and customers in Overzicht GW (including special paint) and
  Overzicht THG (agreed with the user). Never De Gier itself. An order that
  was in there stays followed until shipped.
- A customer sees all own orders automatically, linked on the exact
  Klantnaam from Bemet, and can change nothing.
- By invitation only: sales with the tick (default off, given by the
  administrator) and the administrator. Sales sees only the customers they
  invited; the administrator sees everything.
- A changed delivery date is only shown after approval by sales. The first
  date is shown right away. Bemet stays leading: the change comes from the
  import, the app never changes Bemet.
- Sales gets a push notification when a date is waiting for approval, only
  for the customers they invited (agreed; to be built in part 2).
- Customers cannot request another delivery date (agreed); they call sales.
- Status: Gepland; In productie (tick Bouw, Spuit, Afbouw or Start); Gereed
  (tick Gereed, or nothing left to produce); Verzonden (Bemet status D or
  E), visible for 30 days.
- Order gone from the export, or moved to another customer: hidden for the
  first customer, never deleted. An empty import changes nothing.
- Never pass on prices, machines, breakdowns, scrap or names of employees.
- KLANT_SUPABASE_SERVICE_KEY is only in the secrets, never on GitHub and
  never in the secrets of the customer app.
