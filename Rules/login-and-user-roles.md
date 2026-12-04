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
