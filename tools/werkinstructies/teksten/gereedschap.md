titel: Werkinstructie Gereedschap test
pad: Verspaning › Gereedschap test
lead: Met deze pagina leg je tests van snijgereedschap vast en vergelijk je ze met het gereedschap dat we nu gebruiken.

## Waarvoor gebruik je deze pagina

Je test hier gereedschap (wisselplaten, frezen, boren) van verschillende leveranciers. De app rekent uit hoe lang een bewerking duurt en wat het gereedschap per stuk kost.

Je vergelijkt elke test met de **benchmark**. Dat is de test van het gereedschap dat we nu gebruiken.

Iedereen die de pagina in zijn menu heeft, mag tests invullen, wijzigen en verwijderen. De beheerder heeft bovendien de lijst met leveranciers en extra velden in beheer.

## De pagina in één oogopslag

![De pagina op het tabblad Nieuwe test](gereedschap-1.jpg)

1. De vier tabbladen: **Nieuwe test**, **Overzicht**, **Grafiek** en **Instelblad**.
2. **Code of barcode zoeken in de catalogus**: vult gegevens in uit de prijslijst.
3. **Barcode scannen of getal intikken**: voor een doosje met barcode.
4. Het formulier. Het bestaat uit zes genummerde blokken: Algemeen, Snijgegevens, Extra parameters, Resultaten, Benchmark en Berekening.

## Een nieuwe test invullen

1. Kies het tabblad **Nieuwe test**.
2. Ken je de code of barcode van het gereedschap? Tik hem in bij **Code of barcode zoeken in de catalogus** en druk op Enter. De catalogus is de prijslijst van de leveranciers. Controleer wat er is ingevuld.
3. Vul in blok 1 **Bewerking** (Draaien, Frezen of Vertanden) en **Soort bewerking** in.
4. Kies bij **Artikelnummer (F-artikel)** het artikel. Typ om te zoeken.
5. Vul **Machine**, **Materiaal**, **Seriegrootte (stuks)**, **Leverancier**, **Type gereedschap**, **Gereedschap / code**, **Type houder**, **Omschrijving**, **Operator** en **Verkoper (salesman)** in.
6. Staat iets niet in de lijst? Kies **+ Nieuw...**, of bij het type **Zelf invullen...**.

![Blok Algemeen, ingevuld voor artikel F.1001.10](gereedschap-2.jpg)

### Voorbeeld

Je tikt de code WNMG 080408-DS in. De app vult de leverancier (Demo Snijtechniek), de omschrijving en de prijs in. Daarna kies je zelf onder andere Voordraaien, artikel F.1001.10, machine Sprint 65-3, materiaal C45 en serie 120.

## Barcode scannen

1. Open **Barcode scannen of getal intikken**.
2. Maak een foto van de barcode, of tik het getal in (of scan het met een scanner).
3. Staat de barcode in de catalogus, of is hij bij een eerdere test gebruikt? Dan vult de app de gegevens in. Controleer ze.
4. Is de barcode nieuw? Vul de gegevens zelf in. Bij **Test opslaan** wordt de barcode aan de test gekoppeld.

## Snijgegevens en resultaten invullen

1. Vul in blok 2 de snijgegevens in. Welke velden je ziet, hangt af van de soort bewerking.
2. Zet bij draaien of frezen **Meerdere snedes** aan als je in meer dan één snede werkt. Vul dan per snede de lengte en de snedediepte in. **+ Snede toevoegen** neemt de waarden van de vorige snede over.
3. Vul in blok 3 de extra velden in, als die er zijn. Onder **+ Parameter toevoegen** kun je een veld bijmaken.
4. Vul in blok 4 de **Standtijd per snijkant** in (hoeveel stuks of minuten een snijkant meegaat), met **Aantal snijkanten** en **Prijs gereedschap (€)**.
5. Vul als je die hebt de **Gemeten cyclustijd**, **Opmerkingen** en foto's in.

![Blok Snijgegevens, met de waarden van de gekozen benchmark in het blauwe vak](gereedschap-3.jpg)

![Blok Resultaten](gereedschap-4.jpg)

Alle snijgegevens zijn vrij. Hoe meer je invult, hoe meer de app uitrekent. Mist er iets, dan zie je een streepje.

## Kiezen waarmee je vergelijkt en opslaan

