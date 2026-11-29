NAAM:          Productieplanning met capaciteit
CATEGORIE:     Planning
APP-VERSIE:    Python / Streamlit (eerder ook in React)
STATUS:        Klaar en werkend (lokaal en online, ook telefoon/tablet)

DOEL:
In één overzicht zien welke bewerkingen per machine gepland staan, in
welke week, hoe vol de machines zitten en wat de status van elke
bewerking is. Vanuit de planning kunnen orders gestart en gestopt worden.

GEBRUIKERS:
- Beheerder: bekijkt de planning en de capaciteit
- Collega/operator: bekijkt de planning en start/stopt orders

WERKING:
1. De gebruiker opent de pagina "Productieplanning".
2. Bovenaan staat de capaciteitstabel per machinegroep:
   achterstand + actuele week + 6 weken, met uren en daaronder
   het percentage bezetting.
3. Onder de capaciteitstabel staan de filters:
   - machinegroep (of alle groepen)
   - bewerkingsplaats (of alle machines)
4. Daaronder staat de planning in blokken per machinegroep, met per
   bewerking: artikelnummer, productienummer, omschrijving,
   bewerkingsplaats, startdatum volgend, status en weekkolommen met uren.
5. De gebruiker klikt (of tikt) één keer op een regel; het venster
   "Order starten/stoppen" gaat open (zie skill Order starten en stoppen).
6. Na starten, stoppen of gereedmelden ververst de status in de planning.

INVOER:
- Weekbezetting (import WB_WEEKBEZ)
- Vaste lijst bewerkingsplaatsen met groep en WeekCapa
- Starts/stops en gereedmeldingen uit de database

UITVOER:
- Capaciteitstabel met bezetting in % per machinegroep per week
- Planningstabel per machinegroep met status per bewerking

REGELS:
- Machinegroepen: A Draaien, B Eisele - Emag, C Frezen,
  D Vertanden - Kasto - Boren, E Overige; DR006 zonder groep.
- Bezetting % = geplande uren / WeekCapa x 100%.
- Weekkolommen: achterstand + actuele week + 6 weken; de actuele week
  heeft een andere kleur.
- Achterstand (uren in weken vóór de actuele week) wordt rood getoond.
- Volgorde: groepen bij elkaar, bewerkingsplaatsen in vaste
  weergavevolgorde (bijv. A: DR005 onderaan; B: DR001 onder ZG003;
  D: ZG002 Kasto onder VT005), binnen een bewerkingsplaats op
  startdatum volgend van laag naar hoog.
- Klantnaam wordt niet getoond (altijd De Gier).
- Dikke lijn tussen bewerkingsplaatsen; geen aparte kleur per
  bewerkingsplaats (te druk).
- Status per bewerking (productieordernummer + bewerkingsplaats),
  als gekleurde pil met bolletje:
  - Gepland (paars): staat in de planning, nog niet gestart
  - In productie (groen)
  - Gestopt (oranje)
  - Storing (rood, 🔴): de machine staat nu stil door een storing
  - Onderhoud (🔧): de machine staat nu stil door onderhoud, of er
    staat deze week nog onderhoud gepland
  - Order Gereed (blauw); de regel wordt doorgestreept/grijs
- Storing en onderhoud in de status (bron: pagina Storingen):
  - Telt alleen als de melding niet op Opgelost staat en nu loopt
    (starttijd voorbij, eindtijd nog niet; geen eindtijd = tot eind
    van de huidige week).
  - Draaiende order: storing/onderhoud alleen als de machine waarop
    hij draait stilstaat. Gestopte of nog niet gestarte order: als
    de bewerkingsplaats stilstaat.
  - DR0042/DR0043: staat maar één machine stil, dan staat de plaats
    niet stil.
  - Nog niet gestarte order krijgt ook 🔧 als er in zijn week (eerste
    geplande week, achterstand = huidige week) nog onderhoud van de
    hele plaats komt. Onderhoud dat op Opgelost staat of al voorbij
    is telt hier NIET mee (anders blijft het teken staan na afronden).
  - Volgorde belangrijkste status: In productie, Gestopt, Storing,
    Onderhoud, Gepland, Order Gereed.
  - Statussen worden 5 minuten onthouden; na melden, starten/stoppen
    of gereedmelden wordt dat direct ververst.
- Capaciteit: storing en onderhoud gaan af van de WeekCapa van die
  week, ook als het al afgerond is (de uren waren toen niet beschikbaar).
- Artikelnummer blauw onderstreept (klikbaar) en vast links bij
  horizontaal scrollen; kolomkoppen blijven staan bij verticaal scrollen.
- Op telefoon/tablet: minimale kolombreedtes en hogere regels, zodat
  een regel goed aan te tikken is.

TECHNIEK:
- Tabel: AgGrid (streamlit-aggrid), één klik op een regel opent het venster
- Lettertype en tabelstijl centraal: utils/tabel_stijl.py (Segoe UI)
- Status: utils/status.py
- Groepen, capaciteit, volgorde: data/bewerkingsplaatsen.py

BESTANDEN:
- paginas/planning.py          (capaciteitstabel, filters, planning)
- data/bewerkingsplaatsen.py   (groepen, WeekCapa, weergavevolgorde)
- utils/status.py              (status per bewerking)
- utils/tabel_stijl.py         (lettertype en stijl van de tabellen)
- components/order_actie.py    (venster Order starten/stoppen)

GETEST:
- Capaciteitstabel en percentages kloppen
- Filters op groep en bewerkingsplaats werken
- Klik/tik op een regel opent het venster, ook op telefoon en tablet
- Statuskleuren en doorstrepen bij Order Gereed werken
- Afgerond onderhoud (Opgelost) geeft geen 🔧 meer bij geplande orders