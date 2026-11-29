NAAM:          Voorraad-pagina met artikelvenster
CATEGORIE:     Voorraad
APP-VERSIE:    Python / Streamlit (eerder ook in React, zonder
               artikelvenster)
STATUS:        Werkend (lokaal en online, ook telefoon/tablet);
               zie NOG TE CONTROLEREN

DOEL:
Snel de voorraad van een artikel opzoeken en zien of het in de planning
staat. Met één klik op een artikel alle informatie over dat artikel
zien: productieorders, PCE, afkeur, hoe vaak het dit jaar is gemaakt en
de meetrapporten.

GEBRUIKERS:
- Beheerder en collega's: zoeken artikelen op en bekijken de details

WERKING:
1. De gebruiker opent de pagina "Voorraad".
2. Bovenaan staan een zoekbalk en een filter.
3. Tijdens het typen in de zoekbalk wordt de lijst direct gefilterd
   (live zoeken).
4. De tabel toont per artikel: artikelnummer, omschrijving, voorraad,
   reserveringen, minimum, kostprijs en status.
5. De gebruiker klikt/tikt op een regel; het artikelvenster gaat open
   (in het midden van het scherm).
6. Het artikelvenster toont tegels en kaartjes met:
   - de productieorders van dit artikel, met per order de status uit
     de planning
   - PCE per order
   - aantal geproduceerd en afkeur (aantal en %)
   - hoe vaak het artikel dit jaar is geproduceerd
   - meetrapporten om te downloaden

INVOER:
- Voorraad en kostprijs (import LM_MAT)
- Openstaande orders (import OI_INPRO)
- Planning en status (import WB_WEEKBEZ + starts/stops)
- Afkeurregistraties en meetrapporten
- Orderhistorie (import DO_ORDER)

UITVOER:
- Voorraadtabel met status per artikel
- Artikelvenster met alle gegevens van één artikel

REGELS:
- Kolom verkoopprijs wordt niet getoond (wel ingelezen).
- Status per artikel:
  - Gepland (paars): het artikel staat in de productieplanning maar
    is nog niet gestart
  - In productie (groen), Gestopt (oranje), Storing (rood),
    Onderhoud (🔧), Order Gereed (blauw): de status uit de planning
    (regels: zie skill Productieplanning met capaciteit)
  - Meerdere orders: de belangrijkste status telt (In productie,
    Gestopt, Storing, Onderhoud, Gepland, Order Gereed)
  - Geen status: het artikel staat niet in de planning
  - Verdwijnt de order uit de planning, dan vervalt de status.
- "Hoe vaak geproduceerd" telt orders uit de orderhistorie met
  status 9 t/m X én Geproduceerd > 0, in het jaar van Productie gereed.
- Artikelnummer blauw onderstreept (klikbaar) en vast links bij
  horizontaal scrollen; kolomkoppen blijven staan bij verticaal scrollen.

TECHNIEK:
- Tabel: AgGrid (streamlit-aggrid), één klik opent het venster
- Live zoeken: streamlit-keyup
- Status: utils/status.py
- Tabelstijl en lettertype: utils/tabel_stijl.py (Segoe UI)

BESTANDEN:
- paginas/voorraad.py              (de Voorraad-pagina)
- components/artikel_details.py    (het artikelvenster)
- utils/status.py                  (status uit de planning)
- utils/opslag.py                  (laden uit Supabase)
- utils/tabel_stijl.py             (stijl van de tabel)

GETEST:
- Live zoeken en filter werken
- Statuskolom met kleuren werkt
- Tabel werkt op telefoon en tablet (artikelnummer vast links)

NOG TE CONTROLEREN:
- Of het artikelvenster (tegels en kaartjes) volledig getest is en
  alle onderdelen toont.