1. Is dit het gereedschap dat we nu gebruiken? Vink dan **Dit is ons huidige gereedschap (benchmark)** aan.
2. Anders kies je bij **Vergelijk met benchmark** de juiste test. De lijst toont alle benchmarks van dezelfde soort bewerking, ook van andere artikelen. Let dus op het artikelnummer.
3. Kijk in blok 6 naar de berekening.
4. Klik op **Test opslaan**. Je ziet daarna **Test opgeslagen.** en het formulier is weer leeg.

![Blok Berekening met het verschil ten opzichte van de benchmark](gereedschap-5.jpg)

### Voorbeeld

De nieuwe plaat wordt vergeleken met de benchmark CNMG 120408-VB voor F.1001.10.

| | Benchmark | Nieuwe test |
|---|---|---|
| Snijsnelheid vc (m/min) | 200 | 240 |
| Voeding f (mm/omw) | 0,25 | 0,25 |
| Diameter D en lengte L (mm) | 40 en 120 | 40 en 120 |
| Standtijd per snijkant (stuks) | 50 | 100 |
| Snijkanten en prijs | 4 en € 10 | 4 en € 14 |

**Bewerkingstijd** van de nieuwe plaat (de tijd in het materiaal):

- toerental: 240 × 1000 : (3,14 × 40) = ongeveer 1910 omwentelingen per minuut;
- tijd: 120 : (0,25 × 1910) × 60 = **15,1 seconden**;
- de benchmark doet er 18,1 seconden over, dus de nieuwe plaat is 17% sneller.

**Kosten per stuk** (prijs : snijkanten : stuks per snijkant):

- nieuw: € 14 : 4 : 100 = **€ 0,035**;
- benchmark: € 10 : 4 : 50 = € 0,050;
- verschil: 30% goedkoper, ook al is de plaat duurder.

**Prijs per serie** van 120 stuks: € 0,035 × 120 = € 4,20. Met de benchmark is dat € 6,00, dus je bespaart € 1,80.

Het **spaanvolume Q** is hoeveel materiaal er per minuut wordt weggehaald: 240 × 0,25 × 2 = 120 cm³/min, tegen 100 bij de benchmark.

Vul je de standtijd in minuten in? Dan rekent de app die eerst om: minuten × 60 : bewerkingstijd in seconden = stuks per snijkant.

## Tests bekijken en filteren

1. Kies het tabblad **Overzicht**.
2. Tests staan bij elkaar per benchmark. Tests zonder benchmark staan onderaan.
3. Wil je minder zien? Open **Filters** en kies op bewerking, soort, artikelnummer, leverancier, type of operator. Met **Wis filters** zie je alles weer.
4. Met **Excel downloaden** krijg je de tests die je ziet in een Excel-bestand.
5. Tik op een test voor alle gegevens.

![Het overzicht met de benchmark voor F.1001.10 en de tests die ermee vergeleken zijn](gereedschap-6.jpg)

1. **Filters**.
2. **Excel downloaden**. Staat er een filter aan, dan heet de knop **Excel downloaden (gefilterd)**.
3. Een blok per benchmark, met de benchmark bovenaan en per test vier scores.

### Voorbeeld

De test van Demo Snijtechniek heeft +100% standtijd (100 in plaats van 50 stuks), -30% kosten per stuk, -17% tijd en +20% spaanvolume. Alles is groen, dus deze plaat is op alle punten beter.

## Het venster van een test

In het venster zie je alle gegevens, de score en de foto's. Bovenaan stel je de benchmark in. Dat wordt direct bewaard.

![Het venster van een test met de score ten opzichte van de benchmark](gereedschap-7.jpg)

1. De schakelaar waarmee je deze test de benchmark maakt.
2. De keuze met welke benchmark je de test vergelijkt.

## Een rapport naar de leverancier sturen

1. Open de test en ga naar **Rapport naar de leverancier**.
2. Klik op **PDF-rapport maken** en daarna op **PDF downloaden**.
3. Vul het **E-mailadres leverancier** in en klik op **Mail openen**.
4. Je eigen mailprogramma opent met een korte tekst. Voeg de PDF zelf als bijlage toe.

![Onderaan het venster: rapport maken, mailen en wijzigen](gereedschap-8.jpg)

Het rapport is altijd één A4 met hoogstens vier foto's. Het e-mailadres wordt niet bewaard.

