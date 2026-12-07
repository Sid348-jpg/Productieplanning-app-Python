# Dashboard-kit

Het Dashboard van de Productieplanning-app (grote kaarten met tekening) als losse map, zodat
een andere Streamlit-app er precies hetzelfde uitziet en even snel is.

## Inbouwen

1. Kopieer de map `dashboard_kit` naar de hoofdmap van de andere app (naast `app.py`).
2. Zorg dat die app Streamlit 1.68 of nieuwer gebruikt (zelfde als hier; de pagina steunt op
   `st.html` met `unsafe_allow_javascript` en `st.container(height=...)`).
3. Maak een pagina zoals `voorbeeld_pagina.py` en zet die als startpagina in `st.navigation`.
4. De pagina's waar de kleine kaarten naartoe gaan (`"pagina": "voorraad"`) moeten in het menu
   staan met die url-naam (bestandsnaam zonder `.py`, zoals `paginas/voorraad.py`).

De opmaak van de rest van de app (De Gier-rood, lettertype, kassenachtergrond, `.streamlit/config.toml`)
staat in `app.py` van de Productieplanning-app; neem die over voor een identiek geheel.

## Wat je meegeeft

`toon_dashboard(acties, groepen, menu_kaarten, bij_keuze, woorden)`; zie de uitleg bovenin
`dashboard.py` en het voorbeeld. Twee stappen kiezen (actie, groep, item) gaat in de browser zelf;
alleen de laatste tik (het item) roept `bij_keuze` aan op de server.

## Tekeningen

- Machine/station: `soort` in `machine_tekening.py`: draaien, langdraaien, frezen, vertanden,
  zagen, wassen, brootsen, afpersen, boren, werkbank, testbank, verpakken.
- Eigen tekening: `registreer("naam", svg_vorm, lamp_x, bovenkant)` onderaan
  `machine_tekening.py` (kijk naar de bestaande tekeningen als voorbeeld; 120 x 66 vak).
- Grote kaarten: `starten`, `stoppen`, `voorraad`, `onderhoud`, `storing` in `iconen.py`.
- De lamp op de tekeningen krijgt de kleur van de actie (groen bij starten, rood bij stoppen).

## Goed om te weten

- Alle stappen staan in één keer in de pagina; welke zichtbaar is, hangt af van het stukje achter
  de `#` in de adresbalk. Wijzig de namen van de CSS-klassen en de sleutels (`dg_...`) niet.
- De kleine kaarten klikken het menu van Streamlit aan (`stSidebarNavLink`); dat is een aanname over
  de opbouw van Streamlit. Werkt dat niet, dan werkt de kaart nog als gewone link.
- Test in de andere app met de snelheidstest van de Productieplanning-app (`tools/snelheid`).
- Test hier: `tests/test_dashboard_kit.py` controleert dat de kit exact dezelfde pagina geeft als
  het echte Dashboard.
