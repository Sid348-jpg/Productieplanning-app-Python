titel: Werkinstructie Voorraadbeheer
pad: Logistiek › Voorraadbeheer
lead: Je zoekt snel de voorraad van een artikel op en ziet of het in de planning staat. Met één tik zie je alle productieorders van dat artikel.

## Waarvoor gebruik je deze pagina

Je gebruikt deze pagina om te zien hoeveel er van een artikel ligt, hoeveel daarvan gereserveerd is en of er nieuwe productie aankomt. De beheerder en collega's gebruiken hem om op te zoeken. Je past hier niets aan.

## De pagina in één oogopslag

![De pagina Voorraadbeheer met zoekbalk, filters en artikeltegels](voorraad-1.jpg)

1. **Laatst bijgewerkt**: wanneer de voorraad is ingelezen.
2. **Zoeken**: op artikelnummer of omschrijving.
3. **Filter**: toon alleen een bepaalde groep artikelen.
4. **Testfilter (proef)**: extra filters die de verkoop uitprobeert.
5. Het aantal artikelen dat je nu ziet, van het totaal.
6. Een tegel per artikel. Tik erop voor de productieorders.

## Een tegel lezen

![De tegel van artikel F.1002.10](voorraad-2.jpg)

- **Voorraad**: wat er ligt.
- **Gereserveerd**: wat al is toegewezen.
- **Beschikbaar**: voorraad min gereserveerd. Rood als het onder 0 is.
- **Min.**: de minimale voorraad. Alleen zichtbaar als die is ingesteld.
- **Kostprijs**: de kostprijs per stuk. De verkoopprijs zie je niet.
- Rechtsboven de status uit de productieplanning.

### Voorbeeld

F.1002.10 heeft 18 op voorraad en 40 gereserveerd: 18 - 40 = -22 beschikbaar. Je komt dus 22 stuks tekort. De voorraad (18) is ook lager dan het minimum (50). De status **In productie** laat zien dat er aan dit artikel gewerkt wordt.

## Een artikel zoeken

1. Typ een stukje van het artikelnummer of de omschrijving bij **Zoeken**.
2. De lijst wordt tijdens het typen korter.

![Zoeken op het woord huis geeft twee artikelen](voorraad-3.jpg)

### Voorbeeld

Met "huis" houd je 2 van de 16 artikelen over: F.1004.10 en E.2001.10.

## Filteren

1. Kies bij **Filter** wat je wilt zien.
2. De mogelijkheden zijn:
   - **Alle artikelen**
   - **Alleen artikelen in de planning**
   - **Gepland**
   - **Gepland en in productie**
   - **Gestopt**
   - **Voorraad onder minimum**
   - **Meer gereserveerd dan voorraad**
   - **Uitbesteed (alles)**
   - **Uitbesteed: ligt bij leverancier**
   - **Uitbesteed: nog niet besteld**

Uitbesteed betekent dat een bewerking (bijvoorbeeld harden of verzinken) bij een ander bedrijf gebeurt. Een artikel telt mee als een van zijn open orders zo'n regel heeft.

![Het filter Voorraad onder minimum met drie artikelen](voorraad-5.jpg)

### Voorbeeld

Met **Voorraad onder minimum** zie je 3 artikelen. Bij F.1010.10 is de voorraad 12 en het minimum 25.

![Het filter Uitbesteed (alles) met één artikel](voorraad-4.jpg)

Met **Uitbesteed (alles)** zie je in de demo alleen F.1002.10.

## Een testfilter gebruiken

1. Kies bij **Testfilter (proef)** een filter. Het werkt samen met het gewone filter en met zoeken.
2. Zet het daarna terug op **Geen testfilter**.

| Testfilter | Welke artikelen |
|---|---|
| Direct leverbaar | Beschikbaar is meer dan 0 |
| Niet leverbaar en niet gepland | Beschikbaar is 0 of minder en geen status |
| Tekort maar al gepland | Beschikbaar is minder dan 0 en er is een status |
| Bijna onder minimum | Voorraad is minstens het minimum, maar minder dan 1,5 keer het minimum |
| Geen voorraad | Voorraad is 0 of minder |
| Voorraad zonder beweging | Er ligt voorraad, maar het artikel is dit jaar niet geproduceerd |

![Het testfilter Tekort maar al gepland](voorraad-6.jpg)

### Voorbeeld

**Tekort maar al gepland** geeft 4 artikelen. F.1007.10 heeft 75 op voorraad en 90 gereserveerd (15 tekort) en is al **In productie**.

## De productieorders van een artikel bekijken

1. Tik op de tegel van het artikel (je mag overal op de tegel tikken).
2. Bovenaan zie je **Dit jaar geproduceerd** en **Gemiddelde PCE**. PCE is het deel van de doorlooptijd dat er echt aan een order gewerkt is.
3. Daaronder staat een kaartje per productieorder, de nieuwste eerst, met status, leverdatum, PCE, geproduceerd en afkeur.
4. Zijn er meer dan 12 orders, tik dan op **Toon alle orders**.
5. Onder **Meetrapporten** tik je op de knop **Openen** om een rapport te bekijken. De knop kan te smal zijn voor het hele woord.
6. Sluit het venster met het kruisje.

![Het venster met de productieorders en meetrapporten van F.1001.10](voorraad-7.jpg)

### Voorbeeld

F.1001.10 is dit jaar 3 keer geproduceerd. Order 90001/001 heeft 120 geproduceerd, met 2 afkeur: 2 / 120 = 1,7%. PCE is hier nog niet bekend (een streepje).

Let op: **Geproduceerd** telt de aantallen van alle gereedgemelde bewerkingen van de order bij elkaar op. Daardoor kan het hoger zijn dan het aantal stuks van de order.

## Kleuren en betekenis

| Kleur of label | Betekenis |
|---|---|
| Gepland (paars) | Staat in de planning, nog niet gestart |
| In productie (groen) | Er wordt aan gewerkt |
| Gestopt (roze) | Gestopt. Bijvoorbeeld "Gestopt 300/800": 300 van de 800 gemaakt |
| Storing (rood) | Stil door een storing |
| Onderhoud (blauw) | Stil door onderhoud |
| Order Gereed (blauw) | De order in de planning is gereed |
| Geen label | Het artikel staat niet in de planning |
| Rood blokje Beschikbaar | Er is meer gereserveerd dan er ligt |
| Rode afkeur in het venster | Afkeur van 5% of meer |

## Goed om te weten

- Heeft een artikel meer orders, dan zie je de belangrijkste status: eerst In productie, dan Gestopt, Storing, Onderhoud, Gepland en Order Gereed.
- Je ziet 30 tegels tegelijk. Tik op **Toon meer** voor de volgende 30. Na zoeken of filteren begint de lijst weer bij 30.
- De voorraad is zo vers als de laatste import. Wijzigingen van buiten de app zie je na hooguit 15 minuten.
- **Dit jaar geproduceerd** telt de orders uit de orderhistorie die dit jaar gereed waren.

## Problemen oplossen

| Wat zie je | Oorzaak | Wat doe je |
|---|---|---|
| "Er is nog geen voorraad geïmporteerd." | Er zijn geen gegevens | Vraag de beheerder om te importeren |
| "Geen artikelen gevonden met deze filters." | Zoeken en filters samen leveren niets op | Maak Zoeken leeg en zet de filters terug |
| "Geen productieorders gevonden voor dit artikel." | Er is geen order van dit artikel bekend | Niets; dit kan kloppen |
| Bij een meetrapport staat "Niet gevonden" of "Fout" | Het bestand is niet op te halen | Probeer later opnieuw of meld het |
