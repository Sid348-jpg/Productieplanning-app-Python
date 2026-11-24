NAAM:          Order starten en stoppen
CATEGORIE:     Productie
APP-VERSIE:    Python / Streamlit (eerder ook in React)
STATUS:        Klaar en werkend (lokaal en online, ook telefoon/tablet)

DOEL:
Operators melden in de app wanneer ze een bewerking starten en stoppen,
en op welke machine. Zo is te zien welke machine met welke order bezig
is, en zijn de echte tijden beschikbaar voor de PCE-berekening.

GEBRUIKERS:
- Collega/operator: start en stopt orders
- Beheerder: kan hetzelfde, en ziet de gegevens terug in PCE en Controle

WERKING:
1. De operator opent de Productieplanning en klikt/tikt op de regel van
   de bewerking.
2. Het venster "Order starten/stoppen" gaat open (in het midden van
   het scherm).
3. Starten:
   - De machine staat standaard op de geplande bewerkingsplaats, maar
     kan gewijzigd worden (bijv. bij storing of onderhoud).
   - De starttijd staat op "nu", maar kan aangepast worden als de
     start vergeten was: in stappen van 5 minuten of zelf invullen
     (knoppen -1 uur, -5 min, +5 min, Nu).
   - De operator klikt op Starten; de status wordt "In productie".
4. Stoppen:
   - De operator klikt op Stoppen.
   - Optioneel: vinkje "onbemand gelopen" en het aantal uren dat de
     machine onbemand heeft gelopen (bijv. 's nachts).
   - De app vraagt altijd: "Is de order gereed?"
     - Nee: de order ligt stil en gaat later verder;
       status wordt "Gestopt".
     - Ja: het afkeurscherm gaat open (zie skill Afkeur registreren);
       na opslaan wordt de status "Order Gereed".
5. Een gestopte order kan later opnieuw gestart worden; elke start en
   stop wordt apart bewaard.

INVOER:
- Machine (standaard de geplande bewerkingsplaats)
- Starttijd (standaard nu, aan te passen)
- Stoptijd (nu)
- Vinkje onbemand gelopen + aantal onbemande uren (optioneel)
- Antwoord op "Is de order gereed?" (ja/nee)

UITVOER:
- Starts en stops per bewerking in de database
- Status in de planning: In productie / Gestopt / Order Gereed
- Gegevens voor de PCE (tijd op de machine) en de Controle-tab

REGELS:
- Status en gereedmelding gelden per bewerking
  (productieordernummer + bewerkingsplaats), niet per hele order.
- Onderscheid:
  - bewerkingsplaats = de regel in de planning (voor status en
    doorstrepen)
  - machine = waarop echt gedraaid is
- Frezen (groep C): meerdere orders tegelijk op één machine mogelijk
  (huis en deksel door elkaar), elk apart starten/stoppen via de eigen
  regel.
- Andere groepen: één order tegelijk per machine.
- Groep E (Overige): nog geen starten/afkeur tot de afkeuroorzaken
  voor die groep bepaald zijn.
- De tijd op de machine telt in de PCE alleen binnen het werkrooster
  (nacht, weekend en vrije dagen tellen als nul), behalve de ingevulde
  onbemande uren: die tellen erbij.

TECHNIEK:
- Opslag: Supabase-tabel "order_starts" (starts/stops per order,
  bewerkingsplaats en machine; kolommen o.a. onbemand en
  onbemand_uren; geen unieke regel meer zodat groep C meerdere
  orders tegelijk kan draaien; controle zit in de app)
- Venster in het midden van het scherm: CSS in app.py

BESTANDEN:
- components/order_actie.py    (venster Order starten/stoppen)
- components/afkeur_popup.py   (opent na "gereed? Ja")
- paginas/planning.py          (klik op regel opent het venster)
- utils/status.py              (status uit de starts/stops)

GETEST:
- Starten, stoppen en "gereed? Ja/Nee" werken
- Statuskleuren in de planning veranderen mee
- Meerdere orders tegelijk op één machine bij Frezen werkt
- Werkt op telefoon en tablet (venster netjes in het midden)y