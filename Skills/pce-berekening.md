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

REGELS:
- PCE = bewerkingstijd / doorlooptijd x 100%
- Bewerkingstijd per bewerking =
  insteltijd + cyclustijd x alle onderdelen (goed + afkeur)
  (insteltijd in minuten, cyclustijd in seconden per stuk)
- Doorlooptijd begint bij de datum invoer; een start kan nooit vóór de
  datum invoer liggen.
- Voorbereiding = 6 werkdagen na de datum invoer:
  1 dag order aanmaken + inkoop, 5 dagen levertijd materiaal
  (nu een vaste waarde, later echte inkoopdata).
  - Telt wel mee in de doorlooptijd, maar apart als "Voorbereiding",
    niet als wachttijd.
  - In hele dagen, naar boven afgerond.
- Wachttijd =
  - tijd tussen einde voorbereiding en start 1e bewerking
  - tijd tussen stop van een bewerking en start van de volgende
- Uitzondering Frezen (groep C): materiaal ligt altijd op voorraad,
  dus geen voorbereiding; de tijd van datum invoer tot de
  1e bewerking telt als wachttijd.
- Tijd telt alleen binnen het werkrooster:
  - ma-do 06:00-22:45, vrijdag 06:00-22:00, elke dag 2 uur pauze
  - laatste 2 weken van het jaar alleen dagdienst, 38 uur per week
  - nacht, weekend en vrije dagen tellen als nul
  - behalve ingevulde onbemande uren: die tellen erbij
- Orders die tegelijk op één machine lopen (bijv. huis en deksel bij
  Frezen): de gezamenlijke tijd op de machine wordt verdeeld naar
  verhouding van de cyclustijd (bijv. 440 sec en 310 sec), niet elk
  de volle tijd. Het blijven 2 aparte productieorders.
- Kolomnamen: "Wachttijd" en "Bewerkingstijd".
- Geen aparte tabel "PCE per bewerkingsplaats"; de filters volstaan.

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