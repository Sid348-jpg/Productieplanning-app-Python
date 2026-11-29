NAAM:          Regels - Lay-out, telefoon/tablet en online zetten
HOORT BIJ:     Skills/lay-out-telefoon-tablet-en-online.md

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
