titel: Werkinstructie Productieorders
pad: Verspaning › Productieorders
lead: Een overzicht van alle openstaande productieorders: wat is al gereed, wat moet nog, en wat is de status in de planning.

## Waarvoor gebruik je deze pagina

Je ziet hier snel welke orders te laat zijn, welke deze week geleverd moeten worden en hoe ver ze zijn. De tegels zijn alleen om te bekijken: je kunt er niet op tikken. Starten en stoppen doe je op de Productieplanning.

De pagina is zichtbaar voor de beheerder en voor iedereen die hem van de beheerder toegewezen heeft gekregen. **Bemet** is het bedrijfssysteem waar de orders vandaan komen.

## De pagina in één oogopslag

![De pagina Productieorders met de tellers, filters en de orders die te laat zijn](orders-1.jpg)

1. Vier tellers over alle open orders. Filters veranderen ze niet.
2. **Orders die ik volg** (alleen met het recht om orders te volgen).
3. **Zoeken**, **Status** en **Filter**.
4. De orders, verdeeld over **Leverdatum verstreken**, **Deze week** en **Later**, op volgorde van leverdatum.

De tellers betekenen:

- **Open orders**: alle openstaande orders.
- **Leverdatum verstreken**: leverdatum vóór vandaag.
- **In productie**: er loopt nu een bewerking.
- **Niet in de planning**: de order heeft geen status in de weekplanning.

## Een ordertegel lezen

1. Kijk links naar de ring: het deel dat gereed is.
2. Lees het artikelnummer, de omschrijving en het ordernummer.
3. Kijk rechts naar de status uit de planning.
4. Lees onderaan de leverdatum, hoeveel er gereed is en hoeveel er nog moet.

![De orders van deze week, elk met ring, status en aantallen](orders-2.jpg)

### Voorbeeld

Order 90006/001 (artikel F.1006.10, Voorbeeld bus): 300 van 800 gereed. De ring toont 300 / 800 x 100% = 38%. Nog te produceren: 800 − 300 = 500. De leverdatum is 11-12-2026 en de status is **Gestopt**.

## Orders zoeken en filteren

1. Typ bij **Zoeken** een artikelnummer, ordernummer of deel van de omschrijving.
2. Kies bij **Status** bijvoorbeeld **Gestopt**, **In productie** of **Niet in de planning**.
3. Kies bij **Filter** eventueel **Leverdatum verstreken**.

Onder de filters staat hoeveel orders je nu ziet.

![Alleen de gestopte orders](orders-3.jpg)

1. Het statusfilter.
2. Het aantal orders dat je nu ziet.

### Voorbeeld

Kies je bij **Status** de keuze **Gestopt**, dan zie je 2 van de 20 orders.

## Orders volgen

Volgen kan alleen als je het recht "Mag orders volgen" hebt (of beheerder bent).

1. Kies bij **Orders die ik volg** een of meer orders. Je kunt zoeken op ordernummer, artikel of omschrijving.
2. Open **Meldingen instellen** en abonneer je eenmalig op jouw eigen kanaal: in de app ntfy (telefoon) of op ntfy.sh/app (pc).
3. Stoppen met volgen doe je met het kruisje achter de order.

![De gevolgde orders en de uitleg om meldingen in te stellen](orders-4.jpg)

1. De orders die je volgt.
2. Jouw eigen kanaal en hoe je je abonneert.

Je krijgt een melding als de order voor het eerst wordt gestart, als de leverdatum wijzigt en als hij gereed is (niet meer open in Bemet). Daarna stopt het volgen. Deel de naam van je kanaal niet: wie hem kent, kan meelezen.

### Voorbeeld

In dit voorbeeld staan onder andere order 90004 (Voorbeeld huis) en 90012 (Voorbeeld koppeling) in de lijst. Je kiest het ordernummer zonder het deel achter de schuine streep.

## Kleuren en betekenis

| Kleur of label | Betekenis |
|---|---|
| Rode kaart **Leverdatum verstreken** | leverdatum vóór vandaag |
| Oranje kaart **Deze week** | leverdatum in deze week |
| Grijze kaart **Later** | later, of geen leverdatum |
| Paars **Gepland** | in de planning, niet gestart of nu niet bezig |
| Groen **In productie** | er loopt een bewerking |
| Roze **Gestopt** | gestopt, niet gereed |
| Rood **Storing** / blauw **Onderhoud** | de machine staat stil |
| **Order Gereed** | gereedgemeld in de app |
| **Niet in de planning** | niet in de weekplanning |

Een order kan meerdere bewerkingen hebben. De pagina toont de belangrijkste status, in deze volgorde: In productie, Gestopt, Storing, Onderhoud, Gepland, Order Gereed.

## Goed om te weten

- De orderlijst is zo vers als de datum bij **Laatst bijgewerkt**. De status uit de planning werkt de app meteen bij na een boeking.
- "Gereed" en "nog te produceren" komen uit Bemet, niet uit de boekingen in de app. Een stop met een aantal stuks zie je hier dus niet meteen terug.
- Een order kan **Gepland** tonen terwijl een eerdere stap al gereed is, zolang een latere stap nog moet.
- Staat er werk bij een externe partij (bijvoorbeeld harden of verzinken) dat nog niet terug is, dan zie je dat als extra blokje op de tegel. Rood betekent te laat.
- Klantnamen staan niet op deze pagina.

## Problemen oplossen

| Wat zie je | Oorzaak | Wat doe je |
|---|---|---|
| "Er zijn nog geen orders geïmporteerd." | De orders zijn nog niet ingelezen. | Vraag de beheerder om te importeren. |
| "Geen orders gevonden met deze filters." | De filters of het zoekwoord passen nergens bij. | Zet **Status** op **Alle statussen**, **Filter** op **Alle orders** en maak **Zoeken** leeg. |
| Je ziet **Orders die ik volg** niet. | Je hebt het recht niet. | Vraag de beheerder om "Mag orders volgen". |
| "Niet opgeslagen: ..." | Het volgen kon niet worden bewaard. | Probeer het opnieuw. |
