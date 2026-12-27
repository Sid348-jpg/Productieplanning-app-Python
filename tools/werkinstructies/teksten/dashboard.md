titel: Werkinstructie Dashboard
pad: Overzicht › Dashboard
lead: Op het Dashboard zie je de verspaning van bovenaf. Je tikt op een machine, stelling, bak of pallet om te zien wat er gebeurt en om iets te melden, te plaatsen of weg te halen.

## Waarvoor gebruik je deze pagina

Dit is de startpagina na het inloggen. Je ziet in één oogopslag welke machine draait, stilstaat of in onderhoud is, en waar materiaal, bakken en pallets staan.

Iedereen aan wie de beheerder deze pagina heeft gegeven, kan kijken. Bij een machine zie je alleen knoppen naar pagina's die jij mag openen. Materiaal, bakken en pallets plaatsen of weghalen kan alleen met het recht **Mag materiaal plaatsen** (de beheerder heeft dat altijd).

## De pagina in één oogopslag

![Het hele Dashboard met het menu ingeklapt: zoeken, plattegrond, stelling en lijst](dashboard-1.jpg)

1. **Zoek materiaal of locatie**: zoek op soort, diameter, PO-nummer (ordernummer), artikel, omschrijving of plek.
2. **Plekken in stellingen bezet**: hoeveel plekken in de twee materiaalstellingen vol zijn.
3. **+**, **−** en **↺**: inzoomen, uitzoomen en terug naar normaal.
4. De plattegrond. Alles wat een machine, robot, stelling, bak of pallet is, kun je aantikken. Uitzondering: het **Centraal magazijn** linksboven en de robot met **later** zijn alleen getekend.
5. **Ruw gietwerk: aantal pallets naast elkaar**: uitklappen om het vak breder of smaller te maken.
6. **Stelling**: kies **Stelling VSA** of **Stelling VSB**.
7. De gekozen stelling van voren. Daaronder staat een lijst van alles wat in die stelling ligt.
8. **Wachttijd per order (waar en hoe lang)**: schakelaar voor het overzicht van hoe lang orders ergens stonden.

De beheerder ziet onderaan soms ook een rode knop, bijvoorbeeld **7 artikelen: tijden in Bemet aanpassen**. Bemet is het bedrijfssysteem waar de orders en tijden vandaan komen. De knop opent de Tijdsanalyse.

## De plattegrond lezen

![De plattegrond met voorbeelden van de lampjes](dashboard-2.jpg)

1. **Sprint 65-1**: groen lampje. Er loopt een order. Het kaartje eronder toont **PO 90002** en artikel **F.1002.10**.
2. **Star SR38-2**: roze lampje. De laatste order (PO 90006) is gestopt, maar nog niet klaar.
3. **H50-2**: rood lampje. Er is een storing.
4. **CTX400**: blauw lampje. De machine is in onderhoud.
5. **Habrama**: grijs lampje en **geen order**. Er is niets gestart.

Onder elke machine staat een orderkaartje. Bij de freesmachines staan er twee, omdat daar twee orders tegelijk kunnen lopen. Een kaartje aantikken is hetzelfde als de machine aantikken.

Is de tekening groter dan je scherm, schuif dan opzij. Met **+** zoom je in en schuif je met één vinger door de tekening. Op iPhone en iPad kun je niet met twee vingers zoomen.

## Een order starten of stoppen

1. Tik op de machine.
2. Tik op **Order starten** of **Order stoppen**.
3. De **Productieplanning** opent met alleen die machine. Tik op de regel van de order en rond daar het starten of stoppen af.

**Order stoppen** zie je alleen als je orders mag stoppen.

![Het venster van machine Sprint 65-1 met de lopende order en de knoppen](dashboard-3.jpg)

### Voorbeeld

Je tikt op **Sprint 65-1**. Het venster toont bewerkingsplaats DR004, **Lamp groen = in productie** en order 90002 (F.1002.10, Voorbeeld tandwiel z=32). Na **Order starten** staat in de planning: "Order starten op Sprint 65-1: tik op de regel van de order."

## Een storing of onderhoud melden

1. Tik op de machine.
2. Tik op **Storing melden** of **Onderhoud melden (gepland)**.
3. De pagina **Storingen & onderhoud** opent met het meldvenster. De machine en de soort zijn al ingevuld.
4. Vul de rest in en tik op **Melden**.

### Voorbeeld

