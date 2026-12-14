NAME:          Rules - Login and user roles
BELONGS TO:    Skills/login-and-user-roles.md

REVIEW REQUIRED: The administrator-only database-write statement below
conflicts with documented colleague workflows for starting orders and
registering scrap. Effective Supabase grants and intended permissions need
verification by the app owner and database administrator.

RULES:
- Self-registration is turned off; only the administrator creates
  accounts (via Supabase → Authentication).
- Only the administrator may write to the database; logged-in users may
  read (Row Level Security in Supabase).
- The app recognizes the administrator by the email address
  BEHEERDER_EMAIL.
- Login details and keys are never on GitHub.
- Use .streamlit/secrets.toml.example as a key-free local template;
  never commit the populated .streamlit/secrets.toml file.
- The local hub signs in each person with their own Supabase account. Hub
  summaries use that user's token and remain subject to Row Level Security;
  never use the administrator password or a service-role key for hub reads.
- The login screen adds "@degierdrivesystems.com" to a name without "@".
- Finance (Machine-uurtarief, Voorraadwaarde, Stilstandkosten) is only
  for the administrator (BEHEERDER_EMAIL) and the email addresses in
  FINANCE_EMAILS (secrets). Upper/lower case does not matter.
- The table finance_gegevens is protected with Row Level Security: only
  the agreed email addresses may read and write
  (sql/finance_gegevens.sql). Currently (agreed with the user, read and
  save): siddiq.klein@degierdrivesystems.com and
  wouter.heezen@degierdrivesystems.com.
- The addresses in the SQL and in the secrets must be the same.
- Before changing who has Finance access: always ask the user first
  (see Basic-Rules).
- Page access: the administrator always sees all pages. Other users see
  only the pages assigned in the table gebruikers_toegang; not in the
  table (or table unreadable) means no pages.
- Only the administrator may write to gebruikers_toegang; a user may
  only read their own row (sql/2026-12-gebruikers-toegang.sql).
- Beheer pages are never assignable. Finance and Gereedschapskosten
  pages need their own access on top of the assignment.
- SUPABASE_SERVICE_KEY (secrets only, never on GitHub) is used only to
  create accounts, only by the administrator, and for nothing else.
- Revoking access never deletes the account or any data.
- Stopping orders needs the tick mag_stoppen (gebruikers_toegang), default
  off for new users; the administrator always may. Unreadable or no row
  means no. The Dashboard hides Order stoppen and the order window hides
  Stop order without it.
- Placing/removing bundles, bins and pallets needs the tick mag_plaatsen
  (default off; administrator always). The database checks the same tick
  (RLS of verspaning_bundels and verspaning_dragers). Unreadable means no.
- The session is only refreshed during a page run (never silently in the
  background), and every new refresh token goes into the cookie right
  away (only with "Ingelogd blijven"). Supabase refresh tokens work once:
  an old token in the cookie logs the user out.
- An already used refresh token is never sent to Supabase again when the
  server knows its successor (another tab or session used it): that
  newest session is taken over instead. Used tokens are remembered in
  server memory only, for at most 12 hours.
- Never rely on st.context.cookies alone for the login cookie: it is empty
  on Streamlit Community Cloud. Fall back to reading it in the browser.
