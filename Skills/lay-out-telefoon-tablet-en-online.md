NAAM:          Lay-out, telefoon/tablet en online zetten
CATEGORIE:     Techniek en uiterlijk
APP-VERSIE:    Python / Streamlit (React-versie stond op Netlify)
STATUS:        Klaar en werkend; zie NOG TE DOEN

DOEL:
De app ziet eruit in de stijl van De Gier, werkt goed op computer,
telefoon en tablet, en staat online zodat collega's hem overal kunnen
openen.

GEBRUIKERS:
- Beheerder: beheert de code en het online zetten
- Collega's: openen de app in de browser of vanaf het startscherm

WERKING:
1. De gebruiker opent de app via de link van Streamlit Cloud.
2. Het inlogscherm verschijnt (zie skill Inloggen en gebruikersrollen).
3. Na het inloggen ziet de gebruiker de app in de De Gier-stijl:
   - volledig De Gier-logo linksboven
   - lichte menubalk met rode accenten
   - achtergrond: foto van een rij kassen met een rode gloed
4. Op telefoon en tablet past de app zich aan:
   - inlogscherm en logo passen op het scherm
   - tabellen: artikelnummer vast links, de rest horizontaal scrollen
   - regels zijn hoog genoeg om aan te tikken
   - vensters (pop-ups) staan altijd in het midden van het scherm
5. Na een wijziging in de code: commit en push naar GitHub; Streamlit
   Cloud zet de nieuwe versie automatisch online.

REGELS (lay-out):
- Kleuren: wit met rode accenten; geen blauw als hoofdkleur
  (De Gier RAL5009-blauw afgewezen).
- Lettertype overal Segoe UI, zoals de De Gier-website
  (degierdrivesystems.com).
- Achtergrond: echte foto van kassen (static/kassen.jpg) met rode
  gloed; de foto wordt in app.py zelf ingelezen (base64), anders is
  hij online niet zichtbaar.
- Volledig logo (assets/logo.png), niet alleen de G.
- Geen aparte kleur per bewerkingsplaats in tabellen (te druk).
- Statuskleuren overal hetzelfde: Gepland paars, In productie groen,
  Gestopt oranje, Storing rood, Onderhoud 🔧, Order Gereed blauw.

REGELS (online):
- Hosting: Streamlit Community Cloud (eigen bedrijfsserver overwogen,
  niet gekozen).
- Code staat in een privé GitHub-repo; de app zelf staat op public,
  de inlog via Supabase beschermt de gegevens.
- Sleutels (secrets.toml) staan nooit op GitHub; online staan ze bij
  Advanced settings → Secrets in Streamlit Cloud.
- Python-versie online: 3.13; branch van de repo heet master
  (niet main).
- Alle benodigde pakketten staan in requirements.txt.

TECHNIEK:
- Pakketten (requirements.txt): streamlit, supabase, pandas,
  streamlit-cookies-controller, streamlit-keyup, streamlit-aggrid
- Lay-out, achtergrond en CSS voor kleine schermen: app.py
- Tabelstijl en lettertype: utils/tabel_stijl.py
- Lokaal starten: .venv activeren (.venv\Scripts\Activate.ps1),
  daarna python -m streamlit run app.py
- Projectmap: C:\VSC\Productieplanning-app-Python
- GitHub-repo: Sid348-jpg/Productieplanning-app-Python (privé)

BESTANDEN:
- app.py                   (lay-out, CSS, achtergrond, logo, menu)
- assets/logo.png          (volledig De Gier-logo)
- static/kassen.jpg        (achtergrondfoto)
- utils/tabel_stijl.py     (stijl van alle tabellen)
- requirements.txt         (pakketten voor Streamlit Cloud)
- .gitignore               (houdt secrets.toml van GitHub)

GETEST:
- Online op Streamlit Cloud, als beheerder en als collega
- Kassenfoto zichtbaar online
- Telefoon en tablet: inlogscherm, tabellen en vensters goed;
  cookiefout bij inloggen op telefoon opgelost

NOG TE DOEN:
- De online app is traag: optimaliseren (kleinere kassenfoto,
  gegevens tijdelijk onthouden).
- Controleren of de Python-app met icoon op het startscherm van
  telefoon/tablet staat.