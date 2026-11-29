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
   - light menu bar with red accents
   - background: photo of a row of greenhouses with a red glow
4. On phone and tablet the app adapts:
   - login screen and logo fit on the screen
   - tables: article number fixed on the left, the rest scrolls
     horizontally
   - rows are tall enough to tap
   - windows (pop-ups) are always in the middle of the screen
5. After a code change: commit and push to GitHub; Streamlit Cloud
   puts the new version online automatically.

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

SPEED (done):
- Greenhouse photo reduced to 1280 px wide, about 130 KB (was 263 KB);
  it lies behind a white haze, so the lower quality is not visible.
- Loaded data is remembered for 5 minutes (st.cache_data), also the
  start dates and purchase dates of the PCE.

TO DO:
- Check whether the app is noticeably faster online.
- Check whether the Python app is on the home screen of phone/tablet
  with an icon.
