NAAM:          Import weekbezetting (WB_WEEKBEZ)
CATEGORIE:     Imports
APP-VERSIE:    Python / Streamlit (eerder ook in React)
STATUS:        Klaar en werkend (lokaal en online)

DOEL:
Alle geplande bewerkingen per bewerkingsplaats (machine) uit Bemet in de
app zetten. Dit is de basis van de Productieplanning, de capaciteitstabel,
het starten/stoppen van orders en de PCE-berekening.

GEBRUIKERS:
- Beheerder: importeert het bestand
- Collega: ziet het resultaat op de Productieplanning-pagina en
  start/stopt orders vanuit de planning

WERKING:
1. De beheerder maakt in Bemet de export WB_WEEKBEZ (weekbezettingslijst)
   als txt-bestand.
2. De beheerder opent in de app de pagina "Beheer (importeren)".
3. Bij de import voor de weekbezetting staat welk bestand geladen moet
   worden (WB_WEEKBEZ.txt).
4. De beheerder kiest het bestand.
5. De app leest alle regels en zet ze om naar bewerkingen.
6. Oude bewerkingsplaatsen worden omgezet naar de huidige
   (zie REGELS).
7. De app bewaart de weekbezetting in de database. De vorige
   weekbezetting wordt helemaal vervangen.
8. De app toont een melding met het aantal bewerkingen en het totaal
   aantal uren.

INVOER:
- Bestand WB_WEEKBEZ.txt (export uit Bemet, txt)
- Kolommen: Status, Projectnummer, Klantnaam, Productienummer,
  Artikelnummer, Omschrijving, Theoretische StartDatum, LevDat,
  Startdatum volgend, Uren, Seriegrootte, Bewerkingsplaats, Cyclustijd,
  Doorlooptijd, Insteltijd, Weeknummer

UITVOER:
- Lijst met geplande bewerkingen (ongeveer 175 stuks, ruim 2500 uur)
  met per bewerking: productienummer, artikelnummer, omschrijving,
  bewerkingsplaats, uren, weeknummer, startdatum volgend, seriegrootte,
  insteltijd, cyclustijd
- Gebruikt door: Productieplanning (incl. capaciteitstabel),
  Order starten/stoppen, Afkeur, PCE, status op Voorraad en Orders

REGELS:
- Alleen de beheerder mag importeren.
- Een nieuwe import vervangt de hele vorige weekbezetting.
- Het bestand is UTF-16 met vaste kolombreedtes (geen scheidingsteken).
- Klantnaam wordt niet getoond (altijd De Gier).
- Samengevoegde/vervallen bewerkingsplaatsen:
  - DR0041 (Sprint 65-3) bestaat niet meer → alles telt bij DR0042
  - FR001 bestaat niet meer → alles telt bij FR003
  - VT001 (Habrama) bestaat niet meer → alles telt bij VT005
  - VS001 (Velzen) → alles telt bij VS002
- Elke bewerkingsplaats hoort bij een machinegroep uit de vaste lijst
  bewerkingsplaatsen (A Draaien, B Eisele - Emag, C Frezen,
  D Vertanden - Kasto - Boren, E Overige; DR006 zonder groep).
- Insteltijd, cyclustijd en seriegrootte uit dit bestand zijn de
  geplande waarden; voor de PCE worden de werkelijke waarden uit het
  afkeurscherm gebruikt.

TECHNIEK:
- Inlezen en omzetten: utils/importeren.py
- Vaste lijst bewerkingsplaatsen, groepen, capaciteit (WeekCapa in
  uren per week) en weergavevolgorde: data/bewerkingsplaatsen.py
- Opslag: Supabase-tabel "gegevens", regel met naam "weekbezetting"
  (data als jsonb)
- Laden in de app: utils/opslag.py (laad_gegevens)

BESTANDEN:
- paginas/beheer.py            (importknop voor WB_WEEKBEZ)
- utils/importeren.py          (leest en zet WB_WEEKBEZ.txt om)
- data/bewerkingsplaatsen.py   (47 bewerkingsplaatsen met groep en
                                capaciteit, omzetting DR0041/FR001)
- utils/opslag.py              (bewaren en laden uit Supabase)
- paginas/planning.py          (toont de planning)

GETEST:
- Import van WB_WEEKBEZ.txt: ongeveer 175 bewerkingen ingelezen
- DR0041 staat onder DR0042, FR001 onder FR003, VT001 onder VT005,
  VS001 onder VS002
- Productieplanning toont de nieuwe gegevens, ook online en op telefoon