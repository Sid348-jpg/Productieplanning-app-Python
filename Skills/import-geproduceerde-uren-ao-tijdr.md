NAAM:          Import geproduceerde uren (AO_TIJDR)
CATEGORIE:     Imports
APP-VERSIE:    Python / Streamlit (eerder ook in React)
STATUS:        Klaar en werkend (lokaal en online)

DOEL:
De echt gewerkte uren per bewerkingsplaats (machine) per week uit Bemet
in de app zetten. Daarmee laat de Benutting-pagina zien hoeveel procent
van de capaciteit echt is geproduceerd, en welke machines goed draaien
of meer aandacht nodig hebben.

GEBRUIKERS:
- Beheerder: importeert het bestand (één keer per week)
- Collega: ziet het resultaat op de Benutting-pagina

WERKING:
1. De beheerder maakt in Bemet de export AO_TIJDR (tijdregistratie)
   als txt-bestand, voor één week.
2. De beheerder opent in de app de pagina "Beheer (importeren)".
3. Bij de import voor de geproduceerde uren staat welk bestand geladen
   moet worden (AO_TIJDR.txt).
4. De beheerder kiest het bestand.
5. De app leest alle regels en telt de gewerkte tijd per
   bewerkingsplaats per week.
6. De app voegt de week toe aan de al bewaarde weken:
   - Een nieuwe week wordt toegevoegd.
   - Een week die al bestond wordt vervangen (alleen die week).
   - Alle andere weken blijven bewaard.
7. De app toont een melding met het aantal regels en het totaal
   aantal uren.

INVOER:
- Bestand AO_TIJDR.txt (export uit Bemet, txt), per week één bestand
- Gebruikte kolommen: Bewerkingsplaats, Jaar-Wk, Datum, Gewerkte tijd,
  Calculatienummer

UITVOER:
- Geproduceerde uren per bewerkingsplaats per week (bijv. week 2026-45:
  76 regels, 598,26 uur)
- Gebruikt door: Benutting-pagina (geproduceerde uren als % van de
  WeekCapa per bewerkingsplaats)

REGELS:
- Alleen de beheerder mag importeren.
- Per week een nieuw bestand importeren.
- Oude weken blijven altijd bewaard; een opnieuw geïmporteerde week
  vervangt alleen die week.
- Het bestand is UTF-16 met vaste kolombreedtes (geen scheidingsteken).
- Samengevoegde/vervallen bewerkingsplaatsen worden net als bij de
  weekbezetting omgezet: DR0041 → DR0042, FR001 → FR003,
  VT001 → VT005, VS001 → VS002.
- Benutting % = geproduceerde uren / WeekCapa x 100%
  (WeekCapa = capaciteit in uren per week uit de vaste lijst
  bewerkingsplaatsen).
- De geproduceerde uren staan alleen op de Benutting-pagina, niet in
  de Productieplanning.

TECHNIEK:
- Inlezen, omzetten en samenvoegen met oude weken: utils/importeren.py
- Capaciteit per bewerkingsplaats: data/bewerkingsplaatsen.py
- Opslag: Supabase-tabel "gegevens", regel met naam "geproduceerd"
  (data als jsonb)
- Laden in de app: utils/opslag.py (laad_gegevens)

BESTANDEN:
- paginas/beheer.py            (importknop voor AO_TIJDR)
- utils/importeren.py          (leest AO_TIJDR.txt en voegt weken samen)
- data/bewerkingsplaatsen.py   (WeekCapa per bewerkingsplaats)
- utils/opslag.py              (bewaren en laden uit Supabase)
- paginas/benutting.py         (toont de benutting)

GETEST:
- Import van week 2026-45: 76 regels, 598,26 uur
- Opnieuw importeren van dezelfde week vervangt alleen die week,
  oude weken blijven staan
- Benutting-pagina toont de percentages, ook online

IDEE VOOR LATER:
- Echte uren per order gebruiken via het Calculatienummer
  (bijv. voor de PCE).