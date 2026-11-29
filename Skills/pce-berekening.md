NAAM:          PCE-berekening
CATEGORIE:     Prestaties
APP-VERSIE:    Python / Streamlit (eerder ook in React)
STATUS:        Werkend (lokaal en online); zie NOG TE CONTROLEREN

DOEL:
Per productieorder de process cycle efficiency (PCE) berekenen: hoeveel
van de totale doorlooptijd er echt aan het product is gewerkt, en
hoeveel tijd er gewacht is. Zo is te zien hoe lang een order in de
fabriek staat ten opzichte van het werk (bijv. ma-wo onderweg voor
20 uur werk).

GEBRUIKERS:
- Beheerder en collega's: bekijken de PCE per order

WERKING:
1. De gebruiker opent de pagina "PCE", tab "PCE".
2. Bovenaan staan de filters: machinegroep en bewerkingsplaats.
3. Per productieorder staat een kaart met:
   - de PCE in %
   - een tijdlijnbalk met voorbereiding, wachttijd en bewerkingstijd
   - per bewerking: bewerkingsplaats, periode (eerste start tot laatste
     stop), wachttijd en bewerkingstijd
4. Alle bewerkingen met hetzelfde productieordernummer horen bij
   dezelfde order en worden samen berekend.

INVOER:
- Datum invoer (import OI_INPRO)
- Starts en stops per bewerking, met onbemande uren
  (Order starten en stoppen)
- Werkelijke insteltijd, cyclustijd, aantal goed en afkeur
  (Afkeur registreren)
- Werkrooster en vrije dagen

UITVOER:
- PCE in % per productieorder
- Voorbereiding, wachttijd en bewerkingstijd per order en per bewerking

REGELS:        zie Rules/pce-berekening.md

TECHNIEK:
- Berekening: utils/pce.py
- Werktijd binnen het rooster: utils/werktijd.py
- Werkrooster: data/werktijden.py
- Vrije dagen: Supabase-tabel "vrije_dagen"
- Starts/stops: Supabase-tabel "order_starts"
- Insteltijd, cyclustijd, aantallen: Supabase-tabel
  "afkeur_registraties"

BESTANDEN:
- paginas/pce.py          (PCE-pagina met tabs PCE en Controle)
- utils/pce.py            (PCE-berekening)
- utils/werktijd.py       (rekenen met werktijd en vrije dagen)
- data/werktijden.py      (werkrooster)

GETEST:
- PCE per order klopt met de huidige gegevens
- Vrije dagen worden overgeslagen
- Verdeling van machinetijd naar cyclustijd werkt

NOG TE CONTROLEREN:
- Of de datum invoer uit de OI_INPRO-import al als start van de
  doorlooptijd in de PCE wordt gebruikt.

IDEEËN VOOR LATER:
- Voorbereiding baseren op echte inkoopdata (leverdatum materiaal).
- Echte uren per order uit AO_TIJDR (calculatienummer) gebruiken.