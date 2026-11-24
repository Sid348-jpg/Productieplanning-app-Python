NAAM:          Afkeur-overzicht
CATEGORIE:     Kwaliteit
APP-VERSIE:    Python / Streamlit (eerder ook in React)
STATUS:        Klaar en werkend (lokaal en online)

DOEL:
Zien hoeveel afkeur er is, waardoor die komt en wat het kost: per order,
per machine (bewerkingsplaats) en per machinegroep. Zo is te zien welke
machines of oorzaken aandacht nodig hebben.

GEBRUIKERS:
- Beheerder en collega's: bekijken het overzicht
- Beheerder: kan registraties wijzigen of verwijderen

WERKING:
1. De gebruiker opent de pagina "Afkeur" (via het menu of de
   Afkeur-tegel op het Dashboard).
2. Bovenaan staan de filters:
   - machinegroep (of alle groepen)
   - bewerkingsplaats (of alle machines)
3. Daaronder staat een samenvatting van de gekozen selectie:
   totaal geproduceerd, totaal afkeur, afkeur % en afkeurkosten.
4. Daaronder staan alle afgemelde orders onder elkaar (zoals in de
   Productieplanning), met per order:
   productieordernummer, artikelnummer, operator, aantal goed,
   aantal afkeur, afkeur %, een balk met blokjes en de kosten.
5. Per machine is een overzicht van de afkeuroorzaken te zien.
6. Bij een order met meetrapporten kan de gebruiker die openen of
   downloaden.

INVOER:
- Afkeurregistraties (uit het afkeurscherm)
- Kostprijs per artikel (uit de import LM_MAT)
- Machinegroepen en bewerkingsplaatsen (vaste lijst)

UITVOER:
- Samenvatting per selectie (alle machines, per groep of per machine)
- Lijst met orders met afkeur en kosten
- Overzicht afkeuroorzaken per machine
- Meetrapporten om te openen

REGELS:
- Afkeur % = afkeur / (goed + afkeur) x 100%.
- Afkeurkosten = aantal afkeur x kostprijs (niet de verkoopprijs).
- Balk: 4 blokjes van 25% (schaal tot 100%).
- Elke machine (bewerkingsplaats) heeft zijn eigen lijst met oorzaken;
  met het filter zijn ze per groep of allemaal samen te bekijken.
- Geen aparte tabellen per machinegroep of per bewerkingsplaats meer;
  die cijfers zie je via de filters in de samenvatting bovenaan.

TECHNIEK:
- Gegevens: Supabase-tabel "afkeur_registraties"
- Meetrapporten: Supabase-bucket "meetrapporten"
- Kostprijs: voorraad uit tabel "gegevens" (import LM_MAT)

BESTANDEN:
- paginas/afkeur.py            (de Afkeur-pagina)
- data/bewerkingsplaatsen.py   (groepen voor de filters)
- data/afkeur_oorzaken.py      (namen van de oorzaken)
- utils/opslag.py              (laden van voorraad/kostprijs)

GETEST:
- Filters op groep en bewerkingsplaats werken
- Samenvatting, afkeur % en kosten kloppen
- Meetrapporten zijn te openen