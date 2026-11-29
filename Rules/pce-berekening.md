NAAM:          Regels - PCE-berekening
HOORT BIJ:     Skills/pce-berekening.md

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
