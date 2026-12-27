titel: Werkinstructie Machinebenutting
pad: Verspaning › Machinebenutting
lead: Zie per machine hoe vol hij gepland was, hoeveel er echt is geproduceerd en hoe goed de planning is gehaald.

## Waarvoor gebruik je deze pagina

Je ziet welke machines goed draaien en welke aandacht vragen. De pagina is zichtbaar voor de beheerder en voor iedereen die hem toegewezen heeft gekregen. Je kunt er niets wijzigen.

Er zijn drie kengetallen, elk met een vaste kleur:

| Kengetal | Kleur | Som |
|---|---|---|
| **Belading** | blauw | geplande uren / capaciteit x 100% |
| **Benutting** | groen | geproduceerde uren / capaciteit x 100% |
| **Planbetrouwbaarheid** | oranje | geproduceerde uren / geplande uren x 100% |

De **capaciteit** is het vaste aantal uren dat een machine per week beschikbaar is.

## De pagina in één oogopslag

![De pagina Machinebenutting voor week 50 met het totaal van alle machines](benutting-1.jpg)

1. De filters **Week**, **Machinegroep** en **Machine**.
2. De uitleg van de drie kleuren.
3. **Totaal selectie**: een meter per kengetal, met de uren eronder.
4. De **achterstand** (alleen bij de huidige week) en de belading inclusief achterstand.

Daaronder staat per machinegroep een kaart per machine.

## Het totaal lezen

1. Controleer bij **Week** welke week je ziet. Standaard is dat de huidige week.
2. Lees per meter het percentage en de uren eronder.

### Voorbeeld

Week 50, alle machines:

- Belading: 807,8 / 985 x 100% = 82,0%
- Benutting: 282,5 / 985 x 100% = 28,7%
- Planbetrouwbaarheid: 282,5 / 807,8 x 100% = 35,0%
- Belading inclusief achterstand: (807,8 + 8) / 985 x 100% = 82,8%

In dit voorbeeld is het pas dinsdag van week 50, dus de benutting en de planbetrouwbaarheid zijn nog laag.

## Een machinekaart lezen

1. Zoek de machine onder zijn groep. Achter de naam staat de code van de machine.
2. Lees van boven naar beneden: blauw (belading), groen (benutting), oranje (planbetrouwbaarheid). Rechts staan de uren.
3. De vijf blokjes onder elk percentage zijn elk 20%.
4. De lamp op de tekening is de status van nu, net als op het Dashboard. Het is geen oordeel over de cijfers.

![De machinekaarten van de groep Draaien](benutting-2.jpg)

### Voorbeeld

Sprint 65-2/3 (DR0042), week 50:

- Belading: 104,8 / 120 x 100% = 87%
- Benutting: 36,7 / 120 x 100% = 31%
- Planbetrouwbaarheid: 36,7 / 104,8 x 100% = 35%
- Er is 8 uur achterstand. Belading inclusief achterstand: (104,8 + 8) / 120 x 100% = 94%

## Een andere week of groep bekijken

1. Kies bij **Week** een week. Je kunt kiezen uit weken met geproduceerde uren, de huidige week en de komende 8 weken waarvoor planning is. De week staat als jaar en weeknummer: 2026-49 is week 49 van 2026.
2. Kies bij **Machinegroep** een groep, of bij **Machine** één machine.

![Week 49 voor de groep Vertanden](benutting-3.jpg)

### Voorbeeld

Week 49, Vertanden (P200, P60 en P90):

- Belading: 135,9 / 180 x 100% = 75,5%
- Benutting: 124 / 180 x 100% = 68,9%
- Planbetrouwbaarheid: 124 / 135,9 x 100% = 91,2%

## Kleuren en betekenis

| Wat zie je | Betekenis |
|---|---|
| Blauw | Belading |
| Groen | Benutting |
| Oranje | Planbetrouwbaarheid |
| Gestreepte rand | reservemachine (Sprint 50) |
| Lamp rood / blauw / oranje | storing / onderhoud / melding, draait door |
| Lamp groen / roze / grijs | in productie / order gestopt / niets gestart |
| Roze blok onder een kaart | achterstand op die machine |

Boven de 100% blijft het getal staan. De meters en blokjes stoppen bij vol.

## Goed om te weten

- De geproduceerde uren komen uit de urenregistratie van Bemet (het bedrijfssysteem). Ze zijn zo vers als de datum bij **Laatst bijgewerkt**, niet live.
- Voor de huidige en voorbije weken is de geplande tijd de planning zoals die bij het inlezen is bewaard. Zo vergelijk je met wat er toen gepland stond. Een toekomstige week gebruikt de planning van nu.
- **Achterstand** is alles wat in de huidige planning vóór deze week staat. Het telt niet mee in de belading van de week zelf. Ook uren van een bewerking die in de app al gereed is gemeld, tellen mee zolang die in de weekplanning staat.
- De reservemachine heeft in het totaal geen capaciteit, maar zijn geplande en geproduceerde uren tellen wel mee. Daardoor kan het totaal boven 100% komen.
- Sprint 65-2/3 en Star SR38 zijn elk twee machines samen, met 120 uur per week.

## Problemen oplossen

| Wat zie je | Oorzaak | Wat doe je |
|---|---|---|
| "Nog geen geproduceerde uren geladen." | De uren zijn nog niet ingelezen. | Vraag de beheerder om te importeren (Gegevensbeheer). |
| Planbetrouwbaarheid toont "-" of "niet te berekenen". | Toekomstige week, geen planning bewaard of niets gepland. | Kies een voorbije week. |
| "Van week ... is geen geplande tijd bewaard" | De week is van vóór het bewaren van de planning. | Alleen de benutting is dan bruikbaar. |
| "Van deze week is nog geen planning vastgelegd" | De planning van deze week is nog niet bij een import vastgelegd. | Wacht op de volgende import. |
| "Deze week is nog niet begonnen" | Je kijkt naar een toekomstige week. | Gebruik alleen de belading. |
