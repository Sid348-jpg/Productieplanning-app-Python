NAAM:          Benutting
CATEGORIE:     Prestaties
APP-VERSIE:    Python / Streamlit (eerder ook in React)
STATUS:        Klaar en werkend (lokaal en online)

DOEL:
Zien hoeveel procent van de capaciteit per machine echt is gebruikt
(geproduceerd). Zo is te zien welke machines goed draaien en welke meer
aandacht nodig hebben.

GEBRUIKERS:
- Beheerder en collega's: bekijken de benutting per machine

WERKING:
1. De gebruiker opent de pagina "Benutting".
2. Bovenaan staan de filters:
   - machinegroep (of alle groepen)
   - bewerkingsplaats (of alle machines)
3. Per bewerkingsplaats (machine) toont de app per week:
   - geproduceerde uren
   - capaciteit (WeekCapa)
   - benutting in %
   - een balk die de benutting laat zien

INVOER:
- Geproduceerde uren per bewerkingsplaats per week
  (import AO_TIJDR)
- Capaciteit per bewerkingsplaats in uren per week (WeekCapa uit de
  vaste lijst bewerkingsplaatsen)

UITVOER:
- Benutting in % per bewerkingsplaats per week

REGELS:
- Benutting % = geproduceerde uren / WeekCapa x 100%.
- Getoond per bewerkingsplaats (machine), niet opgeteld per
  machinegroep; met het filter zijn de machines per groep te bekijken.
- Samengevoegde/vervallen bewerkingsplaatsen: DR0041 telt bij DR0042,
  VT001 bij VT005, VS001 bij VS002
  (WeekCapa 120), FR001 telt bij FR003.
- AFPERS hoort bij groep E (Overige).
- Reservemachines (nu DR003 Sprint 50, "reserve": True in
  data/bewerkingsplaatsen.py): per machine gewoon zichtbaar met %, maar
  in de totalen (Totaal selectie en dashboardtegel) tellen alleen de
  geproduceerde uren mee, niet de capaciteit. Totaal kan dan boven 100%
  komen: dan was de reserve echt nodig.
- In de Productieplanning (capaciteitstabel) telt een reservemachine
  met 0 uur capaciteit: alles wat erop gepland staat is extra en drukt
  op de groep. Per machine staat hij als "reserve" in de tabel.
- De benutting staat alleen op deze pagina, niet in de
  Productieplanning.

TECHNIEK:
- Gegevens: Supabase-tabel "gegevens", regel "geproduceerd"
- Capaciteit en groepen: data/bewerkingsplaatsen.py

BESTANDEN:
- paginas/benutting.py         (de Benutting-pagina)
- data/bewerkingsplaatsen.py   (WeekCapa en groepen)
- utils/opslag.py              (laden uit Supabase)

GETEST:
- Percentages kloppen
- Filters op groep en machine werken

WENS:
- Balk met blokjes van 10% (controleren of dit al gebouwd is).