titel: Werkinstructie Gegevensbeheer
pad: Beheer › Gegevensbeheer
lead: Hier lees je de bestanden uit Bemet in en beheer je vrije dagen, controles en de lijsten van Gereedschap test.

## Waarvoor gebruik je deze pagina

Bemet is ons ERP-systeem. De app krijgt de gegevens uit Bemet via bestanden die je hier importeert. Ook houd je hier de vrije dagen bij, controleer je of orders goed zijn afgerond en beheer je leveranciers, catalogus en parameters van Gereedschap test. Alleen de beheerder ziet deze pagina.

## De pagina in één oogopslag

![De tabbladen en de eerste importblokken](gegevensbeheer-1.jpg)

1. De zes tabbladen: **Importeren**, **Vrije dagen**, **Controle**, **Leveranciers**, **Catalogus** en **Parameters**.
2. **Productieorders importeren**.
3. **Assemblageplanning importeren**.
4. **Weekbezetting importeren**.

Scroll je verder, dan volgen geproduceerde uren, voorraad, vervallen artikelen, orderhistorie en afkeurlijsten.

## Een bestand importeren

1. Maak de export in Bemet.
2. Kijk in het blok bij **Te laden bestand** en **Nu in de app**. Zo zie je wat er nu staat en van wanneer.
3. Kies het bestand met **Upload**.
4. Lees de blauwe melding: hoeveel regels zijn er gelezen en wat wordt vervangen?
5. Klik op **Importeren**. Er verschijnt een melding dat het bewaard is.

![Productieorders: gelezen, nog niet geïmporteerd](gegevensbeheer-2.jpg)

### Voorbeeld: productieorders

In het voorbeeldbestand staan 3 open orders. Afgeronde orders (status 9 t/m X) laat de app weg. De datum invoer wordt apart bewaard en blijft altijd staan.

![Geproduceerde uren: de app vertelt welke weken nieuw zijn en welke vervangen worden](gegevensbeheer-3.jpg)

### Voorbeeld: geproduceerde uren

Het bestand heeft 3 regels (21,75 uur). Week 2026-51 is nieuw, week 2026-50 wordt vervangen. Alle andere weken blijven staan.

## Welk bestand voor welk blok

| Blok | Bestand | Wat gebeurt er | Wat verandert er daarna |
|---|---|---|---|
| Productieorders | OI_INPRO.txt | Vervangt de orderlijst | Productieorders, Voorraadbeheer (orders per artikel), Dashboard, orders volgen, Gereedschapskosten, PCE, Kengetallen |
| Assemblageplanning | Bemet-export Calc WerkVB (CSV) | Vervangt de planning; gereed gemelde regels gaan ook naar de klantenapp | Assemblageplanning, Klanten, orders volgen |
| Weekbezetting | WB_WEEKBEZ.txt | Vervangt de weekbezetting helemaal | Productieplanning, Machinebenutting, status bij Productieorders, Kengetallen, PCE, Tijdsanalyse |
| Geproduceerde uren | AO_TIJDR.txt | Vervangt alleen de weken in het bestand | Machinebenutting, Kengetallen, gerealiseerde waarde bij Machine-uurtarieven |
| Voorraad en prijzen | LM_MAT.txt | Vervangt de voorraad | Voorraadbeheer, Productieplanning, Dashboard en TV-weergave, Non-conformiteiten (kosten), Gereedschap test, Voorraadwaardering |
| Vervallen artikelen | LM_MAT_VERVALLEN.txt | Vervangt de lijst met oude artikelen (alleen kostprijs, telt niet als voorraad) | Non-conformiteiten |
| Orderhistorie | DO_ORDER.txt | Voegt toe en werkt bij; de rest blijft | PCE, Voorraadbeheer (geproduceerd dit jaar), Gereedschapskosten, Kengetallen |
| Afkeurlijsten | Excel (.xlsx): Sprints/CTX, EMAG, Hecs, Vertanding | Vervangt alleen de gekozen lijst | Non-conformiteiten |

PCE is de Procesefficiëntie: hoe snel een order door de productie gaat. Voorraadwaardering verandert niet als Finance een eigen voorraadrapport heeft opgeslagen. Uit DO_ORDER gebruikt de app alleen artikelen die met F of P beginnen.

Voor inkoop en uitbesteding (harderij, verzinken) is hier geen blok. Die bestanden komen alleen binnen via de automatische import op de kantoor-pc.

## Een verkeerd bestand

De app weigert bij **Voorraad en prijzen** een bestand met vervallen artikelen. Zo wordt de voorraad niet overschreven.

![De melding bij het verkeerde voorraadbestand](gegevensbeheer-4.jpg)

## Afkeurlijsten importeren

1. Kies bij **Afkeurlijsten importeren** een of meer Excelbestanden.
2. Controleer per bestand **Welke afkeurlijst is dit?**. De app raadt dit uit de bestandsnaam.
3. Lees de samenvatting. Klap **Wat er verbeterd wordt** open om te zien wat de app aanpast.
4. Klik op **Importeren**.

![Een gelezen afkeurlijst met de verbeteringen](gegevensbeheer-5.jpg)

### Voorbeeld

3 regels van 02-03-2026 t/m 04-05-2026, 230 geproduceerd en 6 afkeur. Op 1 regel verbetert de app het artikelnummer (kleine letter f wordt F) en zet ze 2 stuks afkeur zonder oorzaak op onbekend.

