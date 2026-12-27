titel: Werkinstructie Voorraadwaardering
pad: Finance › Voorraadwaardering
lead: Hier zie je wat de voorraad waard is, in totaal, per artikelgroep en per artikel.

## Waarvoor gebruik je deze pagina

Je ziet in welke artikelen het geld in de voorraad zit. De waarde is **voorraad × kostprijs** (niet de verkoopprijs). Alleen de beheerder en de collega's met Finance-toegang zien deze pagina.

## De pagina in één oogopslag

![De pagina met filters, tegels, groepen en artikelen](voorraadwaardering-1.jpg)

1. **Voorraadrapport uit Bemet inlezen**. Bemet is ons ERP-systeem.
2. De bron van de cijfers en wanneer die is bijgewerkt.
3. Filteren op artikelgroep en zoeken. Erboven staat **Negatieve voorraad meetellen**, eronder **Alleen artikelen met voorraad**.
4. De totalen van wat je nu hebt gefilterd.
5. **Per artikelgroep**: grafiek en tabel.
6. **Per artikel**: de tabel, hoogste waarde bovenaan.

## Filteren en zoeken

1. Kies bij **Artikelgroep** een of meer groepen. De groep is het begin van het artikelnummer, tot de eerste punt (F, E, P, S). Leeg betekent alles.
2. Of typ bij **Zoeken op artikelnummer of omschrijving** een deel van het nummer of de naam.
3. Zet **Alleen artikelen met voorraad** uit als je ook artikelen met 0 wilt zien.

De totalen, de grafiek en de tabellen rekenen alleen met wat je ziet.

### Voorbeeld

Zonder filter is de voorraad € 17.254 waard, met 15 artikelen. Groep F is daarvan € 12.226, dat is 70,9%.

## De waarde per artikel bekijken en downloaden

1. Ga naar **Per artikel**.
2. Klik op een kolomkop om anders te sorteren.
3. Klik op **Download als CSV (Excel)** om de lijst in Excel te openen.

![De tabel per artikel met de downloadknop](voorraadwaardering-2.jpg)

### Voorbeeld

F.1008.10 (Voorbeeld heugel 1 m): 210 stuks × € 16,40 = **€ 3.444**.

## Een voorraadrapport inlezen

Zonder eigen rapport gebruikt de pagina de voorraad die op Gegevensbeheer is geïmporteerd (LM_MAT.txt, het voorraadbestand uit Bemet). Wil je voor Finance een ander rapport gebruiken:

1. Klap **Voorraadrapport uit Bemet inlezen** open.
2. Kies het txt-bestand. De kolommen **Artikel nummer**, **Voorraad** en **Kostprijs** moeten erin staan.
3. Controleer het aantal gelezen artikelen.
4. Klik op **Opslaan als voorraadrapport**.

![Een gelezen rapport, klaar om op te slaan](voorraadwaardering-3.jpg)

Daarna staat bovenaan **Bron: voorraadrapport (Finance)**. Dat rapport gaat vanaf dan altijd voor, ook als er later een nieuwe LM_MAT-import is. Lees dus zelf een nieuw rapport in om de cijfers te verversen.

![Na het opslaan: andere bron en andere totalen](voorraadwaardering-4.jpg)

### Voorbeeld

Na het voorbeeldrapport met 9 artikelen is de waarde € 7.608. Er staat 1 artikel met voorraad zonder kostprijs (de ring in groep S) en 1 artikel met negatieve voorraad. De negatieve telt als 0. Zet je **Negatieve voorraad meetellen** aan, dan telt het als min.

## Goed om te weten

- Alle bedragen en artikelen op de plaatjes zijn verzonnen voorbeelden. Het zijn geen echte cijfers van De Gier.
- Een nieuw rapport vervangt het vorige. Er is geen geschiedenis per maand.
- Artikelen met voorraad maar zonder kostprijs worden geteld in een tegel. Pas de kostprijs aan in Bemet.
- Bedragen als € 1.234,50 in het rapport worden goed gelezen.
- De pagina verandert niets aan de voorraad in de rest van de app.

## Problemen oplossen

| Wat zie je | Oorzaak | Wat doe je |
|---|---|---|
| Je hebt geen toegang tot deze pagina | Geen Finance-toegang | Vraag de beheerder |
| Nog geen voorraad gevonden | Er is geen rapport en geen LM_MAT-import | Lees een rapport in |
| Dit lijkt geen voorraadrapport | De kolom met het artikelnummer ontbreekt | Kies het juiste bestand |
| Kolom(men) niet gevonden in het rapport | Voorraad of Kostprijs ontbreekt | Maak het rapport in Bemet met die kolommen |
| Geen artikelen gevonden met deze filters | Filter of zoekwoord te streng | Maak het filter leeg |
| Opslaan mislukt | De opslag voor Finance is niet ingericht | Meld dit bij de beheerder |
| De cijfers zijn oud | Een eigen rapport gaat voor op de nieuwe import | Lees een nieuw rapport in |