Maakt Sprint 65-2 een vreemd geluid en staat hij stil? Tik op **Sprint 65-2**, dan **Storing melden**, vul de oorzaak en omschrijving in en tik op **Melden**.

## Wekelijks onderhoud openen

1. Tik op de machine.
2. Tik op **Wekelijks onderhoud**. De afvinklijst van die machine opent.

De knop staat er alleen bij machines die op de onderhoudslijst staan. Heeft de machine die week al een storing of onderhoud, dan krijg je een melding in plaats van de lijst.

## Een robot aantikken

1. Tik op een robot (KUKA of UR10).
2. Kies **Storing melden** of **Onderhoud melden (gepland)**.

Voor robots zijn er geen orders. Een groen lampje betekent dat de robot werkt, grijs dat hij nog in aanbouw is (**UNDER CONSTRUCTION**).

## Een bak of pallet plaatsen

1. Tik op de plattegrond op een bak- of palletplek. De hele groep opent groot, in het venster **Bakken en pallets**.
2. Tik op de plek die je wilt vullen.
3. Typ het **PO-nummer**. Het hele nummer is genoeg. Weet je het niet helemaal, typ dan een deel en kies de order uit de lijst. Je kunt ook zoeken met **Artikel (filter)**.
4. Controleer de groene regel met de gekozen order.
5. Vul het aantal in en tik op **Bak opslaan** (of **Pallet opslaan**).

![Venster Bakken en pallets met order 90003/001 klaar om op plek HALF-05 te zetten](dashboard-4.jpg)

1. De gekozen plek (rood omrand).
2. Het PO-nummer van de order.
3. **Aantal bakken**.
4. **Bak opslaan**.

### Voorbeeld

Je zet 1 bak van order 90003/001 (F.1003.10, Voorbeeld wormwiel) op **HALF-05**. Daarnaast zie je in **HALF-02** al 1 bak van order 90002/001, met het label **Prio 1** en "staat er 1 d 5 u" (1 dag en 5 uur).

Bij sommige plekken geldt iets anders:

- **Huis** en **Deksel** bij de freesmachines: kies een artikel dat met E begint (onbewerkt gietwerk). Een PO-nummer hoeft niet.
- **Ruw gietwerk**: het artikel moet met E beginnen. Een PO-nummer hoeft niet.
- **Halffabricaten** en **Klaar voor P200**: na het opslaan gaat er een melding naar de vertanders.
- **Gereed product**: na het opslaan gaat er een melding naar de controleurs.

Na het opslaan verschijnt kort een bevestiging. Is de melding verstuurd, dan staat dat erbij. Staat er dat het niet gelukt is, laat het de controleurs of vertanders dan zelf weten.

## Materiaal in de stelling leggen

1. Kies onder **Stelling** de juiste stelling. Je kunt ook op de stelling in de plattegrond tikken.
2. Tik in het vooraanzicht op de plek. Het venster **Locatie** opent.
3. Kies bij **Wat plaats je?** voor **Materiaal**, **Bak** of **Pallet**.
4. Typ het **PO-nummer**. Voor materiaal kun je alleen een order kiezen die is vrijgegeven en nog op geen machine is gestart.
5. Vul bij materiaal in: **Soort materiaal**, **Diameter (mm)**, **Lengte (mm)** (maximaal 6000) en **Aantal lengtes**.
6. Tik op **Bundel opslaan**.

![Venster Locatie op een smal scherm, met een nieuwe bundel ingevuld voor plek VSA-02-1](dashboard-5.jpg)

### Voorbeeld

In **VSA-02-1** (stelling VSA, vak 2, niveau 1) ligt al 12 keer Ø40 42CrMo4 van 6 m. Je legt er voor order 90008/001 8 lengtes C45 van Ø35 en 6000 mm bij. Wat er al lag, blijft liggen.

Op een breed scherm staan de drie getalvelden naast elkaar. Een ingevuld getal kan daar deels verborgen zijn. Controleer het voordat je opslaat.

## Iets weghalen

1. Open de plek.
2. Kies bij **Wat haal je weg** de bundel, bak of pallet.
3. Vink **Ja, haal dit weg** aan.
4. Tik op **Weghalen**.

Start een order op een machine, dan verdwijnt hij vanzelf van al zijn plekken. Dat hoef je niet zelf te doen.

## Gereed product naar voorraad

1. Tik op een plek bij **Gereed product** en kies de bak.
2. Controleer het aantal en of het product goed gewassen is.
3. Kies bij **Welke bak gaat naar voorraad** de bak.
4. Vink **Ja, gecontroleerd en naar voorraad** aan.
5. Tik op **Naar voorraad**.

