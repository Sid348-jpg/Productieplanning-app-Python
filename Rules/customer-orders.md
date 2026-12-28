# Rules - Customer app

BELONGS TO: Skills/customer-orders.md

- Customers never get an account in the database of the production planning
  (everyone logged in there may read). They have a separate project.
- Only orders and customers in Overzicht GW and
  Overzicht THG (agreed with the user). Never De Gier itself. An order that
  was in there stays followed until shipped.
- Other articles with the same project number and customer as a motor or THG
  are shown too (agreed), so the customer sees more is coming than the motor.
  Also when already ready; not when already shipped before the project was
  followed. Never labour (SP. ARBEID) or P.LAK. No project number: no others.
- Those articles follow the same rules: a changed delivery date also waits for
  approval (agreed). They have no ticks, so they go from Gepland to Gereed.
- Potentiometer and gear set (TWS) are shown with the motor when filled in.
- Paint color (agreed): the P.LAK line is never shown as an order; its RAL color is
  shown with the GW motor(s) of the same customer and project. GW without a
  P.LAK line: RAL 5009 (standard). THG and unpainted articles: no color.
- In doubt (quantities differ, several colors in one project, or an import
  without project numbers): no color. Paint line gone from the export: the
  color stays.
- A customer sees all own orders automatically, linked on the exact
  Klantnaam from Bemet, and can change nothing.
- By invitation only: sales with the tick (default off, given by the
  administrator) and the administrator. Sales sees only the customers they
  invited; the administrator sees everything. The tick is enough to see the
  page Klanten; it is not assigned as a page.
- One salesperson per customer (agreed): inviting for a customer with an
  active invitation from another salesperson is refused. The administrator
  may always, and an invitation from the administrator does not count here.
- First login with a temporary password (agreed): made by the app, shown
  once, never stored; sales passes it on.
- With the temporary password the customer sees no orders: first choose an
  own password, different from the temporary one.
- Revoking works at once (an open screen: at the next click, within 10
  seconds) and never deletes the account or orders.
- The service key skips Row Level Security, so utils/klant_toegang.py checks
  itself, on every change, whether this user may do it.
- Only the date that was on the screen is approved. If the import changed it
  meanwhile, nothing is approved. There is no reject: correct it in Bemet.
- A changed delivery date is only shown after approval by sales. The first
  date is shown right away. Bemet stays leading: the change comes from the
  import, the app never changes Bemet.
- Sales gets a push notification when a date is waiting for approval, only
  for the customers they invited (agreed), once per date. The administrator
  only for the own invitations. Failed or no channel yet: again next run.
- Customers cannot request another delivery date (agreed); they call sales.
- The customer app is in Dutch, English, German, French and Spanish; any
  other browser language gets English. It shows the contact details
  (name, phone, email) of the salesperson who invited the customer (agreed).
  Those are the only employee details a customer sees. Everyone fills in
  only the own details; the email is always the login address.
- Status: Gepland; In productie (tick Bouw, Spuit, Afbouw or Start); Gereed
  (tick Gereed, or nothing left to produce); Verzonden (Bemet status D or
  E), visible for 30 days.
- Order gone from the export, or moved to another customer: hidden for the
  first customer, never deleted. An empty import changes nothing.
- Never pass on prices, machines, breakdowns, scrap or names of
  employees (except the contact above).
- The customer's app has no filter on customer name: Row Level Security
  decides. The connection (login) and the data belong to one visitor: never
  in st.cache_resource or st.cache_data.
- The customer's app only starts with the publishable key and never shows
  technical errors to the customer.
- KLANT_SUPABASE_SERVICE_KEY is only in the secrets of the planning, never on GitHub and
  never in the secrets of the customer app.
- App tile: the G in the ring with "Klant" below. The smallest sizes (browser
  tab, Windows taskbar) only show the G, because the text is unreadable there.
