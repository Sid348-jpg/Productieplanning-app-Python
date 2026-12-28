# Rules: App tile (Android, Windows, iPhone/iPad)

Skill: [../Skills/app-tile.md](../Skills/app-tile.md)

RULES (design):
- Use the full company logo on a white background, not just the G.
  (The customer app is an exception: G in the ring with "Klant" below.)
- Keep the short name short, because it is shown below the tile
  (here: "Planning").
- The Android image (maskable) keeps extra white around the logo:
  Android cuts out a circle. Keep the logo within the middle 80%.
- The Android (maskable) and Apple images have no transparent parts and
  no rounded corners; the phone rounds them itself.

RULES (technical):
- The real size of each image is the same as in the manifest.
- Always provide at least 192x192 and 512x512.
- The script runs before the login, so the tile also works on the login
  screen.
- The script adds the link only once and may never stop the app: if the
  outer page cannot be changed, nothing happens.
- Never put secrets or personal data in the static folder: everyone can
  open those files without logging in.

RULES (use):
- Install only after the app has fully loaded; otherwise the Streamlit
  logo can appear.
- After a change of logo or name: remove the old tile and install the
  app again.
- Check a change on a real Android phone and a Windows pc.
