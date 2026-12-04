NAME:          Layout, phone/tablet and hosting online
CATEGORY:      Technical and appearance
APP VERSION:   Python / Streamlit (React version was on Netlify)
STATUS:        Done and working; see TO DO

GOAL:
The app looks like De Gier, works well on computer, phone and tablet,
and is online so colleagues can open it anywhere.

USERS:
- Administrator: manages the code and putting it online
- Colleagues: open the app in the browser or from the home screen

HOW IT WORKS:
1. The user opens the app via the Streamlit Cloud link.
2. The login screen appears (see skill Login and user roles).
3. After logging in, the user sees the app in the De Gier style:
   - full De Gier logo top left
   - light menu bar with red accents, with the headings "Productie"
     and (only with Finance access) "Finance"; all menu items are
     always shown (no "View more")
   - background: photo of a row of greenhouses with a red glow
4. On phone and tablet the app adapts:
   - login screen and logo fit on the screen
   - tables: article number fixed on the left, the rest scrolls
     horizontally
   - rows are tall enough to tap
   - windows (pop-ups) are always in the middle of the screen
5. After a code change: commit and push to GitHub; Streamlit Cloud
   puts the new version online automatically.
   Sometimes Streamlit Cloud only reloads the page itself and keeps an
   old version of a helper file (utils/...) in memory. The page then
   shows an error such as "AttributeError: ... has no attribute ...".
   Fix: "Manage app" (bottom right) → ⋮ → "Reboot app". If the error
   is still there after the reboot, it is a real code error: check the
   logs under "Manage app".
6. Test app: a second Streamlit Cloud app runs on the branch `test`
   (same main file app.py and same secrets). New features are put there
   first, so the user can try them on a phone or tablet before they go
   to the live app (branch master). The link is found on
   share.streamlit.io (the app with branch `test`). The test app uses
   the real database: test data must be cleaned up afterwards.

RULES:         see Rules/layout-mobile-and-hosting.md

TECHNICAL:
- Packages (requirements.txt): streamlit, supabase, pandas,
  streamlit-cookies-controller, streamlit-keyup, streamlit-aggrid
- Layout, background and CSS for small screens: app.py
- Table style and font: utils/tabel_stijl.py
- Run locally: activate .venv (.venv\Scripts\Activate.ps1),
  then python -m streamlit run app.py
- Project folder: C:\VSC\Productieplanning-app-Python
- GitHub repo: Sid348-jpg/Productieplanning-app-Python (private)

FILES:
- app.py                   (layout, CSS, background, logo, menu)
- assets/logo.png          (full De Gier logo)
- static/kassen.jpg        (background photo)
- utils/tabel_stijl.py     (style of all tables)
- requirements.txt         (packages for Streamlit Cloud)
- .gitignore               (keeps secrets.toml off GitHub)

TESTED:
- Online on Streamlit Cloud, as administrator and as colleague
- Greenhouse photo visible online
- Phone and tablet: login screen, tables and windows fine;
  cookie error when logging in on phone fixed

TO DO:
- The online app is slow: optimize (smaller greenhouse photo,
  temporarily remember data).
- Check whether the Python app is on the home screen of phone/tablet
  with an icon.