## Een test wijzigen of verwijderen

1. Open de test en klap onderaan **Wijzigen of verwijderen** open.
2. Pas de velden aan en klik op **Wijzigingen opslaan**. De bewerking (Draaien, Frezen of Vertanden) kun je niet wijzigen.
3. Verwijderen: vink **Ja, deze test verwijderen** aan en klik op **Test verwijderen**. De foto's verdwijnen mee. Tests die ermee vergeleken werden, hebben daarna geen vergelijking meer.

## De grafiek bekijken

1. Kies het tabblad **Grafiek**.
2. Kies bij **Benchmark** waarmee je wilt vergelijken.
3. Je ziet drie grafieken: standtijd, kosten per stuk en bewerkingstijd. Tik op een balk voor de waarde.

![Grafieken van de benchmark voor F.1001.10 met twee vergeleken tests](gereedschap-9.jpg)

### Voorbeeld

Demo Snijtechniek is op alle drie punten beter (groen). Proef Carbide is op alle drie punten slechter (rood): 20% minder standtijd, 12% duurder per stuk en 11% langzamer.

## Instelblad printen en kopiëren

1. Kies het tabblad **Instelblad** en kies een **Artikel**.
2. Je ziet per soort bewerking het huidige gereedschap met de snijgegevens.
3. Klik op **Instelblad als PDF** om het te printen.
4. Wil je hetzelfde gereedschap voor een ander artikel? Open **Kopiëren naar ander artikel**, kies **Naar artikel** en klik op **Kopiëren**.

![Instelblad van F.1001.10 met het blok voor voordraaien](gereedschap-10.jpg)

Bij kopiëren gaan alleen het gereedschap en de snijgegevens mee. Standtijd, tijden, machine en opmerkingen vul je bij het nieuwe artikel zelf in.

## Kleuren en betekenis

| Kleur of label | Betekenis |
|---|---|
| Groen | Beter dan de benchmark |
| Rood | Slechter dan de benchmark |
| Grijs of **basis** | De benchmark zelf, of niet te vergelijken |
| Zwarte balk in de grafiek | De benchmark |
| Lichtgrijze balk | Gelijk (0%) of niet te vergelijken |
| **Benchmark · huidig** | Het gereedschap dat we nu gebruiken |

Bij kosten en tijd is lager beter. Bij standtijd en spaanvolume is hoger beter.

## Goed om te weten

- Om op te slaan heb je minstens nodig: de soort bewerking, een leverancier, en een type gereedschap of code.
- Per artikel en soort bewerking is er maar één benchmark. Maak je een nieuwe, dan wordt de oude een gewone test. Je krijgt daarvan een melding.
- Staat de code van de leverancier in de catalogus, dan geldt overal de prijs uit de catalogus, ook bij oude tests.
- Artikelnummer, code en houder worden altijd in hoofdletters bewaard.
- De benchmarks worden gebruikt op de pagina **Gereedschapskosten**.
- Spiebaansteken en vertanden hebben eigen velden. Daarbij rekent de app geen spaanvolume uit.

## Problemen oplossen

| Wat zie je | Oorzaak | Wat doe je |
|---|---|---|
| **Kies de soort bewerking.** | De soort bewerking is leeg | Kies hem in blok 1 |
| **Kies of vul een leverancier in.** | De leverancier is leeg | Kies of vul een leverancier in |
| **Vul het type gereedschap of de gereedschapscode in.** | Allebei leeg | Vul één van de twee in |
| **Niet in de catalogus. Vul de gegevens zelf in.** | De code of barcode staat niet in de prijslijst | Vul de gegevens zelf in |
| **Geen barcode herkend.** | De foto is niet goed genoeg | Ga dichterbij, zorg voor licht, of tik het getal in |
| Een streepje bij de berekening | Er mist een gegeven | Vul de snijgegevens, standtijd of prijs aan |
| Geen artikellijst, alleen een invulveld | De voorraad is niet ingelezen | Typ het artikelnummer zelf |
| **Nog geen benchmark** in Grafiek of Instelblad | Er is nog geen test als benchmark gemarkeerd | Maak eerst een benchmark |
| Instelblad kopiëren lukt niet | Het andere artikel heeft al een benchmark voor die soort bewerking | Haal die eerst weg als benchmark in het Overzicht |
