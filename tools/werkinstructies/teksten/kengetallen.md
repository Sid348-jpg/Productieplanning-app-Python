titel: Werkinstructie Kengetallen
pad: Overzicht › Kengetallen
lead: Op Kengetallen zie je de belangrijkste cijfers van productie, kwaliteit en onderhoud bij elkaar. Vanaf een tegel tik je door naar de details.

## Waarvoor gebruik je deze pagina

Je gebruikt deze pagina om snel te zien hoe het ervoor staat. Iedereen aan wie de beheerder de pagina heeft gegeven, kan hem zien. De tegel **Controle** ziet alleen de beheerder.

Dit is niet de startpagina. De startpagina is het **Dashboard** met de plattegrond.

## De pagina in één oogopslag

![De tegels bovenaan Kengetallen](kengetallen-1.jpg)

1. **Productieorders**: aantal openstaande orders. Opent Productieorders.
2. **Voorraad onder minimum**: artikelen met minder voorraad dan het minimum. Opent Voorraadbeheer.
3. **In productie**: aantal bewerkingen (stappen van een order) dat nu loopt, met gestopt, gepland en gereed. Opent de Productieplanning.
4. **Machinebenutting**: gemaakte uren tegenover de capaciteit, in de laatst geïmporteerde week. Opent Machinebenutting.
5. **Non-conformiteiten**: percentage afgekeurde stuks, het aantal en de kosten. Opent Non-conformiteiten.
6. **PCE** (het deel van de doorlooptijd waarin er echt aan de order wordt gewerkt): over de laatste maand. Opent Procesefficiëntie.
7. **Ongeplande stilstand**: dagen stilstand door storingen dit jaar.
8. **Geplande stilstand**: dagen stilstand door onderhoud dit jaar.
9. **Gereedschap test**: aantal gereedschapstests deze maand. Opent Gereedschap test.
10. **Overgeslagen stappen**: verplichte stappen (bijvoorbeeld wassen) die niet zijn gestart, in de laatste 30 dagen. Opent Procesefficiëntie.
11. **Controle**: regels die niet (volledig) zijn afgerond. Opent Gegevensbeheer. Alleen voor de beheerder.

Onder de tegels staat het blok **PCE per route**.

## Doorklikken naar de details

1. Tik op een tegel.
2. De bijbehorende pagina opent.

Je kunt alleen naar een pagina die jij mag openen. De twee stilstandtegels kun je niet aantikken.

### Voorbeeld

De tegel **Voorraad onder minimum** toont **3** van 16 artikelen. Tik erop om in Voorraadbeheer te zien om welke artikelen het gaat.

## De cijfers lezen

- **Machinebenutting**: op het plaatje staat 282 van 985 uur in week 2026-50. 282 ÷ 985 = ongeveer 28,6%. De tegel toont 28,7%, omdat de uren op de tegel zijn afgerond. Loopt de week nog, dan is het cijfer laag.
- **Non-conformiteiten**: afgekeurde stuks ÷ alle gemaakte stuks (goed plus afkeur), over alle registraties. Hier 0,8%, met 86 stuks. De kosten zijn het aantal afgekeurde stuks keer de kostprijs: € 1.361,15.
- **PCE**: 5,4% over 12 orders, met gemiddeld 3,9 werkdagen wachttijd.
- **Stilstand**: hele etmalen (24 uur), vanaf 1 januari. Loopt een storing nog, dan telt hij tot nu. Meldingen waarbij de machine doordraait, tellen niet mee.
- **Gereedschap test**: de regel eronder noemt de beste test tegenover de benchmark (het gereedschap dat je nu gebruikt).

## PCE per route bekijken

Een route is de vaste reeks stappen die een order doorloopt, bijvoorbeeld draaien en dan vertanden.

1. Kies bij het blok **PCE per route** de periode: **1 maand**, **3 maanden** of **6 maanden**.
2. Lees **Totale PCE** en het aantal orders.
3. Lees per route de stappen van links naar rechts. Schuif opzij als de regel niet past.

![PCE per route over 1 maand](kengetallen-2.jpg)

1. De periodeknoppen.
2. De totale PCE van de orders in de routes.

Zo lees je een regel:

- Links staan de route, het aantal orders en de PCE van de hele route.
- Lichtrood is een stap op een machine, met de PCE van die stap.
- Donkerrood is de gemiddelde wachttijd vóór de volgende machinestap, in werkdagen (dg). Een werkdag is 14,75 uur.
- Grijs is een stap zonder machine: **Invoer order**, **Wachten op materiaal** en **Inboeken** (van de laatste bewerking tot productie gereed in Bemet, het bedrijfssysteem).
- Blauw is een parkeerplaats, met de gemiddelde tijd op die plek. Een streepje betekent dat er geen tijd op die plek bekend is.

De PCE van een stap is: bewerkingstijd ÷ (wachttijd vóór de stap + tijd op de machine).

### Voorbeeld

Bij **Route 5 · Frezen + afpersen** wachten de 2 orders gemiddeld 7,1 werkdagen voor het frezen. De PCE van het frezen is daardoor maar 2,6%. Over de hele route is het 4,8%.

![Dezelfde pagina over 3 maanden](kengetallen-3.jpg)

Kies je **3 maanden**, dan tellen hier 35 orders mee in plaats van 10, en is de totale PCE 6,7% in plaats van 6,3%.

## Kleuren en betekenis

| Wat | Groen | Oranje | Rood |
|---|---|---|---|
| Machinebenutting | 80% of hoger | 50% tot 80% | onder 50% |
| Non-conformiteiten | onder 5% | 5% tot 10% | 10% of hoger |
| PCE | 60% of hoger | 40% tot 60% | onder 40% |
| Overgeslagen stappen | 0 | | 1 of meer |
| Controle | 0 | alleen gewone punten | er zijn rode punten |
| Voorraad onder minimum | | | 1 of meer |

Ongeplande stilstand is altijd donkerrood en geplande stilstand altijd blauw. Dat is de soort, geen oordeel.

## Goed om te weten

- Alleen complete orders staan in **PCE per route**. Elke geplande stap moet in de app gestart, gestopt en gereedgemeld zijn (wassen alleen gestart en gestopt). Ook moet de order in Bemet productie gereed zijn. Daarom kan de PCE-tegel meer orders tellen: hier 12, tegenover 10 in de routes, met 2 orders nog niet compleet.
- De cijfers worden 15 minuten onthouden. Wat je in de app wijzigt, telt direct mee. Gegevens uit de automatische import zie je binnen 15 minuten.
- Stilstand wordt na 1 minuut opnieuw gelezen.
- De beheerder kan met **Gegevens verversen** in het menu alles opnieuw ophalen.

## Problemen oplossen

| Wat zie je | Oorzaak | Wat doe je |
|---|---|---|
| Een tegel met **-** en "Laden mislukt" | Dat onderdeel kon niet worden gelezen | Ververs later; blijft het, meld het bij de beheerder |
| "Geen planning geladen" of "Geen uren geladen" | De gegevens zijn nog niet geïmporteerd | Vraag de beheerder te importeren |
| "Geen orders laatste maand" bij PCE | Er zijn in 30 dagen geen orders afgewerkt | Kijk op de PCE-pagina naar een langere periode |
| "x van y zonder start/stop" bij een stap | Die stap is bij sommige orders niet in de app gestart en gestopt | Start en stop elke stap in de app |
| "x van y zonder gereed-datum" bij Inboeken | De datum productie gereed ontbreekt | Controleer de import van de orderhistorie |
| "PCE per route kon niet worden geladen." | Fout bij het rekenen | Ververs de pagina of meld het bij de beheerder |