![Bak van order 90009/001 op GEREED-1, klaar om naar voorraad te zetten](dashboard-6.jpg)

### Voorbeeld

Op **GEREED-1** staat 1 bak F.1009.10 (Voorbeeld flens) van order 90009/001, al 5 u 4 min. Na de controle tik je op **Naar voorraad**. De bak verdwijnt van de plattegrond. De voorraad in Bemet verandert hier niet door.

## Het vak ruw gietwerk aanpassen

1. Klap **Ruw gietwerk: aantal pallets naast elkaar** open.
2. Kies 1 tot en met 12 (de pallets staan 3 hoog).
3. Tik op **Opslaan**.

Smaller maken lukt niet als er nog pallets staan op plekken die dan wegvallen. De app noemt die plekken.

## Zoeken

1. Typ in **Zoek materiaal of locatie** en druk op Enter.
2. De gevonden plekken en stellingen krijgen een rode rand.
3. Maak het veld weer leeg om de randen weg te halen.

![Zoeken op C45: de stellingen met dit materiaal zijn rood omrand](dashboard-7.jpg)

### Voorbeeld

Je zoekt **C45**. Onder het zoekveld staat "3 locaties gevonden (rood omrand)": twee plekken in stelling VSA en één in VSB. Je kunt ook zoeken op **Ø60**, **90015**, **F.1003.10** of **VSA-02**.

## Wachttijd per order bekijken

1. Zet onderaan **Wachttijd per order (waar en hoe lang)** aan.
2. Lees per regel de order, de plek, wanneer hij geplaatst is en hoe lang hij stond.

![Lijst met wachttijd per order](dashboard-8.jpg)

### Voorbeeld

Order 90001/001 staat op **P200-1**, geplaatst op 05-12-2026 om 05:15. Onder **Stond** staat 3 d 5 u. Bij **Weggehaald** staat None: hij staat er nog.

## Kleuren en betekenis

| Kleur of teken | Betekenis |
|---|---|
| Groen lampje | Er loopt een order (bij een robot: werkt) |
| Roze lampje | Order gestopt, nog niet klaar. De uitleg onder de plattegrond noemt dit oranje |
| Rood lampje | Storing |
| Blauw lampje | Onderhoud |
| Grijs lampje | Niets gestart (bij een robot: in aanbouw) |
| Blauwe streep in een stelling | Materiaal |
| Grijze bak, bruine pallet | Bak of pallet staat er |
| Gestippeld | Lege plek |
| Rand met **!** (rood) | Order loopt achter |
| Rand met **1** (rood), **2** (oranje), **3** (geel) | Prio: 1 is het meest dringend |
| Geen rand om een bak | Geen haast |

De rand met teken zie je alleen om bakken met een PO-nummer bij Gereed product, Halffabricaten, Klaar voor P200 en WAS001.

## Goed om te weten

- Op telefoon en tablet verschijnt een venster als vak bovenaan de pagina. Sluit het met het kruisje.
- Na opslaan of weghalen gaat het venster dicht.
- Wat je in de app wijzigt, zie je meteen. Orders en voorraad komen uit Bemet en zijn zo vers als de laatste import.
- Weghalen wist niets. De regel blijft bewaard voor de wachttijd.
- De plekken bij **Uitbesteed (nu weg)** vul en leeg je zelf. Ze veranderen de status van een order niet.
- Het mannetje met de stapelkar is alleen versiering.

## Problemen oplossen

| Wat zie je | Oorzaak | Wat doe je |
|---|---|---|
| "Voor deze machine heb je geen pagina's om naartoe te gaan." | Je hebt geen rechten voor die pagina's | Vraag de beheerder om toegang |
| Geen velden om te plaatsen | Je mist **Mag materiaal plaatsen** | Vraag de beheerder |
| "Geen order gevonden die hier mag staan" | De order is hier niet toegestaan (bijvoorbeeld al gestart, bij materiaal) of het nummer klopt niet | Controleer het PO-nummer en artikel |
| "Kies de order." | Er is nog geen order gekozen | Typ het hele PO-nummer of tik de order aan |
| "Het is niet gelukt: de database heeft het niet bewaard." | Al weggehaald, of je hebt geen recht | Ververs de pagina en kijk of het er nog staat |
| "Niet alles kon worden gelezen." | Een deel van de gegevens is niet bereikbaar. Die plekken lijken leeg | Meld het bij de beheerder |