## Vrije dagen bijhouden

1. Open het tabblad **Vrije dagen**.
2. Pas de tabel aan. Een regel erbij doe je met **+**; verwijderen door links aan te vinken en op het prullenbakje te klikken.
3. Klik op **Wijzigingen opslaan**.
4. Of plak uit Excel: één dag per regel (datum en omschrijving) en klik op **Toevoegen aan de lijst**.

![De lijst met vrije dagen en het plakvak](gegevensbeheer-6.jpg)

### Voorbeeld

In de lijst staan 25-12-2026 (Eerste Kerstdag) en 01-01-2027 (Nieuwjaarsdag). Deze dagen tellen niet mee in PCE, Kengetallen en Stilstandkosten. De grijze regels in het plakvak zijn alleen een voorbeeld.

## Controleren of orders goed zijn afgerond

1. Open het tabblad **Controle**.
2. Klik op een soort om te filteren. Klik nog een keer om alles te zien.
3. Kies eventueel een **Operator**.
4. Los het op op de plek waar het hoort (bijvoorbeeld gereed melden). De regel verdwijnt dan vanzelf. Op dit tabblad verander je niets.

![De lijst met orders die niet goed zijn afgerond](gegevensbeheer-7.jpg)

### Voorbeeld

Er zijn 7 regels "Gereed, geen meetrapport". De oudste is F.1001.10, order 80001/001, op DR0042 door operator Jan Voorbeeld, 84 dagen geleden.

## Leveranciers beheren

1. Een nieuwe: typ de naam bij **Nieuwe leverancier** en klik op **Toevoegen**.
2. Klap een leverancier open. Je kunt een logo uploaden (**Logo opslaan**), de naam wijzigen (**Naam opslaan**) of hem samenvoegen met een dubbele (vink **Ja, samenvoegen** aan en klik op **Samenvoegen**).
3. **Verwijderen** kan alleen als er 0 tests bij staan.

![Een opengeklapte leverancier](gegevensbeheer-8.jpg)

## Een prijslijst in de catalogus zetten

Een catalogus is de lijst met gereedschap, code en prijs per leverancier.

1. Open **Catalogus** en kies de **Leverancier** (of een nieuwe).
2. Upload de **Prijslijst (Excel of CSV)**.
3. Controleer bij **Welke kolom is welke?** de kolommen. Code is verplicht.
4. Kijk naar het aantal nieuwe, gewijzigde en ongewijzigde artikelen en klik op **Importeren**.

![Een gelezen prijslijst vóór het importeren](gegevensbeheer-9.jpg)

### Voorbeeld

Proef Carbide: 3 artikelen gelezen, 3 nieuw, 0 met een andere prijs, 0 ongewijzigd. De app verwijdert niets uit de catalogus.

## Parameters aanpassen

Parameters zijn de extra velden in het formulier van Gereedschap test.

1. Open **Parameters** en kies **Draaien**, **Frezen** of **Vertanden**.
2. Klap een parameter open. Wijzig **Naam**, **Eenheid** of **Volgorde** (laag staat bovenaan) en klik op **Opslaan**.
3. Verwijderen: vink **Ja, ... verwijderen** aan en klik op **Verwijderen**. Waarden in oude tests blijven bewaard.

Een nieuwe parameter maak je in het formulier van Gereedschap test zelf.

![De parameter Koelmiddeldruk bij Draaien](gegevensbeheer-10.jpg)

## Kleuren en betekenis

| Kleur op tabblad Controle | Betekenis |
|---|---|
| Donkerrood | Stap overgeslagen |
| Oranje | Loopt nog, of gestopt en niet gereed gemeld |
| Rood | Loopt al meer dan 24 uur, gestopt al meer dan 48 uur, of gereed maar tijden of start ontbreken |
| Blauw | Gereed, geen meetrapport |

## Goed om te weten

- Alle namen, orders en prijzen op de plaatjes zijn verzonnen voorbeelden.
- Een import is meteen voor iedereen. Controleer daarom eerst de blauwe melding.
- Een deel van de bestanden wordt ook automatisch geïmporteerd vanaf de kantoor-pc. Assemblage en afkeurlijsten niet: die doe je hier.
- Een nieuwe naam bij een leverancier of parameter wordt ook in de opgeslagen tests aangepast.

## Problemen oplossen

| Wat zie je | Oorzaak | Wat doe je |
|---|---|---|
| Deze pagina is alleen voor de beheerder | Je bent geen beheerder | Vraag de beheerder |
| ... is de lijst met vervallen artikelen | Verkeerd blok | Gebruik **Vervallen artikelen importeren** |
| Onbekende oorzaakkolommen in de afkeurlijst | Tussen de kolom datum en percentage afkeur staat een kolom die de app niet als oorzaak kent | Zet de kolommen goed, of laat de oorzaak toevoegen in de app |
| Deze regels konden niet gelezen worden | Een geplakte vrije dag heeft geen goede datum | Gebruik dd-mm-jjjj |
| Verwijderen kan niet bij een leverancier | Er staan nog tests bij | Voeg samen met een andere leverancier |
| De cijfers in de app lijken oud | Niet of niet recent geïmporteerd | Kijk bij **Nu in de app** naar de datum |
