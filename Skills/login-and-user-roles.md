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
2. The user enters email address and password.
3. The password manager of the browser/phone can save the login and
   fill it in automatically.
4. With the checkbox "Ingelogd blijven" (stay logged in) the user stays
   logged in for 30 days.
5. After logging in, the app loads the data from the database.
6. The app checks whether the user is the administrator:
   - Administrator: the menu item "Beheer (importeren)" is visible.
   - Colleague: the menu item "Beheer (importeren)" is not visible.
7. Logging out is done with the button in the sidebar.

INPUT:
- Email address
- Password
- Checkbox "Ingelogd blijven" (optional)

OUTPUT:
- Access to the app
- Menu that matches the role (administrator or colleague)

RULES:         see Rules/login-and-user-roles.md

TECHNICAL:
- Login: Supabase Authentication
- Stay logged in: streamlit-cookies-controller
  (cookie "pp_inlog" with refresh token, valid for 30 days)
- Required keys in .streamlit/secrets.toml:
  SUPABASE_URL, SUPABASE_KEY, BEHEERDER_EMAIL
- BEHEERDER_WACHTWOORD is additionally required by auto_import.py.
- STORING_MELDERS is optional; it defaults to an empty list.
- Use .streamlit/secrets.toml.example as a key-free template.
- Online: the same keys under Secrets in Streamlit Community Cloud

FILES:
- app.py                   (login screen, cookie, menu, logout button)
- paginas/beheer.py        (only visible to the administrator)
- .streamlit/secrets.toml  (keys, not on GitHub)
- .gitignore               (makes sure secrets.toml is not uploaded)

TESTED:
- Logging in as administrator: Beheer visible
- Logging in as colleague: Beheer not visible, data visible
- Online on Streamlit Cloud, phone and tablet
