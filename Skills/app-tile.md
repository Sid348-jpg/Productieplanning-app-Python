# App tile (Android, Windows, iPhone/iPad)

Rules: [../Rules/app-tile.md](../Rules/app-tile.md)

GOAL:    Installing the app gives a tile with the company logo and the
         app name, instead of the Streamlit logo.
USERS:   everyone who installs the app on a phone, tablet or pc

HOW IT WORKS:
1. Android and Windows read the name and images from a manifest
   (static/manifest.json). iPhone and iPad use an apple-touch-icon.
2. Streamlit has no setting for this. A script in app.py removes
   Streamlit's manifest link and adds our own.
3. On Streamlit Cloud the app runs inside a frame, so the script also
   changes the outer page, if the browser allows it.
4. For Apple the image is embedded in the page (data address), because
   iOS cannot fetch the image from Streamlit Cloud itself.

INPUT:   company logo (PNG with transparent background)
OUTPUT:  tile with logo and name on the home screen, start menu, taskbar

FILES:
- .streamlit/config.toml: [server] enableStaticServing = true
- static/manifest.json: name, short name, colors, list of images
- static/tegel-klein-48.png, tegel-klein-96.png, tegel-192.png,
  tegel-512.png: normal tiles
- static/tegel-android-512.png: extra white around the logo ("maskable")
- static/apple-touch-icon.png: 180x180, for iPhone and iPad
- app.py: the script
- tests/test_app_tegel.py: checks the manifest and the image sizes

MANIFEST (static/manifest.json):

```json
{
  "name": "Productieplanning De Gier",
  "short_name": "Planning",
  "id": "/",
  "start_url": "/",
  "scope": "/",
  "display": "standalone",
  "background_color": "#f4f5f7",
  "theme_color": "#ffffff",
  "icons": [
    { "src": "tegel-klein-48.png", "sizes": "48x48", "type": "image/png", "purpose": "any" },
    { "src": "tegel-klein-96.png", "sizes": "96x96", "type": "image/png", "purpose": "any" },
    { "src": "tegel-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any" },
    { "src": "tegel-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any" },
    { "src": "tegel-android-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable" }
  ]
}
```

SCRIPT for Android and Windows (in app.py, before the login):

```python
st.html(
    """
    <script>
    (function () {
        var docs = [document];
        try { if (window.top.document !== document) docs.push(window.top.document); } catch (e) {}
        var adres = new URL("app/static/manifest.json", document.baseURI).href;
        docs.forEach(function (d) {
            if (d.querySelector('link[data-dg-manifest]')) return;
            d.querySelectorAll('link[rel="manifest"]').forEach(function (l) { l.remove(); });
            var l = d.createElement("link");
            l.rel = "manifest";
            l.crossOrigin = "use-credentials";
            l.href = adres;
            l.setAttribute("data-dg-manifest", "1");
            d.head.appendChild(l);
        });
    })();
    </script>
    """,
    unsafe_allow_javascript=True,
)
```

SCRIPT for iPhone and iPad (in app.py, before the login). It fetches
static/apple-touch-icon.png and embeds it in the page:

```python
st.html(
    """
    <script>
    (function () {
        var docs = [document];
        try { if (window.top.document !== document) docs.push(window.top.document); } catch (e) {}
        if (docs.every(function (d) { return d.querySelector('link[data-dg-icoon]'); })) return;
        var adres = new URL("app/static/apple-touch-icon.png", document.baseURI).href;
        function zet(icoon) {
            docs.forEach(function (d) {
                if (d.querySelector('link[data-dg-icoon]')) return;
                d.querySelectorAll('link[rel="apple-touch-icon"], link[rel="apple-touch-icon-precomposed"]')
                    .forEach(function (l) { l.remove(); });
                var l = d.createElement("link");
                l.rel = "apple-touch-icon";
                l.href = icoon;
                l.setAttribute("data-dg-icoon", "1");
                d.head.appendChild(l);
            });
        }
        fetch(adres).then(function (r) {
            if (!r.ok) throw new Error(r.status);
            return r.blob();
        }).then(function (b) {
            var lezer = new FileReader();
            lezer.onload = function () { zet(lezer.result); };
            lezer.readAsDataURL(b);
        }).catch(function () { zet(adres); });
    })();
    </script>
    """,
    unsafe_allow_javascript=True,
)
```

INSTALL (after the app has fully loaded):
- Android (Chrome): menu > Add to Home screen / Install app
- Windows (Edge): menu > Apps > Install this site as an app
- Windows (Chrome): menu > Cast, save and share > Install page as app
- iPhone/iPad (Safari): Share > Add to Home Screen

TESTED:
- Locally: the page uses our manifest and all five images load
- Automatic test: name, image sizes and script

TO DO:
- Check on a real Android phone and a Windows pc with the online app
