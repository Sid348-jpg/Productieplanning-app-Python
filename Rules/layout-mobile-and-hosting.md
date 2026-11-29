NAME:          Rules - Layout, phone/tablet and hosting online
BELONGS TO:    Skills/layout-mobile-and-hosting.md

RULES (layout):
- Colors: white with red accents; no blue as main color
  (De Gier RAL5009 blue rejected).
- Font everywhere Segoe UI, like the De Gier website
  (degierdrivesystems.com).
- Background: photo of greenhouses (static/kassen.jpg) with a red glow.
  The checked-in app references the static image in CSS, and static serving
  is enabled in `.streamlit/config.toml`. Verify the deployed appearance
  separately; the image is not embedded as base64 in this revision.
- Full logo (assets/logo.png), not just the G.
- No separate color per work center in tables (too busy).
- Status colors the same everywhere: Gepland purple, In productie
  green, Gestopt orange, Storing red, Onderhoud 🔧, Order Gereed blue.

RULES (online):
- Hosting: Streamlit Community Cloud (own company server considered,
  not chosen).
- Code is in a private GitHub repo; the app itself is public, the login
  via Supabase protects the data.
- Keys (secrets.toml) are never on GitHub; online they are under
  Advanced settings → Secrets in Streamlit Cloud.
- For local use, copy .streamlit/secrets.toml.example to
  .streamlit/secrets.toml and add real values locally. Never commit the
  populated secrets file.
- Python version online: 3.13; the repo branch is called master
  (not main).
- All required packages are in requirements.txt.
