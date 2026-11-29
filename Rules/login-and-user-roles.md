NAME:          Rules - Login and user roles
BELONGS TO:    Skills/login-and-user-roles.md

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
