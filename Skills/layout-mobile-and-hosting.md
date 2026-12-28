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
   - light menu bar with red accents and no icons before the page
     names. The pages are grouped under main headings (red capitals
     with a thin line underneath):
       Overzicht:   Dashboard
       Verspaning:  Productieplanning, Productieorders,
                    Machinebenutting, Gereedschap test,
                    Tijdsanalyse (only administrator)
       Kwaliteit:   Non-conformiteiten, Procesefficiëntie (PCE)
       Onderhoud:   Storingen & onderhoud
       Logistiek:   Voorraadbeheer
       Finance:     Machine-uurtarieven, Voorraadwaardering,
                    Stilstandkosten (only with Finance access)
       Beheer:      Gegevensbeheer, Gebruikers (only administrator)
     All menu items are always shown (no "View more"). The current
     page has a white background with a red line on the left.
   - at the top of every page: a small line "Heading › Page name",
     the page title with a red line underneath and one short sentence
     that explains what the page is for
   - background: photo of a row of greenhouses with a red glow, except
    on the pages in the new style (below)
3a. New style (the standard from December 2026, on all pages except
   the Finance pages): light grey background without
   the photo, everything on white cards with round corners (like the
   Dashboard and Wekelijks onderhoud), machine drawings with a signal
   lamp in the status color, colored pills and small blocks, tabs as
   round buttons (the chosen one white with red text). Tables become
   cards with tiles; a tile that opens a window can be tapped anywhere.
   Shared code: utils/kaart_stijl.py (pagina_stijl() at the top of the
   page sets the CSS; klik_tegel() = tile with an invisible button over
   it; container keys starting with ks_kaart become a white card).
   Pages in the new style: Dashboard, Kengetallen, all Verspaning
   pages, Non-conformiteiten, PCE, Storingen & onderhoud, Wekelijks
   onderhoud, Voorraadbeheer, Gebruikers and Gegevensbeheer (import
   blocks as white cards, Controle as tiles). Finance keeps the old look.
4. On phone and tablet the app adapts:
   - login screen and logo fit on the screen
   - tables: article number fixed on the left, the rest scrolls
     horizontally
   - rows are tall enough to tap
   - all buttons look pressable and sink when tapped; buttons in
     pop-ups are pill shaped with large bold text: main button blue,
     other actions teal, stopping an order orange (cancel, back, no and
     delete stay white)
   - windows (pop-ups) are always in the middle of the screen; when the
     app frame grows with its content (Streamlit Cloud on iPhone and
     iPad), a script in app.py places the window in the visible part of
     the screen with its top at a fixed place, so it does not move when
     its content gets longer or shorter (e.g. Stop order, Ja/Nee);
     while the keyboard is open (typing) it keeps the full screen
     height, and when the keyboard closes the window is placed again
   - pop-ups are made for reading easily: large letters, bold field
     names, white fields with a dark border, section headings as a red
     bar, tall buttons (on phones slightly smaller)
   - the page does not jump while loading: the hidden part that
     remembers the login (cookie) never takes up space, and opening
     the app builds the page only once
   - the background photo stays the same while a page loads (on touch
     screens it has a fixed height at the top)
   - the page does not fade (blink) while it reloads; the small sign
     top right still shows that the app is busy
   - input fields use 16 px letters on touch screens, and on iPhone and
     iPad the screen does not zoom in by itself when you tap a field
     (zooming with two fingers still works)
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
- Streamlit is pinned (streamlit==1.68.0), so Streamlit Cloud does not
  silently install a newer version (layout fixes such as "no fading
  while reloading" depend on how Streamlit builds the page).
- Layout, background and CSS for small screens: app.py
- Large readable pop-ups: utils/venster_stijl.py
- Table style and font: utils/tabel_stijl.py
- Run locally: activate .venv (.venv\Scripts\Activate.ps1),
  then python -m streamlit run app.py
- Project folder: C:\VSC\Productieplanning-app-Python
- GitHub repo: Sid348-jpg/Productieplanning-app-Python (private)

FILES:
- app.py                   (layout, CSS, background, logo, menu)
- utils/menu.py            (menu headings, page names, order and the
                            heading at the top of every page)
- assets/logo.png          (full De Gier logo)
- static/apple-touch-icon.png (home screen icon: full logo on white, 180x180)
- static/manifest.json, static/tegel-*.png (app tile for Android and
  Windows, made from assets/logo.png; tegel-android-512 has extra white
  around the logo because Android cuts out a circle)
- static/kassen.jpg        (background photo)
- utils/tabel_stijl.py     (style of all tables)
- requirements.txt         (packages for Streamlit Cloud)
- .gitignore               (keeps secrets.toml off GitHub)

TESTED:
- Menu headings and page heading: tests/test_menu.py (who sees which
  heading, every page uses the page heading) and screenshots with
  example data
- Online on Streamlit Cloud, as administrator and as colleague
- Greenhouse photo visible online
- Phone and tablet: login screen, tables and windows fine;
  cookie error when logging in on phone fixed
- No jumping or zooming on phone: tests/test_layout_mobiel.py, and
  measured with an emulated iPhone, iPad and Android phone (example
  data): page stays still while loading, login is remembered, logout
  removes it, input fields 16 px
- Background on iPhone home screen app: emulated a frame that grows with
  its content (like Streamlit Cloud on iOS); the photo no longer jumps
- iPad: windows (Order starten/stoppen, Locatie) opened off screen and
  jumped while filling them in; the Dashboard drawing flashed and the
  page grew in steps while opening. Fixed (December 2026), checked in an
  emulated growing frame

TO DO:
- The online app is slow: optimize further. Done so far: greenhouse
  photo reduced to 1280 px wide, about 130 KB (was 263 KB; same shape,
  behind a white haze so the lower quality is not visible); data is
  remembered for 15 minutes and the dashboard asks the database far
  less (see skill Dashboard).
- Check on a real iPhone/iPad that the home screen icon is the De Gier
  logo (set with JavaScript, see below).
- Check the app tile on a real Android phone and Windows pc.
