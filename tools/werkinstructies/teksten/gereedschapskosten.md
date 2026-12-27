titel: Werkinstructie Gereedschapskosten
pad: Verspaning › Gereedschapskosten
lead: Hier zie je wat het gereedschap per productieorder kost, zonder dat iemand iets hoeft te boeken.

## Waarvoor gebruik je deze pagina

De app rekent de gereedschapskosten uit met de **benchmarks** van de pagina Gereedschap test. Een benchmark is de test van het gereedschap dat we nu voor een artikel gebruiken. Operators hoeven niets te boeken.

Omdat het om bedragen gaat, zien alleen de beheerder en de afgesproken e-mailadressen deze pagina.

## De pagina in één oogopslag

![Kosten per order met het totaal en de lijst](gereedschapskosten-1.jpg)

1. Welke orders je ziet: **Alles**, **Open** of **Afgerond**, en het **Jaar afgerond**.
2. Twee tabbladen: **Kosten per order** en **Per artikel, bewerking, machine, groep**.
3. Het totaal en het aantal orders met een benchmark.
4. Waarschuwing als een benchmark niet compleet is.
5. De lijst met orders, duurste bovenaan.

Onder de lijst staan nog **Orders zonder benchmark** en **Benchmarks van één order**.

## Kosten per order bekijken

1. Kies bovenaan bij **Orders** wat je wilt zien.
2. Wil je alleen een bepaald jaar? Kies het bij **Jaar afgerond**. Dit geldt alleen voor afgeronde orders.
3. Lees de lijst. **Gereed** is het aantal gemaakte stuks. **Benchmarks** is het aantal bewerkingen met een benchmark.
4. Open **Orders zonder benchmark** om te zien welke orders niet meetellen.

### Voorbeeld

Order 80001/001 is 100 stuks van F.1001.10. De kosten per stuk zijn € 0.290, dus de order kost 100 × € 0.290 = **€ 29.00**.

In totaal staan er 36 van de 56 orders in de lijst met een benchmark, samen € 452.

## Zien hoe het bedrag is opgebouwd

1. Ga naar **Benchmarks van één order**.
2. Kies een order bij **Order**.
3. Je ziet per bewerking de machine, leverancier, het gereedschap, de kosten per stuk en de kosten.

![De twee benchmarks van order 80001/001](gereedschapskosten-2.jpg)

### Voorbeeld

Voor F.1001.10 zijn er twee benchmarks. De kosten per stuk van een test zijn: prijs : aantal snijkanten : stuks per snijkant.

| Bewerking | Som per stuk | Voor 100 stuks |
|---|---|---|
| Vertanden, afwikkelen | € 48 : 1 : 200 = € 0.240 | € 24.00 |
| Draaien, voordraaien | € 10 : 4 : 50 = € 0.050 | € 5.00 |
| Samen | € 0.290 | € 29.00 |

De prijzen en standtijden (hoeveel stuks een snijkant meegaat) staan in de test op de pagina Gereedschap test.

## Kosten per artikel, bewerking, machine of groep

1. Kies het tabblad **Per artikel, bewerking, machine, groep**.
2. Kies bij **Kosten per**: **Artikel**, **Bewerking**, **Machine** of **Machinegroep**.
3. De lijst toont het aantal orders, de gemaakte stuks en de kosten. De duurste staat bovenaan.

![De kosten per artikel](gereedschapskosten-3.jpg)

![De kosten per machinegroep](gereedschapskosten-4.jpg)

### Voorbeeld

Per artikel is F.1002.10 het duurst: 4 orders, 490 stuks, € 138.02. Per machinegroep kost frezen € 188.32, vertanden € 180.00 en draaien € 83.63.

## Goed om te weten

- De kosten volgen de benchmark van nu. Vervang je een benchmark, dan veranderen ook de bedragen van oude orders.
- Staat de gereedschapscode in de prijslijst (catalogus), dan geldt die prijs.
- Per artikel telt per soort bewerking één benchmark.
- Bij open orders komt **Gereed** uit de orderstatus. Bij afgeronde orders uit de orderhistorie. Is er nog niets gemaakt, dan zijn de kosten 0.
- Een order die open en afgerond voorkomt, telt één keer, als open order.
- Bewerking, machine en machinegroep komen uit de benchmarktest, niet uit de order.
- De orders en de historie zijn zo vers als de laatste import.

## Problemen oplossen

| Wat zie je | Oorzaak | Wat doe je |
|---|---|---|
| **Je hebt geen toegang tot deze pagina.** | Je adres staat niet bij de afgesproken adressen | Vraag de beheerder |
| Een order staat onder **Orders zonder benchmark** | Voor het artikel is geen benchmark | Leg een benchmark vast in Gereedschap test, met het artikelnummer |
| Waarschuwing: benchmark zonder kosten per stuk | Prijs of standtijd ontbreekt in de test | Vul de test aan. In de kolom **Zonder kosten per stuk** zie je welke bewerking |
| **Er zijn geen orders met deze keuze.** | Het filter geeft niets | Kies **Alles** of **Alle jaren** |
| **De gereedschapstests zijn niet te lezen** | De gegevens konden niet worden opgehaald | Probeer later opnieuw of meld het aan de beheerder |
| **De orderhistorie is niet te lezen; alleen open orders.** | De historie kon niet worden opgehaald | Meld het aan de beheerder |
