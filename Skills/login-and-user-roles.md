NAME:          Login and user roles
CATEGORY:      Login and administration
APP VERSION:   Python / Streamlit (previously also in React)
STATUS:        Done and working (local and online)

GOAL:
Only own employees can use the app. The administrator may import and
change data, colleagues may only view.

USERS:
- Administrator: log in, view everything, import, change, delete
- Colleague: log in, view everything, start/stop orders and fill in scrap

HOW IT WORKS:
1. The user opens the app and sees a login screen (narrow, centered).
2. The user enters only their name (e.g. firstname.lastname) and password;
   "@degierdrivesystems.com" is added automatically. A full email address
   (with "@") is used as typed.
3. The password manager of the browser/phone can save the login and
   fill it in automatically.
4. With the checkbox "Ingelogd blijven" (stay logged in) the user stays
   logged in for 30 days.
5. After logging in, the app loads the data from the database.
6. The app checks whether the user is the administrator:
   - Administrator: the menu heading "Beheer" (Gegevensbeheer, Gebruikers) and
     the page Tijdsanalyse (under Verspaning) are visible.
   - Colleague: "Beheer" and Tijdsanalyse are not visible and cannot be assigned.
   The app also checks access to Finance: the administrator and the
   email addresses in FINANCE_EMAILS see the menu heading "Finance"
   (Machine-uurtarieven, Voorraadwaardering, Stilstandkosten); everyone else
   does not see it, and the Finance pages also refuse to show anything
   to them.
7. Logging out is done with the button in the sidebar.

PAGE ACCESS PER USER:
- The administrator sees everything. Everyone else only sees the pages
  the administrator assigned to them (page Beheer > Gebruikers). Someone
  who is not in the list sees no pages, only a message.
- On the page Gebruikers the administrator creates an account (email +
  password, needs SUPABASE_SERVICE_KEY), or assigns pages to an account
  that already exists, changes the pages later, or revokes access
  (the account itself stays).
- Per user a tick "Mag orders stoppen" (column mag_stoppen, default off
  for new users, on for users that existed). Without it the Dashboard
  has no "Order stoppen" button and the order window has no "Stop order"
  button (stopping needs a measuring report: tablet only). The
  administrator can always stop.
- Per user a tick "Mag materiaal plaatsen" (column mag_plaatsen, default off,
  sql/2026-12-plattegrond-plaatsen.sql). With it the user may place and remove
  bundles, bins and pallets on the Dashboard (floor plan); the administrator
  always may. The machine buttons on the Dashboard only lead to pages the
  user may open.
- Per user the ticks "Mag bakken herplaatsen" and "Mag status herstellen" (columns
  mag_bakken_herplaatsen, mag_status_herstellen, default off,
  sql/2026-12-bakken-en-status-herstellen.sql), see Skills/floor-plan-machining.md. The ticks
  only appear after that SQL has been run.
- Per user a tick "Mag orders volgen" (column mag_volgen, default off,
  sql/2026-12-orders-volgen.sql), see Skills/follow-orders.md.
- Per user a tick "Mag klanten uitnodigen" (column mag_klanten, default off,
  sql/2026-12-klanten-uitnodigen.sql): shows the page Verkoop > Klanten, see
  Skills/customer-orders.md.
- Finance and Gereedschapskosten pages also need their own access
  (FINANCE_EMAILS / GEREEDSCAP_KOSTEN_EMAILS); assigning them is not
  enough. The Beheer pages cannot be assigned.

INPUT:
- Email address
- Password
- Checkbox "Ingelogd blijven" (optional)

OUTPUT:
- Access to the app
- Menu that matches the role (administrator or colleague), with the
  headings Overzicht, Verspaning, Kwaliteit, Onderhoud, Logistiek,
  (only with Finance access) Finance and (only administrator) Beheer

RULES:         see Rules/login-and-user-roles.md

TECHNICAL:
- Login: Supabase Authentication
- Stay logged in: streamlit-cookies-controller
  (cookie "pp_inlog" with refresh token, valid for 30 days)
- Reading the cookie: st.context.cookies when available (locally). Streamlit
  Community Cloud strips cookies before they reach the app, so online the
  cookie is read in the browser with the cookie part (getAll). Until it
  answers, a new session shows only "Inloggen..."; without an answer
  within 5 seconds the login screen follows.
- Staying logged in while working: the Supabase client does not refresh
  in the background (auto_refresh_token off). Each page run calls
  inlog_bijhouden (utils/inlog.py): it refreshes the session when less
  than 15 minutes are left and puts the new refresh token straight into
  the cookie, so the cookie never holds an old (no longer valid) token.
- Several tabs / new sessions: all sessions share the cookie token. A
  server-side TokenKetting (utils/inlog.py, st.cache_resource) remembers
  which refresh token was already used and the session that came out of
  it (12 hours). A tab or new session with an already used token takes
  over that newest session (set_session) instead of sending the old token
  to Supabase again (which failed and logged everyone out). Auto-login
  from the cookie goes through the same chain.
- The cookie part (set) stays on the page with the same data until the
  token changes, so a slow phone/tablet still writes it; before, it was
  there for one run only and a lost write left an old token in the cookie.
- Keys in .streamlit/secrets.toml:
  SUPABASE_URL, SUPABASE_KEY, BEHEERDER_EMAIL, SUPABASE_SERVICE_KEY
  (only to create accounts, see Rules), and FINANCE_EMAILS (list
  of extra email addresses with Finance access, e.g.
  FINANCE_EMAILS = ["name@degierdrivesystems.com"])
- Finance access check without Streamlit: utils/toegang.py
  (heeft_toegang); result in session_state.heeft_finance_toegang
- Online: the same keys under Secrets in Streamlit Community Cloud

FILES:
- app.py                   (login screen, cookie, menu, logout button)
- utils/inlog.py           (refresh session, keep cookie token up to date)
- paginas/beheer.py        (only visible to the administrator)
- utils/toegang.py         (who has Finance access)
- sql/finance_gegevens.sql (same Finance addresses in the database)
- sql/2026-12-gebruikers-toegang.sql (table gebruikers_toegang)
- sql/2026-12-mag-stoppen.sql (column mag_stoppen)
- sql/2026-12-plattegrond-plaatsen.sql (column mag_plaatsen)
- utils/gebruikers.py, components/beheer_gebruikers.py,
  paginas/gebruikers.py    (page Gebruikers, only the administrator)
- utils/menu.py (menu_indeling filters on the assigned pages)
- .streamlit/secrets.toml  (keys, not on GitHub)
- .gitignore               (makes sure secrets.toml is not uploaded)

TESTED:
- Logging in as administrator: Beheer visible
- Logging in as colleague: Beheer not visible, data visible
- Online on Streamlit Cloud, phone and tablet
- Finance access: tests/test_toegang.py and tests/test_finance_menu.py
  (administrator and FINANCE_EMAILS get Finance, others do not; not
  yet tested with the real login)
- Keeping the cookie token up to date and several tabs: tests/test_inlog.py
- Page access: tests/test_gebruikers.py (menu filter, empty menu,
  Finance needs its own access); account creation not yet tested with
  the real Supabase.
