NAME:          Rules - Layout, phone/tablet and hosting online
BELONGS TO:    Skills/layout-mobile-and-hosting.md

RULES (layout):
- Colors: white with red accents; no blue as main color
  (De Gier RAL5009 blue rejected).
- Font everywhere Segoe UI, like the De Gier website
  (degierdrivesystems.com).
- Background: real photo of greenhouses (static/kassen.jpg) with a red
  glow; the photo is read in app.py itself (base64), otherwise it is
  not visible online.
- Full logo (assets/logo.png), not just the G.
- No separate color per work center in tables (too busy).
- Status colors the same everywhere: Gepland purple, In productie
  green, Gestopt orange, Storing red, Onderhoud 🔧, Order Gereed ✅ (pill blue, row grey in the planning).

RULES (online):
- Hosting: Streamlit Community Cloud (own company server considered,
  not chosen).
- Code is in a private GitHub repo; the app itself is public, the login
  via Supabase protects the data.
- Keys (secrets.toml) are never on GitHub; online they are under
  Advanced settings → Secrets in Streamlit Cloud.
- Python version online: 3.13; the repo branch is called master
  (not main).
- All required packages are in requirements.txt.
- Live app = branch master; test app = branch `test` (second Streamlit
  Cloud app, same secrets, same real database). New work goes to `test`
  first; master only after the user's approval.
