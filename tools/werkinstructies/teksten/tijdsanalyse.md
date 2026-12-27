titel: Werkinstructie Tijdsanalyse
pad: Verspaning › Tijdsanalyse
lead: Hier zie je of de insteltijd en cyclustijd in Bemet nog kloppen met wat er echt gemaakt is.

## Waarvoor gebruik je deze pagina

De operator vult bij het gereedmelden de werkelijke **insteltijd** (ombouwen van de machine, in minuten) en **cyclustijd** (tijd per stuk, in seconden) in. Deze pagina vergelijkt die met de geplande tijden uit **Bemet**, ons planningssysteem.

Alleen de beheerder ziet deze pagina.

## De pagina in één oogopslag

![De pagina Tijdsanalyse](tijdsanalyse-1.jpg)

1. **Laatste 3 orders**: de drie nieuwste meldingen.
2. **Aanpassen in Bemet**: artikelen waarvan de tijd niet meer klopt.
3. Zoeken op artikelnummer en **Filters**.
4. Een kaartje per artikel en werkplek. Een werkplek is de machine waarop het gemaakt is.
5. **Meer artikelen**: de rest van de kaartjes.

Op elk kaartje staat eerst de werkelijke en dan de geplande tijd. Daarachter het verschil in procenten. Plus is langzamer, min is sneller.

## Een artikel opzoeken

1. Tik (een deel van) het artikelnummer in bij **Zoek op (een deel van) het artikelnummer**.
2. Of open **Filters** en kies **Periode**, **Machinegroep**, **Machine**, **Insteller** of **Operator**.
3. Klik op **Openen** bij het kaartje. Bij de laatste 3 orders heet de knop **Bekijk historie**.
4. Zoek of filter je, dan zie je alle kaartjes direct, 30 tegelijk. Met **Toon meer** zie je de volgende.

![Het zoekveld en de filters](tijdsanalyse-4.jpg)

### Voorbeeld

Het kaartje F.1001.10 op DR0042 is 4 keer gemaakt. Gemiddeld is instellen 10% langzamer dan gepland (oranje) en de cyclustijd 1% sneller (groen). Het kaartje is daarom oranje.

## Tijden aanpassen in Bemet

1. Open het rode kaartje **Aanpassen in Bemet**. Je ziet per artikel en werkplek de geplande tijd, het advies en de afwijking van de laatste keer.
2. Klik op **Openen**.
3. Pas de tijd aan in Bemet zelf. De app kan Bemet niet wijzigen.
4. Klik daarna op **Aangepast in Bemet**.
5. Het venster sluit en je ziet een groene bevestiging. Die tijd komt pas terug als nieuwe meldingen weer afwijken.

![Het opengeklapte kaartje Aanpassen in Bemet](tijdsanalyse-2.jpg)

Een tijd komt in deze lijst als:

- de laatste twee keer elk meer dan 10% afwijken, of
- de laatste keer meer dan 25% afwijkt.

Dat geldt voor langzamer én sneller, en apart voor insteltijd en cyclustijd.

## Het venster van een artikel

In het venster zie je het advies en de meldingen, van nieuw naar oud. De drie nieuwste staan er direct. Oudere vind je onder **Oudere registraties**. De **insteller** is wie de machine heeft omgebouwd.

![Het venster van F.1011.10 op de werkplek AFPERS](tijdsanalyse-3.jpg)

### Voorbeeld

F.1011.10 op AFPERS heeft een geplande insteltijd van 60 minuten. De laatste drie keer was het 84, 84 en 54 minuten.

- Laatste keer: (84 - 60) : 60 × 100 = **+40%**. Dat is meer dan 25%, dus het artikel staat in de lijst.
- Advies: de middelste van 54, 84 en 84 is **84 minuten**.

## Kleuren en betekenis

| Kleur | Betekenis |
|---|---|
| Groen | Sneller dan gepland, of hoogstens 5% langzamer |
| Oranje | Meer dan 5% en hoogstens 20% langzamer |
| Rood | Meer dan 20% langzamer |
| Grijs | Geen geplande tijd bekend |

Bij **Laatste 3 orders** geldt de grootste afwijking van die melding. Bij de andere kaartjes het grootste gemiddelde verschil. Een artikel kan dus groen zijn en toch in de Bemet-lijst staan, omdat het veel sneller gaat.

## Goed om te weten

- Alleen meldingen met een ingevulde insteltijd of cyclustijd tellen mee.
- De geplande tijd is die van het moment van melden. Ontbreekt die, dan komt hij uit de huidige weekplanning. Is hij er niet, dan zie je een streepje.
- Het advies is de middelste van de laatste drie keer. Bij twee keer is het het gemiddelde. Kijk altijd of het advies echt anders is dan de geplande tijd: dat is niet altijd zo.
- De lijst **Aanpassen in Bemet** en de **Laatste 3 orders** trekken zich niets aan van zoeken en filters.
- Het getal bij **Aanpassen in Bemet** telt artikelen. Eén artikel kan met meer werkplekken in de lijst staan.
- Zonder keuze zie je de laatste 12 maanden.
- Bij wassen vult de operator alleen het aantal producten in. De app rekent de cyclustijd zelf uit: alle gestarte tijd op de wasmachine gedeeld door het aantal. Er is geen insteltijd.
- Is er een nieuwe afwijking, dan kan de app een melding op je telefoon sturen.
- Op het Dashboard zie je als beheerder een rode knop als er tijden aan te passen zijn.
- Meldingen van vóór het veld insteller tonen **Onbekend**.

## Problemen oplossen

| Wat zie je | Oorzaak | Wat doe je |
|---|---|---|
| **Deze pagina is alleen voor de beheerder.** | Je bent geen beheerder | Vraag de beheerder |
| **Er zijn nog geen registraties met een ingevulde insteltijd of cyclustijd.** | Niemand heeft nog een tijd ingevuld | Tijden invullen bij het gereedmelden |
| **Geen registraties voor deze keuze.** | Zoekterm of filter is te streng | Maak het zoekveld leeg of kies een langere periode |
| Een streepje bij Gepland | Geen geplande tijd bekend | Controleer de tijd in Bemet |
| **Opslaan mislukt** bij Aangepast in Bemet | Het vastleggen lukte niet | Meld de foutmelding aan de beheerder |
| **Laden mislukt** | De gegevens konden niet worden opgehaald | Probeer later opnieuw |
