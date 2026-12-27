# Werkinstructies (artifacts)

Maakt de werkinstructies per pagina, en per functie een document met de skill en de rules.
Alles met verzonnen gegevens; de echte database wordt nooit gebruikt.

- `start_demo.sh [poort] [gebruiker] [hoofdbestand]`: demo-app met de klok vast op 8-12-2026 10:15 (nodig: `apt-get install faketime`).
- `demo/kern.py`: gegevens voor de kern; `demo/extra_*.py`: aanvulling per onderwerp (functie `tabellen()`).
- `plaatjes.js`: `open`, `klaar`, `foto` (Playwright), bewaart in `plaatjes/`. Die map staat niet in git (te groot); maak de plaatjes opnieuw met de scripts.
- `foto_*.js`: de scripts die de plaatjes maken.
- `maak_imports.py`: maakt de verzonnen importbestanden in `uit/imports` (eerst draaien voor `foto_gegevensbeheer.js` en `foto_afkeurlijst.js`).
- `teksten/<naam>.md`: de tekst per pagina.
- `bouw.py [naam ...]`: maakt `uit/<naam>/index.html` (en plaatjes) om te publiceren; `bouw.py skills` voor de skills en rules; `bouw.py overzicht` voor de pagina met alle links (adressen in `links.txt`).
