NAAM:          Orders-pagina
CATEGORIE:     Orders
APP-VERSIE:    Python / Streamlit (eerder ook in React)
STATUS:        Klaar en werkend (lokaal en online, ook telefoon/tablet)

DOEL:
Een overzicht van alle openstaande productieorders, met hoeveel er al
gereed is, hoeveel er nog geproduceerd moet worden en wat de status in
de planning is.

GEBRUIKERS:
- Beheerder en collega's: bekijken de openstaande orders

WERKING:
1. De gebruiker opent de pagina "Orders".
2. De tabel toont alle openstaande productieorders met per order:
   - artikelnummer (vooraan)
   - productienummer
   - Totaal (bestelhoeveelheid)
   - Gereed
   - Te produceren
   - Voortgang (balk)
   - leverdatum
   - status uit de planning
3. De gebruiker kan horizontaal scrollen; het artikelnummer blijft
   links staan.

INVOER:
- Openstaande orders (import OI_INPRO)
- Planning en status (import WB_WEEKBEZ + starts/stops)

UITVOER:
- Tabel met openstaande orders, voortgang en status

REGELS:
- Alleen openstaande orders (afgesloten statussen worden bij de
  import al weggelaten).
- Klantnaam wordt niet getoond.
- Te produceren = Totaal - Gereed.
- Voortgang = Gereed / Totaal (als balk).
- De Bemet-status wordt niet getoond; in plaats daarvan de status uit
  de planning: Gepland (paars), In productie (groen), Gestopt (oranje),
  Storing (rood), Onderhoud (🔧), Order Gereed (blauw). Regels voor
  storing/onderhoud: zie skill Productieplanning met capaciteit.
- Artikelnummer vast links bij horizontaal scrollen; kolomkoppen
  blijven staan bij verticaal scrollen.

TECHNIEK:
- Tabel: AgGrid (streamlit-aggrid)
- Status per order: utils/status.py (status_per_order)
- Tabelstijl en lettertype: utils/tabel_stijl.py (Segoe UI)

BESTANDEN:
- paginas/orders.py       (de Orders-pagina)
- utils/status.py         (status uit de planning)
- utils/opslag.py         (laden uit Supabase)
- utils/tabel_stijl.py    (stijl van de tabel)

GETEST:
- Orders, voortgang en status kloppen
- Werkt op telefoon en tablet (artikelnummer vast links)

OPEN VRAAG:
- Is de Orders-pagina nog nodig als alle informatie ook in de
  Voorraad-pagina en de Productieplanning staat?