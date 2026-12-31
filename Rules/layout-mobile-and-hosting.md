NAME:          Rules - Layout, phone/tablet and hosting online
BELONGS TO:    Skills/layout-mobile-and-hosting.md

RULES (layout):
- Colors: white with red accents; no blue as main color
  (De Gier RAL5009 blue rejected).
- Font everywhere Segoe UI, like the De Gier website
  (degierdrivesystems.com).
- Background: real photo of greenhouses (static/kassen.jpg) with a red
  glow; served as a static file (enableStaticServing in
  .streamlit/config.toml).
- On touch screens the background has a fixed height (900 px photo and
  glow at the top, the glow color below it), never "cover" or "fixed":
  on Streamlit Cloud an iPhone (home screen app) lets the page grow with
  its content, and a "cover" background was rescaled while the
  dashboard loaded (the photo jumped).
- New style (standard from December 2026; on all pages except the
  Finance pages, which keep the photo background, see the skill): background plain light grey #f4f5f7 (no
  photo, also on touch screens), white cards (2 px border, radius 16 px),
  colors green #2e9e4f, orange #f08c00, red #D0323A, grey #9aa2ab, ink
  #212121 for outlines of drawings. A tappable tile is fully covered by
  an invisible button (at least as large as the tile, easy to tap on
  phone/tablet). Raw HTML in the new style only below the page title
  (cards, tiles), never for the layout at the top of the page.
- Buttons: all buttons look pressable (they sink when tapped).
- Buttons in pop-ups (window on pc, panel on phone/tablet): pill shape,
  at least 60 px high, text 22 px extra bold. Main button blue #1257c0;
  other action buttons teal #0b6f65 (e.g. "Naar voorraad", "Weghalen",
  machine actions, "Prio opslaan", "Mail openen"); stopping an order
  orange #b85400. Cancel, back, no and delete stay white. A teal button
  that cannot be tapped yet is fully teal too, only paler. CSS in app.py;
  a new teal button gets a key starting with "groen_" added to that list.
- Readable pop-ups (also the panel on phone and tablet): text about
  22 px (phone 20 px), black field names and help texts, fields with a
  dark border, tall buttons. CSS in utils/venster_stijl.py. Write a
  section heading in a pop-up as "##### Title" (red bar).
- Full logo (assets/logo.png), not just the G.
- Home screen icon (iPhone/iPad): static/apple-touch-icon.png, set by a
  script in app.py in the outer Streamlit Cloud page as an embedded
  (data) image, because iOS cannot fetch the app address itself and
  then shows a black "S" (replaces the
  Streamlit logo). Only works when the user adds the app to the home
  screen after the app has loaded.
- App tile for Android and Windows: static/manifest.json (name
  "Productieplanning De Gier", short name "Planning") with the full logo
  on white; the same script part in app.py replaces Streamlit's manifest.
  An app that is already installed must be removed and installed again.
- No separate color per work center in tables (too busy).
- Menu: no icons (emoji) before the page names; pages are grouped under
  main headings (see the skill). Names, headings and the short
  explanation per page are kept in one place: utils/menu.py. A new page
  is added there, with a heading and a one-sentence explanation.
- Every page starts with pagina_kop(...) instead of st.title(...).
- Page names are professional terms: Afkeur is called
  "Non-conformiteiten", Gereedschap testen is called "Gereedschap test",
  Beheer (importeren) is called "Gegevensbeheer", Tijden is called
  "Tijdsanalyse".
- Status colors the same everywhere: Gepland purple, In productie
  green, Gestopt dark blue (`#0b2f6b`, darker than the maintenance blue), Storing red, Onderhoud 🔧, Order Gereed ✅ (pill blue, row grey in the planning).

RULES (phone and tablet):
- Nothing may make the page jump. The cookie part (remember login) is
  always placed in the hidden container key "cookie_vak", and is only
  used to save or remove the cookie; the login cookie is read with
  st.context.cookies. st.session_state["cookies"] is filled before
  CookieController is made, so opening the app does not rerun the
  page.
- Input fields on touch screens: at least 16 px letters, otherwise an
  iPhone zooms in when you tap the field. On iPhone and iPad the app
  adds maximum-scale=1 to the viewport, because the search bars
  (st_keyup) have their own 15 px style that CSS cannot reach.
- While reloading, elements do not fade ([data-stale] opacity 1 in
  app.py); that looked like blinking.
- The red line right of the menu is a box-shadow inside the menu, not a
  border: a border also took 3 px when the menu was collapsed (phone),
  so the page moved sideways while loading.
- Style blocks go in st.html (takes no space), not st.markdown.
- Windows (st.dialog) in a frame that grows with its content
  (Streamlit Cloud on iPhone/iPad): placed in the visible part of the
  screen, top at a fixed place (script in app.py). Not on a pc.
  The height with the keyboard open is never used (half the window
  fell away after typing a PO number); placed again when it closes.
- Clickable drawings (components/klikbare_tekening.py) are only redrawn
  when the drawing changed; the Dashboard floor plan keeps its height
  free before it appears (ruimte_css), so the page does not grow in
  steps.

RULES (online):
- Hosting: Streamlit Community Cloud (own company server considered,
  not chosen).
- Code is in a private GitHub repo; the app itself is public, the login
  via Supabase protects the data.
- Keys (secrets.toml) are never on GitHub; online they are under
  Advanced settings → Secrets in Streamlit Cloud.
- The Streamlit version is pinned in requirements.txt; only upgrade it
  on purpose and check the test app (blinking, jumping) first.
- Python version online: 3.13; the repo branch is called master
  (not main).
- All required packages are in requirements.txt.
- Live app = branch master; test app = branch `test` (second Streamlit
  Cloud app, same secrets, same real database). New work goes to `test`
  first; master only after the user's approval.